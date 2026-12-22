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

    refunds = pd.read_csv(
        DATA_DIR / "cleaned_refunds.csv"
    )

    return customers, orders, refunds


def build_customer_metrics(customers, orders, refunds):

    # Aggregate order information
    order_metrics = orders.groupby("customer_id").agg(
        total_orders=("order_id", "count"),
        total_gmv=("gmv", "sum"),
        total_discount=("discount", "sum"),
        total_delivery_fees=("delivery_fee", "sum"),
        daytime_orders=(
            "daypart",
            lambda x: (x == "Day").sum()
        ),
        nighttime_orders=(
            "daypart",
            lambda x: (x == "Night").sum()
        ),
        launch_orders=(
            "since_launch",
            lambda x: x.astype(bool).sum()
        )
    ).reset_index()

    # Aggregate refunds by customer
    refund_metrics = refunds.groupby("customer_id").agg(
        total_refunds=("gmv", "sum")
    ).reset_index()

    # Combine all customers, including customers with no orders
    result = customers.merge(
        order_metrics,
        on="customer_id",
        how="left"
    )

    result = result.merge(
        refund_metrics,
        on="customer_id",
        how="left"
    )

    # Replace missing purchase values with zero
    numeric_columns = [
        "total_orders",
        "total_gmv",
        "total_discount",
        "total_delivery_fees",
        "daytime_orders",
        "nighttime_orders",
        "launch_orders",
        "total_refunds"
    ]

    result[numeric_columns] = (
        result[numeric_columns].fillna(0)
    )

    # Customer spending after discounts and refunds
    result["net_merchandise_value"] = (
        result["total_gmv"]
        - result["total_discount"]
        + result["total_refunds"]
    )

    result["net_customer_spend"] = (
        result["net_merchandise_value"]
        + result["total_delivery_fees"]
    )

    # Average order value
    result["average_order_value"] = np.where(
        result["total_orders"] > 0,
        result["net_customer_spend"]
        / result["total_orders"],
        0
    )

    # Nighttime order share
    result["night_order_share"] = np.where(
        result["total_orders"] > 0,
        result["nighttime_orders"]
        / result["total_orders"] * 100,
        0
    )

    # Purchase frequency
    result["purchase_frequency"] = np.select(
        [
            result["total_orders"] == 0,
            result["total_orders"] == 1,
            result["total_orders"].between(2, 5),
            result["total_orders"] > 5
        ],
        [
            "No Purchase",
            "One-Time",
            "Occasional",
            "Frequent"
        ],
        default="Unknown"
    )

    # Customer value segments based on spending
    purchasers = result[
        result["total_orders"] > 0
    ]

    result["customer_segment"] = "No Purchase"

    if len(purchasers) > 0:

        low_threshold = purchasers[
            "net_customer_spend"
        ].quantile(0.20)

        high_threshold = purchasers[
            "net_customer_spend"
        ].quantile(0.80)

        result.loc[
            (result["total_orders"] > 0)
            & (
                result["net_customer_spend"]
                <= low_threshold
            ),
            "customer_segment"
        ] = "Low Value"

        result.loc[
            (result["total_orders"] > 0)
            & (
                result["net_customer_spend"]
                > low_threshold
            )
            & (
                result["net_customer_spend"]
                <= high_threshold
            ),
            "customer_segment"
        ] = "Medium Value"

        result.loc[
            (result["total_orders"] > 0)
            & (
                result["net_customer_spend"]
                > high_threshold
            ),
            "customer_segment"
        ] = "High Value"

    return result


def main():

    print("Loading customer, order and refund data...")

    customers, orders, refunds = load_data()

    print("Building customer-level metrics...")

    customer_metrics = build_customer_metrics(
        customers,
        orders,
        refunds
    )

    # Save customer-level dataset
    output_path = (
        DATA_DIR / "customer_level_metrics.csv"
    )

    customer_metrics.to_csv(
        output_path,
        index=False
    )

    # Segment summary
    segment_summary = customer_metrics.groupby(
        "customer_segment"
    ).agg(
        customers=("customer_id", "count"),
        orders=("total_orders", "sum"),
        average_spend=("net_customer_spend", "mean"),
        total_spend=("net_customer_spend", "sum")
    ).reset_index()

    segment_summary.to_csv(
        DATA_DIR / "customer_segment_summary.csv",
        index=False
    )

    # City summary
    city_summary = customer_metrics.groupby(
        "city"
    ).agg(
        customers=("customer_id", "count"),
        purchasing_customers=(
            "total_orders",
            lambda x: (x > 0).sum()
        ),
        total_orders=("total_orders", "sum"),
        total_spend=("net_customer_spend", "sum"),
        average_spend=("net_customer_spend", "mean")
    ).reset_index()

    city_summary.to_csv(
        DATA_DIR / "customer_city_summary.csv",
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
        "non_purchasing_customers": int(
            (customer_metrics["total_orders"] == 0).sum()
        ),
        "total_orders": int(
            customer_metrics["total_orders"].sum()
        ),
        "total_night_orders": int(
            customer_metrics["nighttime_orders"].sum()
        ),
        "total_day_orders": int(
            customer_metrics["daytime_orders"].sum()
        ),
        "total_net_customer_spend": round(
            customer_metrics["net_customer_spend"].sum(),
            2
        )
    }

    with open(
        REPORT_DIR / "customer_intelligence_summary.json",
        "w"
    ) as file:
        json.dump(summary, file, indent=4)

    print("\nCUSTOMER INTELLIGENCE SUMMARY")
    print("=" * 45)

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\nCUSTOMER SEGMENTS")
    print(segment_summary.to_string(index=False))

    print("\nCITY SUMMARY")
    print(city_summary.to_string(index=False))

    print("\nCustomer intelligence analysis completed!")


if __name__ == "__main__":
    main()