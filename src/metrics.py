import json
from pathlib import Path

import pandas as pd


# ============================================================
# PROJECT PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
RAW_DIR = BASE_DIR / "data" / "raw"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# LOAD DATA
# ============================================================

def load_data():

    orders = pd.read_csv(
        PROCESSED_DIR / "cleaned_delivered_orders.csv",
        parse_dates=["created_at_ist"]
    )

    refunds = pd.read_csv(
        PROCESSED_DIR / "cleaned_refunds.csv",
        parse_dates=["created_at_ist"]
    )

    stores = pd.read_csv(
        PROCESSED_DIR / "cleaned_stores.csv"
    )

    riders = pd.read_csv(
        PROCESSED_DIR / "cleaned_riders.csv"
    )

    with open(RAW_DIR / "cost_sheet.json", "r") as file:
        cost_sheet = json.load(file)

    rider_costs = pd.read_csv(
        RAW_DIR / "cost_rider_by_hour.csv"
    )

    return orders, refunds, stores, riders, cost_sheet, rider_costs


# ============================================================
# FINANCIAL CONFIGURATION
# ============================================================

def calculate_financial_metrics(
    orders,
    refunds,
    stores,
    cost_sheet,
    rider_costs
):

    gross_margin = cost_sheet["gross_margin_on_goods"]
    packaging_cost = cost_sheet["packaging_cost_per_order"]
    night_store_cost = cost_sheet[
        "night_store_cost_per_store_per_night_inr"
    ]

    # --------------------------------------------------------
    # Filter post-launch orders
    # --------------------------------------------------------

    launch_orders = orders.loc[
        orders["since_launch"].astype(str).str.lower().isin(
            ["true", "1"]
        )
    ].copy()

    launch_refunds = refunds.loc[
        refunds["since_launch"].astype(str).str.lower().isin(
            ["true", "1"]
        )
    ].copy()

    # --------------------------------------------------------
    # Add rider cost by order hour
    # --------------------------------------------------------

    rider_costs = rider_costs.rename(
        columns={
            "hour": "order_hour_ist",
            "rider_cost_per_order_inr": "rider_cost"
        }
    )

    if "rider_cost" not in rider_costs.columns:
        cost_column = [
            col for col in rider_costs.columns
            if col != "order_hour_ist"
        ][0]

        rider_costs = rider_costs.rename(
            columns={cost_column: "rider_cost"}
        )

    launch_orders = launch_orders.merge(
        rider_costs[["order_hour_ist", "rider_cost"]],
        on="order_hour_ist",
        how="left",
        validate="many_to_one"
    )

    if launch_orders["rider_cost"].isna().any():
        raise ValueError("Missing rider costs for some order hours.")

    # --------------------------------------------------------
    # Calculate order-level net revenue and variable costs
    # --------------------------------------------------------

    launch_orders["net_revenue"] = (
        gross_margin
        * (launch_orders["gmv"] - launch_orders["discount"])
        + launch_orders["delivery_fee"]
    )

    launch_orders["packaging_cost"] = packaging_cost

    launch_orders["variable_cost"] = (
        launch_orders["rider_cost"]
        + launch_orders["packaging_cost"]
    )

    launch_orders["contribution_before_store_cost"] = (
        launch_orders["net_revenue"]
        - launch_orders["variable_cost"]
    )

    # --------------------------------------------------------
    # Calculate gross GMV and refund GMV by original city,
    # daypart and hour
    # --------------------------------------------------------

    launch_orders["refund_gmv"] = 0.0

    refund_summary = (
        launch_refunds.groupby(
            ["original_order_id"],
            as_index=False
        )
        .agg(refund_gmv=("gmv", "sum"))
    )

    launch_orders = launch_orders.merge(
        refund_summary,
        left_on="order_id",
        right_on="original_order_id",
        how="left",
        validate="one_to_one"
    )

    launch_orders["refund_gmv"] = (
        launch_orders["refund_gmv_y"].fillna(0)
        if "refund_gmv_y" in launch_orders.columns
        else launch_orders["refund_gmv"]
    )

    # --------------------------------------------------------
    # Store-night fixed costs
    # Include every night-enabled store, even with zero orders.
    # --------------------------------------------------------

    night_stores = stores.loc[
        stores["night_enabled"].astype(str).str.lower().isin(
            ["true", "1", "yes"]
        )
    ].copy()

    night_orders = launch_orders.loc[
        launch_orders["daypart"].eq("Night")
    ].copy()

    launch_dates = sorted(
        pd.to_datetime(
            launch_orders.loc[
                launch_orders["since_launch"].astype(str).str.lower().isin(
                    ["true", "1"]
                ),
                "order_date_ist"
            ]
        ).dt.date.unique()
    )

    # Use the full launch-to-analysis-end calendar,
    # not only dates with orders.
    first_launch_date = pd.Timestamp("2026-09-28").date()

    last_analysis_date = pd.to_datetime(
        launch_orders["order_date_ist"]
    ).dt.date.max()

    all_launch_dates = pd.date_range(
        start=first_launch_date,
        end=last_analysis_date,
        freq="D"
    ).date

    store_nights = pd.MultiIndex.from_product(
        [
            night_stores["store_id"].unique(),
            all_launch_dates
        ],
        names=["store_id", "order_date_ist"]
    ).to_frame(index=False)

    store_nights["store_night_cost"] = night_store_cost

    # Allocate fixed cost to each store-night's orders.
    night_order_counts = (
        night_orders.groupby(
            ["store_id", "order_date_ist"],
            as_index=False
        )
        .size()
        .rename(columns={"size": "night_order_count"})
    )

    store_nights = store_nights.merge(
        night_order_counts,
        on=["store_id", "order_date_ist"],
        how="left"
    )

    store_nights["night_order_count"] = (
        store_nights["night_order_count"].fillna(0)
    )

    store_nights["allocated_store_cost_per_order"] = (
        store_nights["store_night_cost"]
        / store_nights["night_order_count"].replace(0, pd.NA)
    )

    night_orders = night_orders.merge(
        store_nights[
            [
                "store_id",
                "order_date_ist",
                "allocated_store_cost_per_order"
            ]
        ],
        on=["store_id", "order_date_ist"],
        how="left",
        validate="many_to_one"
    )

    night_orders["allocated_store_cost_per_order"] = (
        night_orders["allocated_store_cost_per_order"].fillna(0)
    )

    # --------------------------------------------------------
    # Build contribution margin table
    # --------------------------------------------------------

    launch_orders["allocated_store_cost_per_order"] = 0.0

    launch_orders = launch_orders.merge(
        night_orders[
            [
                "order_id",
                "allocated_store_cost_per_order"
            ]
        ],
        on="order_id",
        how="left",
        suffixes=("", "_night")
    )

    launch_orders["allocated_store_cost_per_order"] = (
        launch_orders["allocated_store_cost_per_order_night"].fillna(0)
        if "allocated_store_cost_per_order_night" in launch_orders.columns
        else launch_orders["allocated_store_cost_per_order"].fillna(0)
    )

    # Refunds reduce net revenue.
    launch_orders["refund_revenue_impact"] = (
        launch_orders["refund_gmv"] * gross_margin
    )

    launch_orders["contribution_margin"] = (
        launch_orders["contribution_before_store_cost"]
        - launch_orders["allocated_store_cost_per_order"]
        + launch_orders["refund_revenue_impact"]
    )

    # --------------------------------------------------------
    # Summarize by daypart
    # --------------------------------------------------------

    daypart_summary = (
        launch_orders.groupby("daypart")
        .agg(
            orders=("order_id", "nunique"),
            gross_gmv=("gmv", "sum"),
            discounts=("discount", "sum"),
            delivery_fees=("delivery_fee", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            allocated_store_cost=(
                "allocated_store_cost_per_order",
                "sum"
            ),
            refund_gmv=("refund_gmv", "sum"),
            contribution_margin=("contribution_margin", "sum"),
        )
        .reset_index()
    )

    daypart_summary["aov"] = (
        daypart_summary["gross_gmv"]
        / daypart_summary["orders"]
    )

    daypart_summary["net_gmv"] = (
        daypart_summary["gross_gmv"]
        + daypart_summary["refund_gmv"]
    )

    daypart_summary["contribution_margin_per_order"] = (
        daypart_summary["contribution_margin"]
        / daypart_summary["orders"]
    )

    daypart_summary["contribution_margin_pct"] = (
        daypart_summary["contribution_margin"]
        / daypart_summary["net_revenue"]
        * 100
    )

    daypart_summary.to_csv(
        PROCESSED_DIR / "contribution_margin_by_daypart.csv",
        index=False
    )

    # --------------------------------------------------------
    # Contribution margin by city and hour
    # --------------------------------------------------------

    city_hour_summary = (
        launch_orders.groupby(
            ["city", "daypart", "order_hour_ist"]
        )
        .agg(
            orders=("order_id", "nunique"),
            gross_gmv=("gmv", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            store_cost=(
                "allocated_store_cost_per_order",
                "sum"
            ),
            refunds=("refund_gmv", "sum"),
            contribution_margin=("contribution_margin", "sum"),
        )
        .reset_index()
    )

    city_hour_summary["contribution_margin_per_order"] = (
        city_hour_summary["contribution_margin"]
        / city_hour_summary["orders"]
    )

    city_hour_summary.to_csv(
        PROCESSED_DIR / "contribution_margin_by_city_hour.csv",
        index=False
    )

    # --------------------------------------------------------
    # Store-night cost audit
    # --------------------------------------------------------

    store_nights.to_csv(
        PROCESSED_DIR / "store_night_cost_audit.csv",
        index=False
    )

    return (
        launch_orders,
        daypart_summary,
        city_hour_summary,
        store_nights
    )


# ============================================================
# BUSINESS METRICS
# ============================================================

def calculate_business_metrics(
    orders,
    refunds,
    launch_orders
):

    # Filter since-launch data
    launch_orders = launch_orders.copy()

    # Q1: Total delivered orders after cleaning
    q1_total_delivered = len(orders)

    # Q2: Net GMV by city since launch
    city_gmv = (
        launch_orders.groupby("city")
        .agg(
            gross_gmv=("gmv", "sum"),
            orders=("order_id", "nunique")
        )
        .reset_index()
    )

    city_refunds = (
        refunds.loc[
            refunds["since_launch"].astype(str).str.lower().isin(
                ["true", "1"]
            )
        ]
        .groupby("city")["gmv"]
        .sum()
        .reset_index(name="refund_gmv")
    )

    city_gmv = city_gmv.merge(
        city_refunds,
        on="city",
        how="left"
    )

    city_gmv["refund_gmv"] = city_gmv["refund_gmv"].fillna(0)

    city_gmv["net_gmv"] = (
        city_gmv["gross_gmv"] + city_gmv["refund_gmv"]
    )

    city_gmv = city_gmv.sort_values(
        "net_gmv",
        ascending=False
    )

    city_gmv.to_csv(
        PROCESSED_DIR / "net_gmv_by_city.csv",
        index=False
    )

    # Q3: Night order share
    night_order_share = (
        launch_orders["daypart"].eq("Night").mean() * 100
    )

    # Q4: Night/day AOV
    aov = (
        launch_orders.groupby("daypart")
        .agg(
            orders=("order_id", "nunique"),
            gross_gmv=("gmv", "sum")
        )
        .reset_index()
    )

    aov["aov"] = aov["gross_gmv"] / aov["orders"]

    aov.to_csv(
        PROCESSED_DIR / "aov_by_daypart.csv",
        index=False
    )

    # Q5: On-time delivery percentage
    launch_orders["on_time"] = (
        launch_orders["delivered_minutes"]
        <= launch_orders["promised_minutes"]
    )

    on_time = (
        launch_orders.groupby("daypart")["on_time"]
        .mean()
        .mul(100)
        .reset_index(name="on_time_percentage")
    )

    on_time.to_csv(
        PROCESSED_DIR / "on_time_by_daypart.csv",
        index=False
    )

    # Q7: City with most negative CM per night order
    night_city = (
        launch_orders.loc[
            launch_orders["daypart"].eq("Night")
        ]
        .groupby("city")
        .agg(
            orders=("order_id", "nunique"),
            contribution_margin=("contribution_margin", "sum")
        )
        .reset_index()
    )

    night_city["cm_per_night_order"] = (
        night_city["contribution_margin"] / night_city["orders"]
    )

    night_city = night_city.sort_values(
        "cm_per_night_order"
    )

    night_city.to_csv(
        PROCESSED_DIR / "night_cm_by_city.csv",
        index=False
    )

    # Q8: Night repeat rate
    night_customers = (
        launch_orders.loc[
            launch_orders["daypart"].eq("Night")
        ]
        .groupby("customer_id")["order_id"]
        .nunique()
    )

    night_repeat_rate = (
        night_customers.ge(2).mean() * 100
        if len(night_customers) > 0
        else 0
    )

    # Q9: Refund rate by daypart
    launch_refunds = refunds.loc[
        refunds["since_launch"].astype(str).str.lower().isin(
            ["true", "1"]
        )
    ].copy()

    gross_gmv_by_daypart = (
        launch_orders.groupby("daypart")["gmv"]
        .sum()
    )

    refund_gmv_by_daypart = (
        launch_refunds.groupby("daypart")["gmv"]
        .sum()
    )

    refund_rate = []

    for daypart in ["Night", "Day"]:

        gross = gross_gmv_by_daypart.get(daypart, 0)

        refunded = abs(
            refund_gmv_by_daypart.get(daypart, 0)
        )

        refund_rate.append({
            "daypart": daypart,
            "gross_gmv": gross,
            "refunded_gmv": refunded,
            "refund_rate_pct": (
                refunded / gross * 100 if gross else 0
            )
        })

    refund_rate = pd.DataFrame(refund_rate)

    refund_rate.to_csv(
        PROCESSED_DIR / "refund_rate_by_daypart.csv",
        index=False
    )

    # Q10 and Q11: Data quality values
    with open(
        PROCESSED_DIR / "data_quality_report.json",
        "r",
        encoding="utf-8"
    ) as file:
        quality = json.load(file)

    # Summary of business answers
    answers = {
        "Q1_total_delivered_orders": int(q1_total_delivered),
        "Q3_night_order_share_pct": round(night_order_share, 2),
        "Q8_night_repeat_rate_pct": round(night_repeat_rate, 2),
        "Q10_duplicate_rows_removed": quality["duplicate_rows_removed"],
        "Q11_utc_timestamp_rows": quality["utc_stamped_raw_rows"],
    }

    with open(
        REPORT_DIR / "business_metrics_summary.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(answers, file, indent=4)

    print("\nBUSINESS METRICS SUMMARY")
    print("-" * 50)

    for key, value in answers.items():
        print(f"{key}: {value}")

    print("\nNET GMV BY CITY")
    print(city_gmv.to_string(index=False))

    print("\nAOV BY DAYPART")
    print(aov.to_string(index=False))

    print("\nON-TIME DELIVERY BY DAYPART")
    print(on_time.to_string(index=False))

    print("\nREFUND RATE BY DAYPART")
    print(refund_rate.to_string(index=False))

    print("\nNIGHT CONTRIBUTION MARGIN BY CITY")
    print(night_city.to_string(index=False))


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 60)
    print("ZIPPTO NIGHT OWL - BUSINESS METRICS")
    print("=" * 60)

    (
        orders,
        refunds,
        stores,
        riders,
        cost_sheet,
        rider_costs
    ) = load_data()

    (
        launch_orders,
        daypart_summary,
        city_hour_summary,
        store_nights
    ) = calculate_financial_metrics(
        orders,
        refunds,
        stores,
        cost_sheet,
        rider_costs
    )

    calculate_business_metrics(
        orders,
        refunds,
        launch_orders
    )

    print("\nCONTRIBUTION MARGIN BY DAYPART")
    print(daypart_summary.to_string(index=False))

    print("\nCONTRIBUTION MARGIN BY CITY AND HOUR")
    print(city_hour_summary.to_string(index=False))

    print("\nSTORE-NIGHT AUDIT")
    print(f"Total store-nights: {len(store_nights):,}")
    print(
        "Total fixed store cost: ₹"
        f"{store_nights['store_night_cost'].sum():,.2f}"
    )

    print("\nBusiness metrics calculation completed!")


if __name__ == "__main__":
    main()