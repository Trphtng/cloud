import pandas as pd

from ingestion.service import _normalise_columns


def test_normalise_columns_adds_required_schema() -> None:
    raw = pd.DataFrame(
        {
            "Date": pd.to_datetime(["2024-01-01", "2024-01-02"]),
            "Open": [10.0, 11.0],
            "High": [12.0, 13.0],
            "Low": [9.0, 10.0],
            "Close": [11.0, 12.0],
            "Adj Close": [11.0, 12.0],
            "Volume": [1000, 1100],
        }
    )

    result = _normalise_columns(raw, ticker="AAPL")
    assert list(result.columns) == [
        "date",
        "open",
        "high",
        "low",
        "close",
        "adj_close",
        "volume",
        "ticker",
        "ingested_at",
    ]
    assert result["ticker"].unique().tolist() == ["AAPL"]

