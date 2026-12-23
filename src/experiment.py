from pathlib import Path
import json

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.proportion import (
    proportions_ztest,
    proportion_confint
)


# ==========================================================
# 1. CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

PROCESSED_DIR = BASE_DIR / "data" / "processed"
RAW_DIR = BASE_DIR / "data" / "raw"
REPORT_DIR = BASE_DIR / "reports"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

LAUNCH_DATE = pd.Timestamp("2026-09-28")

GROSS_MARGIN = 0.22
PACKAGING_COST = 7.0


# ==========================================================
# 2. LOAD DATA
# ==========================================================

assignment = pd.read_csv(
    PROCESSED_DIR / "cleaned_experiment_assignment.csv"
)

orders = pd.read_csv(
    PROCESSED_DIR / "cleaned_delivered_orders.csv"
)

refunds = pd.read_csv(
    PROCESSED_DIR / "cleaned_refunds.csv"
)

customers = pd.read_csv(
    PROCESSED_DIR / "cleaned_customers.csv"
)

rider_costs = pd.read_csv(
    RAW_DIR / "cost_rider_by_hour.csv"
)

with open(
    RAW_DIR / "cost_sheet.json",
    encoding="utf-8"
) as f:

    cost_sheet = json.load(f)

GROSS_MARGIN = float(
    cost_sheet["gross_margin_on_goods"]
)

PACKAGING_COST = float(
    cost_sheet["packaging_cost_per_order"]
)


# ==========================================================
# 3. PREPARE DATA
# ==========================================================

orders["order_date_ist"] = pd.to_datetime(
    orders["order_date_ist"],
    errors="coerce"
)

orders["order_hour_ist"] = pd.to_numeric(
    orders["order_hour_ist"],
    errors="coerce"
)

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"],
    errors="coerce"
)

refunds["original_order_date_ist"] = pd.to_datetime(
    refunds["original_order_date_ist"],
    errors="coerce"
)

# Determine the end of the observed order period.
ANALYSIS_END_DATE = orders["order_date_ist"].max()

if pd.isna(ANALYSIS_END_DATE):
    raise ValueError(
        "No valid order dates available for experiment analysis."
    )

# Select delivered nighttime orders during the launch period.
# Nighttime is defined as 00:00–03:59 IST.

launch_orders = orders[
    (orders["order_date_ist"] >= LAUNCH_DATE)
    & (orders["order_date_ist"] <= ANALYSIS_END_DATE)
    & (orders["order_hour_ist"].between(0, 3))
].copy()

if launch_orders.empty:
    raise ValueError(
        "No nighttime orders found during the experiment period."
    )

# ----------------------------------------------------------
# REFUND ATTRIBUTION CORRECTION
# ----------------------------------------------------------
#
# Refunds must be attributed to the original order date,
# not the date on which the refund was processed.
#
# This ensures that refunds are assigned to the correct
# experiment observation period.
#
# Only refunds linked to selected nighttime orders
# are included in the experiment contribution calculation.

launch_refunds = refunds[
    (refunds["original_order_date_ist"] >= LAUNCH_DATE)
    & (refunds["original_order_date_ist"] <= ANALYSIS_END_DATE)
].copy()

launch_refunds = launch_refunds[
    launch_refunds["original_order_id"].isin(
        launch_orders["order_id"]
    )
].copy()


# ==========================================================
# 4. CUSTOMER-LEVEL REFUND ATTRIBUTION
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
# 5. CALCULATE ORDER CONTRIBUTION
# ==========================================================

hour_col = next(
    (
        column
        for column in rider_costs.columns
        if "hour" in column.lower()
    ),
    None
)

cost_col = next(
    (
        column
        for column in rider_costs.columns
        if "cost" in column.lower()
    ),
    None
)

if hour_col is None or cost_col is None:
    raise ValueError(
        "Could not identify hour and cost columns "
        "in the rider cost dataset."
    )

rider_cost_map = dict(
    zip(
        rider_costs[hour_col],
        rider_costs[cost_col]
    )
)

launch_orders["rider_cost"] = (
    launch_orders["order_hour_ist"]
    .map(rider_cost_map)
)

if launch_orders["rider_cost"].isna().any():
    raise ValueError(
        "Missing rider cost for some orders."
    )

# Contribution calculation:
#
# Contribution =
# Gross margin on merchandise value after discounts
# + delivery fee revenue
# - rider cost
# - packaging cost
#
# Refund GMV is already negative, so it reduces
# contribution when added to merchandise value.

launch_orders["contribution"] = (
    GROSS_MARGIN
    * (
        launch_orders["gmv"]
        - launch_orders["discount"]
        + launch_orders["refund_gmv"]
    )
    + launch_orders["delivery_fee"]
    - launch_orders["rider_cost"]
    - PACKAGING_COST
)


# ==========================================================
# 6. RANDOMIZATION BALANCE CHECK
# ==========================================================

balance = assignment.merge(
    customers[
        ["customer_id", "city", "signup_date"]
    ],
    on="customer_id",
    how="left"
)

balance_table = pd.crosstab(
    balance["experiment_group"],
    balance["city"]
)

