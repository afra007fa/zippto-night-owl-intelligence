# Final Project Audit
## Zippto Night Owl Intelligence

**Project:** Zippto Night Owl Intelligence
**Prepared by:** Fathima Afra M J
**Audit date:** 24 December 2026
**Analysis period:** 3 August â€“ 22 November 2026
**Nighttime window:** 00:00â€“04:00 IST
**Cities:** Bengaluru, Mumbai, Gurugram and Hyderabad

---

## 1. Audit Overview

This document consolidates the final verification of the Zippto Night Owl Intelligence project.

The audit covers data preparation, business metrics, customer intelligence, promotional experiment analysis, demand forecasting, dashboard functionality, automated testing and documentation.

The objective is to ensure that the project outputs are consistent, reproducible and suitable for business review.

## 2. Data Quality and Cleaning

The cleaning workflow is implemented in `src/clean_data.py`.

| Data quality measure | Result |
|---|---:|
| Raw records | 340,249 |
| Duplicate records removed | 3,702 |
| Test orders excluded | 900 |
| Cancelled orders excluded | 8,661 |
| Delivered orders | 316,981 |
| Refund transactions | 10,005 |

Additional validation:
- City names were standardized across the four target cities.
- Timestamps were converted to Indian Standard Time.
- Order-level time features were created.
- Refund records were checked for unmatched references.
- No unmatched refund records were reported.
- No duplicate refund IDs were reported.
- No missing original order dates or cities were reported in the refund validation.
- Nighttime store-cost allocation was checked across 896 store-nights.
- No zero-order store-nights or unallocated fixed costs were reported.

**Reconciliation note:** The final delivered-order count must be interpreted alongside the separate refund dataset and the exclusion rules. Refund transactions should not be treated as cancelled orders. The raw-record reconciliation should explicitly state whether refund records were included in the original 340,249 records.

## 3. Business Metrics Validation

The business metrics analysis evaluated order volume, average order value, contribution, refunds and day-versus-night performance.

| Metric | Daytime | Nighttime |
|---|---:|---:|
| Average order value | â‚¹575.30 | â‚¹475.08 |
| Contribution per order | â‚¹94.88 | -â‚¹24.36 |
| Refund rate | 1.81% | 2.72% |
| Repeat rate | 91.63% | 85.72% |

Key findings:
- Nighttime orders represented 16.89% of delivered orders.
- Post-launch nighttime delivered orders totalled 29,343.
- Nighttime contribution margin was approximately -5.13% of gross GMV.
- Estimated total nighttime contribution was approximately -â‚¹7.15 lakh.
- Nighttime performance varied significantly across cities.

### City-level nighttime contribution per order

| City | Contribution per order |
|---|---:|
| Bengaluru | -â‚¹4.69 |
| Mumbai | -â‚¹12.34 |
| Gurugram | -â‚¹53.49 |
| Hyderabad | -â‚¹54.67 |

These results indicate that nighttime demand exists, but the economics require improvement before aggressive expansion.

## 4. Customer Intelligence

Customer intelligence analysis covered 42,000 customers.

| Metric | Result |
|---|---:|
| Total customers | 42,000 |
| Customers who purchased | 40,334 |
| Customers without purchases | 1,666 |
| Nighttime customers | 8,968 |
| Night-only customers | 485 |
| Day-and-night customers | 8,483 |
| High-value customers | 8,067 |
| Cross-shopping rate | 94.59% |
| Overall repeat rate | 93.25% |

Key findings:
- Most nighttime customers also purchased during daytime.
- Night-only customers represented a relatively small segment.
- Existing customers provide an opportunity for targeted nighttime engagement.
- High-value customers represent an important segment for retention strategies.

Customer segments are descriptive analytical groups and should not be interpreted as predicted lifetime value.

## 5. Promotional Experiment Audit

The experiment compared free-delivery treatment customers with a control group.

| Experiment group | Customers |
|---|---:|
| Free delivery | 21,098 |
| Control | 20,902 |
| Total | 42,000 |

Randomization balance across cities was checked. The reported city-distribution balance test produced a p-value of 0.492489.

### Experiment findings

| Metric | Result |
|---|---:|
| Conversion relative lift | +1.67% |
| Conversion significance p-value | 0.3773 |
| Orders per user lift | +14.85% |
| GMV per user lift | +15.10% |
| Contribution per user change | -33.13% |

