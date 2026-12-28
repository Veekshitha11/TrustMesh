# Import the existing agent implementations
from agents.analyst import analyze_sales
from agents.reporter import generate_report
from agents.verifier import verify_report

# Import the existing reputation fingerprint function
from core.reputation import generate_dataset_hash

# Test the integrated malicious agent simulations
from attacks.lab import (
    simulate_impersonation,
    simulate_fake_reviews,
    simulate_bad_work
)


# Verify that Atlas calculates correct statistics
def test_sales_analysis():

    sales = [1200, 1500, 1800, 2100, 2400]

    result = analyze_sales(sales)

    assert result["total_revenue"] == 9000
    assert result["average_sales"] == 1800
    assert result["growth_rate"] == 100
    assert result["trend"] == "Increasing"


# Check decreasing sales calculations
def test_declining_sales():

    result = analyze_sales([5000, 4000, 3000, 2000, 1000])

    assert result["growth_rate"] == -80
    assert result["trend"] == "Decreasing"


# Prevent division by zero
def test_zero_initial_sales():

    result = analyze_sales([0, 100, 200])

    assert result["growth_rate"] is None


# Verify that legitimate work passes verification
def test_correct_report(monkeypatch):

    # Disable external AI requests during automated tests
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    # Disable Groq as well to keep automated tests offline
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    sales = [100, 200, 300]

    analysis = analyze_sales(sales)

    report = generate_report(analysis)

    result = verify_report(sales, report)

    assert result["verified"] is True

    assert report["generation_source"] == "Local Fallback"


# Verify that incorrect numerical work is rejected
def test_incorrect_report(monkeypatch):

    # Ensure tests run without external API requests
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    # Disable Groq as well to keep automated tests offline
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    sales = [100, 200, 300]

    report = generate_report(analyze_sales(sales))

    # Introduce an incorrect value in isolated test data
    report["metrics"]["total_revenue"] = 99999.0

    result = verify_report(sales, report)

    assert result["verified"] is False


# Verify consistent dataset normalization
def test_duplicate_dataset_hash():

    first = generate_dataset_hash([100, 200, 300])

    second = generate_dataset_hash([100.0, 200.0, 300.0])

    assert first == second


# Verify identity mismatch protection
def test_impersonation_defense():

    result = simulate_impersonation()

    assert result["blocked"] is True

    assert result["details"]["legitimate_signature_accepted"]


# Verify that peer ratings cannot increase trust
def test_fake_review_defense():

    result = simulate_fake_reviews()

    assert result["blocked"] is True

    assert result["details"]["points_awarded"] == 0


# Verify incorrect work detection and reputation penalties
def test_bad_work_defense():

    result = simulate_bad_work()

    assert result["blocked"] is True

    assert result["new_reputation"] == 40