chi2, balance_p, _, _ = stats.chi2_contingency(
    balance_table
)

group_sizes = assignment[
    "experiment_group"
].value_counts()

print("\n" + "=" * 65)
print("ZIPTTO NIGHT OWL - EXPERIMENT ANALYSIS")
print("=" * 65)

print("\n1. RANDOMIZATION BALANCE")

print(
    "Assigned customers:",
    len(assignment)
)

print("\nGroup sizes:")
print(group_sizes)

print("\nCity distribution:")
print(balance_table)

print(
    "City balance chi-square p-value:",
    round(balance_p, 6)
)


# ==========================================================
# 7. BUILD CUSTOMER-LEVEL EXPERIMENT DATASET
# ==========================================================

customer_metrics = (
    launch_orders.groupby("customer_id")
    .agg(
        night_orders=("order_id", "count"),
        night_gmv=("gmv", "sum"),
        night_discount=("discount", "sum"),
        night_delivery_fees=("delivery_fee", "sum"),
        night_contribution=("contribution", "sum")
    )
)

experiment = assignment.merge(
    customer_metrics,
    on="customer_id",
    how="left"
)

numeric_columns = [
    "night_orders",
    "night_gmv",
    "night_discount",
    "night_delivery_fees",
    "night_contribution"
]

experiment[numeric_columns] = (
    experiment[numeric_columns].fillna(0)
)

experiment["converted"] = (
    experiment["night_orders"] > 0
).astype(int)


# ==========================================================
# 8. GROUP-LEVEL METRICS
# ==========================================================

group_results = (
    experiment.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "nunique"),
        converting_users=("converted", "sum"),
        total_night_orders=("night_orders", "sum"),
        total_gmv=("night_gmv", "sum"),
        total_discount=("night_discount", "sum"),
        total_delivery_fees=("night_delivery_fees", "sum"),
        total_contribution=("night_contribution", "sum")
    )
)

required_groups = {
    "control",
    "free_delivery"
}

if not required_groups.issubset(
    set(group_results.index)
):
    raise ValueError(
        "Experiment data must contain both control "
        "and free_delivery groups."
    )

group_results["conversion_rate_pct"] = (
    group_results["converting_users"]
    / group_results["assigned_users"] * 100
)

group_results["orders_per_assigned_user"] = (
    group_results["total_night_orders"]
    / group_results["assigned_users"]
)

group_results["orders_per_converting_user"] = (
    group_results["total_night_orders"]
    / group_results["converting_users"]
)

group_results["aov"] = (
    group_results["total_gmv"]
    / group_results["total_night_orders"]
)

group_results["gmv_per_assigned_user"] = (
    group_results["total_gmv"]
    / group_results["assigned_users"]
)

group_results["cm_per_assigned_user"] = (
    group_results["total_contribution"]
    / group_results["assigned_users"]
)


# ==========================================================
# 9. TREATMENT LIFT
# ==========================================================

treatment = group_results.loc["free_delivery"]

control = group_results.loc["control"]


def calculate_lift(treatment_value, control_value):

    if control_value == 0:
        return np.nan

    return (
        (treatment_value - control_value)
        / abs(control_value)
        * 100
    )


lift = {
    "conversion_rate_lift_pct": calculate_lift(
        treatment["conversion_rate_pct"],
        control["conversion_rate_pct"]
    ),

    "orders_per_user_lift_pct": calculate_lift(
        treatment["orders_per_assigned_user"],
        control["orders_per_assigned_user"]
    ),

    "aov_lift_pct": calculate_lift(
        treatment["aov"],
        control["aov"]
    ),

    "gmv_per_user_lift_pct": calculate_lift(
        treatment["gmv_per_assigned_user"],
        control["gmv_per_assigned_user"]
    ),

    "contribution_per_user_lift_pct": calculate_lift(
        treatment["cm_per_assigned_user"],
        control["cm_per_assigned_user"]
    )
}


# ==========================================================
# 10. STATISTICAL SIGNIFICANCE
# ==========================================================

# ----------------------------------------------------------
# CONVERSION RATE: TWO-PROPORTION Z-TEST
# ----------------------------------------------------------

successes = np.array([
    int(treatment["converting_users"]),
    int(control["converting_users"])
])

sample_sizes = np.array([
    int(treatment["assigned_users"]),
    int(control["assigned_users"])
])

z_stat, conversion_p = proportions_ztest(
    successes,
    sample_sizes
)


# ----------------------------------------------------------
# 95% WILSON CONFIDENCE INTERVALS
# ----------------------------------------------------------

conversion_ci = {}

for group in [
    "free_delivery",
    "control"
]:

    row = group_results.loc[group]

    low, high = proportion_confint(
        int(row["converting_users"]),
        int(row["assigned_users"]),
        method="wilson"
    )

    conversion_ci[group] = [
        round(low * 100, 3),
        round(high * 100, 3)
    ]


# ----------------------------------------------------------
# WELCH'S T-TESTS
# ----------------------------------------------------------

statistical_tests = {}

