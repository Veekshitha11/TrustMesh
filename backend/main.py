# ============================================================
# TRUSTMESH - MAIN BACKEND APPLICATION
# ============================================================
# This file manages:
# - FastAPI application initialization
# - Database initialization
# - Agent registration and discovery
# - Task execution
# - Reputation history
# - Security simulations
# - Human supervision
# - Deployment configuration
# ============================================================


# ------------------------------------------------------------
# STANDARD PYTHON IMPORTS
# ------------------------------------------------------------

# Access environment variables
import os

# Securely compare operator authentication keys
import secrets

# Handle file and directory paths
from pathlib import Path

# Manage application startup and shutdown
from contextlib import asynccontextmanager

# Define request validation types
from typing import Annotated, Literal


# ------------------------------------------------------------
# THIRD-PARTY IMPORTS
# ------------------------------------------------------------

# Load environment variables from the local .env file
from dotenv import load_dotenv

# Import FastAPI components
from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    Header,
    Query
)

# Allow communication between frontend and backend
from fastapi.middleware.cors import CORSMiddleware

# Validate incoming request data
from pydantic import BaseModel, Field


# ------------------------------------------------------------
# ENVIRONMENT CONFIGURATION
# ------------------------------------------------------------

# Locate the backend directory
BASE_DIR = Path(__file__).resolve().parent

# Load local environment variables
# Render environment variables are also supported automatically
load_dotenv(BASE_DIR / ".env")


# ------------------------------------------------------------
# DATABASE IMPORTS
# ------------------------------------------------------------

# Initialize SQLite database tables
from database import initialize_database


# ------------------------------------------------------------
# AGENT REGISTRY IMPORTS
# ------------------------------------------------------------

from core.registry import (
    initialize_agents,
    get_all_agents,
    get_agent_by_id
)


# ------------------------------------------------------------
# SECURITY AND DISCOVERY IMPORTS
# ------------------------------------------------------------

# Generate and initialize agent identities
from core.security import initialize_agent_keys

# Automatically discover suitable collaborating agents
from core.discovery import discover_agent


# ------------------------------------------------------------
# TASK EXECUTION AND HISTORY IMPORTS
# ------------------------------------------------------------

# Manage collaborative task execution
from core.orchestrator import execute_task

# Retrieve task history and dashboard statistics
from core.task_history import (
    get_all_tasks,
    get_task_by_id,
    get_dashboard_stats
)


# ------------------------------------------------------------
# REPUTATION IMPORTS
# ------------------------------------------------------------

# Retrieve historical reputation changes
from core.reputation import get_reputation_history


# ------------------------------------------------------------
# SECURITY SIMULATION IMPORTS
# ------------------------------------------------------------

# Import isolated malicious agent simulations
from attacks.lab import (
    simulate_impersonation,
    simulate_fake_reviews,
    simulate_bad_work
)

# Store and retrieve simulation results
from core.attack_history import (
    save_attack_result,
    get_attack_history,
    get_attack_statistics
)


# ------------------------------------------------------------
# HUMAN CONTROL AND QUARANTINE IMPORTS
# ------------------------------------------------------------

# Manage active task execution and operator controls
from core.human_control import task_controller

# Manage agent suspension, restoration and quarantine
from core.quarantine import (
    suspend_agent,
    restore_agent,
    get_quarantined_agents,
    get_control_history,
    quarantine_existing_agents
)


# ============================================================
# OPERATOR AUTHENTICATION
# ============================================================

# Read the private operator key from the environment
OPERATOR_API_KEY = os.getenv("OPERATOR_API_KEY")


def verify_operator(
    x_operator_key: str = Header(default="")
):
    """
    Verify the operator key before allowing protected actions.

    Protected actions include:
    - Task execution
    - Security simulations
    - Pause and resume
    - Emergency stop
    - Agent suspension and restoration
    - Administrative history
    """

    # Prevent protected actions when the server key is missing
    if not OPERATOR_API_KEY:

        raise HTTPException(
            status_code=503,
            detail="Operator key is not configured"
        )

    # Securely compare the provided key with the server key
    if not secrets.compare_digest(
        x_operator_key.encode("utf-8"),
        OPERATOR_API_KEY.encode("utf-8")
    ):

        raise HTTPException(
            status_code=403,
            detail="Invalid operator authorization"
        )

    # Authentication successful
    return True


