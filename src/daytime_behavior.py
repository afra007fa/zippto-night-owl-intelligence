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


def analyze_daytime_behavior(customers, orders, refunds):

    # Calculate customer-level day and night orders
    behavior = orders.groupby("customer_id").agg(
        total_orders=("order_id", "count"),

        daytime_orders=(
            "daypart",
            lambda x: (x == "Day").sum()
        ),

        nighttime_orders=(
            "daypart",
            lambda x: (x == "Night").sum()
        ),

        daytime_gmv=(
            "gmv",
            lambda x: x[
                orders.loc[x.index, "daypart"] == "Day"
            ].sum()
        ),

        nighttime_gmv=(
            "gmv",
            lambda x: x[
                orders.loc[x.index, "daypart"] == "Night"
            ].sum()
        ),

        daytime_delivery_fees=(
            "delivery_fee",
            lambda x: x[
                orders.loc[x.index, "daypart"] == "Day"
            ].sum()
        ),

        nighttime_delivery_fees=(
            "delivery_fee",
            lambda x: x[
                orders.loc[x.index, "daypart"] == "Night"
            ].sum()
        )
    ).reset_index()

    # Merge with complete customer list
    behavior = customers.merge(
        behavior,
        on="customer_id",
        how="left"
    )

    numeric_columns = [
        "total_orders",
        "daytime_orders",
        "nighttime_orders",
        "daytime_gmv",
        "nighttime_gmv",
        "daytime_delivery_fees",
        "nighttime_delivery_fees"
    ]

    behavior[numeric_columns] = (
        behavior[numeric_columns].fillna(0)
    )

    # Classify customers based on day/night behavior
    behavior["behavior_segment"] = np.select(
        [
            (
                behavior["daytime_orders"] > 0
            ) & (
                behavior["nighttime_orders"] > 0
            ),

            (
                behavior["daytime_orders"] > 0
            ) & (
                behavior["nighttime_orders"] == 0
            ),

            (
                behavior["daytime_orders"] == 0
            ) & (
                behavior["nighttime_orders"] > 0
            )
        ],
        [
            "Both Day and Night",
            "Day Only",
            "Night Only"
        ],
        default="No Purchase"
    )

    # Calculate refunds by original order daypart
    refunds_by_daypart = refunds.groupby(
        ["customer_id", "original_daypart"]
    )["gmv"].sum().unstack(fill_value=0)

    refunds_by_daypart = refunds_by_daypart.rename(
        columns={
            "Day": "daytime_refunds",
            "Night": "nighttime_refunds"
        }
    ).reset_index()

    behavior = behavior.merge(
        refunds_by_daypart,
        on="customer_id",
        how="left"
    )

    for column in [
        "daytime_refunds",
        "nighttime_refunds"
    ]:
        if column not in behavior.columns:
            behavior[column] = 0

        behavior[column] = behavior[column].fillna(0)

    # Net spending after discounts and refunds
    behavior["daytime_net_spend"] = (
        behavior["daytime_gmv"]
        - behavior["daytime_refunds"]
        + behavior["daytime_delivery_fees"]
    )

    behavior["nighttime_net_spend"] = (
        behavior["nighttime_gmv"]
        - behavior["nighttime_refunds"]
        + behavior["nighttime_delivery_fees"]
    )

    behavior["total_net_spend"] = (
        behavior["daytime_net_spend"]
        + behavior["nighttime_net_spend"]
    )

    # Daytime order share among customers who order at night
    behavior["daytime_order_share_pct"] = np.where(
        behavior["total_orders"] > 0,
        behavior["daytime_orders"]
        / behavior["total_orders"] * 100,
        0
    )

    return behavior


def create_segment_summary(behavior):

    summary = behavior.groupby(
        "behavior_segment"
    ).agg(
        customers=("customer_id", "count"),
        total_orders=("total_orders", "sum"),
        daytime_orders=("daytime_orders", "sum"),
        nighttime_orders=("nighttime_orders", "sum"),
        daytime_spend=("daytime_net_spend", "sum"),
        nighttime_spend=("nighttime_net_spend", "sum"),
        average_total_spend=("total_net_spend", "mean")
    ).reset_index()

    return summary


def main():

    print("Loading datasets...")

    customers, orders, refunds = load_data()

    print("Analyzing customer day/night behavior...")

    behavior = analyze_daytime_behavior(
        customers,
        orders,
        refunds
    )

    # Save customer behavior dataset
    behavior.to_csv(
        DATA_DIR / "customer_daytime_behavior.csv",
        index=False
    )

    # Generate segment summary
    summary = create_segment_summary(behavior)

    summary.to_csv(
        DATA_DIR / "daytime_behavior_summary.csv",
        index=False
    )

    # Analyze nighttime customers
    nighttime_customers = behavior[
        behavior["nighttime_orders"] > 0
    ]

    both_day_night = nighttime_customers[
        nighttime_customers["daytime_orders"] > 0
    ]

    night_only = nighttime_customers[
        nighttime_customers["daytime_orders"] == 0
    ]

    cross_shopping_rate = (
        len(both_day_night)
        / len(nighttime_customers) * 100
        if len(nighttime_customers) > 0
        else 0
    )

    daytime_spend_from_night_customers = (
        nighttime_customers["daytime_net_spend"].sum()
    )

    nighttime_spend_from_night_customers = (
        nighttime_customers["nighttime_net_spend"].sum()
    )

    summary_report = {
        "total_customers": int(
            behavior["customer_id"].nunique()
        ),

        "nighttime_customers": int(
            len(nighttime_customers)
        ),

        "night_only_customers": int(
            len(night_only)
        ),

        "day_and_night_customers": int(
            len(both_day_night)
        ),

        "cross_shopping_rate_pct": round(
            cross_shopping_rate, 2
        ),

        "daytime_spend_from_nighttime_customers": round(
            daytime_spend_from_night_customers, 2
        ),

        "nighttime_spend_from_nighttime_customers": round(
            nighttime_spend_from_night_customers, 2
        ),

        "daytime_orders_from_nighttime_customers": int(
            nighttime_customers["daytime_orders"].sum()
        ),

        "nighttime_orders_from_nighttime_customers": int(
            nighttime_customers["nighttime_orders"].sum()
        )
    }

    with open(
        REPORT_DIR / "daytime_behavior_summary.json",
        "w"
    ) as file:
        json.dump(summary_report, file, indent=4)

    print("\nCUSTOMER DAY/NIGHT BEHAVIOR")
    print("=" * 50)

    for key, value in summary_report.items():
        print(f"{key}: {value}")

    print("\nBEHAVIOR SEGMENT SUMMARY")
    print(summary.to_string(index=False))

    print("\nAnalysis completed successfully!")


if __name__ == "__main__":
    main()