from pathlib import Path
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

def load_data():

    orders = pd.read_csv(
        DATA_DIR / "cleaned_delivered_orders.csv"
    )

    required_columns = [
        "order_id",
        "created_at_ist",
        "order_date_ist",
        "order_hour_ist",
        "daypart",
        "city"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in orders.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    orders["created_at_ist"] = pd.to_datetime(
        orders["created_at_ist"],
        errors="coerce"
    )

    orders["order_date_ist"] = pd.to_datetime(
        orders["order_date_ist"],
        errors="coerce"
    ).dt.normalize()

    orders = orders.dropna(
        subset=[
            "order_id",
            "order_date_ist",
            "city"
        ]
    ).copy()

    if orders.empty:
        raise ValueError(
            "No valid delivered orders available for forecasting."
        )

    return orders


# --------------------------------------------------
# DAILY DEMAND ANALYSIS
# --------------------------------------------------

def prepare_daily_demand(orders):

    daily = (
        orders.groupby("order_date_ist")
        .agg(
            total_orders=("order_id", "nunique"),
            nighttime_orders=(
                "order_id",
                lambda x: x[
                    orders.loc[x.index, "daypart"] == "Night"
                ].nunique()
            ),
            daytime_orders=(
                "order_id",
                lambda x: x[
                    orders.loc[x.index, "daypart"] == "Day"
                ].nunique()
            )
        )
        .reset_index()
    )

    daily = daily.sort_values(
        "order_date_ist"
    )

    # Include dates with zero orders.
    date_range = pd.date_range(
        start=daily["order_date_ist"].min(),
        end=daily["order_date_ist"].max(),
        freq="D"
    )

    daily = (
        daily.set_index("order_date_ist")
        .reindex(date_range, fill_value=0)
        .rename_axis("order_date_ist")
        .reset_index()
    )

    # Calendar features.
    daily["day_of_week"] = (
        daily["order_date_ist"].dt.day_of_week
    )

    daily["day_of_month"] = (
        daily["order_date_ist"].dt.day
    )

    daily["month"] = (
        daily["order_date_ist"].dt.month
    )

    daily["is_weekend"] = (
        daily["day_of_week"] >= 5
    ).astype(int)

    return daily


# --------------------------------------------------
# CITY-WISE DEMAND ANALYSIS
# --------------------------------------------------

def analyze_city_demand(orders):

    city_demand = (
        orders.groupby(
            ["city", "order_date_ist"]
        )
        .agg(
            daily_orders=("order_id", "nunique"),
            nighttime_orders=(
                "order_id",
                lambda x: x[
                    orders.loc[x.index, "daypart"] == "Night"
                ].nunique()
            )
        )
        .reset_index()
    )

    # Create a complete observation date range.
    date_range = pd.date_range(
        start=orders["order_date_ist"].min(),
        end=orders["order_date_ist"].max(),
        freq="D"
    )

    cities = sorted(
        orders["city"].dropna().unique()
    )

    # Create every city-date combination.
    complete_index = pd.MultiIndex.from_product(
        [cities, date_range],
        names=["city", "order_date_ist"]
    )

    # Fill missing city-days with zero orders.
    city_demand = (
        city_demand.set_index(
            ["city", "order_date_ist"]
        )
        .reindex(complete_index, fill_value=0)
        .reset_index()
    )

    city_summary = (
        city_demand.groupby("city")
        .agg(
            total_orders=("daily_orders", "sum"),
            average_daily_orders=("daily_orders", "mean"),
            average_night_orders=("nighttime_orders", "mean"),
            highest_daily_orders=("daily_orders", "max")
        )
        .reset_index()
    )

    return city_demand, city_summary


# --------------------------------------------------
# HOURLY DEMAND ANALYSIS
# --------------------------------------------------

def analyze_hourly_demand(orders):

    hourly = (
        orders.groupby(
            ["order_hour_ist", "daypart"]
        )
        .agg(
            total_orders=("order_id", "nunique")
        )
        .reset_index()
    )

    return hourly


# --------------------------------------------------
# DEMAND FORECASTING
# --------------------------------------------------

def forecast_demand(daily):

    daily = daily.copy()

    daily = daily.sort_values(
        "order_date_ist"
    ).reset_index(drop=True)

    if len(daily) < 30:

        raise ValueError(
            "At least 30 days of daily demand data are required "
            "for this forecasting workflow."
        )

    # --------------------------------------------------
    # LAG AND ROLLING FEATURES
    # --------------------------------------------------

    daily["lag_1"] = (
        daily["total_orders"].shift(1)
    )

    daily["lag_7"] = (
        daily["total_orders"].shift(7)
    )

    daily["rolling_7"] = (
        daily["total_orders"]
        .shift(1)
        .rolling(7)
        .mean()
    )

    daily = daily.dropna().reset_index(drop=True)

    features = [
        "day_of_week",
        "day_of_month",
        "month",
        "is_weekend",
        "lag_1",
        "lag_7",
        "rolling_7"
    ]

    X = daily[features]
    y = daily["total_orders"]

    # --------------------------------------------------
    # CHRONOLOGICAL 80/20 SPLIT
    # --------------------------------------------------

    split_index = int(len(daily) * 0.8)

    if split_index == 0 or split_index >= len(daily):

        raise ValueError(
            "Insufficient data for chronological train/test splitting."
        )

    X_train = X.iloc[:split_index]
    X_test = X.iloc[split_index:]

    y_train = y.iloc[:split_index]
    y_test = y.iloc[split_index:]

    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=8,
        random_state=42
    )

    model.fit(X_train, y_train)

    # --------------------------------------------------
    # TEST PREDICTIONS
    # --------------------------------------------------

    predictions = model.predict(X_test)

    mae = mean_absolute_error(
        y_test,
        predictions
    )

    rmse = np.sqrt(
        mean_squared_error(
            y_test,
            predictions
        )
    )

    actual_average = y_test.mean()

    wape = (
        np.abs(y_test - predictions).sum()
        / y_test.sum() * 100
        if y_test.sum() > 0
        else 0
    )

    # --------------------------------------------------
    # RECURSIVE SEVEN-DAY FORECAST
    # --------------------------------------------------

    history = daily["total_orders"].tolist()

    last_date = daily["order_date_ist"].max()

    future_rows = []

    for day in range(1, 8):

        future_date = (
            last_date + pd.Timedelta(days=day)
        )

        row = {
            "day_of_week": future_date.day_of_week,
            "day_of_month": future_date.day,
            "month": future_date.month,
            "is_weekend": int(
                future_date.day_of_week >= 5
            ),
            "lag_1": history[-1],
            "lag_7": history[-7],
            "rolling_7": np.mean(history[-7:])
        }

        prediction = max(
            0,
            model.predict(
                pd.DataFrame([row])[features]
            )[0]
        )

        prediction = round(prediction)

        future_rows.append({
            "forecast_date": future_date.strftime("%Y-%m-%d"),
            "predicted_orders": prediction
        })

        history.append(prediction)

    forecast_df = pd.DataFrame(
        future_rows
    )

    # --------------------------------------------------
    # FORECAST METRICS
    # --------------------------------------------------

    forecast_metrics = {
        "training_days": int(len(X_train)),
        "testing_days": int(len(X_test)),
        "test_actual_average_orders": round(
            float(actual_average), 2
        ),
        "mae": round(float(mae), 2),
        "rmse": round(float(rmse), 2),
        "wape_pct": round(float(wape), 2)
    }

    return forecast_df, forecast_metrics