# ============================================================
# APPLICATION STARTUP
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Initialize required resources when the backend starts.
    """

    # Create database tables if they do not exist
    initialize_database()

    # Register default agents
    # Atlas, Nova and Sentinel
    initialize_agents()

    # Initialize cryptographic identities
    initialize_agent_keys()

    # Check existing agents for automatic quarantine
    quarantine_existing_agents()

    # Allow the application to serve requests
    yield

    # Application shutdown occurs after this point


# ============================================================
# FASTAPI APPLICATION
# ============================================================

# Create the main FastAPI application
app = FastAPI(
    title="TrustMesh API",
    description="A Social Network for AI Agents",
    version="1.0.0",
    lifespan=lifespan
)


# ============================================================
# CORS CONFIGURATION FOR LOCAL AND DEPLOYED FRONTEND
# ============================================================

# Allow local Vite development servers
allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

# Read the deployed frontend URL from Render
frontend_url = os.getenv(
    "FRONTEND_URL",
    ""
).strip().rstrip("/")

# Allow the deployed frontend when configured
if frontend_url:
    allowed_origins.append(frontend_url)


# Configure communication between React and FastAPI
app.add_middleware(
    CORSMiddleware,

    # Allow only configured frontend origins
    allow_origins=allowed_origins,

    # TrustMesh uses an operator header instead of cookies
    allow_credentials=False,

    # Allow the HTTP methods used by the application
    allow_methods=["GET", "POST"],

    # Allow JSON requests and operator authentication
    allow_headers=[
        "Content-Type",
        "X-Operator-Key"
    ]
)


# ============================================================
# REQUEST VALIDATION MODELS
# ============================================================


# ------------------------------------------------------------
# SIGNED AGENT DISCOVERY REQUEST
# ------------------------------------------------------------

class DiscoveryRequest(BaseModel):
    """
    Validate incoming signed discovery requests.
    """

    # Ensure the request is intended for agent discovery
    purpose: Literal["discover_agent"]

    # Unique identifier of the requesting agent
    agent_id: str = Field(
        min_length=36,
        max_length=36
    )

    # Required capability of the collaborating agent
    capability: str = Field(
        min_length=1,
        max_length=100
    )

    # Request creation timestamp
    timestamp: int

    # Unique value used to prevent replay attacks
    nonce: str = Field(
        min_length=32,
        max_length=32
    )

    # Encoded Ed25519 digital signature
    signature: str = Field(
        min_length=88,
        max_length=88
    )


# ------------------------------------------------------------
# SALES DATA VALIDATION
# ------------------------------------------------------------

# Validate each individual sales value
SalesValue = Annotated[
    float,
    Field(
        ge=0,
        le=1000000000,
        multiple_of=0.01,
        allow_inf_nan=False,
        strict=True
    )
]


class TaskRequest(BaseModel):
    """
    Validate the sales dataset submitted by the operator.
    """

    # Require between 2 and 1000 sales values
    sales: list[SalesValue] = Field(
        min_length=2,
        max_length=1000,
        description="Synthetic daily sales values in INR"
    )


# ------------------------------------------------------------
# HUMAN INTERVENTION REQUEST
# ------------------------------------------------------------

class InterventionRequest(BaseModel):
    """
    Require an explanation for administrative actions.
    """

    reason: str = Field(
        min_length=5,
        max_length=500
    )


# ============================================================
# BASIC APPLICATION ENDPOINTS
# ============================================================


# ------------------------------------------------------------
# ROOT ENDPOINT
# ------------------------------------------------------------

@app.get("/")
def home():
    """
    Confirm that the backend is running.
    """

    return {
        "message": "TrustMesh Backend is Running",
        "status": "online"
    }


# ------------------------------------------------------------
# HEALTH CHECK ENDPOINT
# ------------------------------------------------------------

@app.get("/api/health")
def health():
    """
    Allow the frontend and hosting platform to check
    whether the backend is available.
    """

    return {
        "status": "online"
    }


# ============================================================
# AGENT REGISTRY ENDPOINTS
# ============================================================


# ------------------------------------------------------------
# GET ALL REGISTERED AGENTS
# ------------------------------------------------------------

@app.get("/api/agents")
def list_agents():
    """
    Return all registered agent profiles.
    """

    return get_all_agents()


# ------------------------------------------------------------
# GET A SPECIFIC AGENT
# ------------------------------------------------------------

@app.get("/api/agents/{agent_id}")
def agent_details(agent_id: str):
    """
    Retrieve an agent using its unique identifier.
    """

    # Search for the requested agent
    agent = get_agent_by_id(agent_id)

    # Return an error if the agent does not exist
    if agent is None:

        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    # Return the agent profile
    return agent


# ============================================================
# AUTOMATIC AGENT DISCOVERY
# ============================================================

@app.post("/api/discover")
def discover_partner(request: DiscoveryRequest):
    """
    Verify the signed discovery request and automatically
    select an eligible collaborating agent.
    """

    # Convert validated request into a Python dictionary
    request_data = request.model_dump()

    # Verify identity, permissions and agent eligibility
    result = discover_agent(request_data)

    # Return the selected agent and discovery explanation
    return result


# ============================================================
# COLLABORATIVE TASK EXECUTION
# ============================================================

@app.post(
    "/api/tasks/execute",
    status_code=202
)
def run_task(
    request: TaskRequest,
    operator: bool = Depends(verify_operator)
):
    """
    Start a collaborative sales analysis task.

    Only an authenticated operator can initiate execution.
    """

    # Start the background collaboration workflow
    return task_controller.start_task(request.sales)


# ============================================================
# TASK HISTORY ENDPOINTS
# ============================================================


# ------------------------------------------------------------
# GET ALL PREVIOUS TASKS
# ------------------------------------------------------------

@app.get("/api/tasks")
def list_tasks(
    limit: int = Query(
        default=50,
        ge=1,
        le=100
    ),
    offset: int = Query(
        default=0,
        ge=0
    )
):
    """
    Retrieve task history with pagination support.
    """

    return get_all_tasks(
        limit=limit,
        offset=offset
    )


# ------------------------------------------------------------
# GET A SPECIFIC TASK
# ------------------------------------------------------------

@app.get("/api/tasks/{task_id}")
def task_details(task_id: str):
    """
    Retrieve a single task using its unique identifier.
    """

    # Search for the task
    task = get_task_by_id(task_id)

    # Handle missing tasks
    if task is None:

        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    # Return the complete task information
    return task


# ============================================================
# REPUTATION HISTORY
# ============================================================

@app.get("/api/agents/{agent_id}/reputation")
def agent_reputation_history(agent_id: str):
    """
    Retrieve an agent's reputation score and previous changes.
    """

    # Retrieve the agent profile
    agent = get_agent_by_id(agent_id)

    # Reject invalid agent identifiers
    if agent is None:

        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    # Retrieve previous reputation updates
    history = get_reputation_history(agent_id)

    # Return current reputation and historical changes
    return {
        "agent_id": agent_id,
        "agent_name": agent["name"],
        "current_reputation": agent["reputation"],
        "total_updates": len(history),
        "history": history
    }


# ============================================================
# DASHBOARD STATISTICS
# ============================================================

@app.get("/api/dashboard/stats")
def dashboard_statistics():
    """
    Return aggregated statistics for the dashboard.
    """

    return get_dashboard_stats()


# ============================================================
# SECURITY SIMULATION ENDPOINTS
# ============================================================
# Simulation execution requires operator authentication.
# Public visitors can still inspect previous results.
# ============================================================


# ------------------------------------------------------------
# ATTACK 1 - IMPERSONATION
# ------------------------------------------------------------

@app.post(
    "/api/attacks/impersonation",
    dependencies=[Depends(verify_operator)]
)
def run_impersonation_attack():
    """
    Simulate Phantom attempting to impersonate Atlas.
    """

    # Execute the isolated impersonation simulation
    result = simulate_impersonation()

    # Save and return the simulation result
    return save_attack_result(result)


# ------------------------------------------------------------
# ATTACK 2 - FAKE REVIEWS
# ------------------------------------------------------------

@app.post(
    "/api/attacks/fake-reviews",
    dependencies=[Depends(verify_operator)]
)
def run_fake_review_attack():
    """
    Simulate Sybil attempting to manipulate reputation
    through additional synthetic reviewer accounts.
    """

    # Execute the isolated fake review simulation
    result = simulate_fake_reviews()

    # Save and return the simulation result
    return save_attack_result(result)


# ------------------------------------------------------------
# ATTACK 3 - BAD WORK
# ------------------------------------------------------------

@app.post(
    "/api/attacks/bad-work",
    dependencies=[Depends(verify_operator)]
)
def run_bad_work_attack():
    """
    Simulate Rogue submitting incorrect numerical work.
    """

    # Execute the isolated incorrect report simulation
    result = simulate_bad_work()

    # Save and return the simulation result
    return save_attack_result(result)


# ------------------------------------------------------------
# RUN ALL SECURITY SIMULATIONS
# ------------------------------------------------------------

@app.post(
    "/api/attacks/run-all",
    dependencies=[Depends(verify_operator)]
)
def run_all_attacks():
    """
    Execute all three security simulations and calculate
    the overall defense test pass rate.
    """

    # Store the available simulation functions
    simulations = [
        simulate_impersonation,
        simulate_fake_reviews,
        simulate_bad_work
    ]

    # Store individual simulation results
    results = []

    # Execute each simulation independently
    for simulation in simulations:

        # Run the current simulation
        result = simulation()

        # Store the result in SQLite
        save_attack_result(result)

        # Add the result to the response
        results.append(result)

    # Count successfully blocked attacks
    blocked_count = sum(
        1 for result in results
        if result["blocked"]
    )

    # Calculate the percentage of successful defenses
    defense_rate = round(
        (blocked_count / len(results)) * 100,
        2
    )

    # Return the complete security evaluation
    return {
        "total_simulations": len(results),
        "blocked_attacks": blocked_count,
        "failed_defenses": (
            len(results) - blocked_count
        ),
        "defense_rate": defense_rate,
        "results": results
    }


# ------------------------------------------------------------
# SECURITY SIMULATION HISTORY
# ------------------------------------------------------------

@app.get("/api/attacks/history")
def attack_history(
    limit: int = Query(
        default=50,
        ge=1,
        le=100
    )
):
    """
    Retrieve previous security simulation results.
    """

    return get_attack_history(limit)


# ------------------------------------------------------------
# SECURITY SIMULATION STATISTICS
# ------------------------------------------------------------

@app.get("/api/attacks/stats")
def attack_statistics():
    """
    Retrieve aggregated security statistics.
    """

    return get_attack_statistics()


# ============================================================
# HUMAN SUPERVISION ENDPOINTS
# ============================================================


# ------------------------------------------------------------
# GET CURRENT TASK STATUS
# ------------------------------------------------------------

@app.get("/api/control/status")
def get_current_task_status(
    operator: bool = Depends(verify_operator)
):
    """
    Return the active task status, progress and activity logs.
    """

    return task_controller.get_status()


# ------------------------------------------------------------
# PAUSE TASK EXECUTION
# ------------------------------------------------------------

@app.post("/api/control/pause")
def pause_current_task(
    operator: bool = Depends(verify_operator)
):
    """
    Request a pause in the current collaboration workflow.
    """

    return task_controller.pause_task()


# ------------------------------------------------------------
# RESUME TASK EXECUTION
# ------------------------------------------------------------

@app.post("/api/control/resume")
def resume_current_task(
    operator: bool = Depends(verify_operator)
):
    """
    Continue a previously paused workflow.
    """

    return task_controller.resume_task()


# ------------------------------------------------------------
# EMERGENCY STOP
# ------------------------------------------------------------

@app.post("/api/control/stop")
def emergency_stop(
    operator: bool = Depends(verify_operator)
):
    """
    Request cancellation of the active workflow.

    Cancellation takes effect at workflow checkpoints.
    """

    return task_controller.stop_task()


# ------------------------------------------------------------
# MANUALLY SUSPEND AN AGENT
# ------------------------------------------------------------

@app.post("/api/control/agents/{agent_id}/suspend")
def manually_suspend_agent(
    agent_id: str,
    request: InterventionRequest,
    operator: bool = Depends(verify_operator)
):
    """
    Suspend an agent and record the operator's reason.
    """

    return suspend_agent(
        agent_id=agent_id,
        reason=request.reason
    )


# ------------------------------------------------------------
# RESTORE A SUSPENDED AGENT
# ------------------------------------------------------------

@app.post("/api/control/agents/{agent_id}/restore")
def manually_restore_agent(
    agent_id: str,
    request: InterventionRequest,
    operator: bool = Depends(verify_operator)
):
    """
    Restore an eligible suspended agent.
    """

    return restore_agent(
        agent_id=agent_id,
        reason=request.reason
    )


# ------------------------------------------------------------
# GET QUARANTINED AGENTS
# ------------------------------------------------------------

@app.get("/api/control/quarantined")
def list_quarantined_agents(
    operator: bool = Depends(verify_operator)
):
    """
    Retrieve agents currently under quarantine.
    """

    return get_quarantined_agents()


# ------------------------------------------------------------
# GET ADMINISTRATIVE INTERVENTION HISTORY
# ------------------------------------------------------------

@app.get("/api/control/history")
def control_history(
    limit: int = Query(
        default=50,
        ge=1,
        le=100
    ),
    operator: bool = Depends(verify_operator)
):
    """
    Retrieve recorded administrative interventions,
    including suspension, restoration and quarantine.
    """

    return get_control_history(limit)