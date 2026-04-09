# Hướng dẫn chạy hệ thống

Tài liệu này hướng dẫn chạy project theo 2 cách:

1. Chạy local trên máy cá nhân
2. Chạy trên Databricks

---

## 1. Yêu cầu môi trường

Trước khi chạy, cần chuẩn bị:

- Python `3.10+`
- `pip`
- Kết nối Internet để tải dữ liệu từ Yahoo Finance
- Nếu chạy cloud: tài khoản Databricks
- Nếu chạy local với Spark ETL: cài `JDK 11` hoặc `JDK 17`

Khuyến nghị:

- Tạo virtual environment riêng cho project
- Dùng thư mục repo gốc làm working directory

Lưu ý rất quan trọng với ETL local:

- `PySpark` bắt buộc cần Java
- cần cấu hình `JAVA_HOME`
- cần thêm `%JAVA_HOME%\\bin` vào `PATH`

---

## 2. Cấu hình project

File cấu hình chính:

- [app_config.yaml](/d:/code/python/cloud/stock_prediction/configs/app_config.yaml)

Các thông số quan trọng:

- `tickers`: danh sách mã cổ phiếu cần xử lý
- `start_date`, `end_date`: khoảng thời gian lấy dữ liệu
- `prediction_horizon`: số ngày dự đoán trước
- `delta_table_path`: nơi lưu Delta table
- `predictions_output_path`: file prediction đầu ra
- `model_registry_dir`: nơi lưu model tốt nhất

Ví dụ mặc định:

```yaml
data:
  tickers:
    - AAPL
    - TSLA
    - MSFT
```

---

## 3. Chạy local từng bước

### Bước 1: Cài thư viện

Tại thư mục project:

```bash
pip install -r requirements.txt
```

### Bước 2: Chạy ingestion

```bash
python -m ingestion.cli --config configs/app_config.yaml
```

Kết quả:

- Dữ liệu thô được lưu tại `data/raw/`
- Có file theo từng ticker và file tổng `all_tickers.parquet`

### Bước 3: Chạy ETL Spark + Delta Lake

```bash
python -m etl.cli --config configs/app_config.yaml
```

Kết quả:

- Dữ liệu sau xử lý lưu ở `data/processed/`
- Feature Delta table lưu ở `data/delta/stock_features`

### Bước 4: Train model

```bash
python -m model.cli --config configs/app_config.yaml
```

Kết quả:

- Lưu model tốt nhất tại `artifacts/models/best_model.joblib`
- Lưu metrics tại `artifacts/model_metrics/model_metrics.json`
- Lưu prediction tại `artifacts/predictions/latest_predictions.parquet`

### Bước 5: Tạo dashboard

```bash
python -m dashboard.cli --config configs/app_config.yaml
```

Kết quả:

- Dashboard HTML được sinh tại `artifacts/dashboard/stock_dashboard.html`

### Bước 6: Chạy API

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

Sau đó truy cập:

- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/predict/AAPL`
- `http://127.0.0.1:8000/data?limit=20`

---

## 4. Thứ tự chạy chuẩn

Luôn chạy theo đúng thứ tự sau:

```text
ingestion -> etl -> train -> dashboard -> api
```

Nếu bỏ qua bước ETL hoặc train thì API và dashboard sẽ không có artifact mới để đọc.

---

## 5. Chạy nhanh toàn bộ local

Bạn có thể chạy tuần tự các lệnh sau:

