# Threading allows tasks to execute in the background
from threading import Thread, Condition

# Used to create unique task identifiers
import uuid

# Used to safely copy task information
from copy import deepcopy

# Used to record execution timestamps
from datetime import datetime, timezone

# Used for short demonstration delays between stages
import time

# Used to report API errors
from fastapi import HTTPException

# Import database connection
from database import get_connection

# Import intervention logging functionality
from core.quarantine import record_control_action


# ----------------------------------------
# CUSTOM TASK CANCELLATION EXCEPTION
# ----------------------------------------

# Raised when a human stops an ongoing task
class TaskCancelled(Exception):
    pass


# ----------------------------------------
# TASK CONTROLLER
# ----------------------------------------

class TaskController:

    def __init__(self):

        # Condition allows safe communication between
        # the background worker and API requests
        self.condition = Condition()

        # Store the latest task and its current state
        self.current_task = None

        # Store the background worker
        self.worker = None


    # Store an operator intervention in SQLite
    def record_action(self, action, reason, task_id):

        connection = get_connection()

        try:

            record_control_action(
                connection=connection,
                action=action,
                task_id=task_id,
                performed_by="Human Operator",
                reason=reason
            )

            connection.commit()

        finally:
            connection.close()


    # Add a timestamped message to the live activity log
    def add_log(self, agent, action):

        self.current_task["logs"].append({
            "agent": agent,

            "action": action,

            "timestamp": datetime.now(
                timezone.utc
            ).isoformat()
        })


    # Start a new background task
    def start_task(self, sales):

        # Import locally to avoid circular imports
        from core.orchestrator import execute_task

        with self.condition:

            # Allow only one active background task at a time
            if self.worker and self.worker.is_alive():

                raise HTTPException(
                    status_code=409,
                    detail="Another task is already running"
                )

            # Generate a unique identifier for this task
            task_id = str(uuid.uuid4())

            # Initialize task information
            self.current_task = {
                "task_id": task_id,

                "status": "Running",

                "progress": 0,

                "current_agent": None,

                "current_action": "Initializing task",

                "logs": [],

                "result": None,

                "error": None,

                "started_at": datetime.now(
                    timezone.utc
                ).isoformat()
            }

            # Record task initialization
            self.add_log(
                "System",
                "Task started by human operator"
            )

            # Store the task start event
            self.record_action(
                "TASK_STARTED",
                "Background task started",
                task_id
            )

            # Create a background worker
            self.worker = Thread(
                target=self.run_worker,
                args=(execute_task, list(sales), task_id),
                daemon=True
            )

            # Begin background execution
            self.worker.start()

            # Return immediately so that the frontend
            # can monitor or control the running task
            return {
                "task_id": task_id,
                "status": "Running",
                "message": "Task started successfully"
            }


    # Execute the actual multi-agent workflow
    def run_worker(self, execute_task, sales, task_id):

        try:

            # Pass this controller to the orchestrator
            # so that it can check for pause and stop requests
            result = execute_task(
                sales,
                controller=self,
                task_id=task_id
            )

            with self.condition:

                # Store the completed task result
                self.current_task["result"] = result

                self.current_task["status"] = result["status"]

                self.current_task["progress"] = 100

                self.current_task["current_agent"] = None

                self.current_task["current_action"] = (
                    "Task execution finished"
                )

                self.add_log(
                    "System",
                    "Task execution finished"
                )

        except TaskCancelled:

            # Handle emergency cancellation
            with self.condition:

                self.current_task["status"] = "Stopped"

                self.current_task["current_agent"] = None

                self.current_task["current_action"] = (
                    "Stopped by human operator"
                )

                self.add_log(
                    "System",
                    "Task stopped before completion"
                )

        except Exception as error:

            # Record unexpected task failures
            with self.condition:

                self.current_task["status"] = "Failed"

                self.current_task["current_agent"] = None

                # Return useful validation messages
                # without exposing internal server details
                if isinstance(error, HTTPException):
                    self.current_task["error"] = error.detail
                else:
                    self.current_task["error"] = (
                        "Task execution failed. Check backend logs."
                    )

                self.add_log(
                    "System",
                    "Task execution failed"
                )

            # Print the error in the backend terminal
            print("Background task error:", error)


    # Check whether execution is allowed to continue
    # The orchestrator calls this before each major stage
    def checkpoint(self, agent, action, progress):

        with self.condition:

            # Remain paused until the operator resumes
            # or stops the current task
            while self.current_task["status"] == "Paused":
                self.condition.wait()

            # Immediately exit at this checkpoint if stopped
            if self.current_task["status"] == "Stopping":
                raise TaskCancelled()

            # Update live task information
            self.current_task["current_agent"] = agent

            self.current_task["current_action"] = action

            self.current_task["progress"] = progress

            # Record the current agent activity
            self.add_log(agent, action)

            # Add a short delay so that users can observe
            # each stage during the demonstration
            # This delay is interruptible
            deadline = time.monotonic() + 2

            while True:

                # Stop execution when requested
                if self.current_task["status"] == "Stopping":
                    raise TaskCancelled()

                # Wait for the operator to resume execution
                if self.current_task["status"] == "Paused":

                    self.condition.wait()

                    continue

                # Calculate remaining demonstration time
                remaining = deadline - time.monotonic()

                if remaining <= 0:
                    break

                # Wait without blocking control requests
                self.condition.wait(timeout=remaining)


    # Save the final task only if it was not cancelled
    def finalize(self, save_function):

        with self.condition:

            # Do not finalize while the task is paused
            while self.current_task["status"] == "Paused":
                self.condition.wait()

            # Prevent stopped tasks from receiving rewards
            if self.current_task["status"] == "Stopping":
                raise TaskCancelled()

            # Mark the final database transaction as started
            self.current_task["status"] = "Finalizing"

            # Complete the database transaction once
            return save_function()


    # Pause the current task
    def pause_task(self):

        with self.condition:

            # Only running tasks can be paused
            if (
                self.current_task is None
                or self.current_task["status"] != "Running"
            ):

                raise HTTPException(
                    status_code=409,
                    detail="No running task available to pause"
                )

            # Record the intervention before changing state
            self.record_action(
                "TASK_PAUSED",
                "Task paused by operator",
                self.current_task["task_id"]
            )

            # Change the task state
            self.current_task["status"] = "Paused"

            self.add_log(
                "Human Operator",
                "Paused task execution"
            )

            # Notify the background worker
            self.condition.notify_all()

            return {
                "status": "Paused",
                "message": "Task paused successfully"
            }


    # Resume a previously paused task
    def resume_task(self):

        with self.condition:

            # Only paused tasks can be resumed
            if (
                self.current_task is None
                or self.current_task["status"] != "Paused"
            ):

                raise HTTPException(
                    status_code=409,
                    detail="No paused task available"
                )

            self.record_action(
                "TASK_RESUMED",
                "Task resumed by operator",
                self.current_task["task_id"]
            )

            # Continue background execution
            self.current_task["status"] = "Running"

            self.add_log(
                "Human Operator",
                "Resumed task execution"
            )

            # Wake the paused worker
            self.condition.notify_all()

            return {
                "status": "Running",
                "message": "Task resumed successfully"
            }


    # Stop the currently running or paused task
    def stop_task(self):

        with self.condition:

            if (
                self.current_task is None
                or self.current_task["status"]
                not in ["Running", "Paused"]
            ):

                raise HTTPException(
                    status_code=409,
                    detail="No active task available to stop"
                )

            # Request cooperative cancellation
            self.current_task["status"] = "Stopping"

            self.add_log(
                "Human Operator",
                "Emergency stop requested"
            )

            # Wake the worker even if it is currently paused
            self.condition.notify_all()

            self.record_action(
                "EMERGENCY_STOP",
                "Emergency stop requested by operator",
                self.current_task["task_id"]
            )

            return {
                "status": "Stopping",
                "message": "Emergency stop requested"
            }


    # Retrieve the current state of the task
    def get_status(self):

        with self.condition:

            # No task has been started yet
            if self.current_task is None:

                return {
                    "status": "Idle",
                    "progress": 0,
                    "logs": [],
                    "result": None
                }

            # Return a copy to avoid exposing mutable state
            return deepcopy(self.current_task)


# Create one shared task controller for the backend
task_controller = TaskController()