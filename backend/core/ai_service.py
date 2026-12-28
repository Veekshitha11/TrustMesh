# Load environment variables and JSON utilities
import os
import json
from pathlib import Path

from dotenv import load_dotenv

# Load backend configuration
load_dotenv(
    Path(__file__).resolve().parent.parent / ".env"
)


# Generate AI-powered business recommendations
def generate_ai_insights(metrics):

    # Read the API key and model from environment variables
    api_key = os.getenv("GEMINI_API_KEY")

    model = os.getenv(
        "GEMINI_MODEL",
        "gemini-2.5-flash"
    )

    # Use local fallback if no API key is configured
    if not api_key:
        return None

    try:
        # Import Gemini only when AI integration is enabled
        from google import genai
        from google.genai import types

        # Create the Gemini client with a bounded timeout
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=8000
            )
        )

        # Only provide calculated synthetic metrics
        # Never provide passwords or private agent keys
        prompt = f"""
        You are Nova, a business intelligence reporting agent.

        Analyze these synthetic sales metrics:

        {json.dumps(metrics)}

        Generate three concise business recommendations.

        Rules:
        - Do not change the supplied calculations.
        - Do not invent additional data.
        - Do not claim that a specific event caused the trend.
        - Do not include numerical claims.
        - Use simple professional English.
        - Keep the entire response under 100 words.
        """

        # Request the AI-generated recommendations
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=500
            )
        )

        # Return usable text when available
        if response.text and response.text.strip():
            return response.text.strip()

        return None

    except Exception as error:

        # Avoid exposing API keys or sensitive error details
        print(
            "AI service unavailable:",
            type(error).__name__
        )

        # Keep the application working through local fallback
        return None