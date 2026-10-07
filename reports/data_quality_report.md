# Data Quality Report — CIC-IDS2017 (TrafficLabelling)

## 1. Dataset version

- Source: UNB CIC — http://cicresearch.ca/CICDataset/CIC-IDS-2017/ (GeneratedLabelledFlows.zip)
- Download date: 2026-10-06 · Retrieved by: Thu (TV1)
- Files processed: 8 CSV flow-level (`data/raw/cicids2017_trafficlabelling_v1/`)
- Pipeline: `preprocessing/profile_dataset.py` + `preprocessing/clean_cicids2017.py`
- Git commit của lần clean: `08d2937`

## 2. Before cleaning (raw)

| Chỉ số | Giá trị |
|---|---:|
| Raw lines (8 file) | 3,119,345 |
| Dòng rỗng (artifact) | 288,602 |
| Dòng dữ liệu thật | 2,830,743 |
| Exact duplicate rows | 203 |
| Giá trị +Inf (flow_bytes_s + flow_packets_s) | 4,376 |
| Missing (flow_bytes_s) | 1,363 |
| Flow Protocol=0 (invalid) | 1,696 |
| Giá trị âm bất hợp lý | ~2.4M ô (Init_Win_bytes -1) + ~3,000 ô khác |
| Cột constant all-zero | 8 |
| Cột trùng tên | `Fwd Header Length` (x2 — bản copy hệt nhau) |
| Timestamp | ghi theo clock 12h không AM/PM (đã giải mã) |

Label distribution (raw, trimmed):

| Label | Count | % |
|---|---:|---:|
| BENIGN | 2,273,097 | 80.300% |
| DoS Hulk | 231,073 | 8.163% |
| PortScan | 158,930 | 5.614% |
| DDoS | 128,027 | 4.523% |
| DoS GoldenEye | 10,293 | 0.364% |
| FTP-Patator | 7,938 | 0.280% |
| SSH-Patator | 5,897 | 0.208% |
| DoS slowloris | 5,796 | 0.205% |
| DoS Slowhttptest | 5,499 | 0.194% |
| Bot | 1,966 | 0.069% |
| Web Attack – Brute Force | 1,507 | 0.053% |
| Web Attack – XSS | 652 | 0.023% |
| Infiltration | 36 | 0.001% |
| Web Attack – Sql Injection | 21 | 0.001% |
| Heartbleed | 11 | 0.000% |

## 3. Cleaning rules

| Rule | Nội dung | Kết quả |
|---|---|---|
| R1 | Drop dòng rỗng hoàn toàn | −288,602 |
| R2 | Drop exact duplicates (raw 85 cột) | −203 (trong file) + −0 (giữa file) |
| R3 | Tên cột: strip + snake_case | `Label`→`label_raw`; trùng tên → `_1` |
| R4 | Ép kiểu numeric; chuỗi không parse được → NaN (có log) | xem cleaning_log |
| R5 | ±Inf → NaN | 4,376 ô |
| R6 | Timestamp: parse theo format per-file + clock 12h→24h (giờ 1–6 = PM) | 1,471,553 dòng được +12h |
| R7 | Label: trim → `label_raw`; `attack_type` (mapping config); `label_binary` | BENIGN=0, còn lại=1 |
| R8 | Provenance: `source_file`, `capture_day` | 2 cột mới |
| R9 | Giá trị âm/-1 sentinel/cột constant/protocol=0: **GIỮ NGUYÊN** + document | không sửa giá trị feature |
| R10 | Dtype chuẩn: integral→Int64, timestamp→datetime64 | xem data dictionary |

## 3.1. Bằng chứng rule R6 (clock 12h)

| Attack | UNB schedule | Ghi trong file | Sau +12h |
|---|---|---|---|
| SSH-Patator | 14:00–15:00 | 02:00–03:00 | 14–15h ✓ |
| Infiltration | 14:19–15:45 | 02:00–03:00 | 14–15h ✓ |
| DDoS LOIT | 15:56–16:16 | 03:00–05:00 | 15–17h ✓ |
| FTP-Patator | 09:20–10:20 | 09:00–10:00 | giữ nguyên ✓ |

## 4. After cleaning

| Chỉ số | Giá trị |
|---|---:|
| Rows | 2,830,540 |
| Columns | 89 (77 features + 7 metadata + label_raw + 4 thêm) |
| Inf còn lại | 0 |
| Missing cells | 5,726 (flow_bytes_s 2,863 + flow_packets_s 2,863) |
| Duplicates còn lại | 0 |
| Timestamp | 2017-07-03 08:55:58 → 2017-07-07 17:02:00 (giờ 08:00–17:xx) |
| label_binary | benign_0 = 2,272,895 · attack_1 = 557,645 |
| Output | `data/processed/clean_cicids2017.parquet` + `data/sample/cicids2017_sample.csv` (31,193 rows) |

