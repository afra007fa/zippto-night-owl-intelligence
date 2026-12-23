# Analysis Methodology
## Zippto Night Owl Intelligence
### Nighttime Business Performance & Customer Intelligence

## 1. Project Overview

Zippto Night Owl Intelligence is a data analytics project designed to evaluate nighttime business performance, understand customer behaviour, measure promotional effectiveness, forecast demand and identify growth opportunities.

The analysis covers four cities:

- Bengaluru
- Mumbai
- Gurugram
- Hyderabad

The full dataset covers **August 3 to November 22, 2026**.

The nighttime delivery window is defined as **00:00–04:00 IST**, covering hours 00:00, 01:00, 02:00 and 03:00.

The nighttime service launch date is **September 28, 2026**. Post-launch nighttime performance is evaluated from September 28 through November 22, 2026, inclusive.

## 2. Data Preparation

Raw datasets were processed using Python and Pandas.

The preparation workflow included:

1. Removing duplicate records.
2. Excluding test orders.
3. Separating delivered, cancelled and refunded transactions.
4. Converting legacy UTC timestamps to IST while preserving timestamps already recorded in IST.
5. Standardizing city names.
6. Creating customer, date, hour and daypart attributes.
7. Linking refund transactions to their original orders.
8. Generating validated processed datasets.

Delivered orders are used for order-volume and delivery-performance metrics. Cancelled and test orders are excluded from delivered-order analysis.

Refund transactions are maintained separately and linked to their original orders. For post-launch refund analysis, refunds are attributed to the original order date and original order city rather than the date on which the refund was processed.

The cleaning workflow is implemented in `src/clean_data.py`.

## 3. Business Metrics Analysis

Business metrics were calculated using the cleaned datasets.

Key measures include:

- Total delivered orders
- Gross and net GMV
- Average order value (AOV)
- Nighttime order share
- On-time delivery rate
- Refund rate
- Contribution margin
- Contribution per order
- Customer repeat rate

### Financial Assumptions

The contribution analysis uses the following assumptions:

| Cost Component | Assumption |
|---|---:|
| Gross margin | 22% |
| Packaging cost | ₹7 per order |
| Rider cost (00:00–04:00) | ₹58 per order |
| Rider cost (04:00–06:00) | ₹42 per order |
| Rider cost (06:00–22:00) | ₹34 per order |
| Rider cost (22:00–24:00) | ₹42 per order |
| Night store fixed cost | ₹2,300 per store per night |

The gross-margin assumption is applied to merchandise value after discounts. Delivery fee revenue is included in the contribution calculation, while rider costs, packaging costs and applicable nighttime fixed store costs are treated as operating costs.

Refunds are separately tracked and reflected in net GMV and refund analysis. Refunds are attributed to the original order for post-launch reporting.

These figures are analytical assumptions rather than independently verified accounting costs. Contribution margin should therefore be interpreted as an estimate based on the specified cost model.

### Nighttime Fixed-Cost Allocation

The post-launch analysis covers:

- Night-enabled stores: 16
- Calendar nights: 56
- Total store-nights: 896
- Fixed cost per store per night: ₹2,300
- Total nighttime fixed store costs: ₹20,60,800

The store-night calculation uses the period September 28 to November 22, 2026, inclusive.

All 896 expected store-nights are accounted for, with no zero-order store-nights or unallocated fixed costs in the final audit.

## 4. Customer Intelligence Analysis

Customer-level metrics were calculated using purchasing history and net customer spend.

Customers were classified into four segments:

- **High Value:** Top 20% of purchasing customers by net spend.
- **Medium Value:** Middle 60%.
- **Low Value:** Bottom 20%.
- **No Purchase:** Customers without a recorded purchase.

Additional analysis examined:

- Daytime and nighttime purchasing behaviour.
- Cross-shopping between day and night.
- Repeat purchase rates.
- Customer spending patterns.
- City-level customer distribution.
- Monthly first-purchase cohorts.

The monthly retention analysis uses the first observed purchase month, not the customer signup month. November represents a partial observation period through November 22.

Retention can increase in later observed months when customers who were inactive in an earlier month return to purchase. Consequently, the cohort analysis should not be interpreted as a strictly declining survival curve.

