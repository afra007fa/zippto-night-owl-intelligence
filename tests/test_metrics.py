import json
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORT_PATH = BASE_DIR / "reports" / "business_metrics_summary.json"


def test_metrics_files_exist():
    required_files = [
        "net_gmv_by_city.csv",
        "aov_by_daypart.csv",
        "on_time_by_daypart.csv",
        "contribution_margin_by_daypart.csv",
        "night_cm_by_city.csv",
        "refund_rate_by_daypart.csv",
        "store_night_cost_audit.csv",
    ]

    for filename in required_files:
        assert (PROCESSED_DIR / filename).exists()


def test_total_delivered_orders():
    df = pd.read_csv(
        PROCESSED_DIR / "cleaned_delivered_orders.csv"
    )

    assert len(df) == 316981
    assert df["order_id"].is_unique


def test_net_gmv_by_city():
    df = pd.read_csv(
        PROCESSED_DIR / "net_gmv_by_city.csv"
    )

    assert set(df["city"]) == {
        "Bengaluru",
        "Mumbai",
        "Gurugram",
        "Hyderabad",
    }

    assert (df["net_gmv"] > 0).all()


def test_night_contribution_is_negative():
    df = pd.read_csv(
        PROCESSED_DIR / "contribution_margin_by_daypart.csv"
    )

    night = df.loc[df["daypart"] == "Night"]

    assert len(night) == 1
    assert night.iloc[0]["contribution_margin"] < 0


def test_store_night_cost_audit():
    df = pd.read_csv(
        PROCESSED_DIR / "store_night_cost_audit.csv"
    )

    # Verify the number of night-enabled stores.
    assert df["store_id"].nunique() == 16

    # Verify the corrected analysis period.
    assert df["order_date_ist"].nunique() == 56

    # Verify total store-night combinations.
    assert len(df) == 896

    # Verify corrected fixed store cost.
    assert round(
        df["fixed_store_cost"].sum(), 2
    ) == 2060800.00

    # Verify there are no zero-order store-nights.
    assert (df["night_order_count"] == 0).sum() == 0

    # Verify there is no unallocated fixed cost.
    assert round(
        df["unallocated_zero_order_cost"].sum(), 2
    ) == 0.00


def test_experiment_results_exist():
    path = REPORT_PATH.parent / "experiment_results.json"

    assert path.exists()


def test_experiment_group_results():
    df = pd.read_csv(
        PROCESSED_DIR / "experiment_group_results.csv"
    )

    assert set(df["experiment_group"]) == {
        "control",
        "free_delivery",
    }

    assert df["assigned_users"].sum() == 42000