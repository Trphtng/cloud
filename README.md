# Hệ thống phân tích và dự đoán giá cổ phiếu trên nền tảng Cloud sử dụng Databricks

Đây là project theo hướng `production mini` cho đề tài đồ án:

> Hệ thống phân tích và dự đoán giá cổ phiếu trên nền tảng Cloud sử dụng Databricks

Project được thiết kế theo tư duy `Microservices / SOA`, trong đó mỗi nghiệp vụ chính là một service độc lập, có thể chạy riêng hoặc được điều phối bởi `Databricks Jobs`.

## 1. Điểm nổi bật của hệ thống

- Hỗ trợ multi-stock: `AAPL`, `TSLA`, `MSFT`
- Ingestion từ dữ liệu thật của Yahoo Finance qua `yfinance`
- ETL bằng `PySpark` + `Delta Lake`
- Feature engineering gồm `MA10`, `MA20`, `Lag`, `RSI`
- Train 3 mô hình: `Linear Regression`, `Random Forest`, `Gradient Boosting`
- Benchmark bằng `RMSE` và tự chọn model tốt nhất
- Sinh prediction artifact dùng chung cho API và dashboard
- Dashboard `Plotly` tương tác
- `FastAPI` cung cấp endpoint `/predict/{ticker}` và `/data`
- Có notebook và Databricks Job template cho workflow hàng ngày

## 2. Cấu trúc project

```text
stock_prediction/
|-- api/
|   |-- main.py
|   |-- schemas.py
|   `-- service.py
|-- common/
|   |-- io.py
|   |-- logger.py
|   |-- settings.py
|   `-- spark.py
|-- configs/
|   |-- app_config.yaml
|   `-- databricks_job.json
|-- dashboard/
|   |-- cli.py
|   `-- plotly_service.py
|-- docs/
|   |-- architecture.md
|   |-- databricks_deployment.md
|   `-- databricks_free_edition_cells.md
|-- etl/
|   |-- cli.py
|   `-- pipeline.py
|-- ingestion/
|   |-- cli.py
|   `-- service.py
|-- model/
|   |-- cli.py
|   `-- trainer.py
|-- notebooks/
|   |-- 00_databricks_setup.py
|   |-- 01_ingestion_job.py
|   |-- 02_etl_job.py
|   |-- 03_train_job.py
|   `-- 04_dashboard_job.py
|-- tests/
|   |-- test_ingestion_service.py
|   `-- test_model_trainer.py
|-- .env.example
|-- requirements.txt
`-- README.md
```

## 3. Kiến trúc microservices / SOA

```text
Client / User
     |
     v
FastAPI Service ----> Prediction Artifacts <---- ML Training Service
     |                                             ^
     v                                             |
Dashboard Service <--------------------------------+
     ^
     |
ETL Service (Spark + Delta Lake) <---- Ingestion Service (Yahoo Finance)
     |
     v
