"""Reusable Plotly, Matplotlib, and Seaborn visualisation components."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns

NEON_PALETTE: list[str] = ["#00F5FF", "#A855F7", "#FF3CAC", "#00FF9D", "#3B82F6"]


def apply_chart_theme(fig: go.Figure) -> go.Figure:
    """Apply consistent dark neon glassmorphism styling to any Plotly figure."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(8, 11, 20, 0.45)",
        font=dict(family="Public Sans, system-ui, sans-serif", color="#E2E8F0", size=12),
        title_font=dict(family="Chakra Petch, system-ui, sans-serif", size=15, color="#FFFFFF"),
        hoverlabel=dict(bgcolor="#101727", bordercolor="#00F5FF", font_color="#FFFFFF", font_size=12),
        legend=dict(font=dict(color="#CBD5E1")),
    )
    fig.update_xaxes(
        gridcolor="rgba(255, 255, 255, 0.07)",
        zerolinecolor="rgba(255, 255, 255, 0.14)",
        tickfont=dict(color="#A1A1AA"),
        title_font=dict(color="#CBD5E1"),
    )
    fig.update_yaxes(
        gridcolor="rgba(255, 255, 255, 0.07)",
        zerolinecolor="rgba(255, 255, 255, 0.14)",
        tickfont=dict(color="#A1A1AA"),
        title_font=dict(color="#CBD5E1"),
    )
    return fig


def plot_correlation_heatmap(corr_df: pd.DataFrame) -> plt.Figure:
    """Create a dark-themed Seaborn correlation heatmap matching the neon glass UI."""
    fig, ax = plt.subplots(figsize=(7, 4.8), dpi=120)
    fig.patch.set_facecolor("#101727")
    ax.set_facecolor("#080B14")
    sns.heatmap(
        corr_df,
        annot=True,
        fmt=".2f",
        cmap="coolwarm",
        center=0,
        linewidths=0.6,
        linecolor="#1e293b",
        square=True,
        cbar_kws={"shrink": 0.8},
        ax=ax,
    )
    ax.set_title("Numerical Feature Correlation Matrix", fontsize=12, fontweight="bold", color="#FFFFFF", pad=12)
    ax.tick_params(colors="#CBD5E1")
    cbar = ax.collections[0].colorbar
    if cbar is not None:
        cbar.ax.tick_params(colors="#CBD5E1")
    plt.tight_layout()
    return fig


def plot_distribution_histogram(df: pd.DataFrame, column: str, color: str = "#00F5FF") -> go.Figure:
    """Create an interactive Plotly histogram with marginal box plot."""
    fig = px.histogram(
        df,
        x=column,
        nbins=30,
        marginal="box",
        title=f"{column} Distribution",
        color_discrete_sequence=[color],
        template="plotly_dark",
        height=370,
    )
    fig.update_layout(
        xaxis_title=column,
        yaxis_title="Frequency",
        margin=dict(l=20, r=20, t=45, b=20),
    )
    return apply_chart_theme(fig)


def plot_revenue_vs_profit_scatter(df: pd.DataFrame) -> go.Figure:
    """Create an interactive Revenue vs. Profit scatter plot colored by Category."""
    color_col = "Category" if "Category" in df.columns else None
    hover_cols = [c for c in ["Product Name", "Region", "Quantity"] if c in df.columns]

    fig = px.scatter(
        df,
        x="Revenue",
        y="Profit",
        color=color_col,
        color_discrete_sequence=NEON_PALETTE,
        hover_data=hover_cols,
        title="Revenue vs. Profit Relationship",
        template="plotly_dark",
        height=380,
    )
    fig.update_layout(margin=dict(l=20, r=20, t=45, b=20))
    return apply_chart_theme(fig)


def plot_categorical_bar(cat_df: pd.DataFrame, col_name: str) -> go.Figure:
    """Create a horizontal bar chart for categorical frequency counts."""
    sorted_df = cat_df.sort_values("Count", ascending=True)
    fig = px.bar(
        sorted_df,
        x="Count",
        y=col_name,
        orientation="h",
        text="Share (%)",
        title=f"Distribution of {col_name}",
        color="Count",
        color_continuous_scale=["#3B82F6", "#00F5FF", "#A855F7"],
        template="plotly_dark",
        height=max(280, min(460, 35 * len(sorted_df) + 100)),
    )
    fig.update_traces(texttemplate="%{text}%", textposition="outside")
    fig.update_layout(
        coloraxis_showscale=False,
        margin=dict(l=20, r=35, t=45, b=20),
        xaxis_title="Order Count",
        yaxis_title="",
    )
    return apply_chart_theme(fig)
