from pathlib import Path
import json
import pandas as pd
import numpy as np

# ==========================================================
# 1. CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

LAUNCH_DATE = pd.Timestamp("2026-09-28").date()
ANALYSIS_END_DATE = pd.Timestamp("2026-11-22").date()

# ==========================================================
# 2. LOAD DATA
# ==========================================================

orders = pd.read_csv(
    PROCESSED_DIR / "cleaned_delivered_orders.csv"
)

refunds = pd.read_csv(
    PROCESSED_DIR / "cleaned_refunds.csv"
)

stores = pd.read_csv(
    PROCESSED_DIR / "cleaned_stores.csv"
)

rider_costs = pd.read_csv(
    RAW_DIR / "cost_rider_by_hour.csv"
)

with open(RAW_DIR / "cost_sheet.json", "r") as f:
    cost_sheet = json.load(f)

with open(
    PROCESSED_DIR / "data_quality_report.json", "r"
) as f:
    quality = json.load(f)

GROSS_MARGIN = float(cost_sheet["gross_margin_on_goods"])
PACKAGING_COST = float(cost_sheet["packaging_cost_per_order"])
STORE_NIGHT_COST = float(
    cost_sheet["night_store_cost_per_store_per_night_inr"]
)

# ==========================================================
# 3. DATA PREPARATION
# ==========================================================

