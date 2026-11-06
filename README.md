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
chỉ khác timestamp), 66 features:

| Split | Model | Recall | FPR | Precision | PR-AUC |
|---|---|---:|---:|---:|---:|
| Random | RandomForest | 0,9997 | 0,0087 | 0,9532 | 0,9999 |
| Random | LogisticRegression | 0,9222 | 0,0107 | 0,9385 | 0,9732 |
| Random | IsolationForest | 0,0123 | 0,0065 | 0,2505 | 0,5132 |
| Time (within-day) | RandomForest | 0,9639 | 0,0100 | 0,9380 | 0,9927 |
| Time (within-day) | LogisticRegression | 0,7990 | 0,0079 | 0,9408 | 0,9311 |
| Time (within-day) | IsolationForest | 0,0197 | 0,0492 | 0,0590 | 0,3370 |

Protocol của lần chạy này:

- **Split `time_based` kiểu `within_day`**: chia trong từng ngày, riêng cho từng họ
  tấn công theo timestamp (75% phần đầu = train, 25% phần cuối = test) + khoảng đệm
  1% flow mỗi bên ranh giới chống rò rỉ phiên tấn công.
- **Loại trùng lặp** trước khi split để không còn leakage do bản sao feature giống
  hệt nhau nằm ở cả train lẫn test.
- **Operating point**: RandomForest và LogisticRegression đều chạy ở ngân sách
  FPR ~1% (RF time split đóng băng threshold trên holdout do phân phối score
  sáng/chiều lệch mạnh).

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
database/           # schema.sql, import (Hoàn)
traffic_analysis/   # traffic modeling (Nam)
time_series/        # time-series analysis (Mai Anh)
network_experiment/ # Mininet (Vũ)
attack_detection/   # ML (Ánh)
dashboard/          # Streamlit (Tú)
models/
```

## Status
Data Preparation done; downstream modules in development.
