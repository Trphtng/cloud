from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

from common.io import load_json
from common.settings import ProjectSettings, load_settings


@lru_cache(maxsize=1)
def get_settings() -> ProjectSettings:
    return load_settings()


@lru_cache(maxsize=1)
def load_prediction_frame() -> pd.DataFrame:
    settings = get_settings()
    predictions_path = Path(settings.resolve_dbfs_fuse_path(settings.storage.predictions_output_path))
    dataframe = pd.read_parquet(predictions_path)
    dataframe["date"] = pd.to_datetime(dataframe["date"])
    return dataframe.sort_values(["ticker", "date"]).reset_index(drop=True)


@lru_cache(maxsize=1)
def load_metrics() -> dict:
    settings = get_settings()
    metrics_path = Path(settings.resolve_dbfs_fuse_path(settings.storage.metrics_output_path))
    return load_json(metrics_path)


def get_prediction_history(ticker: str, limit: int = 30) -> pd.DataFrame:
    predictions = load_prediction_frame()
    filtered = predictions[predictions["ticker"].str.upper() == ticker.upper()]
    if filtered.empty:
        raise KeyError(f"No prediction data available for ticker={ticker}")
    return filtered.tail(limit)


def get_latest_prediction(ticker: str) -> dict:
    metrics = load_metrics()
    history = get_prediction_history(ticker=ticker, limit=30)
    latest_row = history.iloc[-1].to_dict()
    latest_row["date"] = history.iloc[-1]["date"].date()

    return {
        "ticker": ticker.upper(),
        "best_model_name": metrics["best_model_name"],
        "best_rmse": metrics["best_rmse"],
        "latest_prediction": latest_row,
        "history": [
            {**record, "date": pd.Timestamp(record["date"]).date()}
            for record in history.to_dict(orient="records")
        ],
    }


def get_market_data(ticker: str | None = None, limit: int = 100) -> dict:
    dataframe = load_prediction_frame()
    if ticker:
        dataframe = dataframe[dataframe["ticker"].str.upper() == ticker.upper()]
    records = dataframe.tail(limit).copy()
    records["date"] = records["date"].dt.date
    return {"total_records": len(records), "records": records.to_dict(orient="records")}

