# JSON allows us to store additional simulation details
import json

# Import the main database connection
from database import get_connection


# ----------------------------------------
# SAVE ATTACK SIMULATION RESULTS
# ----------------------------------------

def save_attack_result(result):

    # Establish a connection with the main database
    connection = get_connection()

    try:

        # Store the simulation outcome for future inspection
        connection.execute("""
            INSERT INTO attack_history (
                attack_id,
                attack_type,
                attacker,
                description,
                defense,
                blocked,
                previous_reputation,
                new_reputation,
                message,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            result["attack_id"],

            result["attack_type"],

            result["attacker"],

            result["description"],

            result["defense"],

            # Convert Boolean values into SQLite integers
            int(result["blocked"]),

            result["previous_reputation"],

            result["new_reputation"],

            result["message"],

            # Convert additional evidence into JSON
            json.dumps(result["details"]),

            result["created_at"]
        ))

        # Permanently save the simulation result
        connection.commit()

        # Return the same result to the API caller
        return result

    except Exception:

        # Undo incomplete database changes
        connection.rollback()

        raise

    finally:
        connection.close()


# ----------------------------------------
# RETRIEVE ATTACK HISTORY
# ----------------------------------------

def get_attack_history(limit=50):

    connection = get_connection()

    try:

        # Retrieve the most recent simulations first
        records = connection.execute("""
            SELECT *
            FROM attack_history
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,)).fetchall()

        # Store formatted simulation results
        history = []

        for record in records:

            # Convert the SQLite row into a dictionary
            attack = dict(record)

            # Convert SQLite integers back into Boolean values
            attack["blocked"] = bool(
                attack["blocked"]
            )

            # Convert JSON evidence into Python objects
            attack["details"] = json.loads(
                attack["details"]
            )

            history.append(attack)

        return history

    finally:
        connection.close()


# ----------------------------------------
# RETRIEVE SECURITY STATISTICS
# ----------------------------------------

def get_attack_statistics():

    connection = get_connection()

    try:

        # Count all executed attack simulations
        total_attacks = connection.execute("""
            SELECT COUNT(*)
            FROM attack_history
        """).fetchone()[0]

        # Count simulations where the defense passed
        blocked_attacks = connection.execute("""
            SELECT COUNT(*)
            FROM attack_history
            WHERE blocked = 1
        """).fetchone()[0]

        # Calculate how many simulations failed their checks
        failed_defenses = total_attacks - blocked_attacks

        # Calculate the percentage of successful defense tests
        if total_attacks > 0:

            defense_rate = round(
                (blocked_attacks / total_attacks) * 100,
                2
            )

        else:

            defense_rate = 0

        # Count simulations grouped by attack type
        attack_types = connection.execute("""
            SELECT
                attack_type,
                COUNT(*) AS total,
                SUM(blocked) AS blocked

            FROM attack_history

            GROUP BY attack_type

            ORDER BY attack_type
        """).fetchall()

        # Return the statistics for the security dashboard
        return {
            "total_simulations": total_attacks,

            "blocked_attacks": blocked_attacks,

            "failed_defenses": failed_defenses,

            "defense_rate": defense_rate,

            "attack_types": [
                dict(record)
                for record in attack_types
            ]
        }

    finally:
        connection.close()