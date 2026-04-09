from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


def ensure_parent_directory(path_value: str | Path) -> Path:
    path = Path(path_value)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def save_json(payload: dict[str, Any], output_path: str | Path) -> None:
    path = ensure_parent_directory(output_path)
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2, ensure_ascii=False)


def load_json(input_path: str | Path) -> dict[str, Any]:
    path = Path(input_path)
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_dataframe(df: pd.DataFrame, output_path: str | Path) -> None:
    path = ensure_parent_directory(output_path)
    df.to_parquet(path, index=False)


def load_dataframe(input_path: str | Path) -> pd.DataFrame:
    return pd.read_parquet(input_path)

