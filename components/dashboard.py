"""Module 1: Interactive Business Dashboard & KPI Components."""

from __future__ import annotations

from typing import Any
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.charts import NEON_PALETTE, apply_chart_theme


def compute_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Calculate core business KPIs from the active dataset."""
    if df is None or df.empty:
        return {
            "total_revenue": 0.0,
            "total_sales": 0,
            "total_orders": 0,
            "total_profit": 0.0,
            "profit_margin": 0.0,
            "avg_order_value": 0.0,
            "num_customers": 0,
        }

    total_revenue = float(df["Revenue"].sum()) if "Revenue" in df.columns else 0.0
    total_profit = float(df["Profit"].sum()) if "Profit" in df.columns else 0.0
    total_sales = int(df["Quantity"].sum()) if "Quantity" in df.columns else len(df)
    total_orders = int(df["Order ID"].nunique()) if "Order ID" in df.columns else len(df)
    num_customers = int(df["Customer ID"].nunique()) if "Customer ID" in df.columns else 0

    avg_order_value = total_revenue / total_orders if total_orders > 0 else 0.0
    profit_margin = (total_profit / total_revenue * 100.0) if total_revenue > 0 else 0.0

    return {
        "total_revenue": total_revenue,
        "total_sales": total_sales,
        "total_orders": total_orders,
        "total_profit": total_profit,
        "profit_margin": profit_margin,
        "avg_order_value": avg_order_value,
        "num_customers": num_customers,
    }


def render_kpi_cards(kpis: dict[str, Any]) -> None:
    """Render 5 styled 3D neon glassmorphism KPI cards in a horizontal row."""
    icons = {
        "rev": '<path d="M12 3v18M16 7.5c0-1.7-1.8-3-4-3s-4 1.3-4 3 1.8 2.6 4 3 4 1.3 4 3-1.8 3-4 3-4-1.3-4-3"/>',
        "sal": '<path d="M5 20V10M12 20V4M19 20v-7"/>',
        "pro": '<path d="M3 17l6-6 4 4 8-8M15 7h6v6"/>',
        "aov": '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M3 10h18"/>',
        "cus": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.6-3.6 3.2-5.5 6.5-5.5s5.9 1.9 6.5 5.5M17 4.5a3.5 3.5 0 010 7M21.5 20c-.3-2.4-1.4-4-3.2-4.8"/>',
    }
    cards = [
        (
            "Total Revenue",
            f"${kpis['total_revenue']:,.2f}",
            f"Across {kpis['total_orders']:,} orders",
            "",
            icons["rev"],
        ),
        (
            "Total Sales (Units)",
            f"{kpis['total_sales']:,}",
            "Total units sold",
            "accent-blue",
            icons["sal"],
        ),
        (
            "Total Profit",
            f"${kpis['total_profit']:,.2f}",
            f"Margin: {kpis['profit_margin']:.1f}%",
            "accent-emerald",
            icons["pro"],
        ),
        (
            "Avg Order Value",
            f"${kpis['avg_order_value']:,.2f}",
            "Revenue per order",
            "accent-amber",
            icons["aov"],
        ),
        (
            "Customers",
            f"{kpis['num_customers']:,}",
            "Unique active customers",
            "accent-cyan",
            icons["cus"],
        ),
    ]

    cols = st.columns(len(cards))
    for col, (label, value, sub, accent, svg_path) in zip(cols, cards):
        col.markdown(
            f"""
            <div class="kpi-card {accent}">
                <div class="kpi-top">
                    <span class="kpi-label">{label}</span>
                    <span class="kpi-ico">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{svg_path}</svg>
                    </span>
                </div>
                <div class="kpi-value">{value}</div>
                <div class="kpi-sub">{sub}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _filter_dashboard_data(df: pd.DataFrame) -> pd.DataFrame:
    """Render interactive filters and return the filtered DataFrame."""
    filtered = df.copy()
    if "Order Date" in filtered.columns:
        filtered["Order Date"] = pd.to_datetime(filtered["Order Date"], errors="coerce")

    with st.expander("Dashboard Filters", expanded=False):
        f1, f2, f3 = st.columns(3)

        if "Order Date" in filtered.columns and filtered["Order Date"].notna().any():
            min_dt = filtered["Order Date"].min().date()
            max_dt = filtered["Order Date"].max().date()
            date_range = f1.date_input("Order Date Range", value=(min_dt, max_dt), min_value=min_dt, max_value=max_dt)
            if isinstance(date_range, tuple) and len(date_range) == 2:
                start_d, end_d = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
                filtered = filtered[(filtered["Order Date"] >= start_d) & (filtered["Order Date"] <= end_d)]

        if "Category" in filtered.columns:
            categories = sorted(filtered["Category"].dropna().unique().tolist())
            selected_cats = f2.multiselect("Category", options=categories, default=categories)
            if selected_cats:
                filtered = filtered[filtered["Category"].isin(selected_cats)]

        if "Region" in filtered.columns:
            regions = sorted(filtered["Region"].dropna().unique().tolist())
            selected_regions = f3.multiselect("Region", options=regions, default=regions)
            if selected_regions:
                filtered = filtered[filtered["Region"].isin(selected_regions)]

    return filtered


