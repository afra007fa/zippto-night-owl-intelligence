from pathlib import Path
import json

import pandas as pd
import numpy as np


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)


def load_data():
    customers = pd.read_csv(
        DATA_DIR / "cleaned_customers.csv"
    )

    orders = pd.read_csv(
        DATA_DIR / "cleaned_delivered_orders.csv"
    )

    return customers, orders


def analyze_repeat_purchases(customers, orders):

    # Overall customer purchase frequency
    frequency = orders.groupby("customer_id").agg(
        total_orders=("order_id", "count"),
        first_order=("order_date_ist", "min"),
        last_order=("order_date_ist", "max"),
        nighttime_orders=(
            "daypart",
            lambda x: (x == "Night").sum()
        ),
        daytime_orders=(
            "daypart",
            lambda x: (x == "Day").sum()
        )
    ).reset_index()

    result = customers.merge(
        frequency,
        on="customer_id",
        how="left"
    )

    result["total_orders"] = (
        result["total_orders"].fillna(0)
    )

    result["nighttime_orders"] = (
        result["nighttime_orders"].fillna(0)
    )

    result["daytime_orders"] = (
        result["daytime_orders"].fillna(0)
    )

    result["customer_type"] = np.select(
        [
            result["total_orders"] == 0,
            result["total_orders"] == 1,
            result["total_orders"] > 1
        ],
        [
            "No Purchase",
            "One-Time Customer",
            "Repeat Customer"
        ],
        default="Unknown"
    )

    # Repeat purchase rate
    purchasing = result[
        result["total_orders"] > 0
    ]

    repeat_customers = purchasing[
        purchasing["total_orders"] > 1
    ]

    repeat_rate = (
        len(repeat_customers) / len(purchasing) * 100
        if len(purchasing) else 0
    )

    # Nighttime customer repeat rate
    nighttime_customers = result[
        result["nighttime_orders"] > 0
    ]

    nighttime_repeat = nighttime_customers[
        nighttime_customers["nighttime_orders"] > 1
    ]

    nighttime_repeat_rate = (
        len(nighttime_repeat)
        / len(nighttime_customers) * 100
        if len(nighttime_customers) else 0
    )

    # Daytime customer repeat rate
    daytime_customers = result[
        result["daytime_orders"] > 0
    ]

    daytime_repeat = daytime_customers[
        daytime_customers["daytime_orders"] > 1
    ]

    daytime_repeat_rate = (
        len(daytime_repeat)
        / len(daytime_customers) * 100
        if len(daytime_customers) else 0
    )

    return (
        result,
        repeat_rate,
        nighttime_repeat_rate,
        daytime_repeat_rate
    )


def calculate_monthly_retention(orders):

    orders = orders.copy()

    orders["order_date_ist"] = pd.to_datetime(
        orders["order_date_ist"]
    )

    orders["order_month"] = (
        orders["order_date_ist"]
        .dt.to_period("M")
    )

    # First purchase month for each customer
    first_purchase = (
        orders.groupby("customer_id")["order_month"]
        .min()
        .rename("cohort_month")
    )

    orders = orders.join(
        first_purchase,
        on="customer_id"
    )

    # Calculate month difference
    orders["cohort_age"] = (
        (orders["order_month"].dt.year
         - orders["cohort_month"].dt.year) * 12
        +
        (orders["order_month"].dt.month
         - orders["cohort_month"].dt.month)
    )

    cohort_data = orders.groupby(
        ["cohort_month", "cohort_age"]
    )["customer_id"].nunique().reset_index()

    cohort_data.rename(
        columns={"customer_id": "active_customers"},
        inplace=True
    )

    cohort_sizes = (
        cohort_data[
            cohort_data["cohort_age"] == 0
        ][["cohort_month", "active_customers"]]
        .rename(
            columns={
                "active_customers": "cohort_size"
            }
        )
    )

    cohort_data = cohort_data.merge(
        cohort_sizes,
        on="cohort_month"
    )

    cohort_data["retention_pct"] = (
        cohort_data["active_customers"]
        / cohort_data["cohort_size"] * 100
    )

    cohort_data["cohort_month"] = (
        cohort_data["cohort_month"].astype(str)
    )

    return cohort_data


def main():

    print("Loading customer and order data...")

    customers, orders = load_data()

    print("Calculating repeat-purchase metrics...")

    (
        customer_metrics,
        repeat_rate,
        nighttime_repeat_rate,
        daytime_repeat_rate
    ) = analyze_repeat_purchases(
        customers,
        orders
    )

    # Save customer-level results
    customer_metrics.to_csv(
        DATA_DIR / "customer_retention_metrics.csv",
        index=False
    )

    # Customer type summary
    customer_summary = customer_metrics.groupby(
        "customer_type"
    ).agg(
        customers=("customer_id", "count"),
        total_orders=("total_orders", "sum"),
        average_orders=("total_orders", "mean")
    ).reset_index()

    customer_summary.to_csv(
        DATA_DIR / "customer_repeat_summary.csv",
        index=False
    )

    print("Calculating monthly retention...")

    monthly_retention = calculate_monthly_retention(
        orders
    )

    monthly_retention.to_csv(
        DATA_DIR / "monthly_customer_retention.csv",
        index=False
    )

    # City-level repeat purchase
    city_summary = customer_metrics.groupby(
        "city"
    ).agg(
        customers=("customer_id", "count"),
        repeat_customers=(
            "customer_type",
            lambda x: (x == "Repeat Customer").sum()
        ),
        total_orders=("total_orders", "sum")
    ).reset_index()

    city_summary["repeat_rate_pct"] = (
        city_summary["repeat_customers"]
        / city_summary["customers"] * 100
    )

    city_summary.to_csv(
        DATA_DIR / "city_repeat_purchase_summary.csv",
        index=False
    )

    # Overall summary
    summary = {
        "total_customers": int(
            customer_metrics["customer_id"].nunique()
        ),

        "purchasing_customers": int(
            (customer_metrics["total_orders"] > 0).sum()
        ),

        "repeat_customers": int(
            (customer_metrics["total_orders"] > 1).sum()
        ),

        "one_time_customers": int(
            (customer_metrics["total_orders"] == 1).sum()
        ),

        "overall_repeat_rate_pct": round(
            repeat_rate, 2
        ),

        "nighttime_customers": int(
            (customer_metrics["nighttime_orders"] > 0).sum()
        ),

        "nighttime_repeat_rate_pct": round(
            nighttime_repeat_rate, 2
        ),

        "daytime_repeat_rate_pct": round(
            daytime_repeat_rate, 2
        )
    }

    with open(
        REPORT_DIR / "customer_retention_summary.json",
        "w"
    ) as file:
        json.dump(summary, file, indent=4)

    print("\nCUSTOMER RETENTION SUMMARY")
    print("=" * 45)

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\nCUSTOMER TYPE SUMMARY")
    print(customer_summary.to_string(index=False))

    print("\nCITY REPEAT-PURCHASE SUMMARY")
    print(city_summary.to_string(index=False))

    print("\nMONTHLY RETENTION")
    print(monthly_retention.to_string(index=False))

    print("\nCustomer retention analysis completed!")


if __name__ == "__main__":
    main()