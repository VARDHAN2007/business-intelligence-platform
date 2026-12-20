"""Module 4: Sales & Revenue Performance Analysis."""

from __future__ import annotations

import pandas as pd


def get_monthly_sales_and_revenue(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate monthly units sold, order counts, revenue, profit, and MoM growth."""
    if df is None or df.empty or "Order Date" not in df.columns:
        return pd.DataFrame()

    temp = df.copy()
    temp["Order Date"] = pd.to_datetime(temp["Order Date"], errors="coerce")
    temp = temp.dropna(subset=["Order Date"])
    if temp.empty:
        return pd.DataFrame()

    temp["Month_dt"] = temp["Order Date"].dt.to_period("M").dt.to_timestamp()
    agg_dict: dict[str, tuple[str, str]] = {
        "Units Sold": ("Quantity", "sum"),
        "Orders": ("Order ID", "nunique"),
        "Revenue": ("Revenue", "sum"),
        "Profit": ("Profit", "sum"),
    }
    monthly = (
        temp.groupby("Month_dt", as_index=False)
        .agg(**agg_dict)
        .sort_values("Month_dt")
        .reset_index(drop=True)
    )
    monthly["Month"] = monthly["Month_dt"].dt.strftime("%Y-%m")
    monthly["Revenue"] = monthly["Revenue"].round(2)
    monthly["Profit"] = monthly["Profit"].round(2)
    monthly["MoM Growth (%)"] = (monthly["Revenue"].pct_change() * 100.0).round(2)
    return monthly


def get_category_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, orders, revenue, profit, and margin by category."""
    if df is None or df.empty or "Category" not in df.columns:
        return pd.DataFrame()

    cat = (
        df.groupby("Category", as_index=False)
        .agg(
            **{
                "Units Sold": ("Quantity", "sum"),
                "Orders": ("Order ID", "nunique"),
                "Revenue": ("Revenue", "sum"),
                "Profit": ("Profit", "sum"),
            }
        )
        .sort_values("Revenue", ascending=False)
        .reset_index(drop=True)
    )
    cat["Revenue"] = cat["Revenue"].round(2)
    cat["Profit"] = cat["Profit"].round(2)
    cat["Profit Margin (%)"] = ((cat["Profit"] / cat["Revenue"].replace(0, pd.NA)) * 100.0).fillna(0.0).round(2)
    return cat


def get_product_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, revenue, profit, and margin by product."""
    if df is None or df.empty or "Product Name" not in df.columns:
        return pd.DataFrame()

    group_cols = ["Product Name", "Category"] if "Category" in df.columns else ["Product Name"]
    prod = (
        df.groupby(group_cols, as_index=False)
        .agg(
            **{
                "Units Sold": ("Quantity", "sum"),
                "Orders": ("Order ID", "nunique"),
                "Revenue": ("Revenue", "sum"),
                "Profit": ("Profit", "sum"),
            }
        )
        .sort_values("Revenue", ascending=False)
        .reset_index(drop=True)
    )
    prod["Revenue"] = prod["Revenue"].round(2)
    prod["Profit"] = prod["Profit"].round(2)
    prod["Profit Margin (%)"] = ((prod["Profit"] / prod["Revenue"].replace(0, pd.NA)) * 100.0).fillna(0.0).round(2)
    return prod


def get_top_and_low_products(df: pd.DataFrame, n: int = 5) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return top N and bottom N products ranked by Revenue."""
    prod = get_product_performance(df)
    if prod.empty:
        return pd.DataFrame(), pd.DataFrame()

    n = max(1, min(n, len(prod)))
    top_n = prod.head(n).reset_index(drop=True)
    low_n = prod.tail(n).sort_values("Revenue", ascending=True).reset_index(drop=True)
    return top_n, low_n
