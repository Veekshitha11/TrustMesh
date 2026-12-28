# Import the existing AI service
from core import ai_service


# Test round-robin provider selection
def test_round_robin(monkeypatch):

    # Use fake keys so no credentials are required
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    # Reset provider state for this test
    monkeypatch.setattr(ai_service, "provider_index", 0)

    monkeypatch.setattr(
        ai_service,
        "provider_cooldowns",
        {"Groq": 0, "Gemini": 0}
    )

    # Retrieve provider order twice
    first = ai_service.get_provider_order()
    second = ai_service.get_provider_order()

    # Confirm that provider priority rotates
    assert first == ["Groq", "Gemini"]
    assert second == ["Gemini", "Groq"]


# Test automatic failover when Groq is unavailable
def test_provider_failover(monkeypatch):

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    monkeypatch.setattr(ai_service, "provider_index", 0)

    monkeypatch.setattr(
        ai_service,
        "provider_cooldowns",
        {"Groq": 0, "Gemini": 0}
    )

    # Simulate an unavailable provider
    def unavailable(prompt):
        raise TimeoutError("Simulated timeout")

    # Replace external services with local test functions
    monkeypatch.setattr(
        ai_service,
        "generate_groq_response",
        unavailable
    )

    monkeypatch.setattr(
        ai_service,
        "generate_gemini_response",
        lambda prompt: "Successful backup response"
    )

    # Execute provider selection
    result = ai_service.generate_ai_insights(
        {"trend": "Increasing"}
    )

    # Confirm automatic recovery
    assert result["provider"] == "Gemini"
    assert result["fallback_used"] is True

    # Confirm that the failing provider entered cooldown
    assert "Groq" not in ai_service.get_provider_order()


# Test local fallback when no API keys are configured
def test_local_fallback(monkeypatch):

    # Remove both keys for this isolated test
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    result = ai_service.generate_ai_insights(
        {"trend": "Stable"}
    )

    # Confirm the service remains functional
    assert result["content"] is None
    assert result["provider"] == "Local Fallback"