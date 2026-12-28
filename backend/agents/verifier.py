# Decimal provides accurate numerical calculations
from decimal import Decimal, ROUND_HALF_UP

# Used to calculate an independent average
from statistics import mean


# Round calculated results to two decimal places
def round_metric(value):

    return float(
        value.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )
    )


# Sentinel independently verifies the submitted report
def verify_report(sales, report):

    # Reject reports that do not follow the expected structure
    if not isinstance(report, dict):

        return {
            "verified": False,
            "status": "Rejected",
            "errors": ["Invalid report format"]
        }

    # Extract the metrics submitted by the report writer
    submitted_metrics = report.get("metrics")

    # Reject reports with missing or invalid metrics
    if not isinstance(submitted_metrics, dict):

        return {
            "verified": False,
            "status": "Rejected",
            "errors": ["Report metrics are missing or invalid"]
        }

    # Convert original sales data into Decimal values
    values = [
        Decimal(str(value))
        for value in sales
    ]

    # Independently calculate total revenue
    # Sentinel does not call Atlas's analyze_sales function
    expected_total = Decimal("0")

    for value in values:
        expected_total += value

    # Independently calculate average sales
    expected_average = mean(values)

    # Independently find the highest and lowest sales days
    best_index = max(
        range(len(values)),
        key=lambda i: values[i]
    )

    worst_index = min(
        range(len(values)),
        key=lambda i: values[i]
    )

    # Calculate expected percentage growth
    if values[0] != 0:

        expected_growth = (
            (values[-1] - values[0]) * 100
        ) / values[0]

        expected_growth = round_metric(expected_growth)

    else:
        expected_growth = None

    # Independently determine the direction of sales
    difference = values[-1] - values[0]

    if difference > 0:
        expected_trend = "Increasing"

    elif difference < 0:
        expected_trend = "Decreasing"

    else:
        expected_trend = "Stable"

    # Store the correct values calculated by Sentinel
    expected_metrics = {
        "total_records": len(values),
        "total_revenue": round_metric(expected_total),
        "average_sales": round_metric(expected_average),
        "highest_sales": round_metric(values[best_index]),
        "lowest_sales": round_metric(values[worst_index]),
        "best_day": best_index + 1,
        "worst_day": worst_index + 1,
        "growth_rate": expected_growth,
        "trend": expected_trend
    }

    # Store all detected errors instead of stopping
    # after discovering the first incorrect value
    errors = []

    # Compare each submitted metric with the expected value
    for metric, expected_value in expected_metrics.items():

        # Check whether the metric is present
        if metric not in submitted_metrics:

            errors.append({
                "metric": metric,
                "error": "Missing metric"
            })

            continue

        # Retrieve the value submitted by Nova
        actual_value = submitted_metrics[metric]

        # Reject incorrect values and inappropriate data types
        if (
            type(actual_value) is not type(expected_value)
            or actual_value != expected_value
        ):

            errors.append({
                "metric": metric,
                "expected": expected_value,
                "received": actual_value
            })

    # Check whether the report includes a readable summary
    if (
        not isinstance(report.get("summary"), str)
        or not report["summary"].strip()
    ):
        errors.append({
            "error": "Report summary is missing"
        })

    # Check whether a recommendation is included
    if (
        not isinstance(report.get("recommendation"), str)
        or not report["recommendation"].strip()
    ):
        errors.append({
            "error": "Recommendation is missing"
        })

    # Reject the report if any errors were found
    if errors:

        return {
            "verified": False,
            "status": "Rejected",
            "message": "Report verification failed",
            "errors": errors
        }

    # Approve the report if all metric checks pass
    return {
        "verified": True,
        "status": "Approved",
        "message": "All numerical metrics verified successfully",
        "metrics_checked": len(expected_metrics),
        "errors": []
    }