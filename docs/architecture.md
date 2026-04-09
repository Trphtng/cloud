# Kiến trúc hệ thống

## 1. Kiến trúc logic

```text
                        +----------------------+
                        |   Yahoo Finance API  |
                        |     (yfinance)       |
                        +----------+-----------+
                                   |
                                   v
                    +--------------+---------------+
                    | Ingestion Microservice       |
                    | - fetch multi-stock data     |
                    | - validate schema            |
                    | - save raw parquet           |
                    +--------------+---------------+
                                   |
                                   v
                    +--------------+---------------+
                    | ETL Microservice (Spark)     |
                    | - cleaning / deduplicate     |
                    | - MA10 / MA20 / Lag / RSI    |
                    | - write Delta Lake           |
                    +--------------+---------------+
                                   |
                        +----------+----------+
                        |                     |
                        v                     v
        +---------------+-------------+  +----+------------------+
        | ML Training Microservice    |  | Storage Layer         |
        | - Linear Regression         |  | - Raw Parquet         |
        | - Random Forest             |  | - Processed Parquet   |
        | - Gradient Boosting         |  | - Delta Tables        |
        | - RMSE benchmark            |  | - Model Artifacts     |
        +---------------+-------------+  +----+------------------+
                        |                     |
                        v                     |
             +----------+-----------+         |
             | Prediction Artifacts |<--------+
             | - predictions        |
             | - best model         |
             | - metrics            |
             +----------+-----------+
                        |
            +-----------+-----------+
            |                       |
            v                       v
 +----------+-----------+  +--------+----------------+
 | FastAPI Microservice |  | Plotly Dashboard Service|
 | /predict/{ticker}    |  | actual vs predicted     |
 | /data                |  | multi-stock analytics   |
 +----------------------+  +-------------------------+
```

## 2. Tư duy SOA / Microservices

- `ingestion/` là service lấy dữ liệu và phát hành raw layer.
- `etl/` là service xử lý dữ liệu bằng Spark, ghi Delta Lake.
- `model/` là service huấn luyện, đánh giá và publish prediction artifact.
- `api/` là service phục vụ inference/query cho ứng dụng ngoài.
- `dashboard/` là service tạo lớp trình bày dữ liệu cho người dùng cuối.
- Databricks Jobs đóng vai trò orchestration layer để điều phối các service theo workflow.

## 3. Storage layers

- `data/raw`: raw parquet từ Yahoo Finance.
- `data/processed`: feature parquet sau ETL.
- `data/delta/stock_features`: feature store dạng Delta Lake.
- `data/delta/stock_predictions`: prediction table dạng Delta Lake.
- `artifacts/models`: model tốt nhất đã serialize.
- `artifacts/predictions`: dữ liệu actual/prediction để API và dashboard dùng chung.

## 4. Luồng chạy hàng ngày

1. Databricks Job chạy notebook ingestion để lấy dữ liệu mới nhất.
2. ETL notebook làm sạch dữ liệu và cập nhật feature Delta table.
3. Training notebook train lại model, benchmark RMSE, publish model tốt nhất.
4. Dashboard notebook tạo HTML dashboard mới từ artifact vừa sinh ra.
5. API service đọc artifact để trả dự đoán mới nhất.

