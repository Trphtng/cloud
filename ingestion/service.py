from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

from common.logger import get_logger
from common.settings import ProjectSettings

LOGGER = get_logger(__name__)


@dataclass(slots=True)
class IngestionResult:
    ticker: str
    rows: int
    output_path: str


def _normalise_columns(dataframe: pd.DataFrame, ticker: str) -> pd.DataFrame:
    if isinstance(dataframe.columns, pd.MultiIndex):
        dataframe.columns = dataframe.columns.get_level_values(0)

    cleaned = dataframe.reset_index()
    cleaned.columns = [str(column).strip().lower().replace(" ", "_") for column in cleaned.columns]
    cleaned["ticker"] = ticker
    cleaned["ingested_at"] = datetime.now(timezone.utc)

    if "adj_close" not in cleaned.columns and "adj close" in cleaned.columns:
        cleaned.rename(columns={"adj close": "adj_close"}, inplace=True)

    cleaned.rename(columns={"date": "date"}, inplace=True)

    expected_columns = [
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
    for column in expected_columns:
        if column not in cleaned.columns:
            cleaned[column] = None

    cleaned["date"] = pd.to_datetime(cleaned["date"], utc=True).dt.tz_localize(None)
    cleaned = cleaned[expected_columns].sort_values("date").reset_index(drop=True)
    return cleaned


def fetch_single_ticker(
    ticker: str,
    start_date: str,
    end_date: str,
    interval: str,
) -> pd.DataFrame:
    LOGGER.info("Downloading market data for %s", ticker)
    dataframe = yf.download(
        tickers=ticker,
        start=start_date,
        end=end_date,
        interval=interval,
        progress=False,
        auto_adjust=False,
        threads=False,
    )
    if dataframe.empty:
        raise ValueError(f"No data returned for ticker={ticker}")
    return _normalise_columns(dataframe, ticker=ticker)


def save_raw_dataset(dataframe: pd.DataFrame, output_dir: Path, ticker: str) -> str:
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{ticker.lower()}.parquet"
    dataframe.to_parquet(output_path, index=False)
    LOGGER.info("Saved raw dataset for %s to %s", ticker, output_path)
    return str(output_path)


def run_ingestion(settings: ProjectSettings, tickers: list[str] | None = None) -> list[IngestionResult]:
    selected_tickers = tickers or settings.data.tickers
    raw_output_dir = Path(settings.resolve_dbfs_fuse_path(settings.storage.raw_parquet_dir))

    results: list[IngestionResult] = []
    combined_frames: list[pd.DataFrame] = []

    for ticker in selected_tickers:
        try:
            frame = fetch_single_ticker(
                ticker=ticker,
                start_date=settings.data.start_date,
                end_date=settings.data.end_date,
                interval=settings.data.interval,
            )
        except Exception as error:
            LOGGER.exception("Failed to ingest ticker %s: %s", ticker, error)
            continue

        combined_frames.append(frame)
        output_path = save_raw_dataset(frame, raw_output_dir, ticker=ticker)
        results.append(IngestionResult(ticker=ticker, rows=len(frame), output_path=output_path))

    if not combined_frames:
        raise RuntimeError("Ingestion failed for all tickers. Please verify network access and ticker symbols.")

    combined_dataset = pd.concat(combined_frames, ignore_index=True).sort_values(["ticker", "date"])
    combined_output_path = raw_output_dir / "all_tickers.parquet"
    combined_dataset.to_parquet(combined_output_path, index=False)
    LOGGER.info("Saved combined raw dataset to %s", combined_output_path)
    return results
