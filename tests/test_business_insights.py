"""Unit tests for modules.business_insights."""

from pathlib import Path
import pandas as pd

from modules.business_insights import generate_business_insights
from modules.data_processing import load_sample_dataset

SAMPLE_CSV = Path(__file__).resolve().parent.parent / "data" / "sample_business_data.csv"


def test_generate_business_insights_on_sample_data() -> None:
    df = load_sample_dataset(SAMPLE_CSV)
    result = generate_business_insights(df)

    assert "insights" in result and "recommendations" in result
    assert len(result["insights"]) >= 4
    assert len(result["recommendations"]) >= 2

    topics = {item["topic"] for item in result["insights"]}
    assert "Top Revenue Driver" in topics
    assert "Category Profitability" in topics


def test_generate_business_insights_detects_decline_and_empty() -> None:
    # Empty DataFrame
    empty_res = generate_business_insights(pd.DataFrame())
    assert empty_res["insights"] == []
    assert len(empty_res["recommendations"]) == 1

    # Synthetic declining dataset
    df_decline = pd.DataFrame(
        {
            "Order ID": [f"ORD-{i}" for i in range(1, 7)],
            "Order Date": pd.to_datetime(["2024-01-15", "2024-02-15", "2024-03-15", "2024-04-15", "2024-05-15", "2024-06-15"]),
            "Customer ID": ["C1"] * 6,
            "Product Name": ["Prod A"] * 6,
            "Category": ["Cat A"] * 6,
            "Quantity": [10, 10, 10, 2, 2, 1],
            "Unit Price": [100.0] * 6,
            "Revenue": [1000.0, 1000.0, 1000.0, 200.0, 200.0, 100.0],
            "Cost": [500.0, 500.0, 500.0, 100.0, 100.0, 50.0],
            "Profit": [500.0, 500.0, 500.0, 100.0, 100.0, 50.0],
            "Region": ["North"] * 6,
        }
    )
    res = generate_business_insights(df_decline)
    assert any("Declining revenue trend" in item["title"] for item in res["insights"])
