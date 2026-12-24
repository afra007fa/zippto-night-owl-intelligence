# Zippto Night Owl Intelligence
## Final Project Audit

**Project:** Nighttime Business Performance & Customer Intelligence  
**Analysis Period:** August 3 – November 22, 2026  
**Nighttime Window:** 00:00–04:00 IST  
**Nighttime Launch Date:** September 28, 2026  
**Cities:** Bengaluru, Mumbai, Gurugram, Hyderabad

---

## 1. Audit Overview

This document summarizes the technical and analytical review of Zippto Night Owl Intelligence.

The project evaluates nighttime business performance, customer behaviour, promotional effectiveness, profitability, and demand forecasting through data analytics, statistical testing, machine learning, and an interactive Streamlit dashboard.

The audit covers data preparation, analytical calculations, financial assumptions, experiment methodology, forecasting, customer intelligence, dashboard presentation, documentation, and automated testing.

---

## 2. Data Quality and Cleaning

### Cleaning Summary

| Metric | Result |
|---|---:|
| Raw records | 340,249 |
| Duplicate records removed | 3,702 |
| Test orders excluded | 900 |
| Delivered orders | 316,981 |
| Refund transactions | 10,005 |
| Cancelled orders excluded | 8,661 |

### Validation Results

- City names standardized.
- Legacy UTC timestamps converted to IST.
- Application timestamps retained in IST.
- Duplicate delivered order IDs checked.
- Invalid and test records excluded from primary order analysis.
- Refund transactions linked to original orders.
- Refund attribution fields retained for daypart and launch-period analysis.

### Audit Assessment

The data cleaning workflow and its principal integrity checks were reviewed. Refund linkage and delivered-order counts were reconciled against the analytical outputs.

Additional automated edge-case testing remains a recommended improvement.

---

## 3. Business Metrics and Financial Analysis

The project compares daytime and nighttime order performance, revenue, delivery efficiency, refunds, and contribution margin.

### Key Findings

| Metric | Result |
|---|---:|
| Total delivered orders | 316,981 |
| Nighttime orders after launch | 29,343 |
| Nighttime order share | 16.89% |
| Daytime AOV | ₹575.30 |
| Nighttime AOV | ₹475.08 |
| Daytime CM per order | ₹94.88 |
| Nighttime CM per order | -₹24.36 |
| Nighttime CM percentage of gross GMV | -5.13% |
| Total nighttime contribution margin | Approximately -₹7.15 lakh |

### Store-Night Cost Audit

| Metric | Result |
|---|---:|
| Night-enabled stores | 16 |
| Nights observed after launch | 56 |
| Store-nights | 896 |
| Fixed store costs | ₹20,60,800 |
| Zero-order store-nights | 0 |
| Unallocated fixed costs | ₹0 |

### Audit Assessment

The contribution-margin calculations, nighttime cost allocation, and daypart metrics were reviewed.

Nighttime operations generate meaningful order volume but show negative contribution margin under the project's stated cost assumptions.

---

## 4. Customer Intelligence

The project evaluates customer spending, purchasing frequency, daypart behaviour, retention, and customer segments.

### Key Findings

| Metric | Result |
|---|---:|
| Registered customers | 42,000 |
| Purchasing customers | 40,334 |
| Nighttime customers | 8,968 |
| Day-and-night customers | 8,483 |
| Night-only customers | 485 |
| High-value customers | 8,067 |
| Overall repeat rate | 93.25% |
| Nighttime repeat rate | 85.72% |
| Daytime repeat rate | 91.63% |

### Audit Assessment

Customer aggregation, behavioural segmentation, and day/night classification were reviewed.

The corrected net-spend formula is:

**Net Spend = GMV − Discounts + Refunds + Delivery Fees**

Refund GMV is negative and is attributed to the original order's daypart.

Customer value segments represent observed spending rather than customer lifetime value or profitability.

Independent numerical reconciliation of all customer spending summaries remains a recommended final validation.

---

## 5. Experiment Analysis

The free-delivery experiment evaluates customer behaviour and financial impact.

### Experiment Population

| Group | Assigned Customers |
|---|---:|
| Control | 20,902 |
| Free Delivery | 21,098 |
| Total | 42,000 |

