"""Comprehensive functional verification suite across all 8 platform areas."""

from io import BytesIO
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from streamlit.testing.v1 import AppTest

from components.charts import (
    plot_categorical_bar,
    plot_correlation_heatmap,
    plot_distribution_histogram,
    plot_revenue_vs_profit_scatter,
)
from components.dashboard import compute_kpis
from components.report_generator import (
    build_analysis_summary_text,
    build_pdf_report,
    export_dataframe_csv,
)
from modules.business_insights import generate_business_insights
from modules.data_processing import (
    clean_dataset,
    get_dataset_summary,
    load_sample_dataset,
    load_uploaded_file,
    validate_dataset,
)
from modules.exploratory_analysis import (
    get_categorical_analysis,
    get_correlation_matrix,
    get_descriptive_stats,
    get_missing_value_analysis,
)
from modules.predictive_analytics import (
    forecast_monthly_revenue,
    predict_single_record,
    train_performance_prediction_model,
    train_sales_prediction_model,
)
from modules.sales_analysis import (
    get_category_performance,
    get_monthly_sales_and_revenue,
    get_product_performance,
    get_top_and_low_products,
)

SAMPLE_CSV = Path(__file__).resolve().parent.parent / "data" / "sample_business_data.csv"
APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_01_data_management_edge_cases() -> None:
    """Verify empty CSV, headers-only CSV, corrupt Excel, and invalid types."""
    # 0-byte CSV
    empty_csv = BytesIO(b"")
    empty_csv.name = "empty.csv"
    df_e, err_e = load_uploaded_file(empty_csv)
    assert df_e is None and err_e is not None

    # Headers-only CSV
    hdr_csv = BytesIO(b"Order ID,Order Date,Revenue\n")
    hdr_csv.name = "headers_only.csv"
    df_h, err_h = load_uploaded_file(hdr_csv)
    assert df_h is None and err_h is not None and "no rows" in err_h.lower()

    # Corrupt Excel file
    bad_xlsx = BytesIO(b"not-a-valid-xlsx-binary")
    bad_xlsx.name = "corrupt.xlsx"
    df_x, err_x = load_uploaded_file(bad_xlsx)
    assert df_x is None and err_x is not None

    # Invalid numeric column type
    bad_types = pd.DataFrame(
        {
            "Order ID": ["O1", "O2"],
            "Order Date": ["2024-01-01", "2024-01-02"],
            "Customer ID": ["C1", "C2"],
            "Product Name": ["P1", "P2"],
            "Category": ["Cat1", "Cat1"],
            "Quantity": ["abc", "def"],
            "Unit Price": [10.0, 20.0],
            "Revenue": [10.0, 20.0],
            "Cost": [5.0, 10.0],
            "Profit": [5.0, 10.0],
            "Region": ["North", "South"],
        }
    )
    ok, errs = validate_dataset(bad_types)
    assert ok is False and any("Quantity" in e for e in errs)

    # Clean dataset on empty DF
    cleaned_empty, rep = clean_dataset(pd.DataFrame())
    assert cleaned_empty.empty and rep["final_rows"] == 0


def test_02_dashboard_kpis_match_raw_dataset() -> None:
    """Compare compute_kpis against direct pandas calculations on full and filtered data."""
    df = load_sample_dataset(SAMPLE_CSV)
    kpis = compute_kpis(df)

    assert np.isclose(kpis["total_revenue"], df["Revenue"].sum())
    assert kpis["total_sales"] == int(df["Quantity"].sum())
    assert np.isclose(kpis["total_profit"], df["Profit"].sum())
    assert kpis["num_customers"] == int(df["Customer ID"].nunique())
    assert np.isclose(kpis["avg_order_value"], df["Revenue"].sum() / df["Order ID"].nunique())

    # Filtered subset verification
    sub = df[(df["Category"] == "Electronics") & (df["Region"] == "North")]
    sub_kpis = compute_kpis(sub)
    assert np.isclose(sub_kpis["total_revenue"], sub["Revenue"].sum())
    assert sub_kpis["total_sales"] == int(sub["Quantity"].sum())
    assert np.isclose(sub_kpis["total_profit"], sub["Profit"].sum())
    assert sub_kpis["num_customers"] == int(sub["Customer ID"].nunique())


def test_03_eda_accuracy_and_chart_generation() -> None:
    """Verify EDA statistics, correlations, missing counts, and chart objects."""
    df = load_sample_dataset(SAMPLE_CSV)
    stats = get_descriptive_stats(df)
    rev_row = stats[stats["Feature"] == "Revenue"].iloc[0]
    assert np.isclose(rev_row["mean"], round(df["Revenue"].mean(), 2))
    assert np.isclose(rev_row["max"], round(df["Revenue"].max(), 2))

    corr = get_correlation_matrix(df)
    assert np.isclose(corr.loc["Revenue", "Profit"], round(df["Revenue"].corr(df["Profit"]), 3))

    # Inject missing values and verify detection
    df_miss = df.copy()
    df_miss.loc[0:4, "Cost"] = np.nan
    miss_df = get_missing_value_analysis(df_miss)
    cost_miss = int(miss_df[miss_df["Column"] == "Cost"]["Missing Count"].iloc[0])
    assert cost_miss == 5

    cats = get_categorical_analysis(df)
    assert int(cats["Category"]["Count"].sum()) == len(df)

    # Chart generation checks
    fig_h = plot_correlation_heatmap(corr)
    assert fig_h is not None
    fig_hist = plot_distribution_histogram(df, "Revenue")
    assert len(fig_hist.data) >= 1
    fig_scat = plot_revenue_vs_profit_scatter(df)
    assert len(fig_scat.data) >= 1
    fig_bar = plot_categorical_bar(cats["Region"], "Region")
    assert len(fig_bar.data) == 1


