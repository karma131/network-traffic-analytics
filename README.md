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

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python preprocessing/verify_raw_files.py --input data/raw/cicids2017_trafficlabelling_v1 --rows
```

(Debian/Ubuntu chặn `pip install` system-wide — PEP 668, dùng venv như trên.)

## Dataset

- **CIC-IDS2017** (UNB CIC) — biến thể **TrafficLabelling (GeneratedLabelledFlows)**, tải từ nguồn chính thức UNB
- 85 cột: có `Timestamp`, `Protocol`, `Src/Dst IP`, `Src/Dst Port` + 77 flow features + `Label`
- Unit of analysis: network flow · Task chính: binary intrusion detection (Benign vs Attack)
- Chi tiết scope: [`reports/dataset_scope.md`](reports/dataset_scope.md)
- Hướng dẫn tải & quy tắc dữ liệu: [`data/README.md`](data/README.md)

## Repository Structure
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

## Status
In development
