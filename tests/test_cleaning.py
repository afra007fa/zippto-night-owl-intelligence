import pandas as pd

from src.clean_data import (
    standardize_city,
    convert_timestamps,
    add_order_time_features,
)


def test_standardize_city():
    cities = pd.Series([
        "Bangalore",
        "blr",
        "Bombay",
        "Gurgaon",
        "Hyd",
        "Mumbai"
    ])

    result = standardize_city(cities)

    expected = [
        "Bengaluru",
        "Bengaluru",
        "Mumbai",
        "Gurugram",
        "Hyderabad",
        "Mumbai"
    ]

    assert result.tolist() == expected


def test_convert_app_timestamp():
    df = pd.DataFrame({
        "source_system": ["app"],
        "created_at": ["2026-09-28 01:30:00"]
    })

    result = convert_timestamps(df)

    assert str(result.iloc[0].tz) == "Asia/Kolkata"
    assert result.iloc[0].hour == 1


def test_convert_legacy_timestamp():
    df = pd.DataFrame({
        "source_system": ["legacy_pos"],
        "created_at": ["2026-09-27 20:00:00"]
    })

    result = convert_timestamps(df)

    assert str(result.iloc[0].tz) == "Asia/Kolkata"
    assert result.iloc[0].hour == 1
    assert result.iloc[0].day == 28


def test_add_order_time_features():
    df = pd.DataFrame({
        "created_at_ist": pd.to_datetime([
            "2026-09-28 01:00:00+05:30",
            "2026-09-28 10:00:00+05:30",
            "2026-09-28 23:00:00+05:30"
        ])
    })

    result = add_order_time_features(df)

    assert result["daypart"].tolist() == [
        "Night",
        "Day",
        "Day"
    ]

    assert result["order_hour_ist"].tolist() == [
        1, 10, 23
    ]

    assert result["since_launch"].all()


def test_cleaned_orders_integrity():
    from pathlib import Path

    file_path = (
        Path(__file__).resolve().parent.parent
        / "data"
        / "processed"
        / "cleaned_delivered_orders.csv"
    )

    assert file_path.exists()

    df = pd.read_csv(
        file_path,
        usecols=[
            "order_id",
            "status",
            "is_test",
            "order_hour_ist",
            "daypart"
        ]
    )

    assert df["order_id"].is_unique
    assert (df["status"] == "DELIVERED").all()
    assert (~df["is_test"].astype(bool)).all()
    assert len(df) == 316981

    assert (
        df["daypart"] == "Night"
    ).sum() == 29343

    assert (
        df["daypart"] == "Day"
    ).sum() == 287638