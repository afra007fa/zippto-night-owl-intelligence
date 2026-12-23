# Data Quality Documentation
## Zippto Night Owl Intelligence

### 1. Overview

This document describes the data cleaning, validation and quality-control procedures applied during the Zippto Night Owl Intelligence project.

The objective was to transform the raw challenge datasets into reliable, analysis-ready datasets for business metrics, customer intelligence, experiment analysis and demand forecasting.

The cleaning workflow is implemented in `src/clean_data.py`.

### 2. Data Sources

The project uses the following datasets:

- Orders
- Customers
- Stores
- Riders
- Experiment assignments
- Refund transactions

Raw datasets were retained separately from processed datasets to preserve the original source data and support reproducibility.

### 3. Data Cleaning Procedures

The following procedures were implemented in `src/clean_data.py`.

**Duplicate Removal**
- Identified and removed duplicate order records.
- Removed 3,702 duplicate rows.

**Test Order Removal**
- Identified and excluded 900 test orders from business analysis.

**Order Status Validation**
- Retained delivered orders for delivered-order performance analysis.
- Excluded 8,661 cancelled orders from delivered-order metrics.
- Kept non-delivered transactions separate from delivered-order analysis.

**Refund Validation**
- Separated 10,005 refund transactions from delivered-order records.
- Verified that all 10,005 refund transactions were linked to their original orders.
- Retained refund records in a separate processed dataset.
- Used original order information for refund attribution in post-launch analysis to avoid assigning refunds to the wrong reporting date or city.

**Timestamp Standardization**
- Converted legacy UTC timestamps into Indian Standard Time (IST).
- Treated application timestamps as IST.
- Created standardized date, hour and daypart fields.

**City Standardization**
- Standardized city names across datasets to ensure consistent city-level analysis.

### 4. Final Data Quality Results

| Data Quality Metric | Result |
|---|---:|
| Raw order records | 340,249 |
| Duplicate rows removed | 3,702 |
| Test orders excluded | 900 |
| Cancelled orders excluded | 8,661 |
| Refund transactions separated | 10,005 |
| Delivered orders retained | 316,981 |
| Refund transactions linked | 10,005 |

The final delivered-order dataset contains 316,981 records.

All 10,005 refund transactions were successfully linked to their original orders and retained separately.

### 5. Time-Based Data Validation

All time-based analysis uses Indian Standard Time (IST).

The nighttime definition is:

**Nighttime: 00:00–04:00 IST**, covering hours 0, 1, 2 and 3.

The cleaned dataset includes standardized fields such as:

- `order_hour_ist`
- `daypart`
- `order_date_ist`
- `since_launch`

These fields support consistent hourly, daily and launch-period analysis.

### 6. Analysis Period

The observed dataset covers **August 3 to November 22, 2026**.

The nighttime service launch date is **September 28, 2026**.

The analysis distinguishes between:

- **Full-period metrics:** August 3 to November 22, 2026.
- **Post-launch metrics:** September 28 to November 22, 2026, inclusive.

The post-launch period contains 56 calendar nights.

For nighttime fixed-cost allocation, the analysis uses:

| Validation Metric | Result |
|---|---:|
| Night-enabled stores | 16 |
| Post-launch calendar nights | 56 |
| Expected store-nights | 896 |
| Fixed cost per store per night | ₹2,300 |
| Total expected fixed store costs | ₹20,60,800 |
| Zero-order store-nights | 0 |
| Unallocated fixed costs | ₹0 |

This validation ensures that nighttime fixed costs are allocated across the correct reporting period rather than including dates outside the observed dataset.

### 7. Processed Data Outputs

The cleaning process generates the following files in `data/processed/`:

| File | Purpose |
|---|---|
| `cleaned_delivered_orders.csv` | Validated delivered-order records |
| `cleaned_customers.csv` | Cleaned customer records |
| `cleaned_stores.csv` | Cleaned store records |
| `cleaned_riders.csv` | Cleaned rider records |
| `cleaned_experiment_assignment.csv` | Validated experiment assignments |
| `cleaned_refunds.csv` | Validated refund transactions |
| `data_quality_report.json` | Data cleaning and quality summary |

### 8. Data Quality Controls

The project applies the following controls:

1. Duplicate records are removed before analysis.
2. Test orders are excluded from business metrics.
3. Cancelled orders are excluded from delivered-order performance analysis.
4. Refund transactions are separated and validated against original orders.
5. Timestamps are standardized to IST.
6. City names are normalized.
7. Nighttime classification uses a consistent four-hour window.
8. Full-period and post-launch reporting periods are distinguished.
9. Nighttime store-night counts and fixed-cost allocations are validated.

### 9. Limitations and Considerations

- The analysis depends on the accuracy and completeness of the supplied challenge datasets.
- Missing or invalid timestamps can affect time-based analysis.
- Refund transactions must remain separate from delivered-order counts to avoid double-counting.
- Refunds should be attributed to their original orders when evaluating the performance of the original order period.
- November 2026 represents a partial observation month, ending November 22.
- Data quality validation does not independently establish the accuracy of every original business record.
- The financial assumptions used in contribution analysis are analytical estimates, not independently verified accounting costs.

### 10. Conclusion

The data cleaning process produced 316,981 validated delivered-order records from 340,249 raw order records.

The workflow removed duplicate and test records, separated cancelled orders and refund transactions, validated refund links, standardized timestamps and normalized city names.

The resulting processed datasets provide a consistent foundation for business metrics, customer intelligence, statistical experimentation, demand forecasting and dashboard reporting.

These procedures improve the reliability, reproducibility and interpretability of the Zippto Night Owl Intelligence project.

---

*Prepared as part of the Zippto Night Owl Intelligence Data Analytics Project.*