# Hashlib helps generate a unique fingerprint for each dataset
import hashlib

# JSON converts Python data into a consistent string format
import json

# Decimal helps normalize equivalent numerical values
from decimal import Decimal

# Import our existing database connection
from database import get_connection

# Automatically isolate agents with critically low reputation
from core.quarantine import (
    check_quarantine,
    get_trust_level
)


# ----------------------------------------
# REPUTATION CONFIGURATION
# ----------------------------------------

# Points awarded for successful task completion
SUCCESS_REWARD = 5

# Points deducted for submitting incorrect work
FAILURE_PENALTY = -10

# Minimum reputation allowed in the network
MIN_REPUTATION = 0

# Maximum reputation allowed in the network
MAX_REPUTATION = 100


# ----------------------------------------
# DATASET FINGERPRINT GENERATION
# ----------------------------------------

# Generate a unique fingerprint for a sales dataset
# This helps prevent duplicate reputation rewards
def generate_dataset_hash(sales):

    # Normalize values into integer paise
    # This ensures 100 and 100.0 produce the same fingerprint
    normalized_sales = [
        int(Decimal(str(value)) * 100)
        for value in sales
    ]

    # Convert the dataset into a consistent JSON format
    dataset_string = json.dumps(
        normalized_sales,
        separators=(",", ":")
    )

    # Generate a SHA-256 fingerprint
    dataset_hash = hashlib.sha256(
        dataset_string.encode("utf-8")
    ).hexdigest()

    return dataset_hash


# ----------------------------------------
# UPDATE AN AGENT'S REPUTATION
# ----------------------------------------

