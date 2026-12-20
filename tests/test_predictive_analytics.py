"""Unit tests for modules.predictive_analytics."""

from pathlib import Path
import pandas as pd

from modules.data_processing import load_sample_dataset
from modules.predictive_analytics import (
    forecast_monthly_revenue,
    predict_single_record,
    train_performance_prediction_model,
    train_sales_prediction_model,
)

SAMPLE_CSV = Path(__file__).resolve().parent.parent / "data" / "sample_business_data.csv"


def test_sales_prediction_training_and_inference() -> None:
    df = load_sample_dataset(SAMPLE_CSV)
    bundle = train_sales_prediction_model(df, model_name="Linear Regression")
    assert bundle["success"] is True
    assert set(bundle["metrics"].keys()) == {"mae", "mse", "r2"}
    assert bundle["metrics"]["r2"] > 0.7

    pred, err = predict_single_record(
        bundle,
        {
            "Quantity": 5,
            "Unit Price": 250.0,
            "Month_Num": 6,
            "Category": "Electronics",
            "Region": "North",
        },
    )
    assert err is None
    assert pred is not None and pred > 0


def test_performance_prediction_training_and_invalid_input() -> None:
    df = load_sample_dataset(SAMPLE_CSV)
    bundle = train_performance_prediction_model(df, model_name="Random Forest Regressor")
    assert bundle["success"] is True
    assert bundle["metrics"]["r2"] > 0.5

    # Negative quantity should be rejected
    pred, err = predict_single_record(
        bundle,
        {
            "Quantity": -2,
            "Unit Price": 200.0,
            "Cost": 120.0,
            "Category": "Furniture",
            "Region": "East",
        },
    )
    assert pred is None
    assert err is not None and "cannot be negative" in err


def test_revenue_forecasting_and_insufficient_data() -> None:
    df = load_sample_dataset(SAMPLE_CSV)
    res = forecast_monthly_revenue(df, months_ahead=3, model_name="Linear Regression")
    assert res["success"] is True
    assert len(res["future_only"]) == 3
    assert set(res["metrics"].keys()) == {"mae", "mse", "r2"}

    # Insufficient rows for tabular training
    tiny_df = df.head(5)
    tiny_res = train_sales_prediction_model(tiny_df)
    assert tiny_res["success"] is False
    assert "Insufficient training data" in tiny_res["error"]

    # Insufficient months for forecasting
    one_month_df = df[df["Order Date"].dt.to_period("M") == df["Order Date"].dt.to_period("M").iloc[0]]
    fc_err = forecast_monthly_revenue(one_month_df, months_ahead=3)
    assert fc_err["success"] is False
    assert "Insufficient monthly history" in fc_err["error"]