# --------------------------------------------------
# MAIN PIPELINE
# --------------------------------------------------

def main():

    print("Loading cleaned order data...")

    orders = load_data()

    print("Preparing daily demand data...")

    daily = prepare_daily_demand(orders)

    daily.to_csv(
        DATA_DIR / "daily_demand.csv",
        index=False
    )

    print("Analyzing demand by city...")

    city_demand, city_summary = analyze_city_demand(
        orders
    )

    city_demand.to_csv(
        DATA_DIR / "city_daily_demand.csv",
        index=False
    )

    city_summary.to_csv(
        DATA_DIR / "city_demand_summary.csv",
        index=False
    )

    print("Analyzing hourly demand...")

    hourly = analyze_hourly_demand(
        orders
    )

    hourly.to_csv(
        DATA_DIR / "hourly_demand.csv",
        index=False
    )

    print("Training demand forecasting model...")

    forecast_df, forecast_metrics = forecast_demand(
        daily
    )

    forecast_df.to_csv(
        DATA_DIR / "seven_day_demand_forecast.csv",
        index=False
    )

    # --------------------------------------------------
    # SUMMARY REPORT
    # --------------------------------------------------

    summary = {
        "total_observed_days": int(len(daily)),
        "total_orders": int(
            daily["total_orders"].sum()
        ),
        "average_daily_orders": round(
            float(daily["total_orders"].mean()), 2
        ),
        "average_daily_night_orders": round(
            float(daily["nighttime_orders"].mean()), 2
        ),
        "average_daily_day_orders": round(
            float(daily["daytime_orders"].mean()), 2
        ),
        "forecast_model": "RandomForestRegressor",
        "forecast_metrics": forecast_metrics,
        "forecast_next_seven_days": forecast_df.to_dict(
            orient="records"
        )
    }

    with open(
        REPORT_DIR / "demand_forecasting_summary.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4
        )

    # --------------------------------------------------
    # TERMINAL OUTPUT
    # --------------------------------------------------

    print("\nDAILY DEMAND SUMMARY")
    print("=" * 45)

    print(
        f"Observed days: {len(daily)}"
    )

    print(
        f"Total orders: {daily['total_orders'].sum()}"
    )

    print(
        f"Average daily orders: "
        f"{daily['total_orders'].mean():.2f}"
    )

    print("\nCITY DEMAND SUMMARY")

    print(
        city_summary.to_string(index=False)
    )

    print("\nHOURLY DEMAND")

    print(
        hourly.to_string(index=False)
    )

    print("\nFORECAST MODEL METRICS")

    print(
        forecast_metrics
    )

    print("\nNEXT SEVEN DAYS FORECAST")

    print(
        forecast_df.to_string(index=False)
    )

    print(
        "\nDemand forecasting analysis completed!"
    )


if __name__ == "__main__":
    main()