def update_reputation(
    connection,
    agent_id,
    task_id,
    points,
    reason
):

    # Retrieve the current reputation of the agent
    agent = connection.execute("""
        SELECT id, name, reputation
        FROM agents
        WHERE id = ?
    """, (agent_id,)).fetchone()

    # Prevent updating an agent that does not exist
    if agent is None:
        raise ValueError("Agent not found")

    # Store the previous score for tracking
    previous_score = agent["reputation"]

    # Calculate the updated reputation
    new_score = previous_score + points

    # Ensure reputation stays between 0 and 100
    new_score = max(
        MIN_REPUTATION,
        min(MAX_REPUTATION, new_score)
    )

    # Calculate the actual change after applying limits
    # Example: 98 + 5 becomes 100, so the actual gain is 2
    actual_change = new_score - previous_score

    # Store the reputation change in the history table
    # The UNIQUE constraint prevents duplicate updates
    connection.execute("""
        INSERT INTO reputation_history (
            agent_id,
            task_id,
            previous_score,
            new_score,
            score_change,
            reason
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        agent_id,
        task_id,
        previous_score,
        new_score,
        actual_change,
        reason
    ))

    # Update the reputation in the main agents table
    connection.execute("""
        UPDATE agents
        SET reputation = ?
        WHERE id = ?
    """, (
        new_score,
        agent_id
    ))

        # Check whether the updated reputation requires quarantine
    # This uses the same database transaction as the score update
    quarantined = check_quarantine(
        connection=connection,
        agent_id=agent_id,
        reputation=new_score,
        task_id=task_id
    )

    # Determine the agent's current trust classification
    trust_level = get_trust_level(new_score)

    # Return the details for frontend display
       # Return the reputation update and quarantine information
    return {
        "agent_id": agent_id,

        "agent_name": agent["name"],

        "previous_score": previous_score,

        "new_score": new_score,

        "change": actual_change,

        "reason": reason,

        "trust_level": trust_level,

        "quarantined": quarantined
    }


# ----------------------------------------
# PROCESS TASK REPUTATION
# ----------------------------------------

# Decide which agents should receive rewards or penalties
# This function is called only by the backend orchestrator
def process_reputation(
    connection,
    task_id,
    dataset_hash,
    participants,
    verification,
    responsible_agent_id=None
):

    # Store all reputation changes for this task
    changes = []

    # Check whether Sentinel approved the report
    if verification["verified"]:

        # Attempt to register the dataset as rewarded
        # The primary key prevents duplicate rewards
        cursor = connection.execute("""
            INSERT INTO rewarded_datasets (
                dataset_hash,
                task_id
            )
            VALUES (?, ?)
            ON CONFLICT(dataset_hash) DO NOTHING
        """, (
            dataset_hash,
            task_id
        ))

        # If no row was inserted, this dataset
        # has already received a reward
        if cursor.rowcount == 0:

            return {
                "reward_applied": False,
                "duplicate_dataset": True,
                "message": (
                    "Dataset already rewarded. "
                    "No additional reputation points issued."
                ),
                "changes": []
            }

        # Reward each participating agent
        for agent in participants:

            change = update_reputation(
                connection=connection,
                agent_id=agent["id"],
                task_id=task_id,
                points=SUCCESS_REWARD,
                reason="Successfully completed a verified task"
            )

            changes.append(change)

        # Return the successful reputation update
        return {
            "reward_applied": True,
            "duplicate_dataset": False,
            "message": "Verified task rewards processed",
            "changes": changes
        }

    # Handle rejected reports only when the responsible
    # participant has been identified
    if responsible_agent_id is not None:

        # Ensure that the agent actually participated
        # in this task before applying any penalty
        participant_ids = {
            agent["id"]
            for agent in participants
        }

        if responsible_agent_id not in participant_ids:
            raise ValueError("Invalid responsible agent")

        # Deduct reputation from the responsible agent
        change = update_reputation(
            connection=connection,
            agent_id=responsible_agent_id,
            task_id=task_id,
            points=FAILURE_PENALTY,
            reason="Submitted independently verified incorrect work"
        )

        changes.append(change)

        return {
            "reward_applied": False,
            "duplicate_dataset": False,
            "message": "Incorrect work detected. Penalty processed.",
            "changes": changes
        }

    # Avoid penalizing innocent agents when responsibility
    # cannot be established confidently
    return {
        "reward_applied": False,
        "duplicate_dataset": False,
        "message": "Task rejected. No confirmed responsible agent.",
        "changes": []
    }


# ----------------------------------------
# RETRIEVE REPUTATION HISTORY
# ----------------------------------------

# Retrieve all reputation changes for a specific agent
def get_reputation_history(agent_id):

    connection = get_connection()

    try:
        # Retrieve the most recent changes first
        records = connection.execute("""
            SELECT
                reputation_history.id,
                reputation_history.agent_id,
                agents.name AS agent_name,
                reputation_history.task_id,
                reputation_history.previous_score,
                reputation_history.new_score,
                reputation_history.score_change,
                reputation_history.reason,
                reputation_history.created_at

            FROM reputation_history

            JOIN agents
            ON reputation_history.agent_id = agents.id

            WHERE reputation_history.agent_id = ?

            ORDER BY reputation_history.id DESC
        """, (agent_id,)).fetchall()

        # Convert database rows into dictionaries
        return [
            dict(record)
            for record in records
        ]

    finally:
        connection.close()

# ----------------------------------------
# VALIDATE PEER REVIEWS
# ----------------------------------------

# Direct peer ratings are not allowed to influence trust
# Reputation can only be earned through verified task outcomes
def validate_peer_review(
    reviewer_id,
    target_agent_id,
    rating
):

    # Reject invalid rating values
    if type(rating) is not int or not 1 <= rating <= 5:

        return {
            "accepted": False,
            "points_awarded": 0,
            "reason": "Invalid rating value"
        }

    # Prevent an agent from reviewing itself
    if reviewer_id == target_agent_id:

        return {
            "accepted": False,
            "points_awarded": 0,
            "reason": "Self-reviews are not permitted"
        }

    # Even reviews from different accounts cannot
    # directly increase an agent's reputation
    return {
        "accepted": False,
        "points_awarded": 0,
        "reason": (
            "Peer ratings cannot increase reputation. "
            "Only independently verified tasks earn trust."
        )
    }