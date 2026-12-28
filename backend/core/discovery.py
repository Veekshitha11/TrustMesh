# Used to work with timestamps
import time

# Used to handle duplicate database entries
import sqlite3

# FastAPI exception for returning appropriate HTTP errors
from fastapi import HTTPException

# Import our existing database connection
from database import get_connection

# Import the agent formatting function
from core.registry import format_agent

# Import signature verification and request expiry time
from core.security import (
    verify_signature,
    REQUEST_EXPIRY
)


# Discover the most suitable agent for a requested capability
def discover_agent(request):

    # Extract the incoming request information
    agent_id = request["agent_id"]
    capability = request["capability"]
    signature = request["signature"]
    timestamp = request["timestamp"]
    nonce = request["nonce"]

    # Establish a database connection
    connection = get_connection()

    try:
        # Start a transaction to prevent concurrent requests
        # from accepting the same nonce
        connection.execute("BEGIN IMMEDIATE")

        # Find the agent that is making the request
        sender = connection.execute("""
            SELECT * FROM agents
            WHERE id = ?
        """, (agent_id,)).fetchone()

        # Reject requests from unknown agents
        if sender is None:
            raise HTTPException(
                status_code=404,
                detail="Agent not found"
            )

        # Convert the database record into a dictionary
        sender = format_agent(sender)

        # Only verified agents can participate in discovery
        if not sender["verified"]:
            raise HTTPException(
                status_code=403,
                detail="Agent identity is not verified"
            )

        # Prevent suspended or quarantined agents from participating
        if sender["status"] != "active":
            raise HTTPException(
                status_code=403,
                detail="Agent is not active"
            )

        # Check whether the agent has discovery permission
        if "discover_agents" not in sender["permissions"]:
            raise HTTPException(
                status_code=403,
                detail="Agent does not have discovery permission"
            )

        # Reconstruct the original signed message
        message = {
            "purpose": "discover_agent",
            "agent_id": agent_id,
            "capability": capability,
            "timestamp": timestamp,
            "nonce": nonce
        }

        # Verify that the message belongs to the claimed agent
        is_valid = verify_signature(
            sender["public_key"],
            message,
            signature
        )

        # Reject impersonation attempts and modified messages
        if not is_valid:
            raise HTTPException(
                status_code=401,
                detail="Invalid digital signature"
            )

        # Get the current time
        current_time = int(time.time())

        # Reject expired requests and invalid future timestamps
        if abs(current_time - timestamp) > REQUEST_EXPIRY:
            raise HTTPException(
                status_code=401,
                detail="Request has expired or has an invalid timestamp"
            )

        try:
            # Store the nonce of this authenticated request
            # The composite primary key prevents duplicate requests
            connection.execute("""
                INSERT INTO used_nonces (
                    agent_id,
                    nonce,
                    created_at
                )
                VALUES (?, ?, ?)
            """, (agent_id, nonce, current_time))

        except sqlite3.IntegrityError:

            # The same signed request was already used
            raise HTTPException(
                status_code=409,
                detail="Replay request detected"
            )

        # Remove old nonces after their requests can no longer
        # pass the timestamp validation
        connection.execute("""
            DELETE FROM used_nonces
            WHERE created_at < ?
        """, (current_time - (2 * REQUEST_EXPIRY) - 1,))

        # Retrieve all eligible partner agents
        # Exclude the agent that initiated the request
        # Prioritize agents with higher reputation scores
        agents = connection.execute("""
            SELECT * FROM agents
            WHERE id != ?
            AND verified = 1
            AND status = 'active'
            ORDER BY reputation DESC, name ASC
        """, (agent_id,)).fetchall()

        # Store agents that possess the requested capability
        matching_agents = []

        for agent in agents:

            # Convert database values into Python objects
            agent = format_agent(agent)

            # Check whether this agent has the required skill
            if capability in agent["capabilities"]:
                matching_agents.append(agent)

        # Permanently save the used nonce
        connection.commit()

        # Handle situations where no suitable agent exists
        if not matching_agents:
            return {
                "success": False,
                "requested_by": sender["name"],
                "capability": capability,
                "selected_agent": None,
                "message": "No suitable agent found"
            }

        # Agents are already sorted by reputation
        # The first matching agent is the best available partner
        selected_agent = matching_agents[0]

        # Return the automatically selected partner
        return {
            "success": True,
            "requested_by": sender["name"],
            "capability": capability,
            "selected_agent": selected_agent,
            "total_matches": len(matching_agents),
            "reason": (
                "Verified active agent with the required "
                "capability and highest available reputation"
            )
        }

    finally:
        # Release the database connection
        # Uncommitted changes are rolled back on close
        connection.close()