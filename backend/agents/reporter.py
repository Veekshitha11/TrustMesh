# Copy analytical results without modifying Atlas's output
from copy import deepcopy

# Import Gemini recommendation service
from core.ai_service import generate_ai_insights


# Generate a local recommendation when Gemini is unavailable
def generate_recommendation(trend):

    if trend == "Increasing":

        return (
            "Review high-performing sales periods, "
            "identify repeatable strategies and monitor demand."
        )

    elif trend == "Decreasing":

        return (
            "Investigate declining sales and review pricing, "
            "customer engagement and marketing performance."
        )

    return (
        "Monitor sales consistency and explore opportunities "
        "to improve customer retention."
    )


# Nova generates reports using verified analytical inputs
def generate_report(analysis):

    # Preserve the original analysis
    metrics = deepcopy(analysis)

    # Retrieve calculated statistics
    revenue = metrics["total_revenue"]
    average = metrics["average_sales"]
    highest = metrics["highest_sales"]
    lowest = metrics["lowest_sales"]
    growth = metrics["growth_rate"]
    trend = metrics["trend"]

    # Handle zero initial revenue
    if growth is None:

        growth_text = (
            "Percentage growth is unavailable because "
            "the initial sales value was zero."
        )

    else:

        growth_text = (
            f"Overall sales growth was {growth:.2f}%."
        )

    # Generate the numerical summary deterministically
    # This avoids relying on AI for mathematical calculations
    summary = (
        f"Across {metrics['total_records']} days, "
        f"total revenue reached ₹{revenue:,.2f}, "
        f"with average daily sales of ₹{average:,.2f}. "
        f"The highest sales were ₹{highest:,.2f} "
        f"on day {metrics['best_day']}. "
        f"The lowest sales were ₹{lowest:,.2f} "
        f"on day {metrics['worst_day']}. "
        f"{growth_text}"
    )

    # Attempt AI-powered recommendations
    ai_insights = generate_ai_insights(metrics)

    # Select the correct recommendation source
    if ai_insights:

        recommendation = ai_insights
        source = "Gemini AI"

    else:

        recommendation = generate_recommendation(trend)
        source = "Local Fallback"

    # Return the report in the existing verification format
    return {
        "title": "Sales Intelligence Report",
        "summary": summary,
        "metrics": metrics,
        "recommendation": recommendation,
        "generation_source": source
    }