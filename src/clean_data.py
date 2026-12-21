import json
from pathlib import Path

import pandas as pd


# ============================================================
# PROJECT PATHS AND CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

IST = "Asia/Kolkata"
LAUNCH_DATE = pd.Timestamp("2026-09-28", tz=IST)


# ============================================================
# CITY STANDARDIZATION
# ============================================================

CITY_MAPPING = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}


def standardize_city(series):
    cleaned = series.astype("string").str.strip().str.lower()
    return cleaned.map(CITY_MAPPING).fillna(
        series.astype("string").str.strip()
    )


# ============================================================
# TIMESTAMP CONVERSION
# ============================================================

def convert_timestamps(df):
    """
    App timestamps are already in IST but have no timezone marker.
    Legacy POS timestamps are UTC and must be converted to IST.
    """

    result = pd.Series(
        index=df.index,
        dtype=f"datetime64[ns, {IST}]"
    )

    app_mask = df["source_system"].eq("app")
    legacy_mask = df["source_system"].eq("legacy_pos")

    if app_mask.any():
        app_times = pd.to_datetime(
            df.loc[app_mask, "created_at"],
            errors="coerce"
        )
        result.loc[app_mask] = app_times.dt.tz_localize(IST)

    if legacy_mask.any():
        legacy_times = pd.to_datetime(
            df.loc[legacy_mask, "created_at"],
            errors="coerce",
            utc=True
        )
        result.loc[legacy_mask] = legacy_times.dt.tz_convert(IST)

    other_mask = ~(app_mask | legacy_mask)

    if other_mask.any():
        other_times = pd.to_datetime(
            df.loc[other_mask, "created_at"],
            errors="coerce"
        )
        result.loc[other_mask] = other_times.dt.tz_localize(
            IST,
            ambiguous="NaT",
            nonexistent="NaT"
        )

    return result


# ============================================================
# ORDER TIME FEATURES
# ============================================================

def add_order_time_features(df):
    df = df.copy()

    df["order_date_ist"] = df["created_at_ist"].dt.date
    df["order_hour_ist"] = df["created_at_ist"].dt.hour

    df["daypart"] = df["order_hour_ist"].apply(
        lambda hour: "Night" if 0 <= hour <= 3 else "Day"
    )

    df["since_launch"] = df["created_at_ist"] >= LAUNCH_DATE

    return df


# ============================================================
# MAIN CLEANING PIPELINE
# ============================================================

