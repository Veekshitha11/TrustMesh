# Preserve the original analytical results
from copy import deepcopy

# Import our multi-provider AI service
from core.ai_service import generate_ai_insights


# ----------------------------------------
# LOCAL FALLBACK RECOMMENDATIONS
# ----------------------------------------

def generate_recommendation(trend):

    # Provide recommendations even when
    # external AI services are unavailable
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


# ----------------------------------------
# NOVA REPORT GENERATION
# ----------------------------------------

def generate_report(analysis):

    # Preserve Atlas's original calculations
    metrics = deepcopy(analysis)

    # Extract analytical information
    revenue = metrics["total_revenue"]
    average = metrics["average_sales"]
    highest = metrics["highest_sales"]
    lowest = metrics["lowest_sales"]
    growth = metrics["growth_rate"]
    trend = metrics["trend"]

    # Handle zero initial sales
    if growth is None:

        growth_text = (
            "Percentage growth is unavailable because "
            "the initial sales value was zero."
        )

    else:

        growth_text = (
            f"Overall sales growth was {growth:.2f}%."
        )

    # Generate numerical summaries using deterministic code
    # External AI providers cannot modify our calculations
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

    # Request AI recommendations using round robin
    # and automatic provider failover
    ai_result = generate_ai_insights(metrics)

    # Use AI-generated recommendations when available
    if ai_result["content"]:

        recommendation = ai_result["content"]

        source = ai_result["provider"] + " AI"

    else:

        # Continue working when all providers are unavailable
        recommendation = generate_recommendation(trend)

        source = "Local Fallback"

    # Return the final structured report
    return {
        "title": "Sales Intelligence Report",

        "summary": summary,

        "metrics": metrics,

        "recommendation": recommendation,

        # Display the actual successful provider
        "generation_source": source,

        # Record whether failover was necessary
        "fallback_used": ai_result["fallback_used"],

        # Record the providers that were attempted
        "attempted_providers": (
            ai_result["attempted_providers"]
        )
    }