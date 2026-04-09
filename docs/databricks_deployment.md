# Hướng dẫn chạy trên Databricks

## 1. Chuẩn bị repo

1. Import hoặc clone repo này vào Databricks Repos.
2. Mở notebook [00_databricks_setup.py](/d:/code/python/cloud/stock_prediction/notebooks/00_databricks_setup.py).
3. Sửa đường dẫn `%pip install -r ...` cho đúng workspace của bạn.
4. Chạy notebook setup để cài thư viện.

## 2. Cấu hình storage

- Dự án mặc định ghi dữ liệu vào `dbfs:/FileStore/stock_prediction/...` khi chạy trong Databricks runtime.
- Nếu muốn dùng Unity Catalog, đổi `use_unity_catalog: true` trong [app_config.yaml](/d:/code/python/cloud/stock_prediction/configs/app_config.yaml) và chỉnh `catalog`, `schema`.

## 3. Chạy từng bước thủ công

1. Chạy [01_ingestion_job.py](/d:/code/python/cloud/stock_prediction/notebooks/01_ingestion_job.py)
2. Chạy [02_etl_job.py](/d:/code/python/cloud/stock_prediction/notebooks/02_etl_job.py)
3. Chạy [03_train_job.py](/d:/code/python/cloud/stock_prediction/notebooks/03_train_job.py)
4. Chạy [04_dashboard_job.py](/d:/code/python/cloud/stock_prediction/notebooks/04_dashboard_job.py)

## 4. Tạo Databricks Job workflow

- File mẫu job orchestration: [databricks_job.json](/d:/code/python/cloud/stock_prediction/configs/databricks_job.json)
- Workflow logic:

```text
ingestion -> etl -> train -> dashboard
```

- Bạn chỉ cần sửa:
  - `notebook_path`
  - `spark_version`
  - `node_type_id`
  - repo path của bạn

## 5. Lưu ý cho Databricks Free Edition

- Free Edition có giới hạn cluster/runtime, nên ưu tiên chạy thủ công từng notebook hơn là cluster lớn.
- Nếu không dùng Jobs UI đầy đủ, bạn vẫn có thể copy code trong tài liệu [databricks_free_edition_cells.md](/d:/code/python/cloud/stock_prediction/docs/databricks_free_edition_cells.md) vào từng cell.
- Dashboard HTML sẽ được sinh ra trong `artifacts/dashboard/stock_dashboard.html` hoặc tương đương trên DBFS.

