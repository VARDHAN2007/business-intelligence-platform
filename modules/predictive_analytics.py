"""Module 5: Beginner-Friendly Predictive Analytics with Scikit-learn."""

from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

MIN_ORDER_ROWS = 20
MIN_FORECAST_MONTHS = 4


def _build_regressor(model_name: str, random_state: int = 42):
    """Instantiate a supported Scikit-learn regression model."""
    if model_name == "Linear Regression":
        return LinearRegression()
    if model_name == "Random Forest Regressor":
        return RandomForestRegressor(n_estimators=100, random_state=random_state, n_jobs=-1)
    raise ValueError(f"Unsupported model '{model_name}'. Choose 'Linear Regression' or 'Random Forest Regressor'.")


def _evaluate_predictions(y_true: np.ndarray | pd.Series, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, MSE, and R² evaluation metrics."""
    return {
        "mae": round(float(mean_absolute_error(y_true, y_pred)), 2),
        "mse": round(float(mean_squared_error(y_true, y_pred)), 2),
        "r2": round(float(r2_score(y_true, y_pred)), 4),
    }


def _train_tabular_model(
    df: pd.DataFrame,
    target_col: str,
    candidate_numeric: list[str],
    candidate_categorical: list[str],
    model_name: str,
) -> dict[str, Any]:
    """Shared helper to train and evaluate an order-level regression model."""
    if df is None or df.empty:
        return {"success": False, "error": "Dataset is empty. Please load a valid dataset first."}

    if target_col not in df.columns:
        return {"success": False, "error": f"Target column '{target_col}' is missing from the dataset."}

    work_df = df.copy()
    if "Order Date" in work_df.columns and "Month_Num" in candidate_numeric:
        work_df["Order Date"] = pd.to_datetime(work_df["Order Date"], errors="coerce")
        work_df["Month_Num"] = work_df["Order Date"].dt.month

    num_features = [c for c in candidate_numeric if c in work_df.columns]
    cat_features = [c for c in candidate_categorical if c in work_df.columns]

    if not num_features and not cat_features:
        return {
            "success": False,
            "error": f"Insufficient feature columns available to predict '{target_col}'.",
        }

    # Drop rows where target is missing or non-numeric
    work_df[target_col] = pd.to_numeric(work_df[target_col], errors="coerce")
    work_df = work_df.dropna(subset=[target_col])

    if len(work_df) < MIN_ORDER_ROWS:
        return {
            "success": False,
            "error": (
                f"Insufficient training data: found {len(work_df)} valid rows, "
                f"but at least {MIN_ORDER_ROWS} rows are required for reliable predictions."
            ),
        }

    X = work_df[num_features + cat_features]
    y = work_df[target_col]

    transformers = []
    if num_features:
        transformers.append(("num", SimpleImputer(strategy="median"), num_features))
    if cat_features:
        cat_pipe = Pipeline(
            [
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("encoder", OneHotEncoder(handle_unknown="ignore")),
            ]
        )
        transformers.append(("cat", cat_pipe, cat_features))

    preprocessor = ColumnTransformer(transformers=transformers)
    pipeline = Pipeline(
        [
            ("preprocessor", preprocessor),
            ("model", _build_regressor(model_name)),
        ]
    )

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)
    metrics = _evaluate_predictions(y_test, y_pred)

    results_df = pd.DataFrame(
        {
            "Actual": np.round(y_test.to_numpy(), 2),
            "Predicted": np.round(y_pred, 2),
        }
    )

    return {
        "success": True,
        "pipeline": pipeline,
        "model_name": model_name,
        "target": target_col,
        "numeric_features": num_features,
        "categorical_features": cat_features,
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "metrics": metrics,
        "test_results": results_df,
    }


def train_sales_prediction_model(
    df: pd.DataFrame,
    model_name: str = "Random Forest Regressor",
) -> dict[str, Any]:
    """Train a model to predict order-level Revenue (Sales value) from order features."""
    return _train_tabular_model(
        df=df,
        target_col="Revenue",
        candidate_numeric=["Quantity", "Unit Price", "Month_Num"],
        candidate_categorical=["Category", "Region"],
        model_name=model_name,
    )


def train_performance_prediction_model(
    df: pd.DataFrame,
    model_name: str = "Random Forest Regressor",
) -> dict[str, Any]:
    """Train a model to predict Business Performance (Profit) from operational features."""
    return _train_tabular_model(
        df=df,
        target_col="Profit",
        candidate_numeric=["Quantity", "Unit Price", "Cost"],
        candidate_categorical=["Category", "Region"],
        model_name=model_name,
    )


def predict_single_record(model_bundle: dict[str, Any], input_values: dict[str, Any]) -> tuple[float | None, str | None]:
    """Validate user inputs and return a single model prediction."""
    if not model_bundle or not model_bundle.get("success"):
        return None, "Model is not trained."

    for num_col in model_bundle.get("numeric_features", []):
        val = input_values.get(num_col)
        if val is None or not isinstance(val, (int, float)) or np.isnan(val):
            return None, f"Invalid numeric input for '{num_col}'."
        if num_col in ("Quantity", "Unit Price", "Cost") and val < 0:
            return None, f"'{num_col}' cannot be negative."
        if num_col == "Quantity" and val <= 0:
            return None, "'Quantity' must be greater than 0."

    feature_cols = model_bundle["numeric_features"] + model_bundle["categorical_features"]
    input_df = pd.DataFrame([{col: input_values.get(col) for col in feature_cols}])

    try:
        prediction = float(model_bundle["pipeline"].predict(input_df)[0])
        return round(prediction, 2), None
    except Exception as exc:
        return None, f"Prediction failed: {exc}"


def forecast_monthly_revenue(
    df: pd.DataFrame,
    months_ahead: int = 3,
    model_name: str = "Linear Regression",
) -> dict[str, Any]:
    """Forecast future monthly revenue using historical monthly totals."""
    if df is None or df.empty:
        return {"success": False, "error": "Dataset is empty."}

    if "Order Date" not in df.columns or "Revenue" not in df.columns:
        return {"success": False, "error": "Columns 'Order Date' and 'Revenue' are required for revenue forecasting."}

    if months_ahead < 1 or months_ahead > 12:
        return {"success": False, "error": "Forecast horizon must be between 1 and 12 months."}

    temp = df.copy()
    temp["Order Date"] = pd.to_datetime(temp["Order Date"], errors="coerce")
    temp["Revenue"] = pd.to_numeric(temp["Revenue"], errors="coerce")
    temp = temp.dropna(subset=["Order Date", "Revenue"])

    if temp.empty:
        return {"success": False, "error": "No valid dates and revenue records found for forecasting."}

    temp["Month_dt"] = temp["Order Date"].dt.to_period("M").dt.to_timestamp()
    monthly = (
        temp.groupby("Month_dt", as_index=False)["Revenue"]
        .sum()
        .sort_values("Month_dt")
        .reset_index(drop=True)
    )

    if len(monthly) < MIN_FORECAST_MONTHS:
        return {
            "success": False,
            "error": (
                f"Insufficient monthly history: found {len(monthly)} month(s), "
                f"but at least {MIN_FORECAST_MONTHS} months are required for reliable forecasting."
            ),
        }

    monthly["time_idx"] = np.arange(len(monthly))
    monthly["month_of_year"] = monthly["Month_dt"].dt.month

    X = monthly[["time_idx", "month_of_year"]]
    y = monthly["Revenue"]

    # Hold out last max(1, 20%) months for honest evaluation
    test_size = max(1, int(round(len(monthly) * 0.2)))
    X_train, X_test = X.iloc[:-test_size], X.iloc[-test_size:]
    y_train, y_test = y.iloc[:-test_size], y.iloc[-test_size:]

    eval_model = _build_regressor(model_name)
    eval_model.fit(X_train, y_train)
    eval_pred = eval_model.predict(X_test)
    metrics = _evaluate_predictions(y_test, eval_pred)

    # Fit on full history for future forecast
    full_model = _build_regressor(model_name)
    full_model.fit(X, y)
    monthly["Fitted"] = np.round(full_model.predict(X), 2)
    monthly["Type"] = "Historical"

    last_dt = monthly["Month_dt"].max()
    future_rows = []
    for step in range(1, months_ahead + 1):
        next_dt = last_dt + pd.DateOffset(months=step)
        next_idx = len(monthly) - 1 + step
        future_rows.append(
            {
                "Month_dt": next_dt,
                "time_idx": next_idx,
                "month_of_year": next_dt.month,
            }
        )

    future_df = pd.DataFrame(future_rows)
    future_df["Revenue"] = np.round(full_model.predict(future_df[["time_idx", "month_of_year"]]), 2)
    future_df["Fitted"] = future_df["Revenue"]
    future_df["Type"] = "Forecast"

    combined = pd.concat([monthly, future_df], ignore_index=True)
    combined["Month"] = combined["Month_dt"].dt.strftime("%Y-%m")

    return {
        "success": True,
        "model_name": model_name,
        "history_months": len(monthly),
        "months_ahead": months_ahead,
        "metrics": metrics,
        "forecast_df": combined[["Month", "Month_dt", "Revenue", "Fitted", "Type"]],
        "future_only": future_df.assign(Month=future_df["Month_dt"].dt.strftime("%Y-%m"))[["Month", "Revenue"]],
    }
