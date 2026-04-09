# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - ETL Job
# MAGIC Làm sạch dữ liệu, tạo feature và lưu Delta Lake.

# COMMAND ----------

import sys
from pathlib import Path

dbutils.widgets.text("config_path", "configs/app_config.yaml")
config_path = dbutils.widgets.get("config_path")

REPO_ROOT = Path.cwd()
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

# COMMAND ----------

from common.settings import load_settings
from common.spark import get_spark_session
from etl.pipeline import run_etl

settings = load_settings(config_path)
spark = get_spark_session("stock-prediction-etl")
feature_df = run_etl(spark=spark, settings=settings)
display(feature_df.limit(20))