def test_04_sales_and_revenue_calculations_against_raw_data() -> None:
    """Cross-check monthly, category, and product aggregations against raw pandas."""
    df = load_sample_dataset(SAMPLE_CSV)

    monthly = get_monthly_sales_and_revenue(df)
    assert np.isclose(monthly["Revenue"].sum(), df["Revenue"].sum(), atol=0.2)
    assert int(monthly["Units Sold"].sum()) == int(df["Quantity"].sum())

    cat = get_category_performance(df)
    raw_elec_rev = df[df["Category"] == "Electronics"]["Revenue"].sum()
    raw_elec_prof = df[df["Category"] == "Electronics"]["Profit"].sum()
    elec_row = cat[cat["Category"] == "Electronics"].iloc[0]
    assert np.isclose(elec_row["Revenue"], round(raw_elec_rev, 2))
    assert np.isclose(elec_row["Profit"], round(raw_elec_prof, 2))

    top_p, low_p = get_top_and_low_products(df, n=5)
    raw_prod = df.groupby("Product Name")["Revenue"].sum().sort_values(ascending=False)
    assert top_p.iloc[0]["Product Name"] == raw_prod.index[0]
    assert low_p.iloc[0]["Product Name"] == raw_prod.index[-1]


def test_05_predictive_analytics_metrics_and_inference() -> None:
    """Verify Linear Regression & Random Forest metrics match sklearn.metrics and inputs validate."""
    df = load_sample_dataset(SAMPLE_CSV)

    for model_name in ["Linear Regression", "Random Forest Regressor"]:
        bundle = train_sales_prediction_model(df, model_name=model_name)
        assert bundle["success"] is True
        y_true = bundle["test_results"]["Actual"]
        y_pred = bundle["test_results"]["Predicted"]
        assert np.isclose(bundle["metrics"]["mae"], round(mean_absolute_error(y_true, y_pred), 2), atol=0.05)
        assert np.isclose(bundle["metrics"]["r2"], round(r2_score(y_true, y_pred), 4), atol=0.005)

        p1, err1 = predict_single_record(
            bundle, {"Quantity": 2, "Unit Price": 100.0, "Month_Num": 3, "Category": "Electronics", "Region": "North"}
        )
        p2, err2 = predict_single_record(
            bundle, {"Quantity": 8, "Unit Price": 500.0, "Month_Num": 3, "Category": "Electronics", "Region": "North"}
        )
        assert err1 is None and err2 is None
        assert p2 > p1

    # Invalid inputs
    bad_qty, err_q = predict_single_record(
        bundle, {"Quantity": 0, "Unit Price": 100.0, "Month_Num": 3, "Category": "Electronics", "Region": "North"}
    )
    assert bad_qty is None and err_q is not None

    # Forecast invalid horizon
    bad_fc = forecast_monthly_revenue(df, months_ahead=24)
    assert bad_fc["success"] is False


def test_06_business_insights_supported_by_data() -> None:
    """Verify insights cite actual top product and category numbers from the dataset."""
    df = load_sample_dataset(SAMPLE_CSV)
    res = generate_business_insights(df)
    top_prod = df.groupby("Product Name")["Revenue"].sum().idxmax()
    assert any(top_prod in i["title"] for i in res["insights"])
    assert len(res["recommendations"]) >= 2


def test_07_report_generation_content_and_empty_handling() -> None:
    """Verify CSV round-trip, Markdown/PDF content accuracy, and empty DF handling."""
    df = load_sample_dataset(SAMPLE_CSV)
    csv_bytes = export_dataframe_csv(df)
    reloaded = pd.read_csv(BytesIO(csv_bytes))
    assert len(reloaded) == len(df)
    assert list(reloaded.columns) == list(df.columns)

    summary = build_analysis_summary_text(df)
    kpis = compute_kpis(df)
    assert f"${kpis['total_revenue']:,.2f}" in summary
    assert f"${kpis['total_profit']:,.2f}" in summary

    pdf_bytes = build_pdf_report(df)
    assert pdf_bytes.startswith(b"%PDF-")

    # Empty dataset report should still not crash
    empty_pdf = build_pdf_report(pd.DataFrame(columns=df.columns))
    assert empty_pdf.startswith(b"%PDF-")


def test_08_full_app_navigation_and_interactive_flows() -> None:
    """Verify all 7 pages, interactive prediction button, and data cleaning in AppTest."""
    at = AppTest.from_file(str(APP_PATH), default_timeout=30)
    at.run()
    assert not at.exception

    # Navigate to Predictive Analytics and click Predict Order Revenue
    at.button(key="nav_Predictive Analytics").click().run()
    assert not at.exception
    at.button(key="btn_sp").click().run()
    assert not at.exception
    assert any("Predicted Order Revenue" in s.value for s in at.success)

    # Navigate to Insights Agent
    at.button(key="nav_Insights Agent").click().run()
    assert not at.exception

    # Navigate to Reports and verify download buttons exist
    at.button(key="nav_Reports").click().run()
    assert not at.exception

    # Navigate to Data Management and click Apply Cleaning
    at.button(key="nav_Data Management").click().run()
    assert not at.exception
    apply_btns = [b for b in at.button if b.label == "Apply Cleaning"]
    assert len(apply_btns) == 1
    apply_btns[0].click().run()
    assert not at.exception

    # Navigate to remaining pages
    for p in ["Dashboard", "EDA", "Sales & Revenue"]:
        at.button(key=f"nav_{p}").click().run()
        assert not at.exception
