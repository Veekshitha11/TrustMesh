# SQLite is a lightweight database built into Python
import sqlite3

# Path helps us manage file and folder locations
from pathlib import Path


# Define the database location inside the backend folder
# __file__ represents the current Python file
# .parent gives the directory containing this file
DATABASE_PATH = Path(__file__).parent / "trustmesh.db"


# Establish a connection with the SQLite database
def get_connection():

    # Creates the database file automatically if it doesn't exist
    connection = sqlite3.connect(DATABASE_PATH)

    # Allows us to access database columns using their names
    # Example: agent["name"] instead of agent[1]
    connection.row_factory = sqlite3.Row

    return connection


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

        # Save the database changes permanently
        connection.commit()

    finally:
        # Always close the connection, even if an error occurs
        connection.close()