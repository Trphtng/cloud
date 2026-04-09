# Databricks notebook source
# MAGIC %md
# MAGIC # 04 - Dashboard Job
# MAGIC Tạo dashboard HTML tương tác từ prediction artifact.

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
from dashboard.plotly_service import generate_dashboard

settings = load_settings(config_path)
dashboard_path = generate_dashboard(settings)
print(dashboard_path)

# COMMAND ----------

displayHTML(open(dashboard_path, "r", encoding="utf-8").read())

