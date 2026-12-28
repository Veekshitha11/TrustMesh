# Import the three compulsory attack simulations
from attacks.impersonation import simulate_impersonation

from attacks.fake_reviews import simulate_fake_reviews

from attacks.bad_work import simulate_bad_work


# Import attack history and security statistics functions
from core.attack_history import (
    save_attack_result,
    get_attack_history,
    get_attack_statistics
)


# Read environment variables
import os

# Securely compare operator authorization keys
import secrets

# Locate the backend environment file
from pathlib import Path

# Load environment variables from .env
from dotenv import load_dotenv

# FastAPI dependencies and request headers
from fastapi import Depends, Header

# Import the shared background task controller
from core.human_control import task_controller

# Import agent management and quarantine functions
from core.quarantine import (
    suspend_agent,
    restore_agent,
    get_quarantined_agents,
    get_control_history,
    quarantine_existing_agents
)

# Import the multi-agent task execution engine
from core.orchestrator import execute_task

# Query helps validate API query parameters
from fastapi import Query

# Import the reputation history function
from core.reputation import get_reputation_history

# Import task history and dashboard functions
from core.task_history import (
    get_all_tasks,
    get_task_by_id,
    get_dashboard_stats
)

# Used to apply validation rules to individual sales values
from typing import Annotated

# Pydantic validates incoming API request data
from pydantic import BaseModel, Field

# Literal restricts a field to specific allowed values
from typing import Literal

# Import the agent identity initialization function
from core.security import initialize_agent_keys

# Import the automatic agent discovery function
from core.discovery import discover_agent

# Used to manage application startup and shutdown events
from contextlib import asynccontextmanager

# FastAPI is used to create REST API endpoints
# HTTPException is used to return appropriate error responses
from fastapi import FastAPI, HTTPException

# CORS allows our React frontend to communicate with the backend
from fastapi.middleware.cors import CORSMiddleware

# Import the database initialization function
from database import initialize_database

# Import agent management functions from the registry
from core.registry import (
    initialize_agents,
    get_all_agents,
    get_agent_by_id
)

# Load environment variables from the backend folder
load_dotenv(
    Path(__file__).resolve().parent / ".env"
)


# Read the private operator key from the environment
OPERATOR_API_KEY = os.getenv("OPERATOR_API_KEY")


# Validate administrative requests
def verify_operator(
    x_operator_key: str = Header(default="")
):

    # Prevent administrative access when no key is configured
    if not OPERATOR_API_KEY:

        raise HTTPException(
            status_code=503,
            detail="Operator key is not configured"
        )

    # Compare the supplied key with the configured key
    if not secrets.compare_digest(
        x_operator_key.encode("utf-8"),
        OPERATOR_API_KEY.encode("utf-8")
    ):

        raise HTTPException(
            status_code=403,
            detail="Invalid operator authorization"
        )

    return True

# Initialize all required services when the server starts
@asynccontextmanager
async def lifespan(app: FastAPI):


    # Create all required database tables
    initialize_database()

    # Register the default agents
    initialize_agents()

    # Initialize cryptographic identities
    initialize_agent_keys()

    # Check whether any previously stored agents
    # require automatic quarantine
    quarantine_existing_agents()

    # Allow the backend to accept requests
    yield


# Create the FastAPI application
app = FastAPI(
    title="TrustMesh API",
    description="A Social Network for AI Agents",
    version="1.0.0",
    lifespan=lifespan
)


# Configure Cross-Origin Resource Sharing (CORS)
# Our frontend and backend run on different ports
# Frontend: 5173
# Backend: 8000
app.add_middleware(
    CORSMiddleware,

    # Allow requests from our local React frontend
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],

    # We are not using browser authentication cookies
    allow_credentials=False,

    # HTTP methods permitted from the frontend
    allow_methods=["GET", "POST"],

    # Allow request headers such as Content-Type
    allow_headers=["*"]
)

# Define the expected structure of a discovery request
# FastAPI automatically validates incoming request data
class DiscoveryRequest(BaseModel):

    # Allow only discovery requests for this endpoint
    purpose: Literal["discover_agent"]

    # Unique ID of the requesting agent
    agent_id: str = Field(
        min_length=36,
        max_length=36
    )

    # The skill that the requesting agent needs
    capability: str = Field(
        min_length=1,
        max_length=100
    )

    # Time at which the request was generated
    timestamp: int

    # Unique identifier to prevent replay attacks
    nonce: str = Field(
        min_length=32,
        max_length=32
    )

    # Digital signature generated by the requesting agent
    signature: str = Field(
        min_length=88,
        max_length=88
    )