Parquet / Delta Lake / Model Artifacts
```

Chi tiết hơn xem tại [architecture.md](/d:/code/python/cloud/stock_prediction/docs/architecture.md).

Tài liệu chạy chi tiết xem tại [run_guide.md](/d:/code/python/cloud/stock_prediction/docs/run_guide.md).

## 4. Chức năng từng service

### 4.1 Ingestion Service

- File chính: [service.py](/d:/code/python/cloud/stock_prediction/ingestion/service.py)
- Nhiệm vụ:
  - tải dữ liệu từ Yahoo Finance
  - chuẩn hóa schema
  - lưu raw parquet theo từng ticker và file tổng

Chạy local:

```bash
python -m ingestion.cli --config configs/app_config.yaml
```

### 4.2 ETL Service

- File chính: [pipeline.py](/d:/code/python/cloud/stock_prediction/etl/pipeline.py)
- Nhiệm vụ:
  - clean dữ liệu
  - tạo feature `lag_1`, `lag_2`, `lag_3`
  - tạo `ma10`, `ma20`
  - tính `RSI 14`
  - sinh `target_close`
  - lưu parquet processed và Delta table

Chạy local:

```bash
python -m etl.cli --config configs/app_config.yaml
```

### 4.3 Model Training Service

- File chính: [trainer.py](/d:/code/python/cloud/stock_prediction/model/trainer.py)
- Train các model:
  - Linear Regression
  - Random Forest
  - Gradient Boosting
- So sánh theo `RMSE`
- Lưu:
  - `best_model.joblib`
  - `model_metrics.json`
  - `latest_predictions.parquet`

Chạy local:

```bash
python -m model.cli --config configs/app_config.yaml
```

### 4.4 Dashboard Service

- File chính: [plotly_service.py](/d:/code/python/cloud/stock_prediction/dashboard/plotly_service.py)
- Sinh dashboard HTML tương tác gồm:
  - biểu đồ giá đóng cửa nhiều mã
  - actual vs predicted cho từng ticker
  - bảng benchmark model

Chạy local:

```bash
python -m dashboard.cli --config configs/app_config.yaml
```

### 4.5 API Service

- File chính: [main.py](/d:/code/python/cloud/stock_prediction/api/main.py)
- Endpoint:
  - `GET /predict/{ticker}`
  - `GET /data?ticker=AAPL&limit=100`

Chạy local:

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

## 5. Workflow Databricks

Workflow chuẩn:

```text
ingestion -> etl -> train -> dashboard
```

- Notebook orchestration nằm trong thư mục [notebooks](/d:/code/python/cloud/stock_prediction/notebooks)
- Job template nằm trong [databricks_job.json](/d:/code/python/cloud/stock_prediction/configs/databricks_job.json)

## 6. Cách chạy đầy đủ

### Chạy local

1. Cài thư viện:

```bash
pip install -r requirements.txt
```

2. Cài `JDK 11` hoặc `JDK 17` nếu muốn chạy Spark ETL local, sau đó cấu hình:

```powershell
$env:JAVA_HOME="C:\\Program Files\\Java\\jdk-17"
$env:PATH="$env:JAVA_HOME\\bin;$env:PATH"
```

3. Chạy pipeline theo thứ tự:

```bash
python -m ingestion.cli --config configs/app_config.yaml
python -m etl.cli --config configs/app_config.yaml
python -m model.cli --config configs/app_config.yaml
python -m dashboard.cli --config configs/app_config.yaml
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

### Chạy trên Databricks

1. Cài dependencies bằng notebook setup.
2. Chạy các notebook từ `01` đến `04`.
3. Tạo Job workflow từ file JSON mẫu.

Chi tiết xem [databricks_deployment.md](/d:/code/python/cloud/stock_prediction/docs/databricks_deployment.md).

## 7. Feature engineering được triển khai

- `MA10`: trung bình động 10 phiên
- `MA20`: trung bình động 20 phiên
- `lag_1`, `lag_2`, `lag_3`: giá close của các phiên trước
- `daily_return`: tỷ lệ thay đổi ngày hiện tại so với ngày trước
- `RSI 14`: chỉ báo sức mạnh tương đối
- `target_close`: giá close ở `t+1` dùng làm nhãn dự đoán

## 8. Artifact đầu ra

- Raw parquet: `data/raw/*.parquet`
- Processed parquet: `data/processed/`
- Delta feature store: `data/delta/stock_features`
- Prediction Delta table: `data/delta/stock_predictions`
- Model artifact: `artifacts/models/best_model.joblib`
- Metrics: `artifacts/model_metrics/model_metrics.json`
- Predictions: `artifacts/predictions/latest_predictions.parquet`
- Dashboard HTML: `artifacts/dashboard/stock_dashboard.html`

## 9. Mức độ phù hợp cho đồ án 9-10 điểm

Project này không đi theo dạng demo notebook rời rạc mà có đủ:

- phân tầng dữ liệu rõ ràng
- pipeline ETL bằng Spark + Delta Lake
- kiến trúc service-based
- benchmark nhiều model
- API phục vụ dự đoán
- dashboard tương tác
- Databricks workflow automation
- tài liệu triển khai và code có chú thích ở phần quan trọng

## 10. Mở rộng thêm nếu muốn

- thêm model `XGBoost`, `LSTM`, `Prophet`
- tích hợp MLflow Model Registry
- thêm monitoring drift
- triển khai API bằng Docker + Azure App Service / AWS ECS
- thêm alert khi mô hình suy giảm chất lượng
