"""Unit tests for EDA, Sales Analysis, Dashboard KPIs, and Report Generation."""

from pathlib import Path

from components.dashboard import compute_kpis
from components.report_generator import (
    build_analysis_summary_text,
    build_pdf_report,
    export_dataframe_csv,
)
from modules.data_processing import load_sample_dataset
from modules.exploratory_analysis import (
    get_categorical_analysis,
    get_correlation_matrix,
    get_descriptive_stats,
    get_missing_value_analysis,
)
from modules.sales_analysis import (
    get_category_performance,
    get_monthly_sales_and_revenue,
    get_top_and_low_products,
)

SAMPLE_CSV = Path(__file__).resolve().parent.parent / "data" / "sample_business_data.csv"


def test_exploratory_analysis_outputs() -> None:
    df = load_sample_dataset(SAMPLE_CSV)
    stats = get_descriptive_stats(df)
    assert not stats.empty
    assert "mean" in stats.columns

    corr = get_correlation_matrix(df)
    assert corr.shape == (5, 5)

    cats = get_categorical_analysis(df)
    assert "Category" in cats and "Region" in cats

    miss = get_missing_value_analysis(df)
    assert int(miss["Missing Count"].sum()) == 0


def test_sales_analysis_and_kpis() -> None:
    df = load_sample_dataset(SAMPLE_CSV)
    kpis = compute_kpis(df)
    assert kpis["total_orders"] == 750
    assert kpis["total_revenue"] > 0
    assert kpis["total_profit"] > 0
    assert kpis["num_customers"] > 0

    monthly = get_monthly_sales_and_revenue(df)
    assert len(monthly) == 18

    cat_df = get_category_performance(df)
    assert len(cat_df) == 4

    top_p, low_p = get_top_and_low_products(df, n=3)
    assert len(top_p) == 3 and len(low_p) == 3
    assert float(top_p.iloc[0]["Revenue"]) >= float(low_p.iloc[0]["Revenue"])


def test_report_generation_csv_summary_pdf() -> None:
    df = load_sample_dataset(SAMPLE_CSV)
    csv_bytes = export_dataframe_csv(df)
    assert len(csv_bytes) > 1000

    summary_md = build_analysis_summary_text(df)
    assert "Key Performance Indicators" in summary_md
    assert "Predictive Analytics" in summary_md

    pdf_bytes = build_pdf_report(df)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1000