def main():

    print("=" * 60)
    print("ZIPPTO NIGHT OWL - DATA CLEANING PIPELINE")
    print("=" * 60)

    # 1. LOAD RAW ORDERS
    orders = pd.read_csv(RAW_DIR / "orders.csv")

    raw_rows = len(orders)

    print(f"\nRaw order rows: {raw_rows:,}")

    # 2. IDENTIFY UTC TIMESTAMPS
    # Non-capturing group avoids pandas' regex warning.
    utc_pattern = r"(?:Z|[+-]00:00)$"

    utc_stamped_raw_rows = (
        orders["created_at"]
        .astype(str)
        .str.contains(utc_pattern, regex=True)
        .sum()
    )

    # 3. STANDARDIZE CITIES AND CONVERT TIMESTAMPS
    orders["city"] = standardize_city(orders["city"])
    orders["created_at_ist"] = convert_timestamps(orders)

    # 4. HANDLE DUPLICATE ORDER IDS
    source_priority = {
        "app": 0,
        "legacy_pos": 1
    }

    orders["_source_priority"] = (
        orders["source_system"]
        .map(source_priority)
        .fillna(2)
    )

    orders = orders.sort_values(
        by=["order_id", "_source_priority"],
        kind="stable"
    )

    duplicate_rows_removed = int(
        orders.duplicated(subset="order_id").sum()
    )

    orders = orders.drop_duplicates(
        subset="order_id",
        keep="first"
    ).copy()

    orders = orders.drop(columns=["_source_priority"])

    rows_after_deduplication = len(orders)

    # 5. EXCLUDE TEST ORDERS
    orders["is_test"] = (
        orders["is_test"]
        .astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes"])
    )

    test_orders_excluded = int(orders["is_test"].sum())

    orders = orders.loc[~orders["is_test"]].copy()

    # 6. SEPARATE DELIVERED, REFUNDED AND CANCELLED RECORDS
    delivered = orders.loc[
        orders["status"].eq("DELIVERED")
    ].copy()

    refunds = orders.loc[
        orders["status"].eq("REFUNDED")
    ].copy()

    cancelled_orders_excluded = int(
        orders["status"].eq("CANCELLED").sum()
    )

    # 7. ADD TIME FEATURES TO DELIVERED ORDERS
    delivered = add_order_time_features(delivered)
    delivered = delivered.reset_index(drop=True)

    # 8. LINK REFUNDS TO ORIGINAL DELIVERED ORDERS
    refunds = refunds.copy()

    refunds["original_order_id"] = (
        refunds["order_id"]
        .astype(str)
        .str.replace(r"-R$", "", regex=True)
    )

    delivered_order_ids = set(delivered["order_id"])

    refunds["original_order_found"] = (
        refunds["original_order_id"].isin(delivered_order_ids)
    )

    # Preserve the refund's own timestamp for audit purposes.
    refunds["refund_created_at_ist"] = refunds["created_at_ist"]

    original_order_lookup = delivered[
        [
            "order_id",
            "city",
            "created_at_ist",
            "order_date_ist",
            "order_hour_ist",
            "daypart",
            "since_launch",
        ]
    ].copy()

    original_order_lookup = original_order_lookup.rename(
        columns={
            "order_id": "original_order_id",
            "city": "original_city",
            "created_at_ist": "original_created_at_ist",
            "order_date_ist": "original_order_date_ist",
            "order_hour_ist": "original_order_hour_ist",
            "daypart": "original_daypart",
            "since_launch": "original_since_launch",
        }
    )

    refunds = refunds.merge(
        original_order_lookup,
        on="original_order_id",
        how="left",
        validate="many_to_one"
    )

    # Use the original order's attributes for business analysis.
    refunds["city"] = refunds["original_city"]
    refunds["created_at_ist"] = refunds["original_created_at_ist"]
    refunds["order_date_ist"] = refunds["original_order_date_ist"]
    refunds["order_hour_ist"] = refunds["original_order_hour_ist"]
    refunds["daypart"] = refunds["original_daypart"]
    refunds["since_launch"] = refunds["original_since_launch"]

    # 9. VALIDATE REFUND LINKAGE
    linked_refunds = int(
        refunds["original_order_found"].sum()
    )

    unmatched_refunds = int(
        (~refunds["original_order_found"]).sum()
    )

    # 10. CLEAN DIMENSION TABLES
    customers = pd.read_csv(RAW_DIR / "customers.csv")
    stores = pd.read_csv(RAW_DIR / "stores.csv")
    riders = pd.read_csv(RAW_DIR / "riders.csv")

    customers["city"] = standardize_city(customers["city"])
    stores["city"] = standardize_city(stores["city"])
    riders["city"] = standardize_city(riders["city"])

    # 11. LOAD EXPERIMENT ASSIGNMENTS
    experiment = pd.read_csv(
        RAW_DIR / "experiment_assignment.csv"
    )

    # 12. SAVE CLEANED DATASETS
    delivered.to_csv(
        PROCESSED_DIR / "cleaned_delivered_orders.csv",
        index=False
    )

    refunds.to_csv(
        PROCESSED_DIR / "cleaned_refunds.csv",
        index=False
    )

    customers.to_csv(
        PROCESSED_DIR / "cleaned_customers.csv",
        index=False
    )

    stores.to_csv(
        PROCESSED_DIR / "cleaned_stores.csv",
        index=False
    )

    riders.to_csv(
        PROCESSED_DIR / "cleaned_riders.csv",
        index=False
    )

    experiment.to_csv(
        PROCESSED_DIR / "cleaned_experiment_assignment.csv",
        index=False
    )

    # 13. GENERATE DATA QUALITY REPORT
    data_quality_report = {
        "raw_rows": int(raw_rows),
        "utc_stamped_raw_rows": int(utc_stamped_raw_rows),
        "duplicate_rows_removed": int(duplicate_rows_removed),
        "rows_after_deduplication": int(rows_after_deduplication),
        "test_orders_excluded": int(test_orders_excluded),
        "delivered_orders": int(len(delivered)),
        "refund_transactions": int(len(refunds)),
        "cancelled_orders_excluded": int(cancelled_orders_excluded),
        "refunds_linked_to_delivered_orders": int(linked_refunds),
        "unmatched_refunds": int(unmatched_refunds),
        "standardized_cities": sorted(
            delivered["city"].dropna().unique().tolist()
        ),
        "analysis_start_ist": str(
            delivered["created_at_ist"].min()
        ),
        "analysis_end_ist": str(
            delivered["created_at_ist"].max()
        ),
        "night_delivered_orders": int(
            delivered["daypart"].eq("Night").sum()
        ),
        "day_delivered_orders": int(
            delivered["daypart"].eq("Day").sum()
        ),
        "delivered_orders_since_launch": int(
            delivered["since_launch"].sum()
        ),
        "refunds_for_orders_since_launch": int(
            refunds["since_launch"].eq(True).sum()
        ),
    }

    with open(
        PROCESSED_DIR / "data_quality_report.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            data_quality_report,
            file,
            indent=4,
            default=str
        )

    # 14. DISPLAY RESULTS
    print("\nDATA CLEANING COMPLETED")
    print("-" * 40)

    for key, value in data_quality_report.items():
        print(f"{key}: {value}")

    print("\nGenerated files:")

    for file in sorted(PROCESSED_DIR.iterdir()):
        if file.is_file():
            print(f" - {file.name}")

    print("\nPipeline completed successfully!")


if __name__ == "__main__":
    main()