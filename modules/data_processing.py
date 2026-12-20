"""Data loading, validation, inspection, and cleaning utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import pandas as pd

REQUIRED_COLUMNS: list[str] = [
    "Order ID",
    "Order Date",
    "Customer ID",
    "Product Name",
    "Category",
    "Quantity",
    "Unit Price",
    "Revenue",
    "Cost",
    "Profit",
    "Region",
]

NUMERIC_COLUMNS: list[str] = [
    "Quantity",
    "Unit Price",
    "Revenue",
    "Cost",
    "Profit",
]

SUPPORTED_EXTENSIONS: tuple[str, ...] = (".csv", ".xlsx", ".xls")
MAX_UPLOAD_SIZE_MB: int = 25
MAX_UPLOAD_SIZE_BYTES: int = MAX_UPLOAD_SIZE_MB * 1024 * 1024


def load_sample_dataset(file_path: str | Path = "data/sample_business_data.csv") -> pd.DataFrame:
    """Load the built-in sample business dataset from CSV."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Sample dataset not found at: {path}")

    df = pd.read_csv(path)
    if df.empty:
        raise ValueError("Sample dataset is empty.")

    if "Order Date" in df.columns:
        df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")

    return df


def load_uploaded_file(uploaded_file: Any) -> tuple[pd.DataFrame | None, str | None]:
    """Load a CSV or Excel file uploaded via Streamlit.

    Returns:
        Tuple of (DataFrame or None, error_message or None).
    """
    if uploaded_file is None:
        return None, "No file was provided."

    raw_name = getattr(uploaded_file, "name", "") or ""
    safe_name = Path(raw_name).name
    suffix = Path(safe_name).suffix.lower()

    if suffix not in SUPPORTED_EXTENSIONS:
        return None, (
            f"Unsupported file format '{suffix or 'unknown'}'. "
            f"Please upload a CSV or Excel file ({', '.join(SUPPORTED_EXTENSIONS)})."
        )

    file_size = getattr(uploaded_file, "size", None)
    if file_size is None and hasattr(uploaded_file, "getbuffer"):
        file_size = uploaded_file.getbuffer().nbytes
    if isinstance(file_size, (int, float)) and file_size > MAX_UPLOAD_SIZE_BYTES:
        return None, (
            f"File '{safe_name}' exceeds the {MAX_UPLOAD_SIZE_MB} MB upload limit. "
            "Please upload a smaller dataset."
        )

    try:
        if suffix == ".csv":
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file, engine="openpyxl")
    except pd.errors.EmptyDataError:
        return None, "The uploaded file is empty. Please upload a dataset with rows and columns."
    except Exception as exc:
        return None, f"Could not read the uploaded file: {exc}"

    if df.empty:
        return None, "The uploaded dataset contains no rows."

    if "Order Date" in df.columns:
        df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")

    return df, None


def validate_dataset(df: pd.DataFrame | None) -> tuple[bool, list[str]]:
    """Validate that the dataset is non-empty and contains expected columns and types."""
    errors: list[str] = []

    if df is None or df.empty:
        return False, ["Dataset is empty or not loaded."]

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        errors.append(f"Missing required columns: {', '.join(missing_cols)}")

    for col in NUMERIC_COLUMNS:
        if col in df.columns:
            converted = pd.to_numeric(df[col], errors="coerce")
            non_null_original = df[col].notna().sum()
            non_null_converted = converted.notna().sum()
            if non_null_original > 0 and non_null_converted == 0:
                errors.append(f"Column '{col}' must contain numeric values.")

    if "Order Date" in df.columns:
        parsed_dates = pd.to_datetime(df["Order Date"], errors="coerce")
        if df["Order Date"].notna().sum() > 0 and parsed_dates.notna().sum() == 0:
            errors.append("Column 'Order Date' does not contain valid dates.")

    return len(errors) == 0, errors


def get_dataset_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Compute structural metadata, missing values, and duplicate counts."""
    schema_df = pd.DataFrame(
        {
            "Column": df.columns,
            "Data Type": [str(dtype) for dtype in df.dtypes],
            "Missing Values": [int(df[col].isna().sum()) for col in df.columns],
            "Missing (%)": [round(float(df[col].isna().mean() * 100), 2) for col in df.columns],
            "Unique Values": [int(df[col].nunique(dropna=True)) for col in df.columns],
        }
    )

    return {
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "total_missing": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "schema": schema_df,
    }


def clean_dataset(
    df: pd.DataFrame,
    remove_duplicates: bool = True,
    missing_strategy: str = "drop",
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Clean the dataset by normalizing types, removing duplicates, and handling missing values.

    Args:
        df: Input DataFrame.
        remove_duplicates: Whether to drop exact duplicate rows.
        missing_strategy: One of 'drop', 'fill_median', or 'fill_zero'.

    Returns:
        Tuple of (cleaned DataFrame, cleaning report dict).
    """
    if df.empty:
        return df.copy(), {
            "initial_rows": 0,
            "final_rows": 0,
            "duplicates_removed": 0,
            "missing_cells_before": 0,
            "missing_cells_after": 0,
        }

    cleaned = df.copy()
    initial_rows = len(cleaned)
    missing_before = int(cleaned.isna().sum().sum())

    if "Order Date" in cleaned.columns:
        cleaned["Order Date"] = pd.to_datetime(cleaned["Order Date"], errors="coerce")

    for col in NUMERIC_COLUMNS:
        if col in cleaned.columns:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    duplicates_removed = 0
    if remove_duplicates:
        before_dedup = len(cleaned)
        cleaned = cleaned.drop_duplicates().reset_index(drop=True)
        duplicates_removed = before_dedup - len(cleaned)

    if missing_strategy == "drop":
        cleaned = cleaned.dropna().reset_index(drop=True)
    elif missing_strategy == "fill_median":
        for col in cleaned.columns:
            if cleaned[col].isna().any():
                if pd.api.types.is_numeric_dtype(cleaned[col]):
                    median_val = cleaned[col].median()
                    cleaned[col] = cleaned[col].fillna(0 if pd.isna(median_val) else median_val)
                elif pd.api.types.is_datetime64_any_dtype(cleaned[col]):
                    cleaned = cleaned.dropna(subset=[col]).reset_index(drop=True)
                else:
                    mode_series = cleaned[col].mode(dropna=True)
                    fill_val = mode_series.iloc[0] if not mode_series.empty else "Unknown"
                    cleaned[col] = cleaned[col].fillna(fill_val)
    elif missing_strategy == "fill_zero":
        for col in cleaned.columns:
            if cleaned[col].isna().any():
                if pd.api.types.is_numeric_dtype(cleaned[col]):
                    cleaned[col] = cleaned[col].fillna(0)
                elif pd.api.types.is_datetime64_any_dtype(cleaned[col]):
                    cleaned = cleaned.dropna(subset=[col]).reset_index(drop=True)
                else:
                    cleaned[col] = cleaned[col].fillna("Unknown")
    else:
        raise ValueError(f"Unknown missing_strategy '{missing_strategy}'. Use 'drop', 'fill_median', or 'fill_zero'.")

    missing_after = int(cleaned.isna().sum().sum())

    report = {
        "initial_rows": initial_rows,
        "final_rows": len(cleaned),
        "duplicates_removed": duplicates_removed,
        "missing_cells_before": missing_before,
        "missing_cells_after": missing_after,
    }
    return cleaned, report
