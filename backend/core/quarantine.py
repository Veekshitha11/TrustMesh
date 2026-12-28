# FastAPI exception for returning meaningful API errors
from fastapi import HTTPException

# Import the existing database connection
from database import get_connection


# ----------------------------------------
# QUARANTINE CONFIGURATION
# ----------------------------------------

# Agents with reputation below this value
# cannot participate in normal tasks
QUARANTINE_THRESHOLD = 30


# ----------------------------------------
# CLASSIFY AGENT TRUST LEVEL
# ----------------------------------------

def get_trust_level(reputation):

    # Agents with excellent performance
    if reputation >= 80:
        return "Highly Trusted"

    # Agents with normal or good performance
    elif reputation >= 50:
        return "Trusted"

    # Agents that require closer monitoring
    elif reputation >= QUARANTINE_THRESHOLD:
        return "Low Trust"

    # Agents whose reputation is below the safe threshold
    else:
        return "Critical"


# ----------------------------------------
# RECORD CONTROL ACTIONS
# ----------------------------------------

def record_control_action(
    connection,
    action,
    performed_by,
    reason,
    agent_id=None,
    task_id=None
):

    # Store the intervention in the audit history
    # The calling function manages the database transaction
    connection.execute("""
        INSERT INTO control_history (
            action,
            agent_id,
            task_id,
            performed_by,
            reason
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        action,
        agent_id,
        task_id,
        performed_by,
        reason
    ))


# ----------------------------------------
# AUTOMATIC QUARANTINE
# ----------------------------------------

def check_quarantine(
    connection,
    agent_id,
    reputation,
    task_id=None
):

    # No action is required if reputation is sufficient
    if reputation >= QUARANTINE_THRESHOLD:
        return False

    # Retrieve the current agent information
    agent = connection.execute("""
        SELECT name, status
        FROM agents
        WHERE id = ?
    """, (agent_id,)).fetchone()

    # Reject unknown agent IDs
    if agent is None:
        raise ValueError("Agent not found")

    # Avoid recording the same quarantine repeatedly
    if agent["status"] == "quarantined":
        return True

    # Change the agent's status to quarantined
    connection.execute("""
        UPDATE agents
        SET status = 'quarantined'
        WHERE id = ?
    """, (agent_id,))

    # Record the reason for automatic quarantine
    record_control_action(
        connection=connection,
        action="AUTO_QUARANTINE",
        agent_id=agent_id,
        task_id=task_id,
        performed_by="TrustMesh System",
        reason=(
            f"{agent['name']} was quarantined because "
            f"reputation dropped to {reputation}, "
            f"below the threshold of {QUARANTINE_THRESHOLD}."
        )
    )

    return True


# ----------------------------------------
# CHECK EXISTING LOW-REPUTATION AGENTS
# ----------------------------------------

def quarantine_existing_agents():

    # Check previously stored agents when the server starts
    connection = get_connection()

    try:
        # Retrieve agents already below the threshold
        agents = connection.execute("""
            SELECT id, reputation
            FROM agents
            WHERE reputation < ?
            AND status != 'quarantined'
        """, (QUARANTINE_THRESHOLD,)).fetchall()

        # Apply quarantine individually
        for agent in agents:

            check_quarantine(
                connection=connection,
                agent_id=agent["id"],
                reputation=agent["reputation"]
            )

        # Save all automatic quarantine decisions
        connection.commit()

    finally:
        connection.close()


# ----------------------------------------
# MANUALLY SUSPEND AN AGENT
# ----------------------------------------

def suspend_agent(agent_id, reason):

    connection = get_connection()

    try:
        # Prevent conflicting database updates
        connection.execute("BEGIN IMMEDIATE")

        # Retrieve the requested agent
        agent = connection.execute("""
            SELECT name, status
            FROM agents
            WHERE id = ?
        """, (agent_id,)).fetchone()

        # Return an error if the agent does not exist
        if agent is None:

            raise HTTPException(
                status_code=404,
                detail="Agent not found"
            )

        # Only active agents can be manually suspended
        if agent["status"] != "active":

            raise HTTPException(
                status_code=409,
                detail="Agent is already inactive"
            )

        # Disable the agent without deleting its profile
        connection.execute("""
            UPDATE agents
            SET status = 'suspended'
            WHERE id = ?
        """, (agent_id,))

        # Record the manual intervention
        record_control_action(
            connection=connection,
            action="MANUAL_SUSPEND",
            agent_id=agent_id,
            performed_by="Human Operator",
            reason=reason
        )

        # Save the updated status
        connection.commit()

        return {
            "success": True,
            "agent_id": agent_id,
            "agent_name": agent["name"],
            "status": "suspended",
            "message": "Agent suspended successfully"
        }

    finally:
        connection.close()


# ----------------------------------------
# RESTORE AN AGENT
# ----------------------------------------

def restore_agent(agent_id, reason):

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        # Retrieve all information required for restoration
        agent = connection.execute("""
            SELECT name, reputation, status, verified
            FROM agents
            WHERE id = ?
        """, (agent_id,)).fetchone()

        # Reject unknown agent identities
        if agent is None:

            raise HTTPException(
                status_code=404,
                detail="Agent not found"
            )

        # Avoid unnecessary restoration operations
        if agent["status"] == "active":

            raise HTTPException(
                status_code=409,
                detail="Agent is already active"
            )

        # Never restore an unverified identity
        if not agent["verified"]:

            raise HTTPException(
                status_code=403,
                detail="Agent identity must be verified"
            )

        # Prevent low-reputation agents from bypassing quarantine
        if agent["reputation"] < QUARANTINE_THRESHOLD:

            raise HTTPException(
                status_code=403,
                detail=(
                    "Reputation is below the quarantine threshold. "
                    "A separate recovery review is required."
                )
            )

        # Restore the agent's active status
        connection.execute("""
            UPDATE agents
            SET status = 'active'
            WHERE id = ?
        """, (agent_id,))

        # Record the restoration decision
        record_control_action(
            connection=connection,
            action="MANUAL_RESTORE",
            agent_id=agent_id,
            performed_by="Human Operator",
            reason=reason
        )

        connection.commit()

        return {
            "success": True,
            "agent_id": agent_id,
            "agent_name": agent["name"],
            "status": "active",
            "message": "Agent restored successfully"
        }

    finally:
        connection.close()


# ----------------------------------------
# GET QUARANTINED AGENTS
# ----------------------------------------

def get_quarantined_agents():

    connection = get_connection()

    try:
        # Retrieve agents isolated by the reputation engine
        agents = connection.execute("""
            SELECT
                id,
                name,
                role,
                reputation,
                status
            FROM agents
            WHERE status = 'quarantined'
            ORDER BY reputation ASC
        """).fetchall()

        return [
            dict(agent)
            for agent in agents
        ]

    finally:
        connection.close()


# ----------------------------------------
# GET CONTROL HISTORY
# ----------------------------------------

def get_control_history(limit=50):

    connection = get_connection()

    try:
        # Retrieve the latest control actions
        # LEFT JOIN also includes task-level actions
        # that do not have a specific agent ID
        records = connection.execute("""
            SELECT
                control_history.*,
                agents.name AS agent_name

            FROM control_history

            LEFT JOIN agents
            ON control_history.agent_id = agents.id

            ORDER BY control_history.id DESC

            LIMIT ?
        """, (limit,)).fetchall()

        return [
            dict(record)
            for record in records
        ]

    finally:
        connection.close()