from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.io import load_json
from common.logger import get_logger
from common.settings import ProjectSettings

LOGGER = get_logger(__name__)


def load_dashboard_inputs(settings: ProjectSettings) -> tuple[pd.DataFrame, dict]:
    predictions_path = Path(settings.resolve_dbfs_fuse_path(settings.storage.predictions_output_path))
    metrics_path = Path(settings.resolve_dbfs_fuse_path(settings.storage.metrics_output_path))

    predictions = pd.read_parquet(predictions_path)
    predictions["date"] = pd.to_datetime(predictions["date"])
    metrics = load_json(metrics_path)
    return predictions.sort_values(["ticker", "date"]), metrics


def build_multi_stock_figure(predictions: pd.DataFrame) -> go.Figure:
    figure = go.Figure()
    for ticker, frame in predictions.groupby("ticker", sort=False):
        figure.add_trace(
            go.Scatter(
                x=frame["date"],
                y=frame["close"],
                mode="lines",
                name=f"{ticker} close",
            )
        )

    figure.update_layout(
        title="Multi-stock Closing Price Overview",
        template="plotly_white",
        xaxis_title="Date",
        yaxis_title="Closing Price",
        hovermode="x unified",
    )
    return figure


def build_actual_vs_predicted_figure(predictions: pd.DataFrame) -> go.Figure:
    figure = make_subplots(rows=1, cols=1)
    tickers = predictions["ticker"].drop_duplicates().tolist()
    if not tickers:
        raise ValueError("Prediction dataset is empty. Run the training pipeline before generating the dashboard.")

    for index, ticker in enumerate(tickers):
        frame = predictions[predictions["ticker"] == ticker]
        visible = index == 0

        figure.add_trace(
            go.Scatter(
                x=frame["date"],
                y=frame["target_close"],
                mode="lines",
                name=f"{ticker} actual next close",
                visible=visible,
            )
        )
        figure.add_trace(
            go.Scatter(
                x=frame["date"],
                y=frame["prediction"],
                mode="lines",
                name=f"{ticker} predicted next close",
                visible=visible,
            )
        )

    buttons = []
    for index, ticker in enumerate(tickers):
        visibility_mask = [False] * (len(tickers) * 2)
        visibility_mask[index * 2] = True
        visibility_mask[index * 2 + 1] = True
        buttons.append(
            {
                "label": ticker,
                "method": "update",
                "args": [{"visible": visibility_mask}, {"title": f"Actual vs Predicted: {ticker}"}],
            }
        )

    figure.update_layout(
        template="plotly_white",
        title=f"Actual vs Predicted: {tickers[0]}",
        xaxis_title="Date",
        yaxis_title="Next-day Close",
        hovermode="x unified",
        updatemenus=[
            {
                "type": "dropdown",
                "direction": "down",
                "buttons": buttons,
                "x": 1.02,
                "xanchor": "left",
                "y": 1.15,
            }
        ],
    )
    return figure


def render_dashboard_html(predictions: pd.DataFrame, metrics: dict, settings: ProjectSettings) -> str:
    overview_figure = build_multi_stock_figure(predictions)
    comparison_figure = build_actual_vs_predicted_figure(predictions)

    metrics_rows = "".join(
        f"<tr><td>{metric['model_name']}</td><td>{metric['rmse']}</td></tr>"
        for metric in metrics["models"]
    )

    return f"""
    <html>
      <head>
        <title>Stock Prediction Dashboard</title>
        <meta charset="utf-8" />
        <style>
          body {{ font-family: 'Segoe UI', sans-serif; margin: 32px; background: #f7f8fb; color: #1f2937; }}
          .card {{ background: white; padding: 24px; margin-bottom: 24px; border-radius: 16px; box-shadow: 0 10px 30px rgba(15, 23, 42, 0.08); }}
          h1, h2 {{ margin-top: 0; }}
          table {{ width: 100%; border-collapse: collapse; }}
          th, td {{ padding: 12px; border-bottom: 1px solid #e5e7eb; text-align: left; }}
          .hero {{ display: grid; grid-template-columns: 2fr 1fr; gap: 24px; }}
        </style>
      </head>
      <body>
        <div class="card">
          <h1>Cloud Stock Prediction Dashboard</h1>
          <p><strong>Best model:</strong> {metrics['best_model_name']} | <strong>Best RMSE:</strong> {metrics['best_rmse']}</p>
          <p>Generated from parquet -> Spark ETL -> Delta Lake -> Machine Learning artifacts.</p>
        </div>
        <div class="card">
          <h2>Model Benchmark</h2>
          <table>
            <thead><tr><th>Model</th><th>RMSE</th></tr></thead>
            <tbody>{metrics_rows}</tbody>
          </table>
        </div>
        <div class="card">
          <h2>Multi-stock Visualization</h2>
          {overview_figure.to_html(full_html=False, include_plotlyjs='cdn')}
        </div>
        <div class="card">
          <h2>Actual vs Prediction</h2>
          {comparison_figure.to_html(full_html=False, include_plotlyjs=False)}
        </div>
      </body>
    </html>
    """


def generate_dashboard(settings: ProjectSettings) -> str:
    predictions, metrics = load_dashboard_inputs(settings)
    if predictions.empty:
        raise ValueError("Prediction artifact is empty. Dashboard cannot be generated.")
    html = render_dashboard_html(predictions, metrics, settings)
    output_path = Path(settings.resolve_dbfs_fuse_path(settings.storage.dashboard_output_html))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    LOGGER.info("Dashboard HTML generated at %s", output_path)
    return str(output_path)
