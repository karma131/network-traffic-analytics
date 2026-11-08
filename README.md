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

Kết quả train trên full CIC-IDS2017 TrafficLabelling (2.830.540 dòng, 66 features):

| Split | Model | Recall | FPR | Precision | PR-AUC |
|---|---|---:|---:|---:|---:|
| Random | RandomForest | 0,9981 | 0,0023 | 0,9908 | 0,9996 |
| Random | LogisticRegression | 0,8389 | 0,0105 | 0,9516 | 0,9632 |
| Random | IsolationForest | 0,0104 | 0,0169 | 0,1311 | 0,4700 |
| Time | RandomForest | 0,2804 | 0,0015 | 0,9843 | 0,8688 |
| Time | LogisticRegression | 0,2725 | 0,0103 | 0,8986 | 0,6127 |
| Time | IsolationForest | 0,0055 | 0,0165 | 0,1004 | 0,4969 |

Chi tiết: `reports/baseline_v1_full_results.md` và
`model_cicd_2017/exports/evaluation_report.md`.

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

Giao diện 6 màn hình theo prototype Stitch: tổng quan, lưu lượng, phân tích
tấn công, kết nối IP, đánh giá mô hình và chất lượng dữ liệu.

```powershell
& .\.venv\Scripts\python.exe -X utf8 dashboard/server.py
```

Mở [http://127.0.0.1:8050](http://127.0.0.1:8050). Cần có processed Parquet;
không cần PostgreSQL hay model `.joblib` để demo. Hỗ trợ bộ lọc liên kết,
chọn cửa sổ thời gian, khám phá IP, chi tiết flow, xuất CSV.
Hướng dẫn và kịch bản demo: [dashboard/README.md](dashboard/README.md).

## Status
Data Preparation, database/query modules, ML evaluation artifacts and the local
FlowLens dashboard are implemented. The dashboard analyzes historical data;
it does not collect realtime traffic or run live model inference.