for metric in [
    "night_orders",
    "night_gmv",
    "night_contribution"
]:

    treatment_values = experiment.loc[
        experiment["experiment_group"] == "free_delivery",
        metric
    ]

    control_values = experiment.loc[
        experiment["experiment_group"] == "control",
        metric
    ]

    test = stats.ttest_ind(
        treatment_values,
        control_values,
        equal_var=False
    )

    statistical_tests[metric] = {
        "t_statistic": float(test.statistic),
        "p_value": float(test.pvalue)
    }


# ==========================================================
# 11. WEEK-BY-WEEK NOVELTY ANALYSIS
# ==========================================================

launch_orders["week"] = (
    (
        launch_orders["order_date_ist"] - LAUNCH_DATE
    ).dt.days // 7
) + 1

weekly_orders = (
    launch_orders.groupby(
        ["week", "customer_id"]
    )
    .size()
    .reset_index(name="night_orders")
)

# Create all eight experiment weeks
# for every assigned customer.

weeks = pd.DataFrame({
    "week": range(1, 9)
})

weekly = assignment.merge(
    weeks,
    how="cross"
)

weekly = weekly.merge(
    weekly_orders,
    on=["customer_id", "week"],
    how="left"
)

weekly["night_orders"] = (
    weekly["night_orders"].fillna(0)
)

weekly["active"] = (
    weekly["night_orders"] > 0
).astype(int)

weekly_results = (
    weekly.groupby(
        ["week", "experiment_group"]
    )
    .agg(
        assigned_users=("customer_id", "nunique"),
        total_night_orders=("night_orders", "sum"),
        active_users=("active", "sum")
    )
    .reset_index()
)

weekly_results["orders_per_assigned_user"] = (
    weekly_results["total_night_orders"]
    / weekly_results["assigned_users"]
)

weekly_results["conversion_rate_pct"] = (
    weekly_results["active_users"]
    / weekly_results["assigned_users"] * 100
)

weekly_results.to_csv(
    PROCESSED_DIR / "experiment_weekly_results.csv",
    index=False
)


# ==========================================================
# 12. FREE DELIVERY BEHAVIOUR CHECK
# ==========================================================

delivery_fee_check = (
    experiment.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "nunique"),
        total_delivery_fees=("night_delivery_fees", "sum"),
        total_orders=("night_orders", "sum")
    )
)

delivery_fee_check["delivery_fee_per_order"] = (
    delivery_fee_check["total_delivery_fees"]
    / delivery_fee_check["total_orders"]
)


# ==========================================================
# 13. SAVE RESULTS
# ==========================================================

group_results.to_csv(
    PROCESSED_DIR / "experiment_group_results.csv"
)

balance_table.to_csv(
    PROCESSED_DIR / "experiment_randomization_balance.csv"
)

experiment.to_csv(
    PROCESSED_DIR / "experiment_customer_level.csv",
    index=False
)

results = {
    "experiment": "Free Delivery vs Control",

    "assigned_users": int(len(assignment)),

    "group_sizes": {
        str(k): int(v)
        for k, v in group_sizes.items()
    },

    "randomization": {
        "city_balance_chi_square_p_value": float(balance_p)
    },

    "group_results": group_results.reset_index().to_dict(
        orient="records"
    ),

    "treatment_lift_pct": {
        k: float(v)
        for k, v in lift.items()
    },

    "conversion_statistical_test": {
        "z_statistic": float(z_stat),
        "p_value": float(conversion_p),
        "confidence_intervals_pct": conversion_ci
    },

    "customer_level_statistical_tests": statistical_tests,

    "delivery_fee_check": delivery_fee_check.reset_index().to_dict(
        orient="records"
    )
}

with open(
    REPORT_DIR / "experiment_results.json",
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        results,
        f,
        indent=4,
        default=str
    )


# ==========================================================
# 14. DISPLAY RESULTS
# ==========================================================

print("\n2. EXPERIMENT GROUP RESULTS")

print(
    group_results.round(4)
)

print("\n3. TREATMENT LIFT")

for metric, value in lift.items():

    print(
        f"{metric}: {value:.2f}%"
    )

print("\n4. CONVERSION SIGNIFICANCE")

print(
    "Z-statistic:",
    round(z_stat, 4)
)

print(
    "P-value:",
    round(conversion_p, 6)
)

print(
    "95% Conversion confidence intervals:"
)

print(
    conversion_ci
)

print("\n5. CUSTOMER-LEVEL STATISTICAL TESTS")

for metric, result in statistical_tests.items():

    print(
        metric,
        result
    )

print("\n6. WEEK-BY-WEEK RESULTS")

print(
    weekly_results.to_string(index=False)
)

print("\n7. DELIVERY FEE CHECK")

print(
    delivery_fee_check.round(4)
)

print("\n" + "=" * 65)

print(
    "EXPERIMENT ANALYSIS COMPLETED"
)

print("=" * 65)

print("\nFiles saved:")

print("- experiment_group_results.csv")
print("- experiment_randomization_balance.csv")
print("- experiment_customer_level.csv")
print("- experiment_weekly_results.csv")
print("- experiment_results.json")