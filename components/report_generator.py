"""Module 7: Report Generation & Export Utilities (CSV, Summary, PDF)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
import pandas as pd
from fpdf import FPDF

from components.dashboard import compute_kpis
from modules.business_insights import generate_business_insights
from modules.predictive_analytics import forecast_monthly_revenue
from modules.sales_analysis import get_category_performance, get_top_and_low_products


def _pdf_safe(text: str) -> str:
    """Ensure text is compatible with standard FPDF Latin-1 built-in fonts."""
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00b2": "2",
        "\u2022": "*",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


_FORMULA_PREFIXES: tuple[str, ...] = ("=", "+", "-", "@", "\t", "\r")


def _sanitize_csv_cell(value: Any) -> Any:
    """Prevent CSV formula injection (CWE-1236) in string cells."""
    if isinstance(value, str) and value.startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value


def export_dataframe_csv(df: pd.DataFrame) -> bytes:
    """Serialize a DataFrame to UTF-8 CSV bytes with formula-injection protection."""
    safe_df = df.copy()
    for col in safe_df.select_dtypes(include=["object", "string"]).columns:
        safe_df[col] = safe_df[col].map(_sanitize_csv_cell)
    return safe_df.to_csv(index=False).encode("utf-8")


def build_analysis_summary_text(
    df: pd.DataFrame,
    forecast_summary: dict[str, Any] | None = None,
) -> str:
    """Generate a structured Markdown/text executive analysis summary."""
    kpis = compute_kpis(df)
    insights_bundle = generate_business_insights(df)
    cat_df = get_category_performance(df)
    top_prods, _ = get_top_and_low_products(df, n=3)

    if forecast_summary is None:
        fc = forecast_monthly_revenue(df, months_ahead=3, model_name="Linear Regression")
        if fc.get("success"):
            forecast_summary = {
                "model": fc["model_name"],
                "metrics": fc["metrics"],
                "future": fc["future_only"].to_dict(orient="records"),
            }

    lines: list[str] = [
        "# Business Intelligence & Analytics Report",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"Records Analyzed: {len(df):,}",
        "",
        "## 1. Key Performance Indicators (KPIs)",
        f"- Total Revenue: ${kpis['total_revenue']:,.2f}",
        f"- Total Sales (Units): {kpis['total_sales']:,} ({kpis['total_orders']:,} orders)",
        f"- Total Profit: ${kpis['total_profit']:,.2f} (Margin: {kpis['profit_margin']:.1f}%)",
        f"- Average Order Value: ${kpis['avg_order_value']:,.2f}",
        f"- Unique Customers: {kpis['num_customers']:,}",
        "",
        "## 2. Category Performance",
    ]

    if not cat_df.empty:
        for _, row in cat_df.iterrows():
            lines.append(
                f"- {row['Category']}: Revenue ${row['Revenue']:,.2f} | "
                f"Profit ${row['Profit']:,.2f} ({row['Profit Margin (%)']:.1f}% margin)"
            )
    else:
        lines.append("- Category data unavailable.")

    lines.extend(["", "## 3. Top Performing Products"])
    if not top_prods.empty:
        for _, row in top_prods.iterrows():
            lines.append(
                f"- {row['Product Name']}: Revenue ${row['Revenue']:,.2f} | "
                f"Units {int(row['Units Sold']):,} | Profit ${row['Profit']:,.2f}"
            )

    lines.extend(["", "## 4. Business Insights & Recommendations"])
    for item in insights_bundle.get("insights", []):
        lines.append(f"- [{item['topic']}] {item['title']}: {item['detail']}")
    for idx, rec in enumerate(insights_bundle.get("recommendations", []), start=1):
        lines.append(f"  {idx}. Recommendation: {rec}")

    lines.extend(["", "## 5. Predictive Analytics (Revenue Forecast)"])
    if forecast_summary and forecast_summary.get("future"):
        m = forecast_summary["metrics"]
        lines.append(
            f"- Model: {forecast_summary['model']} | MAE: {m['mae']:,.2f} | MSE: {m['mse']:,.2f} | R2: {m['r2']:.4f}"
        )
        for row in forecast_summary["future"]:
            lines.append(f"  - {row['Month']}: Forecasted Revenue ${row['Revenue']:,.2f}")
    else:
        lines.append("- Insufficient historical months for reliable revenue forecasting.")

    return "\n".join(lines)


def build_pdf_report(
    df: pd.DataFrame,
    forecast_summary: dict[str, Any] | None = None,
) -> bytes:
    """Generate a formatted PDF business performance report using fpdf2."""
    kpis = compute_kpis(df)
    insights_bundle = generate_business_insights(df)
    cat_df = get_category_performance(df)
    top_prods, _ = get_top_and_low_products(df, n=5)

    if forecast_summary is None:
        fc = forecast_monthly_revenue(df, months_ahead=3, model_name="Linear Regression")
        if fc.get("success"):
            forecast_summary = {
                "model": fc["model_name"],
                "metrics": fc["metrics"],
                "future": fc["future_only"].to_dict(orient="records"),
            }

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Title Banner
    pdf.set_fill_color(30, 58, 138)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, _pdf_safe("Business Intelligence & Performance Report"), ln=True, align="C", fill=True)

    pdf.set_text_color(71, 85, 105)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(
        0,
        7,
        _pdf_safe(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}   |   Records Analyzed: {len(df):,}"),
        ln=True,
        align="C",
    )
    pdf.ln(4)

    def add_section_header(title: str) -> None:
        pdf.set_text_color(15, 23, 42)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, _pdf_safe(title), ln=True)
        pdf.set_draw_color(203, 213, 225)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(3)

    # 1. KPIs
    add_section_header("1. Executive KPIs")
    pdf.set_font("Helvetica", "", 10)
    kpi_lines = [
        f"Total Revenue: ${kpis['total_revenue']:,.2f}   |   Total Orders: {kpis['total_orders']:,}",
        f"Total Sales (Units): {kpis['total_sales']:,}   |   Unique Customers: {kpis['num_customers']:,}",
        f"Total Profit: ${kpis['total_profit']:,.2f}   |   Profit Margin: {kpis['profit_margin']:.1f}%",
        f"Average Order Value: ${kpis['avg_order_value']:,.2f}",
    ]
    for line in kpi_lines:
        pdf.cell(0, 6, _pdf_safe(line), ln=True)
    pdf.ln(3)

    # 2. Category Breakdown
    add_section_header("2. Category Performance")
    pdf.set_font("Helvetica", "", 9.5)
    if not cat_df.empty:
        for _, row in cat_df.iterrows():
            pdf.cell(
                0,
                6,
                _pdf_safe(
                    f"- {row['Category']}: Revenue ${row['Revenue']:,.2f} | "
                    f"Profit ${row['Profit']:,.2f} | Margin {row['Profit Margin (%)']:.1f}%"
                ),
                ln=True,
            )
    else:
        pdf.cell(0, 6, "No category data available.", ln=True)
    pdf.ln(3)

    # 3. Top Products
    add_section_header("3. Top Performing Products")
    pdf.set_font("Helvetica", "", 9.5)
    if not top_prods.empty:
        for _, row in top_prods.iterrows():
            pdf.cell(
                0,
                6,
                _pdf_safe(
                    f"- {row['Product Name']}: ${row['Revenue']:,.2f} "
                    f"({int(row['Units Sold']):,} units, Profit ${row['Profit']:,.2f})"
                ),
                ln=True,
            )
    pdf.ln(3)

    # 4. Insights & Recommendations
    add_section_header("4. Key Findings & Recommendations")
    pdf.set_font("Helvetica", "", 9.5)
    for item in insights_bundle.get("insights", []):
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, 5.5, _pdf_safe(f"* [{item['topic']}] {item['title']} - {item['detail']}"))
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_x(pdf.l_margin)
    pdf.cell(0, 6, "Recommendations:", ln=True)
    pdf.set_font("Helvetica", "", 9.5)
    for idx, rec in enumerate(insights_bundle.get("recommendations", []), start=1):
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, 5.5, _pdf_safe(f"{idx}. {rec}"))
    pdf.ln(3)

    # 5. Predictive Analytics
    add_section_header("5. Revenue Forecast Summary")
    pdf.set_font("Helvetica", "", 9.5)
    if forecast_summary and forecast_summary.get("future"):
        m = forecast_summary["metrics"]
        pdf.cell(
            0,
            6,
            _pdf_safe(
                f"Model: {forecast_summary['model']} | MAE: {m['mae']:,.2f} | "
                f"MSE: {m['mse']:,.2f} | R2: {m['r2']:.4f}"
            ),
            ln=True,
        )
        for row in forecast_summary["future"]:
            pdf.cell(0, 6, _pdf_safe(f"  - {row['Month']}: Forecasted Revenue ${row['Revenue']:,.2f}"), ln=True)
    else:
        pdf.cell(0, 6, "Insufficient historical months to generate a revenue forecast.", ln=True)

    return bytes(pdf.output())
