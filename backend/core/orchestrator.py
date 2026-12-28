# Generate unique identifiers for individual tasks
import uuid

# Import the task history and reputation processing function
from core.task_history import save_task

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

# Identify which agent submitted incorrect work
# This prevents innocent agents from receiving penalties
def identify_responsible_agent(
    sales,
    analysis,
    report,
    verification,
    analyst,
    reporter
):

    # No agent should receive a penalty
    # when the report has passed verification
    if verification["verified"]:
        return None

    # Construct a temporary report using Atlas's original metrics
    # This allows Sentinel to independently check Atlas's work
    analysis_check_report = {
        "metrics": analysis,
        "summary": "Internal analysis verification",
        "recommendation": "Internal verification"
    }

    # Independently verify the analyst's original calculations
    analysis_verification = verify_report(
        sales,
        analysis_check_report
    )

    # If Atlas submitted incorrect calculations,
    # identify Atlas as responsible for the incorrect analysis
    if not analysis_verification["verified"]:
        return analyst["id"]

    # If the original analysis was correct but the final
    # report failed verification, Nova introduced the error
    if not verification["verified"]:
        return reporter["id"]

    # Avoid penalties if responsibility cannot be determined
    return None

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

       # ----------------------------------------
    # STEP 7: Determine final task status
    # ----------------------------------------

    # Mark the task as completed only if verification succeeds
    task_status = (
        "Completed"
        if verification["verified"]
        else "Rejected"
    )

    # ----------------------------------------
    # STEP 8: Identify responsibility
    # ----------------------------------------

    # Determine whether any agent should receive a penalty
    responsible_agent_id = identify_responsible_agent(
        sales=sales,
        analysis=analysis,
        report=report,
        verification=verification,
        analyst=analyst,
        reporter=reporter
    )

    # ----------------------------------------
    # STEP 9: Prepare complete task results
    # ----------------------------------------

    task_result = {

        # Unique identifier for the current task
        "task_id": task_id,

        # Completed or Rejected
        "status": task_status,

        # Total execution time in milliseconds
        "execution_time_ms": round(execution_time, 2),

        # Store the names of all participating agents
        "agents_involved": {
            "analyst": analyst["name"],
            "reporter": reporter["name"],
            "verifier": verifier["name"]
        },

        # Statistical results generated by Atlas
        "analysis": analysis,

        # Only return the report if it passes verification
        "report": (
            report if verification["verified"]
            else None
        ),

        # Store the verification result from Sentinel
        "verification": verification,

        # Store all agent activity logs
        "activity_logs": activity_logs,

        # Record task starting and completion timestamps
        "started_at": start_time.isoformat(),

        "completed_at": end_time.isoformat()
    }

    # ----------------------------------------
    # STEP 10: Save history and update reputation
    # ----------------------------------------

    # Collect all participating agent profiles
    participants = [
        analyst,
        reporter,
        verifier
    ]

    # Save the task and update reputation in one transaction
    final_result = save_task(
        task_result=task_result,
        sales=sales,
        participants=participants,
        submitted_report=report,
        responsible_agent_id=responsible_agent_id
    )

    # Return the final result with reputation changes
    return final_result