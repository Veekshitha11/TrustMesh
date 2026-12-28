# SQLite is used to create an isolated test database
import sqlite3

# Import the actual quarantine logic
from core.quarantine import check_quarantine


# Verify that low-reputation agents are automatically isolated
def test_automatic_quarantine():

    # Create a temporary database in memory
    connection = sqlite3.connect(":memory:")

    connection.row_factory = sqlite3.Row

    try:

        # Create a minimal agent table for the test
        connection.execute("""
            CREATE TABLE agents (
                id TEXT PRIMARY KEY,
                name TEXT,
                reputation INTEGER,
                status TEXT
            )
        """)

        # Create an isolated control history table
        connection.execute("""
            CREATE TABLE control_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT,
                agent_id TEXT,
                task_id TEXT,
                performed_by TEXT,
                reason TEXT
            )
        """)

        # Register a synthetic low-reputation agent
        connection.execute("""
            INSERT INTO agents
            VALUES ('test-agent', 'Rogue', 20, 'active')
        """)

        # Execute the real quarantine function
        result = check_quarantine(
            connection=connection,
            agent_id="test-agent",
            reputation=20,
            task_id="test-task"
        )

        # Retrieve the updated agent status
        agent = connection.execute("""
            SELECT status
            FROM agents
            WHERE id = 'test-agent'
        """).fetchone()

        # Confirm that automatic quarantine occurred
        assert result is True

        assert agent["status"] == "quarantined"

        # Confirm that the intervention was logged
        event = connection.execute("""
            SELECT action
            FROM control_history
        """).fetchone()

        assert event["action"] == "AUTO_QUARANTINE"

    finally:

        # Destroy the temporary database
        connection.close()