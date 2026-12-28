# SQLite is a lightweight database built into Python
import sqlite3

# Path helps us manage file and folder locations
from pathlib import Path


# Define the database location inside the backend folder
# __file__ represents the current Python file
# .parent gives the directory containing this file
DATABASE_PATH = Path(__file__).parent / "trustmesh.db"

# Establish a connection with our SQLite database
def get_connection():

    # Wait up to 10 seconds if another operation
    # is currently writing to the database
    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=10
    )

    # Allow column access using names
    connection.row_factory = sqlite3.Row

    # Enforce relationships between database tables
    # This prevents invalid agent and task references
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


        # ----------------------------------------
        # ATTACK HISTORY TABLE
        # ----------------------------------------

        # Store the results of all security simulations
        # These records will be displayed on the dashboard
    connection.execute("""
            CREATE TABLE IF NOT EXISTS attack_history (

                -- Unique identifier for each simulation
                attack_id TEXT PRIMARY KEY,

                -- Name of the simulated attack
                attack_type TEXT NOT NULL,

                -- Name of the synthetic malicious agent
                attacker TEXT NOT NULL,

                -- Explanation of the attempted attack
                description TEXT NOT NULL,

                -- Defense mechanism used by the network
                defense TEXT NOT NULL,

                -- 1 means blocked and 0 means successful
                blocked INTEGER NOT NULL
                    CHECK(blocked IN (0, 1)),

                -- Attacker reputation before the simulation
                previous_reputation INTEGER NOT NULL,

                -- Attacker reputation after the simulation
                new_reputation INTEGER NOT NULL,

                -- Explanation of the simulation outcome
                message TEXT NOT NULL,

                -- Additional evidence from the simulation
                details TEXT NOT NULL,

                -- Time at which the simulation occurred
                created_at TEXT NOT NULL
            )
        """)

    
# Initialize the database and create the required tables
def initialize_database():

    # Open a database connection
    connection = get_connection()

    try:
        # Create the agents table only if it doesn't already exist
        # This prevents existing data from being deleted on restart
        connection.execute("""
            CREATE TABLE IF NOT EXISTS agents (

                -- Unique identifier for each agent
                id TEXT PRIMARY KEY,

                -- Agent name must be unique
                name TEXT UNIQUE NOT NULL,

                -- Person or organization that owns the agent
                owner TEXT NOT NULL,

                -- Main responsibility of the agent
                role TEXT NOT NULL,

                -- Skills of the agent stored as a JSON string
                capabilities TEXT NOT NULL,

                -- Actions the agent is allowed to perform
                permissions TEXT NOT NULL,

                -- Initial trust score is 50, limited between 0 and 100
                reputation INTEGER DEFAULT 50
                    CHECK(reputation BETWEEN 0 AND 100),

                -- Current agent status, such as active or quarantined
                status TEXT DEFAULT 'active',

                -- Public key used for digital signature verification
                public_key TEXT UNIQUE,

                -- 0 represents unverified and 1 represents verified
                verified INTEGER DEFAULT 0,

                -- Automatically store the registration date and time
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

                # Store previously used request identifiers
        # This prevents attackers from reusing valid signed requests
        connection.execute("""
            CREATE TABLE IF NOT EXISTS used_nonces (

                -- ID of the agent making the request
                agent_id TEXT NOT NULL,

                -- Unique random value generated for each request
                nonce TEXT NOT NULL,

                -- Time at which the request was accepted
                created_at INTEGER NOT NULL,

                -- Prevent the same agent from reusing a nonce
                PRIMARY KEY (agent_id, nonce)
            )
        """)

            # ----------------------------------------
        # TASK HISTORY TABLE
        # ----------------------------------------

        # Store completed and rejected tasks
        # along with their complete execution details
        connection.execute("""
            CREATE TABLE IF NOT EXISTS tasks (

                -- Unique identifier of the task
                task_id TEXT PRIMARY KEY,

                -- Original sales dataset stored as JSON
                input_data TEXT NOT NULL,

                -- Unique fingerprint of the dataset
                dataset_hash TEXT NOT NULL,

                -- Final task status
                status TEXT NOT NULL,

                -- Agents that participated in the task
                agents_involved TEXT NOT NULL,

                -- Statistical analysis generated by Atlas
                analysis TEXT NOT NULL,

                -- Report submitted by Nova
                report TEXT,

                -- Verification results generated by Sentinel
                verification TEXT NOT NULL,

                -- Reputation changes applied during this task
                reputation_changes TEXT NOT NULL,

                -- Record of agent activities
                activity_logs TEXT NOT NULL,

                -- Time taken to execute the task
                execution_time_ms REAL NOT NULL,

                -- Task starting time
                started_at TEXT NOT NULL,

                -- Task completion time
                completed_at TEXT NOT NULL
            )
        """)

        # ----------------------------------------
        # REPUTATION HISTORY TABLE
        # ----------------------------------------

        # Maintain a permanent record of every trust score change
        connection.execute("""
            CREATE TABLE IF NOT EXISTS reputation_history (

                -- Automatically generated record ID
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                -- Agent whose reputation was updated
                agent_id TEXT NOT NULL,

                -- Task responsible for the reputation change
                task_id TEXT NOT NULL,

                -- Reputation before the update
                previous_score INTEGER NOT NULL,

                -- Reputation after the update
                new_score INTEGER NOT NULL,

                -- Actual points gained or lost
                score_change INTEGER NOT NULL,

                -- Explanation for the reputation update
                reason TEXT NOT NULL,

                -- Time at which the update occurred
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                -- Prevent multiple score changes for the same
                -- agent within the same task
                UNIQUE(agent_id, task_id),

                FOREIGN KEY(agent_id) REFERENCES agents(id),
                FOREIGN KEY(task_id) REFERENCES tasks(task_id)
            )
        """)

        # ----------------------------------------
        # DUPLICATE REWARD PREVENTION TABLE
        # ----------------------------------------

        # Store fingerprints of datasets that have
        # already received a successful task reward
        connection.execute("""
            CREATE TABLE IF NOT EXISTS rewarded_datasets (

                -- A dataset can only receive a reward once
                dataset_hash TEXT PRIMARY KEY,

                -- First successful task using this dataset
                task_id TEXT NOT NULL,

                -- Time at which the reward was issued
                rewarded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY(task_id) REFERENCES tasks(task_id)
            )
        """)

            # ----------------------------------------
        # HUMAN CONTROL AND QUARANTINE HISTORY
        # ----------------------------------------

        # Store manual interventions and automatic
        # quarantine decisions for future auditing
        connection.execute("""
            CREATE TABLE IF NOT EXISTS control_history (

                -- Unique identifier for each control action
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                -- Type of action performed
                action TEXT NOT NULL,

                -- Agent affected by the action, if applicable
                agent_id TEXT,

                -- Task affected by the action, if applicable
                task_id TEXT,

                -- Who initiated the action
                performed_by TEXT NOT NULL,

                -- Explanation for the intervention
                reason TEXT NOT NULL,

                -- Automatically record the time of the action
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Save the database changes permanently
        connection.commit()

    finally:
        # Always close the connection, even if an error occurs
        connection.close()