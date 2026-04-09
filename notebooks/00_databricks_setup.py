# Databricks notebook source
# MAGIC %md
# MAGIC # Stock Prediction Project Setup
# MAGIC Notebook này dùng để cài thư viện và xác nhận repo path trên Databricks.

# COMMAND ----------

# MAGIC %pip install -r /Workspace/Repos/your-user/stock_prediction/requirements.txt

# COMMAND ----------

import sys
from pathlib import Path

REPO_ROOT = Path.cwd()
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

print(f"Repo root: {REPO_ROOT}")

# COMMAND ----------

from common.settings import load_settings

settings = load_settings("configs/app_config.yaml")
print(settings)

