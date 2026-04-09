from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, Field


class PredictionRecord(BaseModel):
    ticker: str
    date: date
    close: float
    target_close: float
    prediction: float
    dataset_split: str
    prediction_error: float


class PredictionResponse(BaseModel):
    ticker: str
    best_model_name: str
    best_rmse: float
    latest_prediction: PredictionRecord
    history: list[PredictionRecord] = Field(default_factory=list)


class DataResponse(BaseModel):
    total_records: int
    records: list[dict[str, Any]]