The confidence interval for the contribution-per-user difference was approximately -â‚¹14.35 to -â‚¹11.12.

**Interpretation:** Free delivery increased ordering activity and customer spending, but reduced contribution per user. The conversion improvement was not statistically significant at the conventional 5% level.

Universal free delivery is therefore not supported by the experiment's contribution results.

## 6. Demand Forecasting Audit

The demand forecasting workflow used historical daily order data.

| Forecast evaluation measure | Result |
|---|---:|
| Historical observations | 112 days |
| Total orders in analysis period | 316,981 |
| Average daily orders | 2,830.19 |
| Training observations | 84 |
| Test observations | 21 |
| MAE | 47.78 |
| RMSE | 57.28 |
| WAPE | 1.55% |

The generated forecast covers 23â€“29 November 2026.

**Important limitation:** These forecast dates are historical relative to the audit date. The output represents a historical forecast exercise, not a live forecast.

The evaluation may be optimistic because lag features during the test period use observed values, whereas a recursive multi-day forecast would depend on previously predicted values.

## 7. Financial Assumptions and Limitations

The financial analysis uses analytical assumptions, including:
- Gross margin assumption of 22%.
- Packaging cost assumption of â‚¹7 per order.
- Rider costs that vary by hour.
- Nighttime fixed store cost of â‚¹2,300 per store per night.
- 16 nighttime-enabled stores.

The estimated nighttime fixed store cost is â‚¹20,60,800 across 896 store-nights.

These are modelling assumptions, not independently verified company financial disclosures.

Actual profitability may differ because of unobserved operating costs, incentives, staffing, taxes and other financial factors.

## 8. Dashboard and Deployment Verification

The Streamlit dashboard was deployed through Streamlit Community Cloud.

Verification performed:
- Dashboard opened successfully.
- Dashboard was tested in a desktop browser.
- Mobile layout was checked.
- Incognito access was tested.
- Login was not required for public access.
- Dashboard filters were tested.
- Required aggregate CSV datasets were added to the repository to support deployment.

The dashboard presents business performance, customer intelligence, experiment findings, demand forecasting and related business insights.

The public dashboard should be checked again after any future deployment changes.

## 9. Automated Testing

The project test suite was executed using:

`python -m pytest -v`

**Result: 12 tests passed.**

The tests cover selected data-cleaning and validation functions.

Passing automated tests do not guarantee that every analytical assumption or business interpretation is correct. Outputs should also be reviewed against the source data and methodology.

## 10. Reproducibility and Project Structure

The analysis is organized into separate Python modules under `src/`.

The main workflows include:

- `src/clean_data.py`
- `src/metrics.py`
- `src/experiment.py`
- `src/confidence_intervals.py`
- `src/customer_intelligence.py`
- `src/daytime_behavior.py`
- `src/customer_retention.py`
- `src/demand_forecasting.py`
- `src/business_insights.py`

The project also contains:
- `dashboard/` for the Streamlit application.
- `tests/` for automated tests.
- `reports/` for generated analytical summaries and the CFO memo.
- `docs/` for project documentation.
- `sql/` for SQL analysis.
- `requirements.txt` for dependencies.

Raw and sensitive row-level datasets should not be unnecessarily committed to the public repository. The dashboard uses the required aggregate outputs.

## 11. Final Business Assessment

The analysis identifies meaningful nighttime customer demand, but nighttime economics are weaker than daytime economics.

The experiment also demonstrates that increasing orders through free delivery does not necessarily improve profitability.

Recommended priorities:

1. Improve nighttime contribution per order.
2. Investigate high-cost nighttime operations, particularly in Gurugram and Hyderabad.
3. Focus on existing customers and targeted engagement.
4. Avoid universal free-delivery promotions without contribution safeguards.
5. Monitor refund rates, average order value and contribution together.
6. Evaluate expansion only after unit economics improve.

## 12. Final Audit Conclusion

The project includes a complete analytical workflow covering data cleaning, business performance, customer intelligence, promotional experimentation, demand forecasting and dashboard presentation.

The automated test suite passed all 12 tests, and the deployed dashboard was successfully accessed and tested.

The findings consistently indicate that nighttime demand is present, but profitability remains the central business challenge.

The project is suitable for final review subject to the documented limitations and final reconciliation of the raw-record and refund counts.

---

**Prepared by:**
Fathima Afra M J
**Project:** Zippto Night Owl Intelligence