### Label distribution sau cleaning (attack_type)

| attack_type | Count |
|---|---:|
| BENIGN | 2,272,895 |
| DOS_HULK | 231,072 |
| PORTSCAN | 158,930 |
| DDOS | 128,027 |
| DOS_GOLDENEYE | 10,293 |
| FTP_PATATOR | 7,938 |
| SSH_PATATOR | 5,897 |
| DOS_SLOWLORIS | 5,796 |
| DOS_SLOWHTTPTEST | 5,499 |
| BOT | 1,966 |
| WEB_ATTACK_BRUTE_FORCE | 1,507 |
| WEB_ATTACK_XSS | 652 |
| INFILTRATION | 36 |
| WEB_ATTACK_SQL_INJECTION | 21 |
| HEARTBLEED | 11 |

## 5. Impact

- Dòng dữ liệu mất: **203 / 2,830,743 (0.0072%)** — toàn bộ là empty artifact + exact duplicates, không mất flow hợp lệ nào khác.
- Không sửa bất kỳ giá trị feature nào (trừ Inf→NaN); các giá trị bất thường được giữ + document để module ML/analysis tự quyết định xử lý.
- Timestamp giờ align về khung làm việc, dùng được cho time-series (RQ2).

## 6. Limitations & notes

- Dataset thu trong testbed có kiểm soát — không đại diện cho Internet thực.
- `Protocol=0` (1,696 dòng) và giá trị -1 sentinel được giữ nguyên: query/lọc cần lưu ý.
- `flow_bytes_s`/`flow_packets_s` có NaN ở nơi Inf bị thay — thống kê rate cần dropna.
- Sample CSV phân tầng theo class, KHÔNG dùng để suy luận thống kê tổng thể.
- Thứ tự dòng trong parquet đã sort theo timestamp.

## 7. Handover — nguồn dữ liệu chính thức

| Mục đích | Dùng file |
|---|---|
| **Database (Hoàn)** | `data/processed/clean_cicids2017.parquet` |
| Traffic modeling / Time-series / ML / Dashboard | cùng parquet trên |
| Thử code nhanh (không cần data lớn) | `data/sample/cicids2017_sample.csv` |
| ML prototype offline | `data/raw/cicids2017_kaggle_v1/` (reference 79 cột) |

### Hướng dẫn import PostgreSQL (cho Hoàn)

```sql
CREATE TABLE traffic_flows (
  id BIGSERIAL PRIMARY KEY,          -- flow_id KHÔNG unique → dùng id tự sinh
  source_file TEXT,
  capture_day DATE,
  flow_id TEXT,
  source_ip TEXT,
  source_port BIGINT,
  destination_ip TEXT,
  destination_port BIGINT,
  protocol SMALLINT,                 -- 6=TCP, 17=UDP; 0 = invalid (lọc khi query)
  timestamp TIMESTAMP,               -- giờ đã chuẩn hóa 24h
  flow_duration BIGINT,              -- microseconds
  /* ... 77 feature còn lại: BIGINT hoặc DOUBLE PRECISION theo data dictionary */
  label_raw TEXT,
  attack_type TEXT,
  label_binary SMALLINT
);
```

Import nhanh từ Python (khuyến nghị vì có kiểu Int64 nullable):

```python
import pandas as pd
from sqlalchemy import create_engine
engine = create_engine('postgresql+psycopg://user:pass@localhost/traffic')
df = pd.read_parquet('data/processed/clean_cicids2017.parquet')
df.to_sql('traffic_flows', engine, chunksize=50_000, if_exists='append', index=False)
```

Lưu ý: NaN trong parquet → NULL trong DB (ok); mapping dtype đầy đủ xem `reports/data_dictionary.md`; **không import bản reference Kaggle 79 cột**.

## 8. Reproduce pipeline

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python preprocessing/verify_raw_files.py --input data/raw/cicids2017_trafficlabelling_v1
.venv/bin/python preprocessing/profile_dataset.py --input data/raw/cicids2017_trafficlabelling_v1 --output reports/raw_profile
.venv/bin/python preprocessing/clean_cicids2017.py --input data/raw/cicids2017_trafficlabelling_v1
.venv/bin/python preprocessing/build_reports.py
```