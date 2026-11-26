# Customer Engagement & Product Utilization Analytics for Retention Strategy

> **Author:** Tej Patel
> **Project:** Customer Engagement & Product Utilization Analytics for Retention Strategy
> **Suggested repository name:** `customer-engagement-retention-analytics`
> *(alternatives: `bank-engagement-product-utilization-retention`, `engagement-driven-churn-analytics`)*

An end-to-end analytics project (EDA → KPIs → statistical validation → Streamlit dashboard → research paper → executive summary) that
reframes bank customer churn from a **behavioural and relationship-strength perspective** instead of a purely demographic one.

---

## 1. Background & Problem

Banks increasingly recognise that customer behaviour and engagement, not just demographics, determine long-term retention. Customers may look
financially strong (high balance or salary) but still churn because of **low engagement**, **limited product adoption** or **weak relationship depth**.

Despite having the data, banks often lack:

- Quantitative insight into **which behaviours drive retention**
- Clarity on whether **product depth reduces churn**
- Evidence on whether **high balances alone ensure loyalty**

## 2. Objectives

| Primary | Secondary |
|---|---|
| Evaluate the relationship between engagement and churn | Support engagement-driven retention strategies |
| Measure retention impact of product count and product mix | Improve product bundling decisions |
| Identify disengaged yet high-value customers | Reduce silent churn among premium customers |

## 3. Dataset

`data/European_Bank.csv` — 10,000 customers across France, Spain and Germany.

| Column | Description |
|---|---|
| CustomerId | Unique customer identifier |
| Surname | Customer surname |
| CreditScore | Customer creditworthiness |
| Geography | France, Spain, Germany |
| Gender | Male / Female |
| Age | Customer age |
| Tenure | Years with the bank |
| Balance | Account balance |
| NumOfProducts | Number of bank products |
| HasCrCard | Credit card ownership |
| IsActiveMember | Activity indicator |
| EstimatedSalary | Estimated annual salary |
| Exited | Churn indicator (target) |

## 4. Analytical methodology (step by step)

| # | Step | Implemented in |
|---|---|---|
| 1 | **Data ingestion & validation** — load, validate engagement/product fields, binary consistency, churn-label accuracy (16 automated checks) | `src/data_loader.py` |
| 2 | **Engagement classification** — Active Engaged · Inactive Disengaged · Active Low-Product · Inactive High-Balance | `src/engagement.py` |
| 3 | **Product utilization analysis** — churn by #products, single vs multi-product, product depth vs churn | `src/analysis.py`, `src/kpis.py` |
| 4 | **Financial commitment vs engagement** — balance × activity, salary–balance mismatch, at-risk premium customers | `src/analysis.py` |
| 5 | **Retention strength assessment** — sticky-customer profile, churn stability across tiers, engagement thresholds | `src/engagement.py`, `src/analysis.py` |
| 6 | **Statistical validation** — chi-square / Mann-Whitney, logistic regression, cross-validated AUC | `src/analysis.py` |

### Engagement profiles (mutually exclusive)

| Profile | Rule |
|---|---|
| Active Engaged | `IsActiveMember = 1` and `NumOfProducts ≥ 2` |
| Active Low-Product | `IsActiveMember = 1` and `NumOfProducts = 1` |
| Inactive High-Balance | `IsActiveMember = 0` and `Balance ≥ high-balance threshold` (default: top quartile, ≈ €127.6k) |
| Inactive Disengaged | `IsActiveMember = 0` and `Balance < threshold` |

### Key Performance Indicators

| KPI | Definition |
|---|---|
| **Engagement Retention Ratio** | Inactive churn ÷ active churn |
| **Product Depth Index** | Retention of each product-count group ÷ portfolio retention |
| **High-Balance Disengagement Rate** | Share of high-balance customers who are inactive (and how many churn) |
| **Credit Card Stickiness Score** | Retention(card holders) ÷ Retention(non-holders) |
| **Relationship Strength Index (RSI)** | 0–100 composite: 40% activity + 30% product depth + 20% tenure + 10% credit card |