```bash
python -m ingestion.cli --config configs/app_config.yaml
python -m etl.cli --config configs/app_config.yaml
python -m model.cli --config configs/app_config.yaml
python -m dashboard.cli --config configs/app_config.yaml
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## 6. Chạy trên Databricks

### Bước 1: Import repo vào Databricks Repos

Đưa toàn bộ source code lên Databricks Repos hoặc import thủ công.

### Bước 2: Cài dependencies

Mở notebook:

- [00_databricks_setup.py](/d:/code/python/cloud/stock_prediction/notebooks/00_databricks_setup.py)

Điều chỉnh `%pip install -r ...` theo đúng repo path của bạn rồi chạy notebook.

### Bước 3: Chạy từng notebook

Chạy lần lượt:

1. [01_ingestion_job.py](/d:/code/python/cloud/stock_prediction/notebooks/01_ingestion_job.py)
2. [02_etl_job.py](/d:/code/python/cloud/stock_prediction/notebooks/02_etl_job.py)
3. [03_train_job.py](/d:/code/python/cloud/stock_prediction/notebooks/03_train_job.py)
4. [04_dashboard_job.py](/d:/code/python/cloud/stock_prediction/notebooks/04_dashboard_job.py)

### Bước 4: Tạo workflow Databricks Jobs

File mẫu:

- [databricks_job.json](/d:/code/python/cloud/stock_prediction/configs/databricks_job.json)

Workflow:

```text
ingestion -> etl -> train -> dashboard
```

Bạn cần sửa:

- `notebook_path`
- thông số cluster
- repo path thực tế

---

## 7. Chạy trên Databricks Free Edition

Nếu dùng bản free và không tiện tạo Job hoàn chỉnh:

1. Mở tài liệu [databricks_free_edition_cells.md](/d:/code/python/cloud/stock_prediction/docs/databricks_free_edition_cells.md)
2. Copy lần lượt từng cell vào notebook Databricks
3. Chạy theo đúng thứ tự:

```text
setup -> ingestion -> etl -> train -> dashboard
```

---

## 8. Kiểm tra kết quả đầu ra

Sau khi chạy thành công, kiểm tra các vị trí sau:

- `data/raw/`
- `data/processed/`
- `data/delta/stock_features`
- `data/delta/stock_predictions`
- `artifacts/models/`
- `artifacts/model_metrics/`
- `artifacts/predictions/`
- `artifacts/dashboard/`

Các file quan trọng nhất:

- `best_model.joblib`
- `model_metrics.json`
- `latest_predictions.parquet`
- `stock_dashboard.html`

---

## 9. Kiểm tra API

Sau khi bật FastAPI:

### Lấy dự đoán của một mã cổ phiếu

```bash
curl http://127.0.0.1:8000/predict/AAPL
```

### Lấy dữ liệu prediction

```bash
curl "http://127.0.0.1:8000/data?ticker=TSLA&limit=20"
```

---

## 10. Kiểm tra dashboard

Mở file:

- `artifacts/dashboard/stock_dashboard.html`

Dashboard hiển thị:

- benchmark RMSE giữa các model
- biểu đồ giá nhiều mã cổ phiếu
- biểu đồ actual vs predicted theo ticker

---

## 11. Các lỗi thường gặp

### Không tải được dữ liệu Yahoo Finance

Nguyên nhân:

- mất mạng
- Yahoo Finance trả dữ liệu rỗng
- ticker không hợp lệ

Cách xử lý:

- kiểm tra Internet
- kiểm tra lại ticker trong file config
- giảm khoảng ngày nếu dữ liệu quá rộng

### ETL lỗi Spark / Delta

Nguyên nhân:

- chưa cài `pyspark` hoặc `delta-spark`
- path Delta không đúng

Cách xử lý:

- cài lại dependencies từ `requirements.txt`
- kiểm tra `delta_table_path` trong config

### API chạy nhưng không có dữ liệu

Nguyên nhân:

- chưa chạy bước train
- file prediction artifact chưa được tạo

Cách xử lý:

- chạy lại `model.cli`
- kiểm tra file `artifacts/predictions/latest_predictions.parquet`

### Dashboard trắng hoặc thiếu biểu đồ

Nguyên nhân:

- chưa có prediction artifact
- dữ liệu prediction bị rỗng

Cách xử lý:

- chạy lại pipeline train và dashboard

---

## 12. Khuyến nghị khi demo đồ án

Để demo mượt:

1. Chạy pipeline trước giờ bảo vệ để có artifact mới nhất
2. Mở sẵn dashboard HTML
3. Bật sẵn FastAPI swagger tại `/docs`
4. Chuẩn bị trình bày theo luồng:

```text
Yahoo Finance -> Raw Parquet -> Spark ETL -> Delta Lake -> ML Training -> API -> Dashboard
```

---

## 13. File nên đọc kèm

- [README.md](/d:/code/python/cloud/stock_prediction/README.md)
- [architecture.md](/d:/code/python/cloud/stock_prediction/docs/architecture.md)
- [databricks_deployment.md](/d:/code/python/cloud/stock_prediction/docs/databricks_deployment.md)
- [databricks_free_edition_cells.md](/d:/code/python/cloud/stock_prediction/docs/databricks_free_edition_cells.md)
