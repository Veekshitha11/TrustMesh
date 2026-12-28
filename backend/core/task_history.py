# JSON helps store dictionaries and lists in SQLite
import json

# Import our existing database connection
from database import get_connection

# Import reputation engine functions
from core.reputation import (
    generate_dataset_hash,
    process_reputation
)


# ----------------------------------------
# SAVE A TASK AND UPDATE REPUTATION
# ----------------------------------------

def save_task(
    task_result,
    sales,
    participants,
    submitted_report,
    responsible_agent_id=None
):

    # Establish a database connection
    connection = get_connection()

    try:
        # Start a database transaction
        # This prevents simultaneous tasks from receiving
        # duplicate rewards for the same dataset
        connection.execute("BEGIN IMMEDIATE")

        # Generate a unique fingerprint for the dataset
        dataset_hash = generate_dataset_hash(sales)

        # Retrieve the task's unique identifier
        task_id = task_result["task_id"]

        # Store the task before updating reputation
        # This ensures the task exists for foreign key references
        connection.execute("""
            INSERT INTO tasks (
                task_id,
                input_data,
                dataset_hash,
                status,
                agents_involved,
                analysis,
                report,
                verification,
                reputation_changes,
                activity_logs,
                execution_time_ms,
                started_at,
                completed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            task_id,

            # Convert the original dataset into JSON
            json.dumps(sales),

            dataset_hash,

            task_result["status"],

            # Convert dictionaries and lists into JSON strings
            json.dumps(task_result["agents_involved"]),

            json.dumps(task_result["analysis"]),

            # Preserve submitted reports for auditing
            # even when they fail verification
            json.dumps(submitted_report),

            json.dumps(task_result["verification"]),

            # Reputation changes will be added below
            json.dumps({}),

            json.dumps(task_result["activity_logs"]),

            task_result["execution_time_ms"],

            task_result["started_at"],

            task_result["completed_at"]
        ))

        # Calculate reputation rewards or penalties
        reputation_result = process_reputation(
            connection=connection,
            task_id=task_id,
            dataset_hash=dataset_hash,
            participants=participants,
            verification=task_result["verification"],
            responsible_agent_id=responsible_agent_id
        )

        # Add the reputation decision to activity logs
        task_result["activity_logs"].append({
            "agent": "Reputation Engine",
            "action": reputation_result["message"],
            "status": "Processed",
            "timestamp": task_result["completed_at"]
        })

        # Update the task with the reputation results
        # and the final activity logs
        connection.execute("""
            UPDATE tasks
            SET reputation_changes = ?,
                activity_logs = ?
            WHERE task_id = ?
        """, (
            json.dumps(reputation_result),
            json.dumps(task_result["activity_logs"]),
            task_id
        ))

        # Save the task and all reputation changes together
        connection.commit()

        # Include reputation information in the API response
        task_result["reputation"] = reputation_result

        return task_result

    except Exception:

        # Undo all changes if any operation fails
        connection.rollback()

        # Pass the exception to the calling function
        raise

    finally:
        # Always release the database connection
        connection.close()


# ----------------------------------------
# FORMAT DATABASE RECORDS
# ----------------------------------------

# Convert stored JSON strings back into Python objects
def format_task(row):

    # Convert the SQLite row into a dictionary
    task = dict(row)

    # Convert the original dataset back into a list
    task["input_data"] = json.loads(
        task["input_data"]
    )

    # Restore participating agent information
    task["agents_involved"] = json.loads(
        task["agents_involved"]
    )

    # Restore analytical results
    task["analysis"] = json.loads(
        task["analysis"]
    )

    # Restore the submitted report for auditing
    submitted_report = json.loads(
        task["report"]
    )

    # Restore the verification results
    task["verification"] = json.loads(
        task["verification"]
    )

    # Only present verified reports as approved output
    if task["verification"]["verified"]:

        task["report"] = submitted_report

    else:

        # Preserve rejected work separately for inspection
        task["report"] = None

        task["rejected_report"] = submitted_report

    # Restore reputation changes
    task["reputation"] = json.loads(
        task.pop("reputation_changes")
    )

    # Restore activity logs
    task["activity_logs"] = json.loads(
        task["activity_logs"]
    )

    return task


# ----------------------------------------
# GET ALL PREVIOUS TASKS
# ----------------------------------------

def get_all_tasks(limit=50, offset=0):

    connection = get_connection()

    try:
        # Retrieve tasks from newest to oldest
        # Limit and offset help support pagination
        tasks = connection.execute("""
            SELECT *
            FROM tasks
            ORDER BY completed_at DESC, task_id DESC
            LIMIT ? OFFSET ?
        """, (
            limit,
            offset
        )).fetchall()

        # Convert all database rows into readable dictionaries
        return [
            format_task(task)
            for task in tasks
        ]

    finally:
        connection.close()


# ----------------------------------------
# GET ONE SPECIFIC TASK
# ----------------------------------------

def get_task_by_id(task_id):

    connection = get_connection()

    try:
        # Find the task corresponding to the supplied ID
        task = connection.execute("""
            SELECT *
            FROM tasks
            WHERE task_id = ?
        """, (task_id,)).fetchone()

        # Return None if the task does not exist
        if task is None:
            return None

        # Return the formatted task details
        return format_task(task)

    finally:
        connection.close()


# ----------------------------------------
# GET DASHBOARD STATISTICS
# ----------------------------------------

def get_dashboard_stats():

    connection = get_connection()

    try:
        # Count all registered agents
        total_agents = connection.execute("""
            SELECT COUNT(*) FROM agents
        """).fetchone()[0]

        # Count active and verified agents
        active_agents = connection.execute("""
            SELECT COUNT(*)
            FROM agents
            WHERE status = 'active'
            AND verified = 1
        """).fetchone()[0]

        # Count all saved tasks
        total_tasks = connection.execute("""
            SELECT COUNT(*) FROM tasks
        """).fetchone()[0]

        # Count successfully completed tasks
        completed_tasks = connection.execute("""
            SELECT COUNT(*)
            FROM tasks
            WHERE status = 'Completed'
        """).fetchone()[0]

        # Count rejected tasks
        rejected_tasks = connection.execute("""
            SELECT COUNT(*)
            FROM tasks
            WHERE status = 'Rejected'
        """).fetchone()[0]

        # Calculate average reputation of all agents
        average_reputation = connection.execute("""
            SELECT AVG(reputation)
            FROM agents
        """).fetchone()[0]

        # Calculate average task execution time
        average_execution_time = connection.execute("""
            SELECT AVG(execution_time_ms)
            FROM tasks
        """).fetchone()[0]

        # Calculate the task success percentage
        # Prevent division by zero when no tasks exist
        if total_tasks > 0:

            success_rate = round(
                (completed_tasks / total_tasks) * 100,
                2
            )

        else:
            success_rate = 0

        # Return statistics for the frontend dashboard
        return {
            "total_agents": total_agents,

            "active_agents": active_agents,

            "total_tasks": total_tasks,

            "completed_tasks": completed_tasks,

            "rejected_tasks": rejected_tasks,

            "success_rate": success_rate,

            "average_reputation": round(
                average_reputation or 0,
                2
            ),

            "average_execution_time_ms": round(
                average_execution_time or 0,
                2
            )
        }

    finally:
        connection.close()