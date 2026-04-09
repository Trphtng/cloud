from __future__ import annotations

import argparse

from common.settings import load_settings
from common.spark import get_spark_session
from model.trainer import run_training


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train forecasting models and save artifacts.")
    parser.add_argument("--config", dest="config_path", default=None, help="Path to YAML config file")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = load_settings(args.config_path)
    spark = get_spark_session(app_name="stock-prediction-training", enable_delta=True)
    try:
        run_training(settings=settings, spark=spark)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()

