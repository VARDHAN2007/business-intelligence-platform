"""Module 6: Rule-Based Business Insights Agent."""

from __future__ import annotations

from typing import Any
import pandas as pd

from modules.sales_analysis import (
    get_category_performance,
    get_monthly_sales_and_revenue,
    get_product_performance,
)


def generate_business_insights(df: pd.DataFrame) -> dict[str, Any]:
    """Analyze dataset metrics using deterministic rules and return structured insights.

    Returns:
        Dictionary with 'insights' (list of dicts) and 'recommendations' (list of strings).
    """
    if df is None or df.empty:
        return {
            "insights": [],
            "recommendations": ["Load a valid business dataset to generate insights."],
        }

    insights: list[dict[str, str]] = []
    recommendations: list[str] = []

    total_revenue = float(df["Revenue"].sum()) if "Revenue" in df.columns else 0.0
    total_profit = float(df["Profit"].sum()) if "Profit" in df.columns else 0.0
    overall_margin = (total_profit / total_revenue * 100.0) if total_revenue > 0 else 0.0

    # 1. Top & Low Product Revenue Drivers
    prod_df = get_product_performance(df)
    if not prod_df.empty and total_revenue > 0:
        top_prod = prod_df.iloc[0]
        top_share = float(top_prod["Revenue"]) / total_revenue * 100.0
        insights.append(
            {
                "topic": "Top Revenue Driver",
                "severity": "positive",
                "title": f"'{top_prod['Product Name']}' leads all products",
                "detail": (
                    f"Generated ${top_prod['Revenue']:,.2f} ({top_share:.1f}% of total revenue) "
                    f"with a {top_prod['Profit Margin (%)']:.1f}% profit margin across {int(top_prod['Units Sold']):,} units."
                ),
            }
        )
        recommendations.append(
            f"Prioritize inventory availability and bundle promotions around '{top_prod['Product Name']}', "
            f"which contributes {top_share:.1f}% of total revenue."
        )

        if len(prod_df) > 1:
            low_prod = prod_df.iloc[-1]
            insights.append(
                {
                    "topic": "Low-Performing Product",
                    "severity": "warning",
                    "title": f"'{low_prod['Product Name']}' has the lowest revenue",
                    "detail": (
                        f"Generated ${low_prod['Revenue']:,.2f} across {int(low_prod['Units Sold']):,} units "
                        f"with ${low_prod['Profit']:,.2f} profit."
                    ),
                }
            )
            recommendations.append(
                f"Review pricing, marketing visibility, or SKU rationalization for '{low_prod['Product Name']}' "
                f"(lowest revenue at ${low_prod['Revenue']:,.2f})."
            )

    # 2. Category Profitability Check
    cat_df = get_category_performance(df)
    if not cat_df.empty:
        low_margin_cat = cat_df.sort_values("Profit Margin (%)", ascending=True).iloc[0]
        high_margin_cat = cat_df.sort_values("Profit Margin (%)", ascending=False).iloc[0]

        insights.append(
            {
                "topic": "Category Profitability",
                "severity": "info" if low_margin_cat["Profit Margin (%)"] >= 20 else "warning",
                "title": f"Lowest margin in '{low_margin_cat['Category']}' ({low_margin_cat['Profit Margin (%)']:.1f}%)",
                "detail": (
                    f"'{low_margin_cat['Category']}' has the lowest profit margin at {low_margin_cat['Profit Margin (%)']:.1f}%, "
                    f"compared to '{high_margin_cat['Category']}' at {high_margin_cat['Profit Margin (%)']:.1f}% "
                    f"(overall margin: {overall_margin:.1f}%)."
                ),
            }
        )
        if low_margin_cat["Profit Margin (%)"] < overall_margin:
            recommendations.append(
                f"Audit supplier costs and discounting in '{low_margin_cat['Category']}' "
                f"to lift its {low_margin_cat['Profit Margin (%)']:.1f}% margin closer to the {overall_margin:.1f}% company average."
            )

    # 3. Monthly Sales & Revenue Trend Detection
    monthly = get_monthly_sales_and_revenue(df)
    if len(monthly) >= 2:
        if len(monthly) >= 6:
            recent_avg = float(monthly.tail(3)["Revenue"].mean())
            prior_avg = float(monthly.iloc[-6:-3]["Revenue"].mean())
            period_label = "last 3 months vs. prior 3 months"
        else:
            recent_avg = float(monthly.iloc[-1]["Revenue"])
            prior_avg = float(monthly.iloc[-2]["Revenue"])
            period_label = "most recent month vs. previous month"

        if prior_avg > 0:
            pct_change = (recent_avg - prior_avg) / prior_avg * 100.0
            if pct_change <= -5.0:
                insights.append(
                    {
                        "topic": "Sales Trend",
                        "severity": "warning",
                        "title": f"Declining revenue trend ({pct_change:.1f}%)",
                        "detail": (
                            f"Average monthly revenue declined by {abs(pct_change):.1f}% ({period_label}): "
                            f"from ${prior_avg:,.2f} to ${recent_avg:,.2f}."
                        ),
                    }
                )
                recommendations.append(
                    f"Investigate the {abs(pct_change):.1f}% recent revenue decline and launch targeted retention or seasonal campaigns."
                )
            elif pct_change >= 5.0:
                insights.append(
                    {
                        "topic": "Sales Trend",
                        "severity": "positive",
                        "title": f"Growing revenue trend (+{pct_change:.1f}%)",
                        "detail": (
                            f"Average monthly revenue grew by {pct_change:.1f}% ({period_label}): "
                            f"from ${prior_avg:,.2f} to ${recent_avg:,.2f}."
                        ),
                    }
                )
            else:
                insights.append(
                    {
                        "topic": "Sales Trend",
                        "severity": "info",
                        "title": f"Stable revenue trend ({pct_change:+.1f}%)",
                        "detail": f"Average monthly revenue is steady ({period_label}) at ${recent_avg:,.2f}.",
                    }
                )

    # 4. Unusual Monthly Performance Spikes or Drops (Z-score >= 1.5)
    if len(monthly) >= 4:
        rev_mean = float(monthly["Revenue"].mean())
        rev_std = float(monthly["Revenue"].std())
        if rev_std > 0:
            z_scores = (monthly["Revenue"] - rev_mean) / rev_std
            max_idx = int(z_scores.idxmax())
            min_idx = int(z_scores.idxmin())

            if z_scores.iloc[max_idx] >= 1.5:
                row = monthly.iloc[max_idx]
                insights.append(
                    {
                        "topic": "Performance Anomaly",
                        "severity": "positive",
                        "title": f"Unusual revenue spike in {row['Month']}",
                        "detail": f"Revenue reached ${row['Revenue']:,.2f}, significantly above the monthly average of ${rev_mean:,.2f}.",
                    }
                )

            if z_scores.iloc[min_idx] <= -1.5:
                row = monthly.iloc[min_idx]
                insights.append(
                    {
                        "topic": "Performance Anomaly",
                        "severity": "warning",
                        "title": f"Unusual revenue drop in {row['Month']}",
                        "detail": f"Revenue fell to ${row['Revenue']:,.2f}, well below the monthly average of ${rev_mean:,.2f}.",
                    }
                )
                recommendations.append(
                    f"Review operational or seasonal factors behind the {row['Month']} revenue dip (${row['Revenue']:,.2f})."
                )

    # 5. Regional Performance Check
    if "Region" in df.columns and total_revenue > 0:
        reg_df = df.groupby("Region", as_index=False)["Revenue"].sum().sort_values("Revenue", ascending=False)
        if len(reg_df) >= 2:
            top_reg = reg_df.iloc[0]
            low_reg = reg_df.iloc[-1]
            top_reg_share = float(top_reg["Revenue"]) / total_revenue * 100.0
            low_reg_share = float(low_reg["Revenue"]) / total_revenue * 100.0
            insights.append(
                {
                    "topic": "Regional Performance",
                    "severity": "info",
                    "title": f"'{top_reg['Region']}' leads regional revenue ({top_reg_share:.1f}%)",
                    "detail": (
                        f"'{top_reg['Region']}' generated ${top_reg['Revenue']:,.2f} ({top_reg_share:.1f}%), "
                        f"while '{low_reg['Region']}' contributed ${low_reg['Revenue']:,.2f} ({low_reg_share:.1f}%)."
                    ),
                }
            )
            if low_reg_share < 20.0:
                recommendations.append(
                    f"Explore regional growth initiatives in '{low_reg['Region']}', which currently accounts for only {low_reg_share:.1f}% of revenue."
                )

    return {
        "insights": insights,
        "recommendations": recommendations,
    }