def render_dashboard_page(df: pd.DataFrame) -> None:
    """Render Module 1: Business Intelligence Dashboard."""
    st.subheader("Executive Business Dashboard")
    st.caption("High-level overview of revenue, sales volume, profitability, customer reach, and performance trends.")

    if df is None or df.empty:
        st.warning("No dataset loaded. Please visit **Data Management** to load or upload data.")
        return

    filtered_df = _filter_dashboard_data(df)
    if filtered_df.empty:
        st.warning("No records match the selected filters. Adjust the filter criteria to view results.")
        return

    kpis = compute_kpis(filtered_df)
    render_kpi_cards(kpis)
    st.write("")

    # Row 1: Monthly Revenue & Profit Trend + Category Performance
    c_left, c_right = st.columns([3, 2])

    with c_left:
        if "Order Date" in filtered_df.columns and filtered_df["Order Date"].notna().any():
            monthly = (
                filtered_df.assign(Month=filtered_df["Order Date"].dt.to_period("M").dt.to_timestamp())
                .groupby("Month", as_index=False)[["Revenue", "Profit"]]
                .sum()
                .sort_values("Month")
            )
            fig_trend = go.Figure()
            fig_trend.add_trace(
                go.Scatter(
                    x=monthly["Month"],
                    y=monthly["Revenue"],
                    mode="lines+markers",
                    name="Revenue",
                    line=dict(color="#00F5FF", width=3),
                    fill="tozeroy",
                    fillcolor="rgba(0, 245, 255, 0.12)",
                )
            )
            fig_trend.add_trace(
                go.Scatter(
                    x=monthly["Month"],
                    y=monthly["Profit"],
                    mode="lines+markers",
                    name="Profit",
                    line=dict(color="#00FF9D", width=3),
                )
            )
            fig_trend.update_layout(
                title="Monthly Revenue & Profit Overview",
                xaxis_title="Month",
                yaxis_title="Amount ($)",
                hovermode="x unified",
                template="plotly_dark",
                height=370,
                margin=dict(l=20, r=20, t=45, b=20),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(apply_chart_theme(fig_trend), use_container_width=True)

    with c_right:
        if "Category" in filtered_df.columns:
            cat_df = (
                filtered_df.groupby("Category", as_index=False)[["Revenue", "Profit"]]
                .sum()
                .sort_values("Revenue", ascending=False)
            )
            fig_cat = px.bar(
                cat_df,
                x="Category",
                y=["Revenue", "Profit"],
                barmode="group",
                title="Revenue & Profit by Category",
                color_discrete_sequence=["#00F5FF", "#A855F7"],
                template="plotly_dark",
                height=370,
            )
            fig_cat.update_layout(
                margin=dict(l=20, r=20, t=45, b=20),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                yaxis_title="Amount ($)",
            )
            st.plotly_chart(apply_chart_theme(fig_cat), use_container_width=True)

    # Row 2: Regional Revenue Share + Top 5 Products
    c_bot_left, c_bot_right = st.columns(2)

    with c_bot_left:
        if "Region" in filtered_df.columns:
            reg_df = filtered_df.groupby("Region", as_index=False)["Revenue"].sum()
            fig_reg = px.pie(
                reg_df,
                names="Region",
                values="Revenue",
                hole=0.52,
                title="Revenue Share by Region",
                color_discrete_sequence=NEON_PALETTE,
                template="plotly_dark",
                height=350,
            )
            fig_reg.update_layout(margin=dict(l=20, r=20, t=45, b=20))
            st.plotly_chart(apply_chart_theme(fig_reg), use_container_width=True)

    with c_bot_right:
        if "Product Name" in filtered_df.columns:
            top_prod = (
                filtered_df.groupby("Product Name", as_index=False)["Revenue"]
                .sum()
                .sort_values("Revenue", ascending=True)
                .tail(5)
            )
            fig_prod = px.bar(
                top_prod,
                x="Revenue",
                y="Product Name",
                orientation="h",
                title="Top 5 Products by Revenue",
                color="Revenue",
                color_continuous_scale=["#3B82F6", "#00F5FF", "#A855F7"],
                template="plotly_dark",
                height=350,
            )
            fig_prod.update_layout(margin=dict(l=20, r=20, t=45, b=20), coloraxis_showscale=False)
            st.plotly_chart(apply_chart_theme(fig_prod), use_container_width=True)
