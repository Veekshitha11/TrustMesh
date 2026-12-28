# Copy the analysis so that Nova cannot accidentally
# modify the original result produced by Atlas
from copy import deepcopy


# Generate a recommendation based on sales direction
def generate_recommendation(trend):

    # Recommend reviewing successful strategies
    # when the final sales value is higher
    if trend == "Increasing":

        return (
            "Review the strongest sales days and identify "
            "which strategies could be repeated."
        )

    # Recommend investigating declining sales
    elif trend == "Decreasing":

        return (
            "Investigate the decline in sales and review "
            "pricing, customer demand and marketing performance."
        )

    # Recommend monitoring performance when sales are stable
    else:

        return (
            "Monitor sales performance and explore "
            "opportunities to improve customer engagement."
        )


# Nova generates a structured sales report
def generate_report(analysis):

    # Make an independent copy of the analysis
    metrics = deepcopy(analysis)

    # Extract important information from the analysis
    total_revenue = metrics["total_revenue"]
    average_sales = metrics["average_sales"]
    highest_sales = metrics["highest_sales"]
    lowest_sales = metrics["lowest_sales"]

    best_day = metrics["best_day"]
    worst_day = metrics["worst_day"]

    trend = metrics["trend"]
    growth_rate = metrics["growth_rate"]

    # Handle datasets where percentage growth
    # cannot be calculated
    if growth_rate is None:

        growth_summary = (
            "Percentage growth is unavailable because "
            "the initial sales value was zero."
        )

    else:

        # Display percentage growth with two decimal places
        growth_summary = (
            f"Overall sales growth was {growth_rate:.2f}%."
        )

    # Generate a readable summary using the calculated metrics
    summary = (
        f"The dataset contains {metrics['total_records']} "
        f"days of sales records. "
        f"Total revenue was ₹{total_revenue:,.2f}, "
        f"with average daily sales of ₹{average_sales:,.2f}. "
        f"The highest sales of ₹{highest_sales:,.2f} "
        f"were recorded on day {best_day}. "
        f"The lowest sales of ₹{lowest_sales:,.2f} "
        f"were recorded on day {worst_day}. "
        f"{growth_summary}"
    )

    # Generate a recommendation based on the sales trend
    recommendation = generate_recommendation(trend)

    # Return the completed structured report
    # Sentinel will independently verify these metrics
    return {
        "title": "Sales Intelligence Report",
        "summary": summary,
        "metrics": metrics,
        "recommendation": recommendation
    }