## 5. Headline results

| Finding | Result |
|---|---|
| Overall churn | **20.4%** |
| Active vs inactive churn | **14.3%** vs **26.9%** (1.88× — Engagement Retention Ratio) |
| Most vulnerable profile | Inactive High-Balance: **30.5%** churn; Active Engaged: **9.7%** |
| Product depth | 1 product **27.7%** · 2 products **7.6%** · 3 products **82.7%** · 4 products **100%** — *non-linear: the second product helps, 3+ is a red flag* |
| High-balance loyalty | **49.9%** of high-balance customers are inactive; they churn at 30.5% vs 16.9% for active ones |
| At-risk premium customers still on the books | **867** customers · ≈ **€128.8M** balances |
| Credit card stickiness | **1.008** — no meaningful retention effect |
| RSI validation | Churn falls from **73.5%** (weak) to **11.5%** (very strong) |
| Behaviour vs demographics (5-fold CV AUC) | Behaviour **0.777** · Demographics **0.776** · Combined **0.866** |

> **Honest take-away:** engagement and product depth are strong, statistically significant churn drivers, and high balance alone does *not* ensure loyalty.
> But age and geography are equally predictive, and the best strategy combines behavioural and demographic signals.

## 6. Streamlit web application

```bash
streamlit run app.py
```

**Core modules** (sidebar navigation)

1. Overview & Data Validation — KPI scorecard
2. **Engagement vs churn overview**
3. **Product utilization impact analysis**
4. **High-value disengaged customer detector** (with downloadable at-risk list)
5. **Retention strength scoring panels** (includes a single-customer RSI calculator)
6. Statistical Drivers — significance tests, logistic regression, AUC comparison
7. Data Explorer

**User capabilities (sidebar filters):** engagement filters (profile, active/inactive) · **product count sliders** · **balance and salary thresholds**
(plus geography and gender filters).

## 7. Deliverables

| Deliverable | Location |
|---|---|
| Research paper (EDA, insights, recommendations) | `reports/Research_Paper_Customer_Engagement_Retention.docx` |
| Streamlit dashboard (live analytics) | `app.py` |
| Executive summary for government stakeholders | `reports/Executive_Summary_Government_Stakeholders.docx` |
| Figures / result tables / raw results | `reports/figures/`, `reports/tables/`, `reports/results.json` |

## 8. Project structure

```
customer-engagement-retention-analytics/
├── app.py                      # Streamlit dashboard
├── data/European_Bank.csv      # dataset
├── src/
│   ├── data_loader.py          # ingestion & validation
│   ├── engagement.py           # profiles, RSI, derived features
│   ├── kpis.py                 # the 5 KPIs
│   └── analysis.py             # product, financial, retention & statistical analysis
├── scripts/
│   ├── run_analysis.py         # full pipeline → figures, tables, results.json
│   └── build_reports.py        # builds research paper + executive summary (.docx)
├── tests/test_pipeline.py      # pytest suite
├── reports/                    # papers, figures, tables
├── .streamlit/config.toml
├── requirements.txt
└── LICENSE
```

## 9. Quick start

```bash
git clone https://github.com/<your-username>/customer-engagement-retention-analytics.git
cd customer-engagement-retention-analytics
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scripts/run_analysis.py      # regenerate figures, tables, results.json
python scripts/build_reports.py     # regenerate the .docx reports
pytest -q                           # run tests
streamlit run app.py                # launch the dashboard
```

## 10. Limitations

- Cross-sectional snapshot → associations, not proven causation; pilot interventions before scaling.
- 3- and 4-product groups are small (n = 326).
- RSI weights are expert-defined and its product component is derived from observed retention (in-sample).
- `IsActiveMember` timing relative to churn is unknown (possible reverse causality).

## 11. Author

**Tej Patel** · Customer Engagement & Product Utilization Analytics for Retention Strategy

Released under the MIT License.
