from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

DEFAULT_PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _read_yaml(config_path: Path) -> dict[str, Any]:
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as config_file:
        return yaml.safe_load(config_file) or {}


def is_databricks_runtime() -> bool:
    return any(
        os.getenv(variable)
        for variable in ("DATABRICKS_RUNTIME_VERSION", "DB_IS_DRIVER", "DATABRICKS_HOST")
    )


def _coalesce_path(*values: str) -> str:
    for value in values:
        if value:
            return value
    return ""


@dataclass(slots=True)
class StorageConfig:
    raw_parquet_dir: str
    processed_parquet_dir: str
    delta_table_path: str
    predictions_output_path: str
    metrics_output_path: str
    model_registry_dir: str
    dashboard_output_html: str


@dataclass(slots=True)
class DataConfig:
    tickers: list[str]
    start_date: str
    end_date: str
    interval: str
    prediction_horizon: int = 1


@dataclass(slots=True)
class MLConfig:
    target_column: str
    feature_columns: list[str]
    categorical_features: list[str]
    test_size: float
    random_state: int


@dataclass(slots=True)
class APIConfig:
    host: str = "0.0.0.0"
    port: int = 8000


@dataclass(slots=True)
class DatabricksConfig:
    catalog: str = "main"
    schema: str = "stock_prediction"
    delta_table_name: str = "stock_features"
    prediction_table_name: str = "stock_predictions"
    use_unity_catalog: bool = False
    dbfs_base_dir: str = "dbfs:/FileStore/stock_prediction"


@dataclass(slots=True)
class ProjectSettings:
    project_name: str
    environment: str
    data: DataConfig
    storage: StorageConfig
    ml: MLConfig
    api: APIConfig
    databricks: DatabricksConfig
    config_path: Path = field(repr=False)

    @property
    def is_databricks(self) -> bool:
        return is_databricks_runtime()

    @property
    def project_root(self) -> Path:
        return self.config_path.resolve().parent.parent

    def resolve_local_path(self, path_value: str) -> Path:
        path = Path(path_value)
        if path.is_absolute():
            return path
        return self.project_root / path

    def resolve_dbfs_fuse_path(self, path_value: str) -> str:
        if path_value.startswith("dbfs:/"):
            return path_value.replace("dbfs:/", "/dbfs/", 1)
        if self.is_databricks:
            spark_path = self.resolve_spark_path(path_value)
            if spark_path.startswith("dbfs:/"):
                return spark_path.replace("dbfs:/", "/dbfs/", 1)
        return str(self.resolve_local_path(path_value))

    def resolve_spark_path(self, path_value: str) -> str:
        if self.is_databricks:
            if path_value.startswith("dbfs:/"):
                return path_value
            local_path = self.resolve_local_path(path_value)
            relative_path = local_path.relative_to(self.project_root).as_posix()
            return f"{self.databricks.dbfs_base_dir}/{relative_path}"
        return self.resolve_local_path(path_value).as_posix()

    def ensure_directories(self) -> None:
        directories = [
            self.storage.raw_parquet_dir,
            self.storage.processed_parquet_dir,
            self.storage.model_registry_dir,
            Path(self.storage.predictions_output_path).parent.as_posix(),
            Path(self.storage.metrics_output_path).parent.as_posix(),
            Path(self.storage.dashboard_output_html).parent.as_posix(),
        ]
        for directory in directories:
            resolved_directory = (
                Path(self.resolve_dbfs_fuse_path(directory))
                if self.is_databricks
                else self.resolve_local_path(directory)
            )
            resolved_directory.mkdir(parents=True, exist_ok=True)


def load_settings(config_path: str | None = None) -> ProjectSettings:
    config_path_value = _coalesce_path(
        config_path or "",
        os.getenv("APP_CONFIG_PATH", ""),
        "configs/app_config.yaml",
    )
    config_path_obj = Path(config_path_value)
    if not config_path_obj.is_absolute():
        cwd_candidate = Path.cwd() / config_path_obj
        repo_candidate = DEFAULT_PROJECT_ROOT / config_path_obj
        config_path_obj = cwd_candidate if cwd_candidate.exists() else repo_candidate
    data = _read_yaml(config_path_obj)

    project = data.get("project", {})
    storage = data.get("storage", {})
    api = data.get("api", {})
    databricks = data.get("databricks", {})
    ml = data.get("ml", {})

    settings = ProjectSettings(
        project_name=project.get("name", "stock-prediction-databricks"),
        environment=os.getenv("APP_ENV", project.get("environment", "local")),
        data=DataConfig(**data["data"]),
        storage=StorageConfig(**storage),
        ml=MLConfig(**ml),
        api=APIConfig(**api),
        databricks=DatabricksConfig(**databricks),
        config_path=config_path_obj,
    )
    settings.ensure_directories()
    return settings
