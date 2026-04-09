from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from common.io import save_json
from common.logger import get_logger
from common.settings import ProjectSettings

LOGGER = get_logger(__name__)


@dataclass(slots=True)
class TrainingArtifacts:
    best_model_name: str
    best_rmse: float
    model_path: str
    metrics_path: str
    predictions_path: str


def _build_model_candidates(random_state: int) -> dict[str, object]:
    return {
        "linear_regression": LinearRegression(),
        "random_forest": RandomForestRegressor(
            n_estimators=300,
            max_depth=10,
            min_samples_leaf=2,
            random_state=random_state,
            n_jobs=-1,
        ),
        "gradient_boosting": GradientBoostingRegressor(random_state=random_state),
    }


def load_feature_dataset(settings: ProjectSettings, spark=None) -> pd.DataFrame:
    delta_path = settings.resolve_spark_path(settings.storage.delta_table_path)
    if spark is not None:
        LOGGER.info("Loading feature dataset from Delta path %s", delta_path)
        dataframe = spark.read.format("delta").load(delta_path).toPandas()
    else:
        processed_dir = settings.resolve_dbfs_fuse_path(settings.storage.processed_parquet_dir)
        LOGGER.info("Loading feature dataset from parquet directory %s", processed_dir)
        dataframe = pd.read_parquet(processed_dir)

    dataframe["date"] = pd.to_datetime(dataframe["date"])
    return dataframe.sort_values(["ticker", "date"]).reset_index(drop=True)


def time_based_split(dataframe: pd.DataFrame, test_size: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    train_parts: list[pd.DataFrame] = []
    test_parts: list[pd.DataFrame] = []

    for _, ticker_frame in dataframe.groupby("ticker", sort=False):
        split_index = max(int(len(ticker_frame) * (1 - test_size)), 1)
        train_parts.append(ticker_frame.iloc[:split_index].copy())
        test_parts.append(ticker_frame.iloc[split_index:].copy())

    train_df = pd.concat(train_parts, ignore_index=True)
    test_df = pd.concat(test_parts, ignore_index=True)
    return train_df, test_df


def build_pipeline(model_name: str, model: object, settings: ProjectSettings) -> Pipeline:
    numeric_features = settings.ml.feature_columns
    categorical_features = settings.ml.categorical_features

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "numeric",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]
                ),
                numeric_features,
            ),
            (
                "categorical",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("onehot", OneHotEncoder(handle_unknown="ignore")),
                    ]
                ),
                categorical_features,
            ),
        ]
    )

    return Pipeline(steps=[("preprocessor", preprocessor), ("model", model)], verbose=False)


def evaluate_models(train_df: pd.DataFrame, test_df: pd.DataFrame, settings: ProjectSettings) -> tuple[str, Pipeline, list[dict]]:
    feature_columns = settings.ml.feature_columns + settings.ml.categorical_features
    target_column = settings.ml.target_column

    X_train = train_df[feature_columns]
    y_train = train_df[target_column]
    X_test = test_df[feature_columns]
    y_test = test_df[target_column]

    metrics: list[dict] = []
    best_model_name = ""
    best_pipeline: Pipeline | None = None
    best_rmse = float("inf")

    for model_name, estimator in _build_model_candidates(settings.ml.random_state).items():
        pipeline = build_pipeline(model_name=model_name, model=estimator, settings=settings)
        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_test)
        rmse = mean_squared_error(y_test, predictions, squared=False)
        metrics.append({"model_name": model_name, "rmse": round(float(rmse), 6)})
        LOGGER.info("Model %s achieved RMSE %.6f", model_name, rmse)

        if rmse < best_rmse:
            best_rmse = rmse
            best_model_name = model_name
            best_pipeline = pipeline

    if best_pipeline is None:
        raise RuntimeError("No model was trained successfully.")

    metrics.sort(key=lambda item: item["rmse"])
    return best_model_name, best_pipeline, metrics


def create_prediction_dataset(
    best_pipeline: Pipeline,
    full_df: pd.DataFrame,
    train_df: pd.DataFrame,
    settings: ProjectSettings,
) -> pd.DataFrame:
    feature_columns = settings.ml.feature_columns + settings.ml.categorical_features
    prediction_df = full_df.copy()
    prediction_df["prediction"] = best_pipeline.predict(prediction_df[feature_columns])

    train_keys = set(zip(train_df["ticker"], train_df["date"]))
    prediction_df["dataset_split"] = prediction_df.apply(
        lambda row: "train" if (row["ticker"], row["date"]) in train_keys else "test",
        axis=1,
    )
    prediction_df["prediction_error"] = prediction_df[settings.ml.target_column] - prediction_df["prediction"]
    return prediction_df


def save_training_artifacts(
    best_model_name: str,
    best_pipeline: Pipeline,
    metrics: list[dict],
    predictions: pd.DataFrame,
    settings: ProjectSettings,
) -> TrainingArtifacts:
    model_dir = Path(settings.resolve_dbfs_fuse_path(settings.storage.model_registry_dir))
    metrics_path = Path(settings.resolve_dbfs_fuse_path(settings.storage.metrics_output_path))
    predictions_path = Path(settings.resolve_dbfs_fuse_path(settings.storage.predictions_output_path))

    model_dir.mkdir(parents=True, exist_ok=True)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    predictions_path.parent.mkdir(parents=True, exist_ok=True)

    model_path = model_dir / "best_model.joblib"
    joblib.dump(best_pipeline, model_path)
    predictions.to_parquet(predictions_path, index=False)
    save_json(
        {
            "best_model_name": best_model_name,
            "best_rmse": metrics[0]["rmse"],
            "models": metrics,
        },
        metrics_path,
    )
    LOGGER.info("Saved best model to %s", model_path)
    LOGGER.info("Saved predictions to %s", predictions_path)

    return TrainingArtifacts(
        best_model_name=best_model_name,
        best_rmse=metrics[0]["rmse"],
        model_path=str(model_path),
        metrics_path=str(metrics_path),
        predictions_path=str(predictions_path),
    )


def write_prediction_delta(predictions: pd.DataFrame, settings: ProjectSettings, spark=None) -> None:
    if spark is None:
        return

    prediction_spark_df = spark.createDataFrame(predictions)
    output_path = settings.resolve_spark_path("data/delta/stock_predictions")
    prediction_spark_df.write.format("delta").mode("overwrite").save(output_path)
    LOGGER.info("Saved prediction Delta table to %s", output_path)


def run_training(settings: ProjectSettings, spark=None) -> TrainingArtifacts:
    full_df = load_feature_dataset(settings=settings, spark=spark)
    train_df, test_df = time_based_split(full_df, test_size=settings.ml.test_size)
    best_model_name, best_pipeline, metrics = evaluate_models(train_df, test_df, settings)
    predictions = create_prediction_dataset(best_pipeline, full_df, train_df, settings)
    artifacts = save_training_artifacts(best_model_name, best_pipeline, metrics, predictions, settings)
    write_prediction_delta(predictions, settings, spark=spark)
    return artifacts

