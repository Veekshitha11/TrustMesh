# ============================================================
# TRUSTMESH - ISOLATED DEMO MODE
# ============================================================
# Allows judges to explore TrustMesh without an operator key.
#
# Each demo receives:
# - A separate temporary database
# - Independent agent identities
# - Independent task execution
# - Separate reputation history
# - Local recommendations
# - A 10-minute session lifetime
# ============================================================


# Generate random demo session identifiers
import secrets

# Create temporary folders for demo databases
import tempfile

# Manage concurrent requests and session cleanup
import threading

# Track session expiry and request limits
import time

# Store recent request timestamps
from collections import deque

# Run demo sessions in separate Python processes
from multiprocessing import get_context

# Manage database and key paths
from pathlib import Path

# Return appropriate API errors
from fastapi import HTTPException

# Validate incoming demo requests
from pydantic import BaseModel, Field

# Import the existing TrustMesh backend
import main as m


# ============================================================
# EXISTING FASTAPI APPLICATION
# ============================================================

# Reuse all existing TrustMesh endpoints, startup logic,
# CORS configuration and operator authentication.
app = m.app


# ============================================================
# DEMO CONFIGURATION
# ============================================================

# Store currently active demo sessions
sessions = {}

# Protect shared session information
lock = threading.Lock()

# Record recent demo creation requests
starts = deque()

# Demo lifetime in seconds
SESSION_DURATION = 600

# Maximum simultaneous demo sessions
MAX_SESSIONS = 2

# Maximum new demo sessions per minute
MAX_STARTS = 6

# Maximum expensive operations per session per minute
MAX_OPERATIONS = 12


# ============================================================
# REQUEST VALIDATION
# ============================================================

class Call(BaseModel):
    """
    Validate requests made by demo users.
    """

    # Temporary demo session token
    token: str = Field(
        min_length=32,
        max_length=80
    )

    # Requested demo operation
    action: str = Field(
        max_length=120
    )

    # Pagination limit
    limit: int = Field(
        default=50,
        ge=1,
        le=100
    )

    # Pagination offset
    offset: int = Field(
        default=0,
        ge=0,
        le=100000
    )

    # Reuse the existing sales dataset validation
    task: m.TaskRequest | None = None


# ============================================================
# ISOLATED DEMO WORKER
# ============================================================

