# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Train Job
# MAGIC Train nhiều model, chọn model tốt nhất theo RMSE và sinh prediction artifact.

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
from model.trainer import run_training

settings = load_settings(config_path)
spark = get_spark_session("stock-prediction-training")
artifacts = run_training(settings=settings, spark=spark)
display([artifacts])

