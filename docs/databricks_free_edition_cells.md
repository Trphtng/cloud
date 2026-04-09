# Code để dán trực tiếp vào Databricks Free Edition

## Cell 1: Cài thư viện

```python
%pip install yfinance pandas numpy scikit-learn pyyaml joblib plotly pyspark delta-spark pyarrow fastapi uvicorn
dbutils.library.restartPython()
```

## Cell 2: Thiết lập repo path

```python
import sys
from pathlib import Path

REPO_ROOT = Path("/Workspace/Repos/your-user/stock_prediction")
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))
```

## Cell 3: Ingestion

```python
from common.settings import load_settings
from ingestion.service import run_ingestion

settings = load_settings("/Workspace/Repos/your-user/stock_prediction/configs/app_config.yaml")
run_ingestion(settings)
```

## Cell 4: ETL

```python
from common.spark import get_spark_session
from etl.pipeline import run_etl

spark = get_spark_session("stock-prediction-etl")
feature_df = run_etl(spark, settings)
display(feature_df.limit(10))
```

## Cell 5: Train model

```python
from model.trainer import run_training

artifacts = run_training(settings, spark=spark)
artifacts
```

## Cell 6: Dashboard

```python
from dashboard.plotly_service import generate_dashboard

dashboard_path = generate_dashboard(settings)
displayHTML(open(dashboard_path, "r", encoding="utf-8").read())
```

## Cell 7: Kiểm tra dữ liệu Delta

```python
delta_path = settings.resolve_spark_path(settings.storage.delta_table_path)
display(spark.read.format("delta").load(delta_path).limit(20))
```

