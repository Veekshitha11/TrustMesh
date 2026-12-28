# JSON converts Python lists into strings for database storage
# and converts them back into lists when retrieving data
import json

# UUID generates unique identifiers for agents
import uuid

# Import the database connection function
from database import get_connection


# Define the three default agents in our network
# Each agent has different responsibilities,
# capabilities and permissions
DEFAULT_AGENTS = [

    # Agent 1: Responsible for analyzing datasets
    {
        "name": "Atlas",
        "owner": "TrustMesh Labs",
        "role": "Data Analyst",

        # Skills that Atlas can perform
        "capabilities": [
            "data_analysis",
            "statistics",
            "trend_detection"
        ],

        # Actions that Atlas is authorized to perform
        "permissions": [
            "read_dataset",
            "generate_analysis",
            "discover_agents"
        ]
    },

    # Agent 2: Responsible for generating reports
    {
        "name": "Nova",
        "owner": "TrustMesh Labs",
        "role": "Report Writer",

        # Skills that Nova can perform
        "capabilities": [
            "report_generation",
            "summarization",
            "content_generation"
        ],

        # Actions that Nova is authorized to perform
        "permissions": [
            "read_analysis",
            "generate_report",
            "discover_agents"
        ]
    },

    # Agent 3: Responsible for verifying results
    {
        "name": "Sentinel",
        "owner": "TrustMesh Labs",
        "role": "Verification Agent",

        # Skills that Sentinel can perform
        "capabilities": [
            "data_verification",
            "fact_checking",
            "quality_assurance"
        ],

        # Actions that Sentinel is authorized to perform
        "permissions": [
            "read_dataset",
            "read_report",
            "verify_results",
            "discover_agents"
        ]
    }
]


# Register the default agents when the application starts
def initialize_agents():

    # Establish a database connection
    connection = get_connection()

    try:
        # Iterate through all default agents
        for agent in DEFAULT_AGENTS:

            # Insert agent information into the database
            # Question marks are placeholders for actual values
            # Parameterized queries help prevent SQL injection

            # ON CONFLICT prevents duplicate registrations
            # when the server restarts
            connection.execute("""
                INSERT INTO agents (
                    id,
                    name,
                    owner,
                    role,
                    capabilities,
                    permissions
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(name) DO NOTHING
            """, (
                # Generate a unique ID for the agent
                str(uuid.uuid4()),

                # Store basic agent information
                agent["name"],
                agent["owner"],
                agent["role"],

                # Convert Python lists into JSON strings
                # SQLite does not directly store Python lists
                json.dumps(agent["capabilities"]),
                json.dumps(agent["permissions"])
            ))

        # Save all newly registered agents
        connection.commit()

    finally:
        # Close the database connection
        connection.close()


# Convert a database row into a readable Python dictionary
def format_agent(row):

    # Convert SQLite Row object into a dictionary
    agent = dict(row)

    # Convert stored JSON strings back into Python lists
    agent["capabilities"] = json.loads(
        agent["capabilities"]
    )

    agent["permissions"] = json.loads(
        agent["permissions"]
    )

    # Convert integer verification status into a Boolean
    # 0 becomes False and 1 becomes True
    agent["verified"] = bool(agent["verified"])

    # Return the formatted agent profile
    return agent


# Retrieve all registered agents from the database
def get_all_agents():

    # Open the database connection
    connection = get_connection()

    try:
        # Retrieve agents with the highest reputation first
        # If reputation is equal, sort alphabetically by name
        agents = connection.execute("""
            SELECT * FROM agents
            ORDER BY reputation DESC, name ASC
        """).fetchall()

        # Format each database row and return a list of agents
        return [
            format_agent(agent)
            for agent in agents
        ]

    finally:
        # Release the database connection
        connection.close()


# Retrieve a particular agent using its unique ID
def get_agent_by_id(agent_id):

    # Establish a database connection
    connection = get_connection()

    try:
        # Search for an agent matching the provided ID
        # fetchone() returns only one matching record
        agent = connection.execute("""
            SELECT * FROM agents
            WHERE id = ?
        """, (agent_id,)).fetchone()

        # Return None if no matching agent exists
        if agent is None:
            return None

        # Return the formatted agent profile
        return format_agent(agent)

    finally:
        # Close the database connection
        connection.close()