for df in [orders, refunds]:

    df["order_date_ist"] = pd.to_datetime(
        df["order_date_ist"]
    ).dt.date

    df["order_hour_ist"] = pd.to_numeric(
        df["order_hour_ist"]
    ).astype(int)

    for col in ["gmv", "discount", "delivery_fee"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

# Parse the original order date separately for refund attribution.
refunds["original_order_date_ist"] = pd.to_datetime(
    refunds["original_order_date_ist"],
    errors="coerce"
).dt.date

orders["daypart"] = np.where(
    orders["order_hour_ist"].between(0, 3),
    "Night",
    "Day"
)

launch_orders = orders[
    (orders["order_date_ist"] >= LAUNCH_DATE)
    & (orders["order_date_ist"] <= ANALYSIS_END_DATE)
].copy()

launch_refunds = refunds[
    (refunds["original_order_date_ist"] >= LAUNCH_DATE)
    & (refunds["original_order_date_ist"] <= ANALYSIS_END_DATE)
].copy()

# ==========================================================
# 4. RIDER COST
# ==========================================================

hour_column = next(
    col for col in rider_costs.columns
    if "hour" in col.lower()
)

cost_column = next(
    col for col in rider_costs.columns
    if "cost" in col.lower()
)

rider_costs[hour_column] = pd.to_numeric(
    rider_costs[hour_column]
)

rider_costs[cost_column] = pd.to_numeric(
    rider_costs[cost_column]
)

rider_cost_map = dict(
    zip(
        rider_costs[hour_column],
        rider_costs[cost_column]
    )
)

launch_orders["rider_cost"] = (
    launch_orders["order_hour_ist"].map(rider_cost_map)
)

if launch_orders["rider_cost"].isna().any():
    raise ValueError("Rider cost missing for some orders.")

# ==========================================================
# 5. REFUND ATTRIBUTION
# ==========================================================

refund_summary = (
    launch_refunds.groupby("original_order_id")["gmv"]
    .sum()
)

launch_orders["refund_gmv"] = (
    launch_orders["order_id"]
    .map(refund_summary)
    .fillna(0)
)

# ==========================================================
# 6. REVENUE AND VARIABLE CONTRIBUTION
# ==========================================================

launch_orders["gross_revenue"] = (
    (launch_orders["gmv"] - launch_orders["discount"])
    * GROSS_MARGIN
    + launch_orders["delivery_fee"]
)

launch_orders["refund_impact"] = (
    launch_orders["refund_gmv"] * GROSS_MARGIN
)

launch_orders["variable_cost"] = (
    launch_orders["rider_cost"] + PACKAGING_COST
)

launch_orders["contribution_before_store_cost"] = (
    launch_orders["gross_revenue"]
    + launch_orders["refund_impact"]
    - launch_orders["variable_cost"]
)

# ==========================================================
# 7. STORE-NIGHT COST AUDIT
# ==========================================================

stores["night_enabled"] = (
    stores["night_enabled"]
    .astype(str)
    .str.strip()
    .str.lower()
    .isin(["true", "1", "yes"])
)

night_stores = stores[
    stores["night_enabled"]
][["store_id", "city"]].drop_duplicates()

dates = pd.date_range(
    LAUNCH_DATE,
    ANALYSIS_END_DATE,
    freq="D"
).date

store_nights = pd.MultiIndex.from_product(
    [
        night_stores["store_id"],
        dates
    ],
    names=["store_id", "order_date_ist"]
).to_frame(index=False)

store_nights = store_nights.merge(
    night_stores,
    on="store_id",
    how="left"
)

night_orders = launch_orders[
    launch_orders["daypart"] == "Night"
].copy()

night_counts = (
    night_orders.groupby(
        ["store_id", "order_date_ist"]
    )
    .size()
    .reset_index(name="night_order_count")
)

store_nights = store_nights.merge(
    night_counts,
    on=["store_id", "order_date_ist"],
    how="left"
)

store_nights["night_order_count"] = (
    store_nights["night_order_count"]
    .fillna(0)
    .astype(int)
)

store_nights["fixed_store_cost"] = STORE_NIGHT_COST

store_nights["allocated_cost_per_order"] = np.where(
    store_nights["night_order_count"] > 0,
    STORE_NIGHT_COST / store_nights["night_order_count"],
    0
)

store_nights["unallocated_zero_order_cost"] = np.where(
    store_nights["night_order_count"] == 0,
    STORE_NIGHT_COST,
    0
)

total_store_cost = store_nights["fixed_store_cost"].sum()

# Validation
assert len(night_stores) == 16, (
    f"Expected 16 night stores, found {len(night_stores)}"
)

assert len(dates) == 56, (
    f"Expected 56 nights, found {len(dates)}"
)

assert len(store_nights) == 896, (
    f"Expected 896 store-nights, found {len(store_nights)}"
)

assert total_store_cost == 2060800, (
    f"Expected ₹2,060,800, found ₹{total_store_cost}"
)

# ==========================================================
# 8. ALLOCATE STORE COST TO NIGHT ORDERS
# ==========================================================

night_orders = night_orders.merge(
    store_nights[
        [
            "store_id",
            "order_date_ist",
            "allocated_cost_per_order"
        ]
    ],
    on=["store_id", "order_date_ist"],
    how="left"
)

if night_orders["allocated_cost_per_order"].isna().any():
    raise ValueError(
        "Some night orders could not be matched to store-night costs."
    )

allocation_map = night_orders.set_index(
    "order_id"
)["allocated_cost_per_order"]

launch_orders["allocated_store_cost"] = (
    launch_orders["order_id"]
    .map(allocation_map)
    .fillna(0)
)

# ==========================================================
# 9. Q1: TOTAL DELIVERED ORDERS
# ==========================================================

q1 = len(orders)

# ==========================================================
# 10. Q2: NET GMV BY CITY
# ==========================================================

city_gmv = (
    launch_orders.groupby("city")
    .agg(
        gross_gmv=("gmv", "sum"),
        orders=("order_id", "count")
    )
)

city_refunds = (
    launch_refunds.groupby("original_city")["gmv"]
    .sum()
    .rename("refund_gmv")
)

city_gmv = city_gmv.join(
    city_refunds.rename_axis("city")
).fillna(
    {"refund_gmv": 0}
)

city_gmv["net_gmv"] = (
    city_gmv["gross_gmv"] + city_gmv["refund_gmv"]
)

city_gmv = city_gmv.sort_values(
    "net_gmv",
    ascending=False
)

city_gmv.to_csv(
    PROCESSED_DIR / "net_gmv_by_city.csv"
)

# ==========================================================
# 11. Q3: NIGHT ORDER SHARE
# ==========================================================

q3 = (
    (launch_orders["daypart"] == "Night").sum()
    / len(launch_orders) * 100
)

# ==========================================================
# 12. Q4: AOV BY DAYPART
# ==========================================================

aov = (
    launch_orders.groupby("daypart")
    .agg(
        orders=("order_id", "count"),
        gross_gmv=("gmv", "sum")
    )
)

aov["aov"] = aov["gross_gmv"] / aov["orders"]

aov.to_csv(
    PROCESSED_DIR / "aov_by_daypart.csv"
)

# ==========================================================
# 13. Q5: ON-TIME DELIVERY
# ==========================================================

launch_orders["valid_delivery_time"] = (
    launch_orders["delivered_minutes"].notna()
    & launch_orders["promised_minutes"].notna()
)

launch_orders["on_time"] = (
    launch_orders["delivered_minutes"]
    <= launch_orders["promised_minutes"]
)

on_time = (
    launch_orders.groupby("daypart")
    .agg(
        total_orders=("order_id", "count"),
        valid_orders=("valid_delivery_time", "sum"),
        missing_orders=(
            "valid_delivery_time",
            lambda x: (~x).sum()
        ),
        on_time_orders=("on_time", "sum")
    )
)

on_time["on_time_pct"] = (
    on_time["on_time_orders"]
    / on_time["valid_orders"] * 100
)

on_time.to_csv(
    PROCESSED_DIR / "on_time_by_daypart.csv"
)

# ==========================================================
# 14. Q6: CONTRIBUTION MARGIN BY DAYPART
# ==========================================================

daypart_cm = (
    launch_orders.groupby("daypart")
    .agg(
        orders=("order_id", "count"),
        gross_gmv=("gmv", "sum"),
        discounts=("discount", "sum"),
        delivery_fees=("delivery_fee", "sum"),
        refund_gmv=("refund_gmv", "sum"),
        rider_cost=("rider_cost", "sum"),
        variable_contribution=(
            "contribution_before_store_cost", "sum"
        )
    )
)

daypart_cm["packaging_cost"] = (
    daypart_cm["orders"] * PACKAGING_COST
)

daypart_cm["fixed_store_cost"] = 0.0

daypart_cm.loc[
    "Night", "fixed_store_cost"
] = total_store_cost

daypart_cm["contribution_margin"] = (
    daypart_cm["variable_contribution"]
    - daypart_cm["fixed_store_cost"]
)

daypart_cm["cm_per_order"] = (
    daypart_cm["contribution_margin"]
    / daypart_cm["orders"]
)

daypart_cm["cm_pct_of_gmv"] = (
    daypart_cm["contribution_margin"]
    / daypart_cm["gross_gmv"] * 100
)

daypart_cm.to_csv(
    PROCESSED_DIR / "contribution_margin_by_daypart.csv"
)

# ==========================================================
# 15. Q7: NIGHT CONTRIBUTION MARGIN BY CITY
# ==========================================================

city_store_cost = (
    store_nights.groupby("city")["fixed_store_cost"]
    .sum()
)

night_city = (
    night_orders.groupby("city")
    .agg(
        orders=("order_id", "count"),
        variable_contribution=(
            "contribution_before_store_cost", "sum"
        )
    )
)

night_city["fixed_store_cost"] = (
    city_store_cost.reindex(night_city.index).fillna(0)
)

night_city["contribution_margin"] = (
    night_city["variable_contribution"]
    - night_city["fixed_store_cost"]
)

night_city["cm_per_night_order"] = (
    night_city["contribution_margin"]
    / night_city["orders"]
)

night_city = night_city.sort_values(
    "cm_per_night_order"
)

night_city.to_csv(
    PROCESSED_DIR / "night_cm_by_city.csv"
)

# ==========================================================
# 16. CITY AND HOUR CONTRIBUTION ANALYSIS
# ==========================================================

city_hour = (
    launch_orders.groupby(["city", "order_hour_ist"])
    .agg(
        orders=("order_id", "count"),
        gross_gmv=("gmv", "sum"),
        variable_contribution=(
            "contribution_before_store_cost", "sum"
        ),
        allocated_store_cost=("allocated_store_cost", "sum")
    )
    .reset_index()
)

city_hour["contribution_margin"] = (
    city_hour["variable_contribution"]
    - city_hour["allocated_store_cost"]
)

city_hour["cm_per_order"] = (
    city_hour["contribution_margin"]
    / city_hour["orders"]
)

city_hour.to_csv(
    PROCESSED_DIR / "contribution_margin_by_city_hour.csv",
    index=False
)

# ==========================================================
# 17. Q8: NIGHT REPEAT RATE
# ==========================================================

customer_night_orders = (
    night_orders.groupby("customer_id")["order_id"]
    .count()
)

customers_with_night_orders = len(customer_night_orders)

repeat_customers = (
    customer_night_orders >= 2
).sum()

q8 = (
    repeat_customers
    / customers_with_night_orders * 100
)

# ==========================================================
# 18. Q9: REFUND RATE BY DAYPART
# ==========================================================

refund_rates = (
    launch_orders.groupby("daypart")
    .agg(gross_gmv=("gmv", "sum"))
)

refund_by_daypart = (
    launch_orders.groupby("daypart")["refund_gmv"]
    .sum()
)

refund_rates["refunded_gmv"] = (
    refund_by_daypart.abs()
)

refund_rates["refund_rate_pct"] = (
    refund_rates["refunded_gmv"]
    / refund_rates["gross_gmv"] * 100
)

refund_rates.to_csv(
    PROCESSED_DIR / "refund_rate_by_daypart.csv"
)

# ==========================================================
# 19. Q10 AND Q11: DATA QUALITY
# ==========================================================

q10 = quality["duplicate_rows_removed"]
q11 = quality["utc_stamped_raw_rows"]

# ==========================================================
# 20. STORE-NIGHT AUDIT OUTPUT
# ==========================================================

store_nights.to_csv(
    PROCESSED_DIR / "store_night_cost_audit.csv",
    index=False
)

# ==========================================================
# 21. SAVE SUMMARY
# ==========================================================

summary = {
    "Q1_total_delivered_orders": int(q1),

    "Q2_net_gmv_by_city":
        city_gmv.reset_index().to_dict(orient="records"),

    "Q3_night_order_share_pct":
        round(float(q3), 2),

    "Q4_aov_by_daypart":
        aov.reset_index().to_dict(orient="records"),

    "Q5_on_time_by_daypart":
        on_time.reset_index().to_dict(orient="records"),

    "Q6_contribution_margin_by_daypart":
        daypart_cm.reset_index().to_dict(orient="records"),

    "Q7_night_cm_by_city":
        night_city.reset_index().to_dict(orient="records"),

    "Q8_night_repeat_rate_pct":
        round(float(q8), 2),

    "Q9_refund_rate_by_daypart":
        refund_rates.reset_index().to_dict(orient="records"),

    "Q10_duplicate_rows_removed": int(q10),

    "Q11_utc_timestamp_rows": int(q11),

    "store_night_audit": {
        "night_enabled_stores": int(len(night_stores)),
        "calendar_nights": int(len(dates)),
        "store_nights": int(len(store_nights)),
        "total_fixed_cost": float(total_store_cost),
        "zero_order_store_nights": int(
            (store_nights["night_order_count"] == 0).sum()
        ),
        "unallocated_zero_order_cost": float(
            store_nights["unallocated_zero_order_cost"].sum()
        )
    }
}

with open(
    REPORT_DIR / "business_metrics_summary.json",
    "w"
) as f:
    json.dump(summary, f, indent=4, default=str)

# ==========================================================
# 22. DISPLAY RESULTS
# ==========================================================

print("\n" + "=" * 65)
print("ZIPTTO NIGHT OWL - BUSINESS METRICS")
print("=" * 65)

print("\nQ1: Total delivered orders:", q1)

print("\nQ2: NET GMV BY CITY")
print(city_gmv)

print("\nQ3: Night order share:", round(q3, 2), "%")

print("\nQ4: AOV BY DAYPART")
print(aov)

print("\nQ5: ON-TIME DELIVERY")
print(on_time)

print("\nQ6: CONTRIBUTION MARGIN BY DAYPART")
print(daypart_cm)

print("\nQ7: NIGHT CONTRIBUTION MARGIN BY CITY")
print(night_city)

print("\nQ8: Night repeat rate:", round(q8, 2), "%")

print("\nQ9: REFUND RATE BY DAYPART")
print(refund_rates)

print("\nQ10: Duplicate rows removed:", q10)
print("Q11: UTC timestamp rows:", q11)

print("\nSTORE-NIGHT AUDIT")
print("Night-enabled stores:", len(night_stores))
print("Calendar nights:", len(dates))
print("Total store-nights:", len(store_nights))
print(f"Total fixed cost: ₹{total_store_cost:,.2f}")

print(
    "Zero-order store-nights:",
    (store_nights["night_order_count"] == 0).sum()
)

print(
    "Unallocated zero-order fixed cost: ₹{:,.2f}".format(
        store_nights["unallocated_zero_order_cost"].sum()
    )
)

print("\nMetrics saved successfully.")