def worker(pipe, folder):
    """
    Run an independent TrustMesh environment.

    This function executes inside a separate Python process.
    Changes made here do not modify the operator's database
    or task controller.
    """

    # Import database and agent modules inside the worker
    import database

    from core import security

    from agents import reporter

    # Use a separate SQLite database for this demo
    database.DATABASE_PATH = Path(folder) / "demo.db"

    # Store demo agent identities separately
    security.KEY_DIRECTORY = Path(folder) / "keys"

    # Disable paid or external AI calls in demo mode.
    # Nova will use the existing local recommendation logic.
    reporter.generate_ai_insights = lambda metrics: {
        "content": None,
        "fallback_used": True,
        "attempted_providers": []
    }

    # Initialize the isolated database
    m.initialize_database()

    # Register Atlas, Nova and Sentinel
    m.initialize_agents()

    # Generate independent agent identities
    m.initialize_agent_keys()

    # Use this worker's independent task controller
    ctl = m.task_controller


    # --------------------------------------------------------
    # ALLOWED DEMO OPERATIONS
    # --------------------------------------------------------
    # Only these operations can be executed by demo users.
    # Administrative suspension and restoration are excluded.
    # --------------------------------------------------------

    routes = {

        # Agent profiles
        "/agents": m.list_agents,

        # Dashboard statistics
        "/dashboard/stats": m.dashboard_statistics,

        # Security simulation statistics
        "/attacks/stats": m.attack_statistics,

        # Current demo task status
        "/control/status": ctl.get_status,

        # Control only this demo's task
        "/control/pause": ctl.pause_task,
        "/control/resume": ctl.resume_task,
        "/control/stop": ctl.stop_task,

        # Existing isolated security simulations
        "/attacks/impersonation": (
            m.run_impersonation_attack
        ),

        "/attacks/fake-reviews": (
            m.run_fake_review_attack
        ),

        "/attacks/bad-work": (
            m.run_bad_work_attack
        ),

        "/attacks/run-all": (
            m.run_all_attacks
        ),
    }


    # --------------------------------------------------------
    # AGENT REPUTATION HISTORY
    # --------------------------------------------------------

    # Allow reputation history for demo agents only
    for agent in m.list_agents():

        uid = agent["id"]

        routes[f"/agents/{uid}/reputation"] = (
            lambda uid=uid:
                m.agent_reputation_history(uid)
        )


    # Inform the parent application that initialization finished
    pipe.send((200, "ready"))


    # --------------------------------------------------------
    # PROCESS DEMO REQUESTS
    # --------------------------------------------------------

    while True:

        try:
            # Wait for the next validated demo request
            req = pipe.recv()

        except EOFError:

            # Stop when the parent connection closes
            return

        # Stop when the session is closed
        if req is None:
            return

        try:

            # Determine which operation was requested
            path = req.action

            # Retrieve the isolated task history
            if path == "/tasks":

                data = m.list_tasks(
                    req.limit,
                    req.offset
                )

            # Retrieve isolated security history
            elif path == "/attacks/history":

                data = m.attack_history(
                    req.limit
                )

            # Start a collaborative task in this demo
            elif path == "/tasks/execute" and req.task:

                data = ctl.start_task(
                    req.task.sales
                )

            # Execute an explicitly allowed operation
            elif path in routes:

                data = routes[path]()

            # Reject unsupported or administrative operations
            else:

                raise HTTPException(
                    status_code=403,
                    detail="Unavailable in demo mode"
                )

            # Return the successful operation result
            pipe.send((200, data))

        except HTTPException as exc:

            # Preserve application validation errors
            pipe.send((
                exc.status_code,
                exc.detail
            ))

        except Exception:

            # Avoid exposing internal application details
            pipe.send((
                500,
                "Demo operation failed"
            ))


# ============================================================
# DEMO SESSION MANAGEMENT
# ============================================================

class Session:
    """
    Manage an individual judge's temporary demo environment.
    """

    def __init__(self):

        # Prevent simultaneous access to the worker connection
        self.busy = threading.Lock()

        # Store recent expensive operations
        self.calls = deque()

        # Create a temporary directory for database and keys
        self.folder = tempfile.TemporaryDirectory()

        # Create an isolated Python process
        ctx = get_context("spawn")

        # Create communication between backend and worker
        self.pipe, child = ctx.Pipe()

        # Configure the demo worker
        self.process = ctx.Process(
            target=worker,
            args=(
                child,
                self.folder.name
            ),
            daemon=True
        )

        # Start the isolated demo environment
        self.process.start()

        # Close the unused communication endpoint
        child.close()

        # Set the expiration time
        self.expires = (
            time.monotonic() + SESSION_DURATION
        )


    def close(self):
        """
        Stop the isolated process and remove temporary data.
        """

        # Stop the worker if it is still running
        if self.process.is_alive():
            self.process.terminate()

        # Wait until the process exits
        self.process.join()

        # Close the communication channel
        self.pipe.close()

        # Remove the temporary database and keys
        self.folder.cleanup()


# ============================================================
# REQUEST RATE LIMITING
# ============================================================

def check_rate(events, maximum):
    """
    Prevent excessive operations within a one-minute window.
    """

    # Obtain the current monotonic time
    now = time.monotonic()

    # Remove timestamps older than one minute
    while events and events[0] < now - 60:

        events.popleft()

    # Reject excessive requests
    if len(events) >= maximum:

        raise HTTPException(
            status_code=429,
            detail=(
                "Demo limit reached. "
                "Try again in a minute."
            )
        )

    # Record the new operation
    events.append(now)


