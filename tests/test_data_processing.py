"""Unit tests for modules.data_processing."""

from io import BytesIO
from pathlib import Path
import pandas as pd
import pytest

from modules.data_processing import (
    REQUIRED_COLUMNS,
    clean_dataset,
    get_dataset_summary,
    load_sample_dataset,
    load_uploaded_file,
    validate_dataset,
)

SAMPLE_CSV = Path(__file__).resolve().parent.parent / "data" / "sample_business_data.csv"


def test_load_sample_dataset_structure_and_values() -> None:
    df = load_sample_dataset(SAMPLE_CSV)
    assert 500 <= len(df) <= 1000
    for col in REQUIRED_COLUMNS:
        assert col in df.columns
    # Verify Revenue - Cost == Profit within floating point tolerance
    diff = (df["Revenue"] - df["Cost"] - df["Profit"]).abs().max()
    assert diff < 0.02


def test_validate_dataset_valid_and_invalid() -> None:
    df = load_sample_dataset(SAMPLE_CSV)
    is_valid, errors = validate_dataset(df)
    assert is_valid is True
    assert errors == []

    # Missing required column
    bad_df = df.drop(columns=["Profit"])
    is_valid, errors = validate_dataset(bad_df)
    assert is_valid is False
    assert any("Profit" in e for e in errors)

    # Empty dataset
    is_valid, errors = validate_dataset(pd.DataFrame())
    assert is_valid is False


def test_load_uploaded_file_csv_excel_and_invalid() -> None:
    df_sample = load_sample_dataset(SAMPLE_CSV).head(10)

    # CSV upload
    csv_bytes = BytesIO(df_sample.to_csv(index=False).encode("utf-8"))
    csv_bytes.name = "test.csv"
    loaded_csv, err = load_uploaded_file(csv_bytes)
    assert err is None
    assert loaded_csv is not None and len(loaded_csv) == 10

    # Excel upload
    xlsx_bytes = BytesIO()
    df_sample.to_excel(xlsx_bytes, index=False, engine="openpyxl")
    xlsx_bytes.seek(0)
    xlsx_bytes.name = "test.xlsx"
    loaded_xlsx, err = load_uploaded_file(xlsx_bytes)
    assert err is None
    assert loaded_xlsx is not None and len(loaded_xlsx) == 10

    # Invalid extension
    bad_file = BytesIO(b"hello")
    bad_file.name = "notes.txt"
    loaded_bad, err = load_uploaded_file(bad_file)
    assert loaded_bad is None
    assert err is not None and "Unsupported file format" in err


def test_clean_dataset_duplicates_and_missing_values() -> None:
    df = load_sample_dataset(SAMPLE_CSV).head(5).copy()
    # Add a duplicate row and a missing value
    df_dirty = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    df_dirty.loc[1, "Profit"] = None

    summary = get_dataset_summary(df_dirty)
    assert summary["duplicate_rows"] == 1
    assert summary["total_missing"] == 1

    cleaned_drop, report_drop = clean_dataset(df_dirty, remove_duplicates=True, missing_strategy="drop")
    assert report_drop["duplicates_removed"] == 1
    assert report_drop["missing_cells_after"] == 0
    assert len(cleaned_drop) == 4

    cleaned_median, report_med = clean_dataset(df_dirty, remove_duplicates=True, missing_strategy="fill_median")
    assert report_med["duplicates_removed"] == 1
    assert report_med["missing_cells_after"] == 0
    assert len(cleaned_median) == 5

    cleaned_zero, report_zero = clean_dataset(df_dirty, remove_duplicates=False, missing_strategy="fill_zero")
    assert report_zero["duplicates_removed"] == 0
    assert cleaned_zero.loc[1, "Profit"] == 0
