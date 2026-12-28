# Access environment variables
import os

# Convert analytical metrics into JSON
import json

# Track provider cooldown periods
import time

# Ensure thread-safe provider selection
from threading import Lock

# Locate the environment configuration file
from pathlib import Path

# Load environment variables
from dotenv import load_dotenv


# Load environment variables from the backend folder
load_dotenv(
    Path(__file__).resolve().parent.parent / ".env"
)


# ----------------------------------------
# AI PROVIDER CONFIGURATION
# ----------------------------------------

# Define supported AI providers
# Groq is selected first during initial execution
PROVIDERS = ["Groq", "Gemini"]

# Track which provider should receive the next request
provider_index = 0

# Prevent simultaneous requests from modifying
# the provider selection state incorrectly
provider_lock = Lock()

# Temporarily skip failing providers for 60 seconds
COOLDOWN_SECONDS = 60

# Store the time at which each provider becomes available
provider_cooldowns = {
    "Groq": 0,
    "Gemini": 0
}


# ----------------------------------------
# ROUND-ROBIN PROVIDER SELECTION
# ----------------------------------------

def get_provider_order():

    global provider_index

    # Protect shared provider state
    with provider_lock:

        # Rotate the provider priority
        ordered_providers = (
            PROVIDERS[provider_index:]
            + PROVIDERS[:provider_index]
        )

        # Move to the next provider for the next request
        provider_index = (
            provider_index + 1
        ) % len(PROVIDERS)

        # Retrieve a monotonic timestamp
        current_time = time.monotonic()

        # Only include configured providers
        # that are not currently on cooldown
        available_providers = []

        for provider in ordered_providers:

            # Retrieve the corresponding API key
            api_key = os.getenv(
                f"{provider.upper()}_API_KEY"
            )

            # Skip providers without configured keys
            if not api_key or not api_key.strip():
                continue

            # Skip providers that recently failed
            if provider_cooldowns[provider] > current_time:
                continue

            available_providers.append(provider)

        return available_providers


# ----------------------------------------
# PROVIDER FAILURE HANDLING
# ----------------------------------------

def mark_provider_failed(provider):

    # Temporarily remove the failing provider
    # from the selection process
    with provider_lock:

        provider_cooldowns[provider] = (
            time.monotonic() + COOLDOWN_SECONDS
        )

    print(
        f"{provider} temporarily unavailable. "
        f"Cooldown: {COOLDOWN_SECONDS} seconds."
    )


# ----------------------------------------
# CREATE THE AI PROMPT
# ----------------------------------------

def build_prompt(metrics):

    # Only supply calculated synthetic sales metrics
    # Never include private keys or credentials
    return f"""
    You are Nova, an AI business intelligence agent
    working within TrustMesh.

    Analyze the following synthetic sales metrics:

    {json.dumps(metrics, indent=2)}

    Generate three concise business recommendations.

    Requirements:

    - Use the provided metrics as your only data source.
    - Do not invent additional sales information.
    - Do not change any calculated values.
    - Do not include numerical claims.
    - Identify possible areas for improvement.
    - Do not claim to know the causes of sales changes.
    - Use simple professional English.
    - Return plain text without Markdown formatting.
    - Keep your response below 100 words.
    """


# ----------------------------------------
# GROQ AI INTEGRATION
# ----------------------------------------

def generate_groq_response(prompt):

    # Import the official Groq client
    from groq import Groq

    # Retrieve Groq configuration
    api_key = os.getenv("GROQ_API_KEY")

    model = os.getenv(
        "GROQ_MODEL",
        "llama-3.3-70b-versatile"
    )

    # Create a Groq client
    # Disable automatic retries to avoid long waiting times
    with Groq(
        api_key=api_key,
        timeout=8.0,
        max_retries=0
    ) as client:

        # Request business recommendations
        response = client.chat.completions.create(
            model=model,

            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a professional business "
                        "intelligence reporting assistant."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            # Lower temperature encourages consistent responses
            temperature=0.2,

            # Limit the generated response length
            max_completion_tokens=1000
        )

        # Extract the generated text
        content = response.choices[0].message.content

        # Reject empty responses
        if not content or not content.strip():
            raise ValueError("Empty Groq response")

        return content.strip()


# ----------------------------------------
# GEMINI AI INTEGRATION
# ----------------------------------------

def generate_gemini_response(prompt):

    # Import Google's official AI SDK
    from google import genai
    from google.genai import types

    # Retrieve Gemini configuration
    api_key = os.getenv("GEMINI_API_KEY")

    model = os.getenv(
        "GEMINI_MODEL",
        "gemini-2.5-flash"
    )

    # Create the Gemini client with an eight-second timeout
    with genai.Client(
        api_key=api_key,

        http_options=types.HttpOptions(
            timeout=20000
        )
    ) as client:

        # Generate recommendations using Gemini
        response = client.models.generate_content(
            model=model,

            contents=prompt,

            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=500
            )
        )

        # Reject missing or empty AI responses
        if not response.text or not response.text.strip():
            raise ValueError("Empty Gemini response")

        return response.text.strip()


# ----------------------------------------
# MULTI-PROVIDER AI ORCHESTRATION
# ----------------------------------------

def generate_ai_insights(metrics):

    # Create a consistent prompt for both providers
    prompt = build_prompt(metrics)

    # Select provider order using round robin
    providers = get_provider_order()

    # Track which providers were attempted
    attempted_providers = []

    # Try each available provider once
    for provider in providers:

        attempted_providers.append(provider)

        try:

            print(f"Attempting AI provider: {provider}")

            # Generate a response using the selected provider
            if provider == "Groq":

                content = generate_groq_response(prompt)

            else:

                content = generate_gemini_response(prompt)

            # Record successful AI generation
            print(f"AI response generated by {provider}")

            # Return recommendations and provider information
            return {
                "content": content,

                "provider": provider,

                "fallback_used": len(
                    attempted_providers
                ) > 1,

                "attempted_providers": attempted_providers
            }

        except Exception as error:

            # Print safe diagnostic information
            # Avoid printing API keys or full request details
            error_code = getattr(
                error,
                "status_code",
                None
            )

            if error_code is None:
                error_code = getattr(
                    error,
                    "code",
                    "Unknown"
                )

            print(
                f"{provider} failed | "
                f"Error: {type(error).__name__} | "
                f"Status: {error_code}"
            )

            # Temporarily skip this provider
            mark_provider_failed(provider)

            # Automatically try the remaining provider
            continue

    # Both providers failed or were unavailable
    print("Using local recommendation fallback.")

    return {
        "content": None,

        "provider": "Local Fallback",

        "fallback_used": True,

        "attempted_providers": attempted_providers
    }