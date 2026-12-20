"""Module 3: Automated Exploratory Data Analysis (EDA)."""

from __future__ import annotations

import pandas as pd


def get_descriptive_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Return rounded descriptive statistics for all numerical columns."""
    if df is None or df.empty:
        return pd.DataFrame()

    num_df = df.select_dtypes(include="number")
    if num_df.empty:
        return pd.DataFrame()

    stats = num_df.describe().T.round(2)
    stats.index.name = "Feature"
    return stats.reset_index()


def get_categorical_analysis(df: pd.DataFrame, max_unique: int = 30) -> dict[str, pd.DataFrame]:
    """Return value counts and percentage shares for categorical columns."""
    if df is None or df.empty:
        return {}

    cat_cols = df.select_dtypes(include=["object", "category", "string"]).columns.tolist()
    results: dict[str, pd.DataFrame] = {}

    for col in cat_cols:
        if df[col].nunique(dropna=True) > max_unique:
            continue
        counts = df[col].fillna("Missing").value_counts()
        pcts = (counts / len(df) * 100.0).round(2)
        results[col] = pd.DataFrame(
            {
                col: counts.index,
                "Count": counts.values,
                "Share (%)": pcts.values,
            }
        )

    return results


def get_correlation_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Compute Pearson correlation matrix for numerical columns."""
    if df is None or df.empty:
        return pd.DataFrame()

    num_df = df.select_dtypes(include="number")
    if num_df.shape[1] < 2:
        return pd.DataFrame()

    return num_df.corr().round(3)


def get_missing_value_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Return missing value counts and percentages per column."""
    if df is None or df.empty:
        return pd.DataFrame()

    missing_counts = df.isna().sum()
    missing_pct = (df.isna().mean() * 100.0).round(2)

    return pd.DataFrame(
        {
            "Column": df.columns,
            "Missing Count": missing_counts.values,
            "Missing (%)": missing_pct.values,
            "Non-Null Count": (len(df) - missing_counts).values,
        }
    )