# ============================================================
# SESSION CLEANUP
# ============================================================

def remove(token):
    """
    Remove an expired or manually closed demo session.
    """

    # Safely remove the session from active sessions
    with lock:

        session = sessions.pop(
            token,
            None
        )

    # Close the associated worker and temporary database
    if session:

        with session.busy:

            session.close()


# ============================================================
# START DEMO ENDPOINT
# ============================================================

@app.post("/api/demo/start")
def start():
    """
    Create a new demo session without an operator key.
    """

    with lock:

        # Limit simultaneous sessions to protect server memory
        if len(sessions) >= MAX_SESSIONS:

            raise HTTPException(
                status_code=429,
                detail=(
                    "Both demo slots are busy. "
                    "Try again shortly."
                )
            )

        # Limit the number of new sessions
        check_rate(
            starts,
            MAX_STARTS
        )

        # Generate a temporary unpredictable session token
        token = secrets.token_urlsafe(32)

        # Create the isolated environment
        session = Session()

        # Store the session
        sessions[token] = session


    try:

        # Wait for the isolated environment to initialize
        if (
            not session.pipe.poll(25)
            or session.pipe.recv() != (200, "ready")
        ):

            raise TimeoutError

    except (
        EOFError,
        OSError,
        TimeoutError
    ):

        # Clean up an unsuccessful session
        remove(token)

        raise HTTPException(
            status_code=503,
            detail="Demo could not start"
        )


    # Automatically remove the demo after ten minutes
    timer = threading.Timer(
        SESSION_DURATION,
        remove,
        args=(token,)
    )

    # Allow the server to shut down normally
    timer.daemon = True

    # Start the expiration timer
    timer.start()

    # Return only the temporary demo token
    return {
        "token": token,
        "expires_in": SESSION_DURATION
    }


# ============================================================
# EXECUTE DEMO OPERATIONS
# ============================================================

@app.post("/api/demo/call")
def call(req: Call):
    """
    Route a validated request to its isolated demo worker.
    """

    # Find the requested session
    with lock:

        session = sessions.get(
            req.token
        )

    # Reject unknown or expired sessions
    if not session:

        raise HTTPException(
            status_code=410,
            detail="Demo expired. Start another demo."
        )


    # --------------------------------------------------------
    # MANUALLY EXIT DEMO MODE
    # --------------------------------------------------------

    if req.action == "/exit":

        remove(req.token)

        return {
            "closed": True
        }


    # --------------------------------------------------------
    # EXECUTE A DEMO OPERATION
    # --------------------------------------------------------

    with session.busy:

        # Check whether this session has expired
        if (
            session.pipe.closed
            or time.monotonic() >= session.expires
        ):

            raise HTTPException(
                status_code=410,
                detail="Demo expired. Start another demo."
            )


        # Running all three attacks counts as three operations
        cost = (
            3 if req.action == "/attacks/run-all"
            else 1
        )


        # Limit expensive operations
        if (
            req.action == "/tasks/execute"
            or req.action.startswith("/attacks/")
        ):

            # Reading statistics and history remains available
            if req.action not in (
                "/attacks/history",
                "/attacks/stats"
            ):

                for _ in range(cost):

                    check_rate(
                        session.calls,
                        MAX_OPERATIONS
                    )


        try:

            # Forward the validated request to the demo worker
            session.pipe.send(req)

            # Wait for the operation to complete
            if not session.pipe.poll(80):

                raise TimeoutError

            # Retrieve the response
            status, data = session.pipe.recv()

        except (
            OSError,
            EOFError,
            TimeoutError
        ):

            # Invalidate a failed communication channel
            session.pipe.close()

            raise HTTPException(
                status_code=410,
                detail="Demo ended. Start another demo."
            )


        # Return application errors to the frontend
        if status != 200:

            raise HTTPException(
                status_code=status,
                detail=data
            )

        # Return successful results
        return data