from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query

from api.schemas import DataResponse, PredictionResponse
from api.service import get_latest_prediction, get_market_data

app = FastAPI(
    title="Stock Prediction API",
    description="FastAPI service for serving market data and predictions generated on Databricks.",
    version="1.0.0",
)


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/predict/{ticker}", response_model=PredictionResponse)
def predict_ticker(ticker: str) -> PredictionResponse:
    try:
        payload = get_latest_prediction(ticker)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    return PredictionResponse(**payload)


@app.get("/data", response_model=DataResponse)
def get_data(
    ticker: str | None = Query(default=None, description="Optional ticker filter"),
    limit: int = Query(default=100, ge=1, le=5000),
) -> DataResponse:
    payload = get_market_data(ticker=ticker, limit=limit)
    return DataResponse(**payload)
