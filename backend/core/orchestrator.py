# Generate unique identifiers for individual tasks
import uuid

# Record timestamps for agent activities
from datetime import datetime, timezone

# Return appropriate API errors when execution fails
from fastapi import HTTPException

# Import the existing agent registry
from core.registry import get_all_agents

# Import our existing digital signature functionality
from core.security import sign_discovery_request

# Import our existing automatic discovery engine
from core.discovery import discover_agent

# Import the three agent implementations
from agents.analyst import analyze_sales
from agents.reporter import generate_report
from agents.verifier import verify_report


# Map approved local agent identities to their implementations
# This prevents running a different agent under a selected name
AGENT_HANDLERS = {
    "Atlas": analyze_sales,
    "Nova": generate_report,
    "Sentinel": verify_report
}


# Create an activity log entry
# These logs will later be displayed on the frontend
def create_log(agent_name, action, status):

    return {
        "agent": agent_name,
        "action": action,
        "status": status,

        # Store timestamps in UTC
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }


# Check whether an agent can perform a particular operation
def check_permissions(agent, required_permissions):

    # Only active agents can perform tasks
    if agent["status"] != "active":

        raise HTTPException(
            status_code=403,
            detail=f"{agent['name']} is not active"
        )

    # Prevent unverified agents from executing tasks
    if not agent["verified"]:

        raise HTTPException(
            status_code=403,
            detail=f"{agent['name']} is not verified"
        )

    # Ensure that every required permission is available
    for permission in required_permissions:

        if permission not in agent["permissions"]:

            raise HTTPException(
                status_code=403,
                detail=(
                    f"{agent['name']} does not have "
                    f"the required permission: {permission}"
                )
            )


# Automatically discover a partner using a signed request
def find_partner(requesting_agent, capability):

    # Sign the request using the requesting agent's private key
    signed_request = sign_discovery_request(
        requesting_agent["id"],
        capability
    )

    # Send the signed request through our existing discovery engine
    discovery_result = discover_agent(signed_request)

    # Stop execution if no suitable agent is available
    if not discovery_result["success"]:

        raise HTTPException(
            status_code=404,
            detail=f"No eligible agent found for {capability}"
        )

    # Return the automatically selected partner
    return discovery_result["selected_agent"]


# Select an eligible agent to begin data analysis
def find_analyst():

    # Retrieve all agents ordered by reputation
    agents = get_all_agents()

    for agent in agents:

        # Find a verified and active data analyst
        if (
            agent["verified"]
            and agent["status"] == "active"
            and "data_analysis" in agent["capabilities"]
            and "read_dataset" in agent["permissions"]
            and "generate_analysis" in agent["permissions"]
            and agent["name"] == "Atlas"
        ):

            return agent

    # Return an error if no supported analyst is available
    raise HTTPException(
        status_code=404,
        detail="No eligible data analyst found"
    )


# Execute the correct implementation for a selected agent
def execute_agent(agent, expected_handler, *args):

    # Retrieve the implementation associated with this agent
    handler = AGENT_HANDLERS.get(agent["name"])

    # Prevent unsupported agents from executing another role
    if handler is None or handler is not expected_handler:

        raise HTTPException(
            status_code=403,
            detail="No approved implementation for selected agent"
        )

    # Execute the agent's assigned function
    return handler(*args)


# Coordinate the complete multi-agent collaboration workflow
def execute_task(sales):

    # Create a unique identifier for this task
    task_id = str(uuid.uuid4())

    # Store the actions performed during this task
    activity_logs = []

    # Record the task starting time
    start_time = datetime.now(timezone.utc)

    # ----------------------------------------
    # STEP 1: Select the data analysis agent
    # ----------------------------------------

    analyst = find_analyst()

    # Ensure the analyst has the necessary permissions
    check_permissions(
        analyst,
        [
            "read_dataset",
            "generate_analysis",
            "discover_agents"
        ]
    )

    activity_logs.append(
        create_log(
            analyst["name"],
            "Selected as the verified data analyst",
            "Success"
        )
    )

    # ----------------------------------------
    # STEP 2: Perform sales analysis
    # ----------------------------------------

    analysis = execute_agent(
        analyst,
        analyze_sales,
        sales
    )

    activity_logs.append(
        create_log(
            analyst["name"],
            "Calculated sales statistics and growth",
            "Success"
        )
    )

    # ----------------------------------------
    # STEP 3: Discover a report writing agent
    # ----------------------------------------

    reporter = find_partner(
        analyst,
        "report_generation"
    )

    # Verify the report writer's permissions
    check_permissions(
        reporter,
        [
            "read_analysis",
            "generate_report",
            "discover_agents"
        ]
    )

    activity_logs.append(
        create_log(
            analyst["name"],
            f"Discovered {reporter['name']} for report generation",
            "Success"
        )
    )

    # ----------------------------------------
    # STEP 4: Generate the sales report
    # ----------------------------------------

    report = execute_agent(
        reporter,
        generate_report,
        analysis
    )

    activity_logs.append(
        create_log(
            reporter["name"],
            "Generated the sales intelligence report",
            "Success"
        )
    )

    # ----------------------------------------
    # STEP 5: Discover a verification agent
    # ----------------------------------------

    verifier = find_partner(
        reporter,
        "data_verification"
    )

    # Prevent an agent from verifying its own work
    if verifier["id"] in [analyst["id"], reporter["id"]]:

        raise HTTPException(
            status_code=403,
            detail="Independent verification is required"
        )

    # Verify the permissions of the verification agent
    check_permissions(
        verifier,
        [
            "read_dataset",
            "read_report",
            "verify_results"
        ]
    )

    activity_logs.append(
        create_log(
            reporter["name"],
            f"Discovered {verifier['name']} for independent verification",
            "Success"
        )
    )

    # ----------------------------------------
    # STEP 6: Independently verify the report
    # ----------------------------------------

    verification = execute_agent(
        verifier,
        verify_report,
        sales,
        report
    )

    # Record whether the verification succeeded or failed
    activity_logs.append(
        create_log(
            verifier["name"],
            verification["message"],
            "Success" if verification["verified"] else "Failed"
        )
    )

    # Record the task completion time
    end_time = datetime.now(timezone.utc)

    # Calculate total execution time in milliseconds
    execution_time = (
        end_time - start_time
    ).total_seconds() * 1000

    # Determine the final task status
    task_status = (
        "Completed"
        if verification["verified"]
        else "Rejected"
    )

    # Return the complete task result
    return {
        "task_id": task_id,

        "status": task_status,

        "execution_time_ms": round(execution_time, 2),

        # Record which agents participated in the task
        "agents_involved": {
            "analyst": analyst["name"],
            "reporter": reporter["name"],
            "verifier": verifier["name"]
        },

        # Return the analytical results
        "analysis": analysis,

        # Only deliver an approved report to the user
        "report": (
            report if verification["verified"]
            else None
        ),

        # Provide the verification outcome
        "verification": verification,

        # Provide transparency into every completed step
        "activity_logs": activity_logs,

        "started_at": start_time.isoformat(),

        "completed_at": end_time.isoformat()
    }