# 🌙 Zippto Night Owl: Are Late-Night Orders Making or Losing Money?

**Data Analyst (Gen AI) – Round 2 Project**

An end-to-end data analytics project evaluating the profitability, customer behaviour, delivery performance, and business impact of Zippto's midnight-to-4 AM grocery delivery service.

## 📌 Project Overview

Zippto is a 10-minute grocery delivery platform that launched midnight-to-4 AM delivery across four cities.

The company introduced a free-delivery experiment for a randomly assigned half of its users.

This project investigates whether late-night deliveries generate sustainable business value or create financial losses.

### Business Objectives

- Evaluate night versus day order performance.
- Calculate contribution margin and unit economics.
- Identify profitable and loss-making cities.
- Analyse customer retention and repeat ordering.
- Evaluate the free-delivery experiment.
- Develop actionable recommendations for the CFO.

## 🛠️ Technology Stack

| Category | Tools |
|---|---|
| Programming | Python |
| Data Analysis | Pandas, NumPy |
| Visualisation | Matplotlib, Seaborn, Plotly |
| Database | SQL |
| Statistics | SciPy, Statsmodels |
| Dashboard | Streamlit |
| Development | Jupyter Notebook, VS Code |
| Version Control | Git, GitHub |
| AI Assistance | Generative AI tools |

## 📂 Project Structure

```text
zippto-night-owl-analysis/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── notebooks/
│   ├── 01_data_exploration.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── 03_unit_economics.ipynb
│   ├── 04_experiment_analysis.ipynb
│   └── 05_business_questions.ipynb
│
├── sql/
│   ├── 01_data_quality.sql
│   ├── 02_unit_economics.sql
│   ├── 03_business_questions.sql
│   └── 04_experiment_analysis.sql
│
├── dashboard/
│   └── app.py
│
├── reports/
│   ├── final_analysis.pdf
│   └── cfo_memo.pdf
│
├── requirements.txt
└── README.md
```

## 🧹 Data Quality and Cleaning

The dataset contains approximately 300,000 orders covering 16 weeks.

The data quality process will investigate:

1. Duplicate order records.
2. Inconsistent city spellings.
3. Mixed UTC and IST timestamps.
4. Refunds represented as negative rows.
5. Test orders.
6. Missing and invalid values.
7. Delivered versus non-delivered orders.

Every cleaning decision will include the affected row count, correction method, and before-and-after validation.

## 📊 Business Analysis

The project addresses all 12 business questions:

1. Total delivered orders after cleaning.
2. Net GMV by city since launch.
3. Percentage of night orders.
4. Average order value: night versus day.
5. On-time delivery percentage.
6. Contribution margin per order.
7. City with the most negative night contribution margin.
8. Night customer repeat rate.
9. Refund rate: night versus day.
10. Duplicate rows removed.
11. Raw records with UTC timestamps.
12. Free-delivery experiment versus control.

## 💰 Unit Economics

Contribution margin will be calculated using:

**Net Revenue = GMV − Refunds − Discounts**

**Contribution Margin = Net Revenue − Rider Cost − Packaging Cost − Night Store Cost**

The analysis will compare:

- Night versus day profitability.
- Contribution margin by city.
- Contribution margin by hour band.
- Store operating costs, including store-nights with zero orders.

## 🧪 Experiment Analysis

The free-delivery experiment will evaluate:

- Randomisation balance.
- Conversion rate.
- Orders per assigned user.
- Average order value.
- Contribution margin.
- Statistical significance.
- Confidence intervals.
- Weekly novelty and retention effects.

## 📈 Interactive Dashboard

The dashboard will provide:

- Total orders.
- GMV and net GMV.
- Average order value.
- Contribution margin per order.
- Customer repeat rate.
- On-time delivery percentage.

### Dashboard Filters

- City
- Hour band
- Week
- Experiment group

The dashboard will also support detailed order-level exploration.

## 🤖 AI-Assisted Analysis and Validation

Generative AI will assist with:

- SQL query development.
- Python code assistance.
- Exploratory data analysis.
- Statistical interpretation.
- Documentation.

All AI-assisted outputs will be independently checked against source data, calculations, and business logic.

Incorrect or misleading AI suggestions will be documented.

## 📑 Final Deliverables

- Data cleaning and validation notebook.
- SQL queries answering all 12 business questions.
- Unit economics analysis.
- Experiment evaluation.
- Interactive business dashboard.
- One-page CFO recommendation memo.
- Final analytical report.

## 🚀 Project Status

**Status:** In Progress – Round 2

**Submission Deadline:** 27 December 2026, 11:59 PM IST

**Candidate:** Tamilarasan
tamilarasan538@gmail.com

---

*This project aims to determine whether Zippto's late-night delivery strategy creates sustainable customer and financial value.*
