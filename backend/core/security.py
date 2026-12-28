# Used to convert binary keys and signatures into readable strings
import base64

# Used to convert dictionaries into consistent JSON messages
import json

# Used to generate timestamps
import time

# Used to generate unique request identifiers
import uuid

# Used to manage file and folder paths
from pathlib import Path

# Exception raised when a digital signature is invalid
from cryptography.exceptions import InvalidSignature

# Used to convert cryptographic keys into bytes
from cryptography.hazmat.primitives import serialization

# Ed25519 provides public and private key digital signatures
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey
)

# Import our existing database connection
from database import get_connection


# Store private keys outside the public agent profiles
# This folder is excluded from GitHub using .gitignore
KEY_DIRECTORY = (
    Path(__file__).resolve().parent.parent / "private_keys"
)


# Only these locally controlled demo agents
# should automatically receive trusted identities
TRUSTED_AGENTS = ["Atlas", "Nova", "Sentinel"]


# Signed requests are accepted within 120 seconds
REQUEST_EXPIRY = 120


# Convert a Python dictionary into consistent bytes
# Signing and verification must use exactly the same format
def serialize_message(message):

    return json.dumps(
        message,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False
    ).encode("utf-8")


# Convert a private key into its corresponding public key
def get_public_key(private_key):

    # Extract the public key from the private key
    public_key = private_key.public_key()

    # Convert the public key into raw bytes
    public_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    )

    # Convert bytes into a Base64 string for database storage
    return base64.b64encode(public_bytes).decode("utf-8")


# Generate identities for our three default agents
def initialize_agent_keys():

    # Create the private key directory if it doesn't exist
    KEY_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = get_connection()

    try:
        # Retrieve default agent information from the database
        agents = connection.execute("""
            SELECT id, name, public_key
            FROM agents
        """).fetchall()

        for agent in agents:

            # Skip agents that are not trusted demo agents
            if agent["name"] not in TRUSTED_AGENTS:
                continue

            # Create a unique private key file path
            key_path = KEY_DIRECTORY / f"{agent['id']}.key"

            # Reuse existing keys when the server restarts
            if key_path.exists():

                # Read the existing private key
                private_bytes = key_path.read_bytes()

                # Convert stored bytes back into a private key
                private_key = Ed25519PrivateKey.from_private_bytes(
                    private_bytes
                )

            else:

                # An existing public identity must not be silently
                # replaced if its private key has been lost
                if agent["public_key"] is not None:

                    connection.execute("""
                        UPDATE agents
                        SET verified = 0
                        WHERE id = ?
                    """, (agent["id"],))

                    continue

                # Generate a new private key for the agent
                private_key = Ed25519PrivateKey.generate()

                # Convert the private key into bytes
                private_bytes = private_key.private_bytes(
                    encoding=serialization.Encoding.Raw,
                    format=serialization.PrivateFormat.Raw,
                    encryption_algorithm=serialization.NoEncryption()
                )

                # Store the private key locally
                # Never return this key through an API
                with key_path.open("xb") as file:
                    file.write(private_bytes)

            # Generate the corresponding public key
            public_key = get_public_key(private_key)

            # Check whether an existing public key matches
            # the private key stored on this machine
            if (
                agent["public_key"] is not None
                and agent["public_key"] != public_key
            ):

                # Mark the identity as unverified if keys don't match
                connection.execute("""
                    UPDATE agents
                    SET verified = 0
                    WHERE id = ?
                """, (agent["id"],))

                continue

            # Store only the public key in the agent profile
            # Mark the locally provisioned identity as verified
            connection.execute("""
                UPDATE agents
                SET public_key = ?, verified = 1
                WHERE id = ?
            """, (public_key, agent["id"]))

        # Save all identity changes
        connection.commit()

    finally:
        connection.close()


# Sign a discovery request using a local agent's private key
# This function should only be called by trusted backend code
def sign_discovery_request(agent_id, capability):

    # Validate and normalize the UUID before using it in a file path
    agent_id = str(uuid.UUID(agent_id))

    # Locate the agent's private key
    key_path = KEY_DIRECTORY / f"{agent_id}.key"

    # An agent cannot sign messages without a private key
    if not key_path.exists():
        raise ValueError("Private key not found")

    # Load the agent's private key
    private_key = Ed25519PrivateKey.from_private_bytes(
        key_path.read_bytes()
    )

    # Create the message that the agent wants to send
    message = {
        "purpose": "discover_agent",
        "agent_id": agent_id,
        "capability": capability,

        # Current Unix timestamp
        "timestamp": int(time.time()),

        # Unique identifier for this individual request
        "nonce": uuid.uuid4().hex
    }

    # Generate a digital signature for the complete message
    signature = private_key.sign(
        serialize_message(message)
    )

    # Return the message along with its digital signature
    # The private key is never included
    return {
        **message,
        "signature": base64.b64encode(
            signature
        ).decode("utf-8")
    }


# Verify whether a message was signed by the claimed agent
def verify_signature(public_key, message, signature):

    try:
        # Decode the stored public key
        public_bytes = base64.b64decode(
            public_key,
            validate=True
        )

        # Reconstruct the Ed25519 public key
        verification_key = Ed25519PublicKey.from_public_bytes(
            public_bytes
        )

        # Decode the signature received with the request
        signature_bytes = base64.b64decode(
            signature,
            validate=True
        )

        # Verify the signature using the registered public key
        # An invalid signature raises an exception
        verification_key.verify(
            signature_bytes,
            serialize_message(message)
        )

        # Signature is valid
        return True

    except (InvalidSignature, ValueError, TypeError):

        # Reject invalid signatures or malformed keys
        return False