# Define validation rules for individual sales values
# Each value must be a non-negative number
# with a maximum of two decimal places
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


# Define the structure of incoming sales analysis requests
class TaskRequest(BaseModel):

    # Require at least two sales values for comparison
    # Limit the dataset size to keep processing manageable
    sales: list[SalesValue] = Field(
        min_length=2,
        max_length=1000,
        description="Synthetic daily sales values in INR"
    )    

# Root endpoint
# Used to confirm that the backend is running
@app.get("/")
def home():

    return {
        "message": "TrustMesh Backend is Running",
        "status": "online"
    }


# Health check endpoint
# The frontend can use this to check backend availability
@app.get("/api/health")
def health():

    return {
        "status": "online"
    }


# Retrieve all registered agent profiles
# This endpoint will be used by the Agent Dashboard
@app.get("/api/agents")
def list_agents():

    return get_all_agents()


# Retrieve a specific agent using its unique ID
@app.get("/api/agents/{agent_id}")
def agent_details(agent_id: str):

    # Search for the requested agent in the database
    agent = get_agent_by_id(agent_id)

    # Return a 404 error if the agent doesn't exist
    if agent is None:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    # Return the requested agent's profile
    return agent

# Automatically discover a suitable partner agent
@app.post("/api/discover")
def discover_partner(request: DiscoveryRequest):

    # Convert the validated Pydantic model into a dictionary
    request_data = request.model_dump()

    # Verify the identity and find the best matching agent
    result = discover_agent(request_data)

    # Return the discovery result to the caller
    return result

# Start a supervised task in the background
# HTTP 202 means the task has been accepted for processing
@app.post("/api/tasks/execute", status_code=202)
def run_task(
    request: TaskRequest,
    operator: bool = Depends(verify_operator)
):

    # Start background execution and immediately return the task ID
    return task_controller.start_task(request.sales)


# ----------------------------------------
# TASK HISTORY API
# ----------------------------------------

# Retrieve previously executed tasks
@app.get("/api/tasks")
def list_tasks(

    # Return 50 tasks by default
    # Allow a maximum of 100 in a single request
    limit: int = Query(
        default=50,
        ge=1,
        le=100
    ),

    # Specify how many previous records to skip
    # This will help implement frontend pagination
    offset: int = Query(
        default=0,
        ge=0
    )
):

    # Retrieve the stored tasks from SQLite
    return get_all_tasks(
        limit=limit,
        offset=offset
    )


# ----------------------------------------
# INDIVIDUAL TASK DETAILS API
# ----------------------------------------

# Retrieve a particular task using its unique ID
@app.get("/api/tasks/{task_id}")
def task_details(task_id: str):

    # Search for the requested task
    task = get_task_by_id(task_id)

    # Return a 404 response if the task does not exist
    if task is None:

        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    # Return the complete task details
    return task


# ----------------------------------------
# AGENT REPUTATION HISTORY API
# ----------------------------------------

# Retrieve all reputation changes for a particular agent
@app.get("/api/agents/{agent_id}/reputation")
def agent_reputation_history(agent_id: str):

    # Check whether the requested agent exists
    agent = get_agent_by_id(agent_id)

    # Reject requests for unknown agents
    if agent is None:

        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    # Retrieve the agent's previous reputation changes
    history = get_reputation_history(agent_id)

    # Return the current score along with historical changes
    return {
        "agent_id": agent_id,

        "agent_name": agent["name"],

        "current_reputation": agent["reputation"],

        "total_updates": len(history),

        "history": history
    }


# ----------------------------------------
# DASHBOARD STATISTICS API
# ----------------------------------------

# Retrieve real-time statistics from the database
@app.get("/api/dashboard/stats")
def dashboard_statistics():

    # Return network performance and reputation statistics
    return get_dashboard_stats()


# ========================================
# ATTACK SIMULATION API ENDPOINTS
# ========================================


# ----------------------------------------
# ATTACK 1: IMPERSONATION
# ----------------------------------------

@app.post("/api/attacks/impersonation")
def run_impersonation_attack():

    # Execute the isolated identity verification simulation
    result = simulate_impersonation()

    # Store the simulation evidence in the database
    return save_attack_result(result)


# ----------------------------------------
# ATTACK 2: FAKE REVIEWS
# ----------------------------------------

@app.post("/api/attacks/fake-reviews")
def run_fake_review_attack():

    # Execute the synthetic reputation manipulation test
    result = simulate_fake_reviews()

    # Save and return the simulation result
    return save_attack_result(result)


# ----------------------------------------
# ATTACK 3: BAD WORK
# ----------------------------------------

