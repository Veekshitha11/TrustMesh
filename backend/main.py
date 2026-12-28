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


# Manage the application's startup and shutdown lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):

    # Create the database and required tables
    initialize_database()

    # Register default agents if they don't already exist
    initialize_agents()

    # Allow FastAPI to start accepting requests
    yield

    # Shutdown cleanup can be added here in the future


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