City distribution was balanced across groups, with a chi-square test p-value of 0.492489.

### Results

| Metric | Relative Change |
|---|---:|
| Conversion rate | +1.67% |
| Orders per assigned user | +14.85% |
| GMV per assigned user | +15.10% |
| Contribution per assigned user | -33.13% |

Conversion improvement was not statistically significant (p = 0.377279).

Contribution per assigned user decreased significantly, with a 95% confidence interval for the difference of approximately -₹14.35 to -₹11.12.

### Audit Assessment

The experiment's group sizes, customer-level metrics, statistical comparisons, and contribution impact were reviewed.

The results support avoiding universal free delivery under the current cost structure.

A limitation remains regarding the availability of exact experiment assignment and treatment exposure timestamps.

---

## 6. Demand Forecasting

A Random Forest regression model was developed to analyse daily demand and generate a seven-day forecast.

### Results

| Metric | Result |
|---|---:|
| Observed days | 112 |
| Total orders | 316,981 |
| Average daily orders | 2,830.19 |
| Training days | 84 |
| Testing days | 21 |
| MAE | 47.78 |
| RMSE | 57.28 |
| WAPE | 1.55% |

### Audit Assessment

The chronological training and testing split, city-level demand aggregation, and forecasting workflow were reviewed.

City averages were corrected to account for zero-order days using a complete city-date grid.

Forecast performance may be optimistic because historical lag values during the test period use actual observed demand, while future forecasts recursively use predictions.

The generated forecast dates are historical and should not be presented as a current operational forecast.

---

## 7. Dashboard and Business Insights

The Streamlit dashboard contains six sections:

1. Executive Overview
2. Business Metrics
3. Customer Intelligence
4. Experiment Analysis
5. Demand Forecasting
6. Business Insights

### Audit Assessment

Dashboard structure, key business indicators, financial summaries, experiment comparisons, forecasting presentation, and business recommendations were reviewed.

Recommendations are presented as analytical opportunities and hypotheses rather than guaranteed outcomes.

Final end-to-end dashboard verification remains part of the recommended submission checklist.

---

## 8. Automated Testing

The current automated test suite covers:

- City standardization
- Application timestamp conversion
- Legacy timestamp conversion
- Daypart feature generation
- Cleaned-order integrity
- Metrics output existence
- Delivered-order count
- City-level net GMV
- Negative nighttime contribution
- Store-night cost allocation
- Experiment output existence
- Experiment group population

### Latest Test Results

**12 tests passed in 2.25 seconds.**

### Recommended Improvements

- Add cleaning edge-case tests.
- Strengthen financial metric assertions.
- Add refund attribution checks.
- Add customer-level spending reconciliation tests.
- Add end-to-end pipeline validation.

---

## 9. Known Limitations

- Financial calculations depend on analytical assumptions rather than verified company financial disclosures.
- Customer value segments are spending-based.
- Experiment exposure chronology is not fully established by the available assignment data.
- Weekly experiment comparisons are descriptive.
- Forecast performance may be optimistic relative to recursive multi-step deployment.
- Forecast dates represent historical analysis.
- Automated tests cover important checks but do not yet provide comprehensive end-to-end validation.

---

## 10. Final Assessment

Zippto Night Owl Intelligence demonstrates a complete analytical workflow combining data cleaning, financial analysis, customer intelligence, statistical experimentation, demand forecasting, and business visualisation.

The major analytical corrections and source-code audits have been completed, and the current automated test suite passes.

### Overall Audit Status

| Area | Status |
|---|---|
| Data cleaning | Reviewed |
| Business metrics | Reviewed |
| Financial calculations | Reviewed |
| Experiment analysis | Reviewed |
| Customer intelligence | Reviewed |
| Demand forecasting | Reviewed |
| Dashboard | Reviewed |
| Documentation | Updated |
| Automated tests | 12 passed |
| Independent customer-spend reconciliation | Pending |
| Full pipeline verification | Pending |

**Conclusion:** The project is in a strong submission-ready state, subject to the remaining validation and verification tasks.

---

*Zippto Night Owl Intelligence — Turning nighttime delivery data into business decisions.*