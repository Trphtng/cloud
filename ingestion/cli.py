from __future__ import annotations

import argparse

from common.settings import load_settings
from ingestion.service import run_ingestion


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download stock data from Yahoo Finance.")
    parser.add_argument("--config", dest="config_path", default=None, help="Path to YAML config file")
    parser.add_argument(
        "--tickers",
        nargs="*",
        default=None,
        help="Optional tickers to override the default configuration",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = load_settings(args.config_path)
    run_ingestion(settings=settings, tickers=args.tickers)


if __name__ == "__main__":
    main()

