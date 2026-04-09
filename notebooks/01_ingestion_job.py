# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Ingestion Job
# MAGIC Download dữ liệu Yahoo Finance và lưu raw parquet.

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
from ingestion.service import run_ingestion

settings = load_settings(config_path)
results = run_ingestion(settings=settings)
display(results)

