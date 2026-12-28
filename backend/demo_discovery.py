# Import FastAPI's testing client
from fastapi.testclient import TestClient

# Import our FastAPI application
from main import app

# Import the trusted local message signing function
from core.security import sign_discovery_request


# Run the discovery demonstration
def run_demo():

    # Start the application and execute its lifespan function
    with TestClient(app) as client:

        # Retrieve all registered agents
        response = client.get("/api/agents")

        # Raise an error if the API request fails
        response.raise_for_status()

        agents = response.json()

        # Find Atlas from the registered agents
        atlas = next(
            agent for agent in agents
            if agent["name"] == "Atlas"
        )

        print("\n--- TRUSTMESH DISCOVERY DEMO ---")

        print("Requesting Agent:", atlas["name"])
        print("Verified:", atlas["verified"])

        # Atlas requires two different capabilities
        capabilities = [
            "report_generation",
            "data_verification"
        ]

        for capability in capabilities:

            # Atlas signs a request using its own private key
            signed_request = sign_discovery_request(
                atlas["id"],
                capability
            )

            # Send the signed request to the discovery API
            response = client.post(
                "/api/discover",
                json=signed_request
            )

            # Convert the API response into a dictionary
            result = response.json()

            print("\nRequired Capability:", capability)

            # Display any API error
            if response.status_code != 200:
                print("Error:", result)
                continue

            # Display the selected agent
            if result["success"]:

                selected = result["selected_agent"]

                print("Selected Agent:", selected["name"])
                print("Role:", selected["role"])
                print("Reputation:", selected["reputation"])
                print("Reason:", result["reason"])

            else:
                print(result["message"])


# Execute this function only when this file is run directly
if __name__ == "__main__":
    run_demo()