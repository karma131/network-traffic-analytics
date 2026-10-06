# Preprocessing

Data Preparation module (TV1 — Thu): profiling, cleaning, tạo processed dataset.

## Scripts

| Script | Chức năng | Trạng thái |
|---|---|---|
| `download_data.py` | Helper tải data: hướng dẫn/giải nén zip UNB (source `unb`) hoặc tải reference qua Kaggle CLI (source `kaggle`) | Ready |
| `verify_raw_files.py` | Xác minh file raw: đủ 8 file, size, header, delimiter, schema consistency, key fields (hỗ trợ 2 variant: `trafficlabelling` = ACTIVE, `machinelearning` = reference) | Ready |
| `profile_dataset.py` | Profiling chất lượng raw: rows/cols, types, missing, NaN/Inf, duplicates, label distribution | Task 2 (04–06/10) |
| `clean_cicids2017.py` | Cleaning theo rule: chuẩn hóa cột, label_binary/attack_type, Inf→NaN, drop empty rows, protocol=0 rule, xuất Parquet | Task 3 (07–10/10) |
| `data_cleaning.ipynb` | Notebook khám phá (không dùng để tạo deliverable chính) | Task 2 |

## Nguồn dữ liệu đang dùng

- **ACTIVE:** `data/raw/cicids2017_trafficlabelling_v1/` (85 cột, có Timestamp/IP/Protocol) — nguồn bàn giao.
- **Reference:** `data/raw/cicids2017_kaggle_v1/` (79 cột) — chỉ để ML quick-start/đối chiếu.
- Chi tiết quirks đã verify: `configs/dataset_config.yaml` → `verified_quirks`.

## Chạy verify

```bash
# ACTIVE variant (mặc định)
.venv/bin/python preprocessing/verify_raw_files.py \
  --input data/raw/cicids2017_trafficlabelling_v1 --rows

# Reference variant
.venv/bin/python preprocessing/verify_raw_files.py \
  --variant machinelearning --input data/raw/cicids2017_kaggle_v1
```

Output: bảng tóm tắt ra terminal + `reports/raw_file_verification_<variant>.md`.

## Nguyên tắc

- Raw data immutable — mọi logic cleaning nằm trong script có version.
- Không scaling/encoding cho ML ở bước này (tránh data leakage; việc đó thuộc pipeline ML của Ánh).
- Output chính: `data/processed/clean_cicids2017.parquet`.