**Spending calculation limitation:** The daytime behaviour analysis does not consistently deduct discounts from customer spend. Its spending figures should therefore be treated as approximate pre-discount measures rather than exact net customer spend.

## 5. Experiment Analysis

The project evaluates a free-delivery experiment using two assigned groups:

- Control group
- Free-delivery treatment group

The analysis compares:

- Conversion rate
- Orders per assigned user
- Average order value
- GMV per assigned user
- Contribution per assigned user

The analysis distinguishes between increased customer activity and improved profitability.

### Statistical Testing

The following methods were used:

- Chi-square test for randomization balance across cities.
- Two-proportion z-test for conversion-rate comparison.
- Welch's t-test for customer-level order, GMV and contribution comparisons.
- 95% confidence intervals for conversion rates and contribution differences.

A p-value below 0.05 is treated as statistically significant.

Customer-level comparisons use assigned users as the analysis unit. Statistical results should be interpreted in light of the experiment design and the assumptions of the selected tests.

A statistically significant increase in orders or GMV does not automatically establish an improvement in contribution or overall business profitability.

## 6. Demand Forecasting

Daily delivered orders were aggregated to create a time-series dataset.

A Random Forest Regressor was used for demand forecasting.

### Model Evaluation

The data was divided chronologically:

- Training period: 84 days.
- Testing period: 21 days.

The model was evaluated using:

**Mean Absolute Error (MAE):** Measures average absolute prediction error.

**Root Mean Squared Error (RMSE):** Penalizes larger prediction errors more heavily.

**Weighted Absolute Percentage Error (WAPE):** Measures total absolute prediction error relative to total actual demand.

The model generated a seven-day historical forecast for November 23–29, 2026, using observations ending November 22, 2026.

These predictions are historical outputs generated from the available challenge dataset. They are not current operational forecasts and should not be used as live demand estimates.

## 7. Business Opportunity Analysis

The project combines business metrics, customer intelligence, experiment results and demand patterns to identify opportunities.

The analysis focuses on:

1. Converting selected daytime-only customers into nighttime customers.
2. Improving nighttime customer retention.
3. Protecting high-value customers.
4. Optimizing city-level operations.
5. Reducing promotional spending that negatively affects contribution.
6. Improving rider and inventory planning using demand patterns.

Recommendations are intended to be validated through controlled experiments and ongoing performance monitoring.

## 8. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Pandas | Data manipulation and analysis |
| NumPy | Numerical operations |
| DuckDB | Analytical data processing |
| Scikit-learn | Machine learning and forecasting |
| SciPy | Statistical testing |
| Streamlit | Interactive dashboard |
| Plotly | Interactive visualizations |
| Matplotlib | Supporting visualizations |
| Git & GitHub | Version control and project submission |

## 9. Project Workflow

The project follows this sequence:

1. Data cleaning and quality validation.
2. Business metrics calculation.
3. Experiment analysis.
4. Customer intelligence and demand forecasting.
5. Business insights and opportunity identification.
6. Interactive dashboard development.
7. Business reporting and documentation.
8. Final audit and project validation.

## 10. Limitations

- Financial outputs depend on the stated cost and margin assumptions and are not independently verified accounting results.
- Historical customer behaviour does not guarantee future behaviour.
- The daytime behaviour spending analysis does not consistently deduct discounts, so those figures are approximate.
- Monthly retention cohorts use first observed purchase month rather than signup month.
- November retention figures cover only the period through November 22.
- The forecasting model was evaluated on a limited historical observation period.
- The seven-day forecast is based on November 2026 data and is not a current forecast.
- Statistical significance does not automatically establish business profitability.
- Experiment conclusions depend on the assignment design and statistical assumptions.
- Business recommendations require further validation using updated operational data and controlled experiments.

## 11. Conclusion

Zippto Night Owl Intelligence combines data cleaning, business analytics, statistical experimentation, customer segmentation and machine learning to evaluate nighttime delivery performance.

The methodology emphasizes reliable data preparation, transparent financial assumptions, correct refund attribution, measurable business outcomes and evidence-based recommendations.

The ultimate objective is to help Zippto identify sustainable growth opportunities while improving nighttime operational efficiency and contribution margin.

---

*Prepared as part of the Zippto Night Owl Intelligence Data Analytics Project.*