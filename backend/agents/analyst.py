# Decimal helps us perform accurate financial calculations
# It avoids common floating-point rounding errors
from decimal import Decimal, ROUND_HALF_UP


# Round a decimal value to two decimal places
def round_value(value):

    return float(
        value.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )
    )


# Atlas performs statistical analysis on the sales dataset
def analyze_sales(sales):

    # Ensure that sufficient data is available for analysis
    if len(sales) < 2:
        raise ValueError(
            "At least two sales records are required"
        )

    # Convert sales values into Decimal objects
    # This allows more accurate calculations
    values = [
        Decimal(str(value))
        for value in sales
    ]

    # Calculate the number of sales records
    total_records = len(values)

    # Calculate total revenue
    total_revenue = sum(values)

    # Calculate average sales
    average_sales = total_revenue / total_records

    # Find the highest sales value
    highest_sales = max(values)

    # Find the lowest sales value
    lowest_sales = min(values)

    # Find the first day with the highest sales
    # Add 1 because Python indexing starts from 0
    best_day = values.index(highest_sales) + 1

    # Find the first day with the lowest sales
    worst_day = values.index(lowest_sales) + 1

    # Retrieve the first and last sales values
    first_sale = values[0]
    last_sale = values[-1]

    # Calculate overall percentage growth
    # Avoid division by zero when initial sales are zero
    if first_sale != 0:

        growth_rate = (
            (last_sale - first_sale) / first_sale
        ) * 100

        growth_rate = round_value(growth_rate)

    else:

        # Percentage growth is undefined when starting from zero
        growth_rate = None

    # Compare the first and last sales values
    # to determine the overall direction
    if last_sale > first_sale:
        trend = "Increasing"

    elif last_sale < first_sale:
        trend = "Decreasing"

    else:
        trend = "Stable"

    # Return the analysis as a structured dictionary
    # Nova will use this output to generate a report
    return {
        "total_records": total_records,
        "total_revenue": round_value(total_revenue),
        "average_sales": round_value(average_sales),
        "highest_sales": round_value(highest_sales),
        "lowest_sales": round_value(lowest_sales),
        "best_day": best_day,
        "worst_day": worst_day,
        "growth_rate": growth_rate,
        "trend": trend
    }