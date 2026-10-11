# Preprocessing

Data Preparation module (TV1 — Thu): profiling, cleaning, tạo processed dataset.

## Scripts

| Script | Chức năng | Trạng thái |
|---|---|---|
| `download_data.py` | Helper tải data: hướng dẫn/giải nén zip UNB (source `unb`) hoặc tải reference qua Kaggle CLI (source `kaggle`) | Ready |
| `verify_raw_files.py` | Xác minh file raw: đủ 8 file, size, header, delimiter, schema consistency, key fields (hỗ trợ 2 variant: `trafficlabelling` = ACTIVE, `machinelearning` = reference) | Ready |
| `profile_dataset.py` | Profiling chất lượng raw: rows/cols, types, missing, NaN/Inf, duplicates, label distribution, timestamp, top talkers | ✅ Done |
| `clean_cicids2017.py` | Cleaning theo rule R1–R10 (xem docstring): drop empty/dup, snake_case, Inf→NaN, timestamp 12h→24h, label_raw/attack_type/label_binary, xuất Parquet + sample + `cleaning_log.json` | ✅ Done |
| `build_reports.py` | Sinh `reports/data_dictionary.md` (89 cột) + `reports/data_quality_report.md` (before/after + handover PostgreSQL) từ profile.json + cleaning_log.json + schema parquet | ✅ Done |
| `data_cleaning.ipynb` | Notebook khám phá (không dùng để tạo deliverable chính) | Optional |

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

## Chạy pipeline (Task 2 + 3)

```bash
# 1. Profiling (read-only)
.venv/bin/python preprocessing/profile_dataset.py \
  --input data/raw/cicids2017_trafficlabelling_v1 \
  --output reports/raw_profile

# 2. Cleaning → clean dataset + sample + log
.venv/bin/python preprocessing/clean_cicids2017.py \
  --input data/raw/cicids2017_trafficlabelling_v1

# 3. Sinh data dictionary + quality report
.venv/bin/python preprocessing/build_reports.py
```

Output cleaning:
- `data/processed/clean_cicids2017.parquet` — **source of truth** (2,830,540 rows × 89 cols)
- `data/sample/cicids2017_sample.csv` — sample phân tầng 15 nhãn (31,193 rows, commit được)
- `reports/cleaning_log.json` — toàn bộ rule + số liệu before/after + git commit

## Kết quả cleaning đã chạy (2026-10-06)

| Rule | Kết quả |
|---|---|
| R1 drop empty rows | −288,602 (artifact Thursday-Morning) |
| R2 drop exact duplicates | −203 (cross-file: 0) |
| R5 Inf → NaN | 4,376 ô (flow_bytes_s, flow_packets_s) |
| R6 timestamp 12h→24h | +12h cho giờ 1–6 (verify UNB schedule); giờ sạch 08:00–17:10 |
| R7 label | `label_raw` (trim) → `attack_type` (mapping config) → `label_binary` (80.3/19.7) |
| Validation | inf còn lại = 0; 89 cột; dtypes chuẩn (datetime64/Int64/str) |

Nguyên tắc: **không sửa giá trị feature** (giá trị âm/constant được giữ + document);
quyết định cuối về xử lý feature thuộc pipeline ML/analysis.

## Nguyên tắc

- Raw data immutable — mọi logic cleaning nằm trong script có version.
- Không scaling/encoding cho ML ở bước này (tránh data leakage; việc đó thuộc pipeline ML của Ánh).
- Output chính: `data/processed/clean_cicids2017.parquet`.
