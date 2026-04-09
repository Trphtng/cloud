import pandas as pd

from model.trainer import time_based_split


def test_time_based_split_preserves_chronology_per_ticker() -> None:
    dataframe = pd.DataFrame(
        {
            "ticker": ["AAPL"] * 5 + ["MSFT"] * 5,
            "date": pd.date_range("2024-01-01", periods=5).tolist()
            + pd.date_range("2024-02-01", periods=5).tolist(),
            "target_close": range(10),
        }
    )

    train_df, test_df = time_based_split(dataframe, test_size=0.4)
    assert train_df.groupby("ticker").size().to_dict() == {"AAPL": 3, "MSFT": 3}
    assert test_df.groupby("ticker").size().to_dict() == {"AAPL": 2, "MSFT": 2}
    assert train_df.groupby("ticker")["date"].max().lt(test_df.groupby("ticker")["date"].min()).all()

