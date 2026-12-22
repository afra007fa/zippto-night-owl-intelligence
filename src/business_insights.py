from pathlib import Path
import json

import numpy as np
import pandas as pd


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


def analyze_customer_opportunities(customers, orders, refunds):

    # Customer-level order behavior
    customer_orders = orders.groupby("customer_id").agg(
        total_orders=("order_id", "nunique"),
        daytime_orders=(
            "daypart",
            lambda x: (x == "Day").sum()
        ),
        nighttime_orders=(
            "daypart",
            lambda x: (x == "Night").sum()
        ),
        total_gmv=("gmv", "sum"),
        total_discount=("discount", "sum"),
        delivery_fees=("delivery_fee", "sum")
    ).reset_index()

    # Refunds attributed to the original order's daypart
    refund_summary = refunds.groupby("customer_id").agg(
        total_refunds=("gmv", "sum")
    ).reset_index()

    customer_data = customers.merge(
        customer_orders,
        on="customer_id",
        how="left"
    )

    customer_data = customer_data.merge(
        refund_summary,
        on="customer_id",
        how="left"
    )

    numeric_columns = [
        "total_orders",
        "daytime_orders",
        "nighttime_orders",
        "total_gmv",
        "total_discount",
        "delivery_fees",
        "total_refunds"
    ]

    customer_data[numeric_columns] = (
        customer_data[numeric_columns].fillna(0)
    )

    customer_data["net_spend"] = (
        customer_data["total_gmv"]
        - customer_data["total_discount"]
        + customer_data["total_refunds"]
        + customer_data["delivery_fees"]
    )

    customer_data["customer_behavior"] = np.select(
        [
            customer_data["total_orders"] == 0,
            (
                (customer_data["daytime_orders"] > 0)
                & (customer_data["nighttime_orders"] > 0)
            ),
            (
                (customer_data["daytime_orders"] > 0)
                & (customer_data["nighttime_orders"] == 0)
            ),
            (
                (customer_data["daytime_orders"] == 0)
                & (customer_data["nighttime_orders"] > 0)
            )
        ],
        [
            "No Purchase",
            "Day and Night",
            "Day Only",
            "Night Only"
        ],
        default="Unknown"
    )

    # Customer value segments among purchasing customers
    purchasers = customer_data[
        customer_data["total_orders"] > 0
    ]

    lower_threshold = purchasers["net_spend"].quantile(0.20)
    upper_threshold = purchasers["net_spend"].quantile(0.80)

    customer_data["value_segment"] = np.select(
        [
            customer_data["total_orders"] == 0,
            customer_data["net_spend"] <= lower_threshold,
            customer_data["net_spend"] <= upper_threshold,
            customer_data["net_spend"] > upper_threshold
        ],
        [
            "No Purchase",
            "Low Value",
            "Medium Value",
            "High Value"
        ],
        default="Unknown"
    )

    customer_data.to_csv(
        DATA_DIR / "business_customer_opportunities.csv",
        index=False
    )

    # Cross-shopping opportunity
    nighttime_customers = customer_data[
        customer_data["nighttime_orders"] > 0
    ]

    cross_shoppers = nighttime_customers[
        nighttime_customers["daytime_orders"] > 0
    ]

    cross_shopping_rate = (
        len(cross_shoppers) / len(nighttime_customers) * 100
        if len(nighttime_customers) else 0
    )

    # Day-only customers are potential nighttime customers
    day_only_customers = customer_data[
        customer_data["customer_behavior"] == "Day Only"
    ]

    # Customer segment summary
    segment_summary = customer_data.groupby(
        "value_segment"
    ).agg(
        customers=("customer_id", "count"),
        total_orders=("total_orders", "sum"),
        average_net_spend=("net_spend", "mean"),
        total_net_spend=("net_spend", "sum")
    ).reset_index()

    segment_summary.to_csv(
        DATA_DIR / "business_segment_opportunities.csv",
        index=False
    )

    # City opportunity summary
    city_summary = customer_data.groupby("city").agg(
        customers=("customer_id", "count"),
        nighttime_customers=(
            "nighttime_orders",
            lambda x: (x > 0).sum()
        ),
        day_only_customers=(
            "customer_behavior",
            lambda x: (x == "Day Only").sum()
        ),
        total_orders=("total_orders", "sum"),
        total_net_spend=("net_spend", "sum")
    ).reset_index()

    city_summary["nighttime_customer_share_pct"] = (
        city_summary["nighttime_customers"]
        / city_summary["customers"] * 100
    )

    city_summary.to_csv(
        DATA_DIR / "business_city_opportunities.csv",
        index=False
    )

    summary = {
        "total_customers": int(len(customer_data)),
        "purchasing_customers": int(
            (customer_data["total_orders"] > 0).sum()
        ),
        "nighttime_customers": int(
            len(nighttime_customers)
        ),
        "day_and_night_customers": int(
            len(cross_shoppers)
        ),
        "cross_shopping_rate_pct": round(
            cross_shopping_rate, 2
        ),
        "day_only_customers": int(
            len(day_only_customers)
        ),
        "potential_day_to_night_customers": int(
            len(day_only_customers)
        ),
        "high_value_customers": int(
            (customer_data["value_segment"] == "High Value").sum()
        ),
        "high_value_customer_spend": round(
            float(
                customer_data.loc[
                    customer_data["value_segment"] == "High Value",
                    "net_spend"
                ].sum()
            ),
            2
        )
    }

    return summary, segment_summary, city_summary


