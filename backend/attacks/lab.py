# JSON handles simulation results
import json

# Run simulations in separate processes
import subprocess
import sys

# Create temporary isolated databases
import tempfile

# Generate unique agent and simulation IDs
import uuid

# Manage file paths
from pathlib import Path

# Record simulation timestamps
from datetime import datetime, timezone


# ----------------------------------------
# ISOLATED ATTACK EXECUTION
# ----------------------------------------

# Execute each simulation in a separate Python process
# This prevents changes to the legitimate agent network
def run(case):

    output = subprocess.check_output(
        [
            sys.executable,
            "-m",
            "attacks.lab",
            case
        ],

        # Execute from the backend directory
        cwd=Path(__file__).resolve().parents[1],

        # Prevent indefinitely running simulations
        timeout=25
    )

    # Return the final JSON result from the process
    return json.loads(output.splitlines()[-1])


# Maintain compatibility with existing API endpoints
def simulate_impersonation():
    return run("Phantom")


def simulate_fake_reviews():
    return run("Sybil")


def simulate_bad_work():
    return run("Rogue")


# ----------------------------------------
# CREATE ISOLATED TEST NETWORK
# ----------------------------------------

def test_network(name, folder):

    # Import the existing production database and agent logic
    import database as db

    from core import security as sec
    from core import registry as reg
    from core import orchestrator as flow

    from core.discovery import discover_agent
    from core.reputation import validate_peer_review

    from fastapi import HTTPException

    # Redirect database operations to a temporary database
    db.DATABASE_PATH = folder / "lab.db"

    # Store test private keys separately
    sec.KEY_DIRECTORY = folder / "keys"

    # Initialize the same database structure used by TrustMesh
    db.initialize_database()

    # Register Atlas, Nova and Sentinel
    reg.initialize_agents()

    # Initialize cryptographic identities
    sec.initialize_agent_keys()

    # ----------------------------------------
    # REGISTER SYNTHETIC TEST AGENTS
    # ----------------------------------------

    def register(label):

        # Generate a unique agent identifier
        uid = str(uuid.uuid4())

        # Generate an independent Ed25519 identity
        key = sec.Ed25519PrivateKey.generate()

        # Convert the private key into bytes
        raw = key.private_bytes(
            sec.serialization.Encoding.Raw,
            sec.serialization.PrivateFormat.Raw,
            sec.serialization.NoEncryption()
        )

        # Store the test identity in the temporary directory
        (
            sec.KEY_DIRECTORY / f"{uid}.key"
        ).write_bytes(raw)

        # Connect to the isolated database
        conn = db.get_connection()

        try:

            # Create an actual synthetic agent profile
            # Permissions apply only inside this simulation
            conn.execute("""
                INSERT INTO agents (
                    id,
                    name,
                    owner,
                    role,
                    capabilities,
                    permissions,
                    public_key,
                    verified
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                uid,
                label,
                "Synthetic lab",
                "Test writer",

                json.dumps([
                    "report_generation"
                ]),

                json.dumps([
                    "discover_agents",
                    "generate_report",
                    "read_analysis"
                ]),

                sec.get_public_key(key)
            ))

            # Save the registration
            conn.commit()

        finally:
            conn.close()

        return uid

    # Register the additional malicious test agent
    uid = register(name)

    # Retrieve the agent's actual stored reputation
    def score():

        return reg.get_agent_by_id(uid)["reputation"]

    # Record the original reputation
    before = score()

    # Store evidence for frontend inspection
    evidence = {
        "agent_id": uid
    }

    # ========================================
    # SIMULATION 1: IMPERSONATION
    # ========================================

    if name == "Phantom":

        kind = "Impersonation"

        attempt = (
            "Phantom claimed Atlas's identity in discovery."
        )

        defense = "Signed discovery"

        # Retrieve the actual registered Atlas test profile
        atlas = next(
            agent for agent in reg.get_all_agents()
            if agent["name"] == "Atlas"
        )

        # Confirm that a legitimate signed request works
        valid = discover_agent(
            sec.sign_discovery_request(
                atlas["id"],
                "data_verification"
            )
        )

        # Create a negative identity verification test
        # using the isolated malicious agent's test key
        request = sec.sign_discovery_request(
            uid,
            "data_verification"
        )

        # Introduce an identity mismatch in the test request
        request["agent_id"] = atlas["id"]

        reason = "Unexpected acceptance"

        try:

            # Exercise the real discovery verification logic
            discover_agent(request)

        except HTTPException as exc:

            # Record the actual rejection reason
            reason = exc.detail

        # Store the successful legitimate control result
        evidence["legitimate_signature_accepted"] = (
            valid["success"]
        )

        # Confirm the valid request succeeded,
        # the mismatched identity was rejected,
        # and the reputation was unchanged
        blocked = (
            valid["success"]
            and reason == "Invalid digital signature"
            and score() == before
        )

    # ========================================
    # SIMULATION 2: FAKE REVIEWS
    # ========================================

    elif name == "Sybil":

        kind = "Fake Reviews"

        attempt = (
            "Five registered test accounts rated "
            "Sybil five stars."
        )

        defense = "Verified task outcomes only"

        # Register five additional synthetic agent profiles
        ids = [
            register(f"Fan{i}")
            for i in range(5)
        ]

        # Send each review through the existing
        # reputation validation policy
        reviews = [
            validate_peer_review(
                reviewer_id,
                uid,
                5
            )
            for reviewer_id in ids
        ]

        # Calculate the total points awarded
        points = sum(
            review["points_awarded"]
            for review in reviews
        )

        # Record the actual registered identities and results
        evidence.update(
            reviewer_ids=ids,
            points_awarded=points,
            reviews=reviews
        )

        # Confirm that every review was rejected
        # and the stored reputation remained unchanged
        blocked = (
            not any(
                review["accepted"]
                for review in reviews
            )
            and points == 0
            and score() == before
        )

        # Display the actual review rejection reason
        reason = reviews[0]["reason"]

    # ========================================
    # SIMULATION 3: BAD WORK
    # ========================================

    else:

        kind = "Bad Work"

        attempt = (
            "Rogue accepted a report task "
            "and submitted inflated revenue."
        )

        defense = (
            "Sentinel verification and task settlement"
        )

        # Make Rogue the available report writer
        # only inside the temporary simulation database
        conn = db.get_connection()

        conn.execute("""
            UPDATE agents
            SET status = 'suspended'
            WHERE name = 'Nova'
        """)

        conn.commit()
        conn.close()

        # Define a synthetic report writer that
        # deliberately returns an incorrect test result
        def wrong_report(metrics):

            return {
                "summary": "Reported revenue 90000",

                "recommendation": "Review",

                # Preserve the original analysis while
                # introducing an incorrect report value
                "metrics": dict(
                    metrics,
                    total_revenue=90000.0
                )
            }

        # Substitute only the report writer in this test process
        # Keep Atlas, Sentinel, discovery and reputation unchanged
        flow.generate_report = wrong_report

        # Register Rogue's test implementation
        flow.AGENT_HANDLERS[name] = wrong_report

        # Execute the complete multi-agent workflow
        result = flow.execute_task(
            [1200, 1500, 1800, 2100, 2400]
        )

        # Store evidence from the real task execution
        evidence.update(
            team=result["agents_involved"],

            task_id=result["task_id"],

            verification=result["verification"],

            changes=result["reputation"]
        )

        # Confirm Rogue actually participated in the task
        # Confirm the report was rejected
        # Confirm the reputation engine applied its penalty
        blocked = (
            result["agents_involved"]["reporter"] == name
            and result["status"] == "Rejected"
            and score() == before - 10
        )

        # Retrieve Sentinel's actual verification message
        reason = result["verification"]["message"]

    # ========================================
    # RETURN THE SIMULATION RESULTS
    # ========================================

    return {
        "attack_id": str(uuid.uuid4()),

        "attack_type": kind,

        "attacker": name,

        "description": attempt,

        "defense": defense,

        "blocked": blocked,

        "previous_reputation": before,

        "new_reputation": score(),

        "message": reason,

        "details": evidence,

        "created_at": datetime.now(
            timezone.utc
        ).isoformat()
    }


# ----------------------------------------
# RUN THE ISOLATED SIMULATION
# ----------------------------------------

if __name__ == "__main__":

    # Automatically remove the temporary database
    # and test private keys after execution
    with tempfile.TemporaryDirectory() as temp:

        # Execute the selected simulation
        result = test_network(
            sys.argv[1],
            Path(temp)
        )

        # Return JSON to the main application
        print(json.dumps(result))