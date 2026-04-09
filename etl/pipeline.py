from __future__ import annotations

from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window

from common.logger import get_logger
from common.settings import ProjectSettings

LOGGER = get_logger(__name__)


def read_raw_parquet(spark: SparkSession, input_dir: str) -> DataFrame:
    LOGGER.info("Reading raw parquet files from %s", input_dir)
    return spark.read.parquet(f"{input_dir}/*.parquet")


def clean_market_data(df: DataFrame) -> DataFrame:
    return (
        df.dropDuplicates(["ticker", "date"])
        .withColumn("date", F.to_date("date"))
        .withColumn("open", F.col("open").cast("double"))
        .withColumn("high", F.col("high").cast("double"))
        .withColumn("low", F.col("low").cast("double"))
        .withColumn("close", F.col("close").cast("double"))
        .withColumn("adj_close", F.col("adj_close").cast("double"))
        .withColumn("volume", F.col("volume").cast("double"))
        .filter(F.col("close").isNotNull() & F.col("volume").isNotNull())
    )


def create_features(df: DataFrame, prediction_horizon: int) -> DataFrame:
    ordered_window = Window.partitionBy("ticker").orderBy("date")
    trailing_10_window = ordered_window.rowsBetween(-9, 0)
    trailing_20_window = ordered_window.rowsBetween(-19, 0)
    trailing_14_window = ordered_window.rowsBetween(-13, 0)

    df = (
        df.withColumn("lag_1", F.lag("close", 1).over(ordered_window))
        .withColumn("lag_2", F.lag("close", 2).over(ordered_window))
        .withColumn("lag_3", F.lag("close", 3).over(ordered_window))
        .withColumn("ma10", F.avg("close").over(trailing_10_window))
        .withColumn("ma20", F.avg("close").over(trailing_20_window))
        .withColumn("daily_return", (F.col("close") - F.col("lag_1")) / F.col("lag_1"))
    )

    df = df.withColumn("price_delta", F.col("close") - F.col("lag_1"))
    df = df.withColumn("gain", F.when(F.col("price_delta") > 0, F.col("price_delta")).otherwise(F.lit(0.0)))
    df = df.withColumn("loss", F.when(F.col("price_delta") < 0, -F.col("price_delta")).otherwise(F.lit(0.0)))
    df = df.withColumn("avg_gain_14", F.avg("gain").over(trailing_14_window))
    df = df.withColumn("avg_loss_14", F.avg("loss").over(trailing_14_window))
    df = df.withColumn(
        "rsi_14",
        F.when(F.col("avg_loss_14") == 0, F.lit(100.0)).otherwise(
            100 - (100 / (1 + (F.col("avg_gain_14") / F.col("avg_loss_14"))))
        ),
    )
    df = df.withColumn("target_close", F.lead("close", prediction_horizon).over(ordered_window))

    # Remove rows with incomplete lagged windows or missing future target.
    return (
        df.drop("price_delta", "gain", "loss", "avg_gain_14", "avg_loss_14")
        .dropna(
            subset=[
                "lag_1",
                "lag_2",
                "lag_3",
                "ma10",
                "ma20",
                "daily_return",
                "rsi_14",
                "target_close",
            ]
        )
        .orderBy("ticker", "date")
    )


def write_processed_parquet(df: DataFrame, output_dir: str) -> None:
    LOGGER.info("Writing processed parquet dataset to %s", output_dir)
    df.write.mode("overwrite").parquet(output_dir)


def write_delta_table(df: DataFrame, settings: ProjectSettings) -> None:
    delta_path = settings.resolve_spark_path(settings.storage.delta_table_path)
    LOGGER.info("Writing Delta table to %s", delta_path)
    df.write.format("delta").mode("overwrite").save(delta_path)

    if settings.is_databricks and settings.databricks.use_unity_catalog:
        full_table_name = (
            f"{settings.databricks.catalog}."
            f"{settings.databricks.schema}."
            f"{settings.databricks.delta_table_name}"
        )
        df.sparkSession.sql(
            f"CREATE SCHEMA IF NOT EXISTS {settings.databricks.catalog}.{settings.databricks.schema}"
        )
        df.sparkSession.sql(
            f"""
            CREATE TABLE IF NOT EXISTS {full_table_name}
            USING DELTA
            LOCATION '{delta_path}'
            """
        )


def run_etl(spark: SparkSession, settings: ProjectSettings) -> DataFrame:
    raw_input_dir = settings.resolve_spark_path(settings.storage.raw_parquet_dir)
    processed_output_dir = settings.resolve_spark_path(settings.storage.processed_parquet_dir)

    raw_df = read_raw_parquet(spark, raw_input_dir)
    cleaned_df = clean_market_data(raw_df)
    feature_df = create_features(cleaned_df, prediction_horizon=settings.data.prediction_horizon)

    write_processed_parquet(feature_df, processed_output_dir)
    write_delta_table(feature_df, settings)
    LOGGER.info("ETL pipeline completed with %s rows", feature_df.count())
    return feature_df