def analyze_free_delivery_experiment():

    file_path = DATA_DIR / "experiment_group_results.csv"

    if not file_path.exists():
        return {
            "available": False,
            "message": "Experiment results file not found."
        }

    experiment = pd.read_csv(file_path)

    control = experiment[
        experiment["experiment_group"] == "control"
    ].iloc[0]

    treatment = experiment[
        experiment["experiment_group"] == "free_delivery"
    ].iloc[0]

    order_lift = (
        (
            treatment["orders_per_assigned_user"]
            / control["orders_per_assigned_user"]
        ) - 1
    ) * 100

    contribution_lift = (
        (
            treatment["cm_per_assigned_user"]
            / control["cm_per_assigned_user"]
        ) - 1
    ) * 100

    return {
        "available": True,
        "control_orders_per_user": round(
            float(control["orders_per_assigned_user"]), 4
        ),
        "free_delivery_orders_per_user": round(
            float(treatment["orders_per_assigned_user"]), 4
        ),
        "orders_per_user_lift_pct": round(
            float(order_lift), 2
        ),
        "control_contribution_per_user": round(
            float(control["cm_per_assigned_user"]), 2
        ),
        "free_delivery_contribution_per_user": round(
            float(treatment["cm_per_assigned_user"]), 2
        ),
        "contribution_per_user_lift_pct": round(
            float(contribution_lift), 2
        )
    }


def main():

    print("Loading cleaned customer, order and refund data...")

    customers, orders, refunds = load_data()

    print("Analyzing customer opportunities...")

    (
        customer_summary,
        segment_summary,
        city_summary
    ) = analyze_customer_opportunities(
        customers,
        orders,
        refunds
    )

    print("Analyzing free-delivery experiment...")

    experiment_summary = analyze_free_delivery_experiment()

    # Business recommendations based on calculated findings
    recommendations = [
        {
            "area": "Nighttime customer retention",
            "finding": (
                "Existing nighttime customers provide an "
                "opportunity for repeat-purchase campaigns."
            ),
            "recommendation": (
                "Introduce targeted nighttime loyalty rewards "
                "and repeat-order incentives."
            )
        },
        {
            "area": "Day-to-night conversion",
            "finding": (
                f"{customer_summary['day_only_customers']} customers "
                "currently place daytime orders only."
            ),
            "recommendation": (
                "Test limited-time nighttime offers for selected "
                "daytime-only customer groups."
            )
        },
        {
            "area": "Customer value",
            "finding": (
                "High-value customers contribute an important "
                "share of customer spend."
            ),
            "recommendation": (
                "Prioritize retention, personalized offers and "
                "service quality for high-value customers."
            )
        },
        {
            "area": "Free delivery economics",
            "finding": (
                "The experiment increased order frequency but "
                "reduced contribution per assigned user."
            ),
            "recommendation": (
                "Avoid universal free delivery. Test targeted "
                "offers and minimum basket values."
            )
        },
        {
            "area": "City-level growth",
            "finding": (
                "Customer and nighttime demand differ across cities."
            ),
            "recommendation": (
                "Prioritize city-level campaigns and evaluate "
                "profitability before expanding nighttime operations."
            )
        }
    ]

    final_report = {
        "project": "Zippto Night Owl Intelligence",
        "analysis": "Business Insights and Customer Opportunity Analysis",
        "customer_opportunities": customer_summary,
        "free_delivery_experiment": experiment_summary,
        "recommendations": recommendations
    }

    with open(
        REPORT_DIR / "business_insights_summary.json",
        "w"
    ) as file:
        json.dump(final_report, file, indent=4)

    print("\nCUSTOMER OPPORTUNITY SUMMARY")
    print("=" * 50)

    for key, value in customer_summary.items():
        print(f"{key}: {value}")

    print("\nCUSTOMER VALUE SEGMENTS")
    print(segment_summary.to_string(index=False))

    print("\nCITY OPPORTUNITIES")
    print(city_summary.to_string(index=False))

    print("\nFREE DELIVERY EXPERIMENT")
    print(json.dumps(experiment_summary, indent=4))

    print("\nBUSINESS RECOMMENDATIONS")

    for index, item in enumerate(recommendations, start=1):
        print(f"\n{index}. {item['area']}")
        print(f"Finding: {item['finding']}")
        print(f"Recommendation: {item['recommendation']}")

    print("\nBusiness insights analysis completed!")


if __name__ == "__main__":
    main()