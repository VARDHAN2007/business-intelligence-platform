# Business Intelligence & Analytics Platform

A professional, interactive Business Intelligence & Analytics Platform built with Python and Streamlit. It transforms raw business datasets into executive KPIs, automated exploratory data analysis, sales & revenue insights, Scikit-learn predictive models, rule-based business recommendations, and downloadable PDF/CSV/Markdown reports.

---

## Project Objectives

- Enable non-technical and technical users to upload CSV/Excel business data and immediately explore performance without writing code.
- Provide automated data validation, duplicate removal, and missing-value handling.
- Deliver interactive visualisations for revenue, profit, category performance, and product rankings.
- Offer transparent, beginner-friendly machine learning predictions (Sales Prediction, Revenue Forecasting, Profit Prediction) with honest evaluation metrics (`MAE`, `MSE`, `R²`) and data-sufficiency checks.
- Generate rule-based business insights and exportable executive reports without requiring paid APIs or external LLM keys.

---

## Features

1. **Executive Dashboard**: 3D-inspired KPI cards (Total Revenue, Total Sales, Total Profit, Average Order Value, Customer Count), interactive filters, and performance overview charts.
2. **Data Upload & Management**: Upload `.csv` or `.xlsx`/`.xls` files, inspect schema/types/missing values, remove duplicates, handle missing data (`drop`, `median/mode`, `zero`), or load the built-in 750-record sample dataset.
3. **Exploratory Data Analysis (EDA)**: Descriptive statistics, Revenue/Profit histograms with box plots, Revenue vs. Profit scatter plot, Seaborn correlation heatmap, missing value analysis, and categorical breakdowns.
4. **Sales & Revenue Analysis**: Monthly revenue and unit sales trends (with MoM growth %), category profitability, full product revenue rankings, and Top-N vs. Low-N product comparisons.
5. **Predictive Analytics**: Scikit-learn `LinearRegression` and `RandomForestRegressor` models for order-level Sales Prediction, Monthly Revenue Forecasting (1–12 months ahead), and Business Performance (Profit) Prediction.
6. **Business Insights Agent**: Deterministic rule-based engine identifying top revenue drivers, low-margin categories, declining/growing trends, monthly anomalies, and actionable recommendations.
7. **Reports & Exports**: Filter datasets and download **Filtered CSV**, **Analysis Summary (Markdown)**, and **Executive Performance Report (PDF)**.

---

## Technology Stack

- **Python** `3.12+`
- **Streamlit** — Interactive web dashboard and top-bar navigation
- **Pandas & NumPy** — Data processing and numerical calculations
- **Scikit-learn** — Regression models (`LinearRegression`, `RandomForestRegressor`) and metrics (`MAE`, `MSE`, `R²`)
- **Plotly** — Interactive charts and hover tooltips
- **Matplotlib & Seaborn** — Correlation heatmap visualisation
- **OpenPyXL** — Excel (`.xlsx`) file ingestion
- **FPDF2** — Executive PDF report generation
- **Pytest** — Automated unit testing

---

## Project Folder Structure

```text
business_intelligence_platform/
│
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── SECURITY_AUDIT_REPORT.md
├── SECURITY_CHECKLIST.md
│
├── .streamlit/
│   └── config.toml
│
├── data/
│   └── sample_business_data.csv
│
├── modules/
│   ├── __init__.py
│   ├── data_processing.py
│   ├── exploratory_analysis.py
│   ├── sales_analysis.py
│   ├── predictive_analytics.py
│   └── business_insights.py
│
├── components/
│   ├── __init__.py
│   ├── dashboard.py
│   ├── charts.py
│   └── report_generator.py
│
├── assets/
│   └── style.css
│
└── tests/
    ├── __init__.py
    ├── test_data_processing.py
    ├── test_predictive_analytics.py
    ├── test_business_insights.py
    ├── test_analytics_and_reports.py
    ├── test_comprehensive_functional.py
    └── test_security.py
```

---

## Installation Instructions

1. Navigate to the project folder:
   ```bash
   cd business_intelligence_platform
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## Execution Instructions

Run the Streamlit application:
```bash
streamlit run app.py
```

Run the automated test suite:
```bash
pytest -v
```

---

## Sample Dataset Information

The built-in dataset (`data/sample_business_data.csv`) contains **750 synthetic business order records** spanning 18 months (`2024-01-01` to `2025-06-30`) across 4 categories (`Electronics`, `Furniture`, `Office Supplies`, `Software`), 12 products, 4 regions (`North`, `South`, `East`, `West`), and 179 unique customers.

Columns: `Order ID`, `Order Date`, `Customer ID`, `Product Name`, `Category`, `Quantity`, `Unit Price`, `Revenue`, `Cost`, `Profit`, `Region`.

---

## Screenshots

*(Add screenshots of the Dashboard, EDA, Predictive Analytics, and Reports views here after running `streamlit run app.py`.)*

---

## Security Information

- **Local Processing & Data Privacy:** All uploaded datasets are processed strictly in memory (`st.session_state`) and are never persisted to disk, logged, or sent to external APIs.
- **Upload & Export Protections:** File uploads enforce an extension allowlist (`.csv`, `.xlsx`, `.xls`), a 25 MB size limit, and path-traversal filename normalization. Header rendering escapes HTML characters, and CSV exports neutralize formula injection (`=`, `+`, `-`, `@`, `\t`, `\r`).
- **Audits:** See [SECURITY_AUDIT_REPORT.md](SECURITY_AUDIT_REPORT.md) and [SECURITY_CHECKLIST.md](SECURITY_CHECKLIST.md) for full details.
- **Limitation:** Built-in user authentication is not implemented; place the app behind an authenticating reverse proxy before exposing it on an untrusted network.

---

## Future Improvements

- Multi-period year-over-year (YoY) comparison views.
- Customer segmentation (RFM / K-Means clustering) tab.
- Automated column-mapping wizard for arbitrary CSV schemas.
- Scheduled email/Slack report delivery.
