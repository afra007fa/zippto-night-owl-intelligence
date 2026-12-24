# 🌙 Zippto Night Owl Intelligence

**🚀 Live Dashboard:** [Open Zippto Night Owl Intelligence](https://zippto-night-owl-intelligence-ghcbtxwgepuwfoivhh2iwb.streamlit.app/)

### Nighttime Business Performance & Customer Intelligence

An end-to-end data analytics project that evaluates nighttime grocery delivery performance, investigates customer behaviour, measures promotional effectiveness, forecasts demand, and identifies opportunities to improve business profitability.

---

## 1. Project Overview

Late-night delivery creates opportunities for grocery delivery businesses, but increased order volume does not necessarily translate into higher profitability.

**Zippto Night Owl Intelligence** analyses business performance across four Indian cities to understand whether nighttime operations are commercially sustainable.

The project combines data cleaning, exploratory analysis, financial metrics, customer segmentation, statistical experimentation, demand forecasting, and interactive visualisation to support data-driven business decisions.

### Business Objective

To evaluate nighttime business performance between 00:00 and 04:00 IST, identify operational and customer behaviour patterns, measure the impact of free delivery, and recommend strategies for sustainable growth.

---

## 2. Business Context

The analysis covers:

- Bengaluru
- Mumbai
- Gurugram
- Hyderabad

**Analysis period:** August 3 – November 22, 2026
**Nighttime window:** 00:00–04:00 IST
**Nighttime launch date:** September 28, 2026

The project evaluates both pre-launch and post-launch performance, with particular attention to nighttime contribution margin, customer retention, refunds, and promotional effectiveness.

---

## 3. Interactive Dashboard

The Streamlit dashboard contains six analytical sections.

### 1. Executive Overview

- Overall business performance
- Total delivered orders
- Nighttime order share
- Customer repeat rate
- Nighttime contribution margin per order

### 2. Business Metrics

- Daytime versus nighttime AOV
- On-time delivery performance
- Contribution margin analysis
- City-level financial performance
- Refund rates
- Store-night operating cost analysis

### 3. Customer Intelligence

- Customer segmentation
- High-value customer identification
- Daytime and nighttime purchasing behaviour
- Cross-shopping patterns
- Customer retention analysis

### 4. Experiment Analysis

- Control versus free-delivery experiment
- Conversion rate comparison
- Orders and GMV per assigned customer
- Contribution per assigned customer
- Statistical significance testing
- Confidence intervals and weekly trends

### 5. Demand Forecasting

- Daily demand analysis
- City-level demand patterns
- Hourly order distribution
- Random Forest forecasting model
- Seven-day demand forecast

### 6. Business Insights

- Customer growth opportunities
- High-value customer opportunities
- Nighttime customer behaviour
- City-level opportunities
- Data-driven business recommendations

---

## 4. Key Business Findings

### Nighttime Profitability

Nighttime operations generate demand but currently face a profitability challenge.

| Metric                               |      Result |
| ------------------------------------ | ----------: |
| Nighttime orders                     |      29,343 |
| Nighttime order share                |      16.89% |
| Nighttime AOV                        |     ₹475.08 |
| Daytime AOV                          |     ₹575.30 |
| Nighttime CM per order               |     -₹24.36 |
| Nighttime CM percentage of gross GMV |      -5.13% |
| Total nighttime contribution margin  | -₹7.15 lakh |
| Nighttime fixed store costs          | ₹20.61 lakh |

The findings suggest that nighttime operations require changes to pricing, delivery costs, and order economics before expansion.

### Customer Intelligence

| Metric                  | Result |
| ----------------------- | -----: |
| Total customers         | 42,000 |
| Nighttime customers     |  8,968 |
| Day-and-night customers |  8,483 |
| Night-only customers    |    485 |
| High-value customers    |  8,067 |
| Overall repeat rate     | 93.25% |
| Nighttime repeat rate   | 85.72% |

Most nighttime customers also purchase during daytime hours, indicating an opportunity to improve customer engagement across dayparts.

### Free-Delivery Experiment

The experiment evaluated free delivery against the control group.

| Metric                         | Relative change |
| ------------------------------ | --------------: |
| Conversion rate                |          +1.67% |
| Orders per assigned user       |         +14.85% |
| GMV per assigned user          |         +15.10% |
| Contribution per assigned user |         -33.13% |

The conversion improvement was not statistically significant (p = 0.3773).

However, the reduction in contribution per assigned customer was statistically significant.

**Business implication:** Universal free delivery is not recommended based on these results. Targeted promotions and minimum-basket incentives should be investigated instead.

### Demand Forecasting

A Random Forest regression model was developed using historical order data.

| Metric               |   Result |
| -------------------- | -------: |
| Observed days        |      112 |
| Total orders         |  316,981 |
| Average daily orders | 2,830.19 |
| Training days        |       84 |
| Testing days         |       21 |
| MAE                  |    47.78 |
| RMSE                 |    57.28 |
| WAPE                 |    1.55% |

The project also generates a seven-day forecast.

The forecast represents the historical analysis period and is not a current operational forecast.

---

## 5. Technology Stack

| Technology     | Purpose                           |
| -------------- | --------------------------------- |
| Python         | Core programming and analysis     |
| Pandas         | Data manipulation and aggregation |
| NumPy          | Numerical computation             |
| Scikit-learn   | Machine learning and forecasting  |
| SciPy          | Statistical testing               |
| Streamlit      | Interactive dashboard             |
| Plotly         | Interactive visualisations        |
| Matplotlib     | Data visualisation                |
| Pytest         | Automated testing                 |
| Git and GitHub | Version control                   |

---

## 6. Project Structure

```text
zippto-night-owl-intelligence/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── src/
│   ├── clean_data.py
│   ├── metrics.py
│   ├── experiment.py
│   ├── confidence_intervals.py
│   ├── customer_intelligence.py
│   ├── daytime_behavior.py
│   ├── customer_retention.py
│   ├── demand_forecasting.py
│   └── business_insights.py
│
├── dashboard/
│   └── app.py
│
├── tests/
│
├── reports/
│   └── cfo_memo.md
│
├── docs/
│
├── requirements.txt
├── README.md
└── .gitignore
```

---

## 7. Installation and Setup

### Prerequisites

- Python 3.11 or later
- Git
- pip

### Clone the repository

```bash
git clone https://github.com/afra007fa/zippto-night-owl-intelligence.git
```

```bash
cd zippto-night-owl-intelligence
```

### Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Run the analysis

Place the required source datasets in the expected input directory and run the analysis modules in dependency order.

```bash
python -m src.clean_data
python -m src.metrics
python -m src.experiment
python -m src.confidence_intervals
python -m src.customer_intelligence
python -m src.daytime_behavior
python -m src.customer_retention
python -m src.demand_forecasting
python -m src.business_insights
```

### Launch the dashboard

```bash
streamlit run dashboard/app.py
```

---

## 8. Methodology and Assumptions

The project uses the following analytical rules:

- The nighttime period is defined as 00:00–04:00 IST.
- The launch date is September 28, 2026.
- Delivered orders are used for primary order performance metrics.
- Duplicate and test orders are excluded.
- Refunds are attributed to their original orders rather than simply their refund transaction dates.
- Legacy UTC timestamps are converted to IST.
- Financial calculations include merchandise value, discounts, delivery fees, packaging costs, rider costs, and store operating costs.

### Contribution Margin Assumptions

| Component              |                 Assumption |
| ---------------------- | -------------------------: |
| Gross margin           |                        22% |
| Packaging cost         |               ₹7 per order |
| Rider cost             |             Varies by hour |
| Night store fixed cost | ₹2,300 per store per night |
| Night-enabled stores   |                         16 |

These are analytical assumptions used for the project, not verified company financial disclosures.

---

## 9. Limitations

- The analysis uses a defined historical dataset rather than a live production data feed.
- Financial outputs depend on the stated cost assumptions.
- Customer value segments are based on observed spending, not predicted lifetime value.
- Experiment results should be interpreted within the available assignment and exposure data.
- Weekly experiment trends are descriptive rather than separate formal significance tests.
- Forecast evaluation uses historical lag information and may be more optimistic than recursive multi-step forecasting performance.
- Forecast dates are historical and should not be interpreted as current demand predictions.

---

## 10. Business Recommendations

Based on the findings:

1. **Improve nighttime unit economics:** Reassess delivery fees, rider allocation, and operating costs.
2. **Avoid universal free delivery:** Explore targeted discounts and minimum-order thresholds.
3. **Strengthen customer retention:** Develop strategies to convert occasional nighttime buyers into repeat customers.
4. **Optimise city-level operations:** Investigate differences in contribution margin across cities.
5. **Use demand forecasts for planning:** Support staffing and inventory decisions with demand patterns.
6. **Monitor profitability alongside growth:** Track contribution margin rather than relying solely on order volume and GMV.

---

## 11. Project Outcome

Zippto Night Owl Intelligence demonstrates how data analytics, statistical experimentation, machine learning, and business intelligence can work together to evaluate a real-world business problem.

The project moves beyond descriptive reporting by connecting customer behaviour and operational performance with financial outcomes and actionable business recommendations.

**The central finding:** Nighttime demand presents a growth opportunity, but sustainable expansion requires improving unit economics rather than simply increasing order volume.

---

## 12. Author

**Fathima Afra M J**

GitHub: [https://github.com/afra007fa](https://github.com/afra007fa)

---

*Zippto Night Owl Intelligence — Turning nighttime delivery data into business decisions.*