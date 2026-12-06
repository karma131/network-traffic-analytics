# Network Traffic Analytics

Project for Data Management and Visualization.

## Topic
Network Traffic Analysis:
- Modelling
- Methods
- Time-series Representation
- Congestion Control
- Performance Evaluation
- Network Attacks Detection

## Main Focus
- Data management
- Data cleaning and transformation
- Time-series aggregation
- Data visualization
- Interactive dashboard
- Basic traffic modelling / attack detection

## Project Pipeline
Dataset
→ Data Processing
→ Database
→ Analytics
→ Modelling
→ Visualization
→ Dashboard

## Quick Start

```bash
# Linux/macOS
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python preprocessing/download_data.py --source processed

# Windows
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python.exe preprocessing\download_data.py --source processed
```

(Debian/Ubuntu chặn `pip install` system-wide — PEP 668, dùng venv như trên.)

File chính sau khi tải:

```text
data/processed/clean_cicids2017.parquet
```

> Script `download_data.py` chạy được trên cả Linux, macOS và Windows.
> Chi tiết từng nguồn (processed / unb / kaggle): xem [`data/README.md`](data/README.md).

## Dataset

- **CIC-IDS2017** (UNB CIC) — biến thể **TrafficLabelling (GeneratedLabelledFlows)**, tải từ nguồn chính thức UNB
- 85 cột: có `Timestamp`, `Protocol`, `Src/Dst IP`, `Src/Dst Port` + 77 flow features + `Label`
- Unit of analysis: network flow · Task chính: binary intrusion detection (Benign vs Attack)
- Chi tiết scope: [`reports/dataset_scope.md`](reports/dataset_scope.md)
- Hướng dẫn tải & quy tắc dữ liệu: [`data/README.md`](data/README.md)

## Workflow

Có 2 cách làm việc với dữ liệu:

### 1. Dùng dữ liệu đã clean sẵn

Dành cho Database / Analytics / ML / Dashboard khi chỉ cần bắt đầu làm tiếp:

```bash
python preprocessing/download_data.py --source processed
```

Output:

```text
data/processed/clean_cicids2017.parquet
```

Downstream nên đọc file này làm **source of truth**. Không đọc trực tiếp raw CSV nếu không cần kiểm tra lại pipeline cleaning.

### 2. Reproduce từ raw UNB

Dành cho người muốn kiểm chứng hoặc chạy lại toàn bộ bước Data Preparation:

```bash
# 1. Xem hướng dẫn tải raw từ UNB
python preprocessing/download_data.py --source unb

# 2. Sau khi tải GeneratedLabelledFlows.zip thủ công
python preprocessing/download_data.py --source unb \
  --zip ~/Downloads/GeneratedLabelledFlows.zip

# 3. Profile raw data
python preprocessing/profile_dataset.py \
  --input data/raw/cicids2017_trafficlabelling_v1 \
  --output reports/raw_profile

# 4. Clean raw data thành parquet + sample + cleaning log
python preprocessing/clean_cicids2017.py \
  --input data/raw/cicids2017_trafficlabelling_v1 \
  --output data/processed/clean_cicids2017.parquet

# 5. Cập nhật data dictionary và quality report
python preprocessing/build_reports.py
```

Raw verification có thể chạy riêng:

```bash
python preprocessing/verify_raw_files.py \
  --input data/raw/cicids2017_trafficlabelling_v1 --rows
```

> Trên Windows thay `.venv/bin/python` bằng `.venv\Scripts\python.exe`.

## Machine Learning baseline

Kết quả train trên CIC-IDS2017 TrafficLabelling **sau khi loại bỏ dòng trùng lặp**
(2.830.540 → 2.234.367 dòng, loại ~21% dòng có 66 features + nhãn giống hệt nhau,
chỉ khác timestamp), 66 features, 5 model supervised + IsolationForest:

| Split | Model | Recall | FPR | Precision | PR-AUC |
|---|---|---:|---:|---:|---:|
| Random | RandomForest | 0,9965 | 0,0010 | 0,9946 | 0,9998 |
| Random | LightGBM | 0,9986 | 0,0010 | 0,9944 | 0,9998 |
| Random | XGBoost | 0,9986 | 0,0010 | 0,9945 | 0,9998 |
| Random | CatBoost | 0,9985 | 0,0010 | 0,9944 | 0,9997 |
| Random | LogisticRegression | 0,7031 | 0,0012 | 0,9909 | 0,9718 |
| Random | IsolationForest | 0,0125 | 0,0093 | 0,1933 | 0,4917 |
| Time (cross-day) | RandomForest | 0,8729 | 0,0486 | 0,7796 | 0,8972 |
| Time (cross-day) | LightGBM | 0,7209 | 0,0386 | 0,7863 | 0,8892 |
| Time (cross-day) | XGBoost | 0,7458 | 0,0394 | 0,7886 | 0,9004 |
| Time (cross-day) | CatBoost | 0,6429 | 0,0171 | 0,8808 | 0,9249 |
| Time (cross-day) | LogisticRegression | 0,6141 | 0,0192 | 0,8631 | 0,7863 |
| Time (cross-day) | IsolationForest | 0,0021 | 0,0425 | 0,0095 | 0,4161 |

