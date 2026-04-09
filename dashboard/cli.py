from __future__ import annotations

import argparse

from common.settings import load_settings
from dashboard.plotly_service import generate_dashboard


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate interactive Plotly dashboard.")
    parser.add_argument("--config", dest="config_path", default=None, help="Path to YAML config file")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = load_settings(args.config_path)
    generate_dashboard(settings)


if __name__ == "__main__":
    main()