@app.post("/api/attacks/bad-work")
def run_bad_work_attack():

    # Execute the incorrect work verification simulation
    result = simulate_bad_work()

    # Save and return the simulation result
    return save_attack_result(result)


# ----------------------------------------
# RUN ALL THREE ATTACK SIMULATIONS
# ----------------------------------------

@app.post("/api/attacks/run-all")
def run_all_attacks():

    # Store the three available simulation functions
    simulations = [
        simulate_impersonation,
        simulate_fake_reviews,
        simulate_bad_work
    ]

    # Store individual simulation results
    results = []

    # Execute each simulation independently
    for simulation in simulations:

        # Run the security simulation
        result = simulation()

        # Store its outcome in the database
        save_attack_result(result)

        # Add the result to the final response
        results.append(result)

    # Count the number of successful defenses
    blocked_count = sum(
        1 for result in results
        if result["blocked"]
    )

    # Calculate the defense test pass percentage
    defense_rate = round(
        (blocked_count / len(results)) * 100,
        2
    )

    # Return a combined security test report
    return {
        "total_simulations": len(results),

        "blocked_attacks": blocked_count,

        "failed_defenses": (
            len(results) - blocked_count
        ),

        "defense_rate": defense_rate,

        "results": results
    }


# ----------------------------------------
# ATTACK HISTORY
# ----------------------------------------

@app.get("/api/attacks/history")
def attack_history(

    # Return the most recent 50 simulations by default
    limit: int = Query(
        default=50,
        ge=1,
        le=100
    )
):

    # Retrieve previously executed attack simulations
    return get_attack_history(limit)


# ----------------------------------------
# SECURITY STATISTICS
# ----------------------------------------

@app.get("/api/attacks/stats")
def attack_statistics():

    # Retrieve aggregated security test statistics
    return get_attack_statistics()


# ========================================
# HUMAN CONTROL API ENDPOINTS
# ========================================


# Define the request body for manual agent interventions
class InterventionRequest(BaseModel):

    # Require an explanation for administrative actions
    reason: str = Field(
        min_length=5,
        max_length=500
    )


# ----------------------------------------
# LIVE TASK MONITORING
# ----------------------------------------

@app.get("/api/control/status")
def get_current_task_status(
    operator: bool = Depends(verify_operator)
):

    # Return the current agent, progress and live activity logs
    return task_controller.get_status()


# ----------------------------------------
# PAUSE TASK
# ----------------------------------------

@app.post("/api/control/pause")
def pause_current_task(
    operator: bool = Depends(verify_operator)
):

    # Request the current task to pause
    return task_controller.pause_task()


# ----------------------------------------
# RESUME TASK
# ----------------------------------------

@app.post("/api/control/resume")
def resume_current_task(
    operator: bool = Depends(verify_operator)
):

    # Continue a previously paused task
    return task_controller.resume_task()


# ----------------------------------------
# EMERGENCY STOP
# ----------------------------------------

@app.post("/api/control/stop")
def emergency_stop(
    operator: bool = Depends(verify_operator)
):

    # Request cancellation of the running or paused task
    return task_controller.stop_task()


# ----------------------------------------
# MANUALLY SUSPEND AGENT
# ----------------------------------------

@app.post("/api/control/agents/{agent_id}/suspend")
def manually_suspend_agent(
    agent_id: str,
    request: InterventionRequest,
    operator: bool = Depends(verify_operator)
):

    # Prevent an agent from participating in future operations
    return suspend_agent(
        agent_id=agent_id,
        reason=request.reason
    )


# ----------------------------------------
# MANUALLY RESTORE AGENT
# ----------------------------------------

@app.post("/api/control/agents/{agent_id}/restore")
def manually_restore_agent(
    agent_id: str,
    request: InterventionRequest,
    operator: bool = Depends(verify_operator)
):

    # Restore an eligible suspended agent
    return restore_agent(
        agent_id=agent_id,
        reason=request.reason
    )


# ----------------------------------------
# LIST QUARANTINED AGENTS
# ----------------------------------------

@app.get("/api/control/quarantined")
def list_quarantined_agents(
    operator: bool = Depends(verify_operator)
):

    # Retrieve agents automatically isolated by the system
    return get_quarantined_agents()


# ----------------------------------------
# HUMAN INTERVENTION HISTORY
# ----------------------------------------

@app.get("/api/control/history")
def control_history(

    # Limit the number of control records returned
    limit: int = Query(
        default=50,
        ge=1,
        le=100
    ),

    # Require valid operator authentication
    operator: bool = Depends(verify_operator)
):

    # Retrieve the latest human and automatic interventions
    return get_control_history(limit)