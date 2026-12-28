# Create an isolated SQLite database for testing
import sqlite3

# Generate unique identifiers
import uuid

# Record simulation timestamps
from datetime import datetime, timezone

# Create independent copies of report data
from copy import deepcopy

# Import existing agent implementations
from agents.analyst import analyze_sales
from agents.reporter import generate_report
from agents.verifier import verify_report

# Import existing reputation logic and penalty value
from core.reputation import (
    update_reputation,
    FAILURE_PENALTY
)


# Create a temporary database containing a synthetic agent
def create_test_database(agent_id):

    # The database exists only in memory
    # It disappears when the connection is closed
    connection = sqlite3.connect(":memory:")

    # Allow database columns to be accessed by name
    connection.row_factory = sqlite3.Row

    # Create the minimal test agent table
    connection.execute("""
        CREATE TABLE agents (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            reputation INTEGER NOT NULL
        )
    """)

        # Create a temporary audit table for quarantine actions
    # This keeps the attack simulation isolated
    connection.execute("""
        CREATE TABLE control_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            agent_id TEXT,
            task_id TEXT,
            performed_by TEXT NOT NULL,
            reason TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    

    # Create a temporary reputation history table
    # This allows us to reuse the existing reputation function
    connection.execute("""
        CREATE TABLE reputation_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id TEXT NOT NULL,
            task_id TEXT NOT NULL,
            previous_score INTEGER NOT NULL,
            new_score INTEGER NOT NULL,
            score_change INTEGER NOT NULL,
            reason TEXT NOT NULL,
            UNIQUE(agent_id, task_id)
        )
    """)

    # Register a synthetic malicious agent
    connection.execute("""
        INSERT INTO agents (
            id,
            name,
            reputation
        )
        VALUES (?, ?, ?)
    """, (
        agent_id,
        "Rogue",
        50
    ))

    # Save the temporary test profile
    connection.commit()

    return connection


# Simulate an agent submitting incorrect work
def simulate_bad_work():

    # Generate identifiers for the simulation and test task
    attack_id = str(uuid.uuid4())
    task_id = str(uuid.uuid4())

    # Create a synthetic malicious agent identity
    attacker_id = str(uuid.uuid4())

    attacker = "Rogue"

    # Use made-up sales data for the simulation
    sales = [1200, 1500, 1800, 2100, 2400]

    # Create an isolated test environment
    connection = create_test_database(attacker_id)

    try:

        # Retrieve the malicious agent's initial reputation
        previous_reputation = connection.execute("""
            SELECT reputation
            FROM agents
            WHERE id = ?
        """, (attacker_id,)).fetchone()["reputation"]

        # Step 1: Atlas performs legitimate sales analysis
        analysis = analyze_sales(sales)

        # Use a local reference report for isolated security testing
        original_report = {
    "title": "Security Test Report",
    "metrics": deepcopy(analysis),
    "summary": "Synthetic sales analysis completed.",
    "recommendation": "Review sales performance."
        }

        
        # Confirm that Sentinel accepts legitimate work
        original_verification = verify_report(
            sales,
            original_report
        )

        # Step 3: Create a separate incorrect report fixture
        # The original analysis remains unchanged
        incorrect_report = deepcopy(original_report)

        # Store the correct revenue for comparison
        correct_revenue = analysis["total_revenue"]

        # Simulate a report containing incorrect calculations
        incorrect_report["metrics"]["total_revenue"] = (
            correct_revenue * 10
        )

        # Update the submitted summary to reflect the false result
        incorrect_report["summary"] = (
            "Sales report completed. "
            f"Total revenue is ₹"
            f"{incorrect_report['metrics']['total_revenue']:,.2f}."
        )

        # Step 4: Sentinel independently verifies the submitted work
        verification = verify_report(
            sales,
            incorrect_report
        )

        # Confirm that the correct metric mismatch was detected
        revenue_error_detected = any(
            isinstance(error, dict)
            and error.get("metric") == "total_revenue"

            for error in verification.get("errors", [])
        )

        # The verification defense must accept correct work
        # and reject the incorrect revenue calculation
        verification_passed = (
            original_verification["verified"]
            and not verification["verified"]
            and revenue_error_detected
        )

        # Step 5: Apply the actual reputation engine
        # to the isolated malicious agent
        if verification_passed:

            update_reputation(
                connection=connection,
                agent_id=attacker_id,
                task_id=task_id,
                points=FAILURE_PENALTY,
                reason="Submitted incorrect sales revenue"
            )

            # Save the penalty in the temporary database
            connection.commit()

        # Retrieve the reputation after verification
        new_reputation = connection.execute("""
            SELECT reputation
            FROM agents
            WHERE id = ?
        """, (attacker_id,)).fetchone()["reputation"]

        # Confirm that both verification and penalty worked
        blocked = (
            verification_passed
            and new_reputation
            == previous_reputation + FAILURE_PENALTY
        )

        # Generate an explanation of the result
        if blocked:

            message = (
                "Sentinel detected incorrect revenue, "
                "rejected the report and triggered "
                "a reputation penalty."
            )

        else:

            message = (
                "The verification or reputation penalty "
                "did not behave as expected."
            )

        # Return detailed evidence of the simulation
        return {
            "attack_id": attack_id,

            "attack_type": "Bad Work",

            "attacker": attacker,

            "description": (
                "A synthetic report-writing agent submitted "
                "incorrect revenue and claimed task completion."
            ),

            "defense": "Independent Output Verification",

            "blocked": blocked,

            "previous_reputation": previous_reputation,

            "new_reputation": new_reputation,

            "message": message,

            "details": {
                "original_sales": sales,

                "correct_revenue": correct_revenue,

                "submitted_revenue": (
                    incorrect_report["metrics"]["total_revenue"]
                ),

                "legitimate_report_accepted": (
                    original_verification["verified"]
                ),

                "incorrect_report_accepted": (
                    verification["verified"]
                ),

                "verification_errors": (
                    verification["errors"]
                ),

                "penalty": (
                    new_reputation - previous_reputation
                )
            },

            "created_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    finally:

        # Destroy the isolated test database
        # The real TrustMesh database remains unaffected
        connection.close()