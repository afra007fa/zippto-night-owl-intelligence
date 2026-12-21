import pandas as pd
import numpy as np
from scipy import stats

df_data = pd.read_csv(
    "data/processed/experiment_customer_level.csv"
)

metrics = [
    "night_orders",
    "night_gmv",
    "night_contribution"
]

print("\n95% CONFIDENCE INTERVALS")
print("=" * 65)

for metric in metrics:

    treatment = df_data.loc[
        df_data["experiment_group"] == "free_delivery",
        metric
    ].dropna()

    control = df_data.loc[
        df_data["experiment_group"] == "control",
        metric
    ].dropna()

    difference = treatment.mean() - control.mean()

    variance_t = treatment.var(ddof=1)
    variance_c = control.var(ddof=1)

    se = np.sqrt(
        variance_t / len(treatment)
        + variance_c / len(control)
    )

    df = (
        (variance_t / len(treatment) + variance_c / len(control)) ** 2
        /
        (
            (variance_t / len(treatment)) ** 2 / (len(treatment) - 1)
            +
            (variance_c / len(control)) ** 2 / (len(control) - 1)
        )
    )

    critical_value = stats.t.ppf(0.975, df)

    lower = difference - critical_value * se
    upper = difference + critical_value * se

    print(f"\nMetric: {metric}")
    print(f"Treatment mean: {treatment.mean():.4f}")
    print(f"Control mean: {control.mean():.4f}")
    print(f"Difference: {difference:.4f}")
    print(f"95% CI: ({lower:.4f}, {upper:.4f})")