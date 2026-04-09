from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession

from common.settings import is_databricks_runtime


def _java_executable_available() -> bool:
    if shutil.which("java"):
        return True

    java_home = os.getenv("JAVA_HOME")
    if not java_home:
        return False

    java_executable = Path(java_home) / "bin" / ("java.exe" if os.name == "nt" else "java")
    return java_executable.exists()


def _prepare_local_spark_runtime() -> None:
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)

    if not _java_executable_available():
        raise RuntimeError(
            "Local Spark requires Java but no Java runtime was found. "
            "Please install JDK 11 or JDK 17, then set JAVA_HOME and add %JAVA_HOME%\\bin to PATH. "
            "After that, reopen the terminal and rerun the ETL or training step."
        )


def get_spark_session(app_name: str, enable_delta: bool = True) -> SparkSession:
    builder = SparkSession.builder.appName(app_name)

    if not is_databricks_runtime():
        _prepare_local_spark_runtime()
        builder = builder.master("local[*]")

    if not enable_delta:
        return builder.getOrCreate()

    builder = (
        builder.config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.databricks.delta.retentionDurationCheck.enabled", "false")
    )
    return configure_spark_with_delta_pip(builder).getOrCreate()