Protocol của lần chạy này:

- **Random split** dùng `GroupShuffleSplit` theo `flow_id` (5-tuple src-dst-sport-
  dport-proto) để mọi dòng cùng connection nằm trọn một phía, tránh rò rỉ session.
- **Time split kiểu `cross_day`**: train Thứ 2–4, test Thứ 5–6. Threshold chọn từ
  phần cuối 20% mỗi ngày train (temporal validation) + gap 5 phút.
- **Threshold đóng băng trên validation** ở FPR targets 2%, 1%, 0,5%, 0,1%, ưu tiên
  FPR chặt nhất đạt validation recall ≥ 70%; test chỉ được đánh giá một lần ở ngưỡng
  đã khóa (không sweep trên test).
- **Loại trùng lặp** theo `FEATURES + [label_binary]` trước khi split để không còn
  leakage do bản sao feature giống hệt nhau nằm ở cả train lẫn test.
- Supervised chạy ở ngân sách FPR ~0,1% (random) / ~2% (time) — xem cột
  `validation_target_fpr`. IsolationForest calibrate ở FPR 1% trên BENIGN validation.

Chi tiết: `attack_detection/metrics_summary.csv` và
`attack_detection/exports/evaluation_report.md`.

**Model chọn cho demo:** `random_forest` ở `random_split`; `isolation_forest` là
tín hiệu anomaly phụ.

**Tải model artifact:** [Google Drive](https://drive.google.com/drive/folders/1Y-Wr5_IvON3NPZD8Sc_B-pAqoF79WBog?usp=sharing).

## Handover

Phần Data Preparation đã bàn giao các artifact chính:

| Artifact | Mục đích |
|---|---|
| `data/processed/clean_cicids2017.parquet` | Clean dataset chính, dùng cho DB / phân tích / ML / dashboard |
| `data/sample/cicids2017_sample.csv` | Sample nhỏ đã commit, dùng để test code nhanh |
| `reports/data_dictionary.md` | Mô tả schema 89 cột sau cleaning |
| `reports/data_quality_report.md` | Báo cáo chất lượng dữ liệu trước/sau cleaning |
| `reports/cleaning_log.json` | Log rule cleaning và số liệu before/after |
| `configs/dataset_config.yaml` | Data contract, expected files, label mapping, verified quirks |

Người tiếp theo nên bắt đầu từ `data/processed/clean_cicids2017.parquet`.
Nếu file parquet chưa có trong máy local, chạy `download_data.py --source processed`.

Quy tắc bàn giao:

- Không commit raw dataset hoặc processed parquet lên Git vì dung lượng lớn.
- Chỉ commit code, config, reports và sample nhỏ trong `data/sample/`.
- Database / Analytics / ML / Dashboard nên dùng cùng một schema từ `reports/data_dictionary.md`.
- Nếu thay đổi logic cleaning, chạy lại `clean_cicids2017.py` và `build_reports.py`, rồi cập nhật report trước khi bàn giao tiếp.

## Repository Structure
```text
data/
  raw/
    cicids2017_trafficlabelling_v1/   # ACTIVE — nguồn chính (85 cột, không commit)
    cicids2017_kaggle_v1/             # reference — ML quick-start (79 cột)
  interim/            # dữ liệu tạm trong pipeline (không commit)
  processed/          # clean parquet — source of truth (không commit)
  sample/             # sample nhỏ dùng chung (commit)
configs/            # dataset_config.yaml — data contract
preprocessing/      # verify / profile / clean scripts
reports/            # dataset_scope, verification & quality reports
eda/                # EDA & visualization: phân tích, bảng màu, hàm vẽ dùng chung
database/           # schema.sql, import (Hoàn)
traffic_analysis/   # traffic modeling (Nam)
time_series/        # time-series analysis (Mai Anh)
network_experiment/ # Mininet (Vũ)
attack_detection/   # ML (Ánh)
dashboard/          # FlowLens — local Python server + HTML/CSS/JS
models/
```

## Dashboard local — FlowLens

Dashboard có 7 màn hình, gồm tổng quan, hàng đợi cảnh báo, phân tích tấn công,
lưu lượng, kết nối IP, đánh giá mô hình và chất lượng dữ liệu.

```powershell
& .\.venv\Scripts\python.exe -X utf8 dashboard/server.py
```

Mở [http://127.0.0.1:8050](http://127.0.0.1:8050). Dashboard mặc định đọc
`public.traffic_flows` từ PostgreSQL qua `DATABASE_URL` rồi lọc và tổng hợp
bằng Python. Dùng `--source parquet` để mở bằng tệp đã làm sạch khi demo offline.
Dashboard hỗ trợ bộ lọc liên kết, khám phá IP, chi tiết flow và xuất CSV.
Hướng dẫn và kịch bản demo: [dashboard/README.md](dashboard/README.md).

## Status
Data Preparation, database/query modules, ML evaluation artifacts and the local
FlowLens dashboard are implemented. The dashboard analyzes historical data;
it does not collect realtime traffic or run live model inference.
