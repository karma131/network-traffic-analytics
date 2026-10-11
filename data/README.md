# Data Guide

## 1. Data policy

- **Không commit** raw/processed dataset lên Git (dung lượng lớn, đã được `.gitignore` loại trừ).
- Chỉ file sample nhỏ (`data/sample/`) được phép commit.
- Raw data là **immutable** — không sửa CSV trực tiếp (Excel/editor). Mọi xử lý nằm trong script có version.

## 2. Download source

### Nguồn chính (ACTIVE) — CIC-IDS2017 TrafficLabelling từ UNB

| Bước | Link |
|---|---|
| Dataset page | https://www.unb.ca/cic/datasets/ids-2017.html |
| Download (điền form name/email/organization) | http://cicresearch.ca/CICDataset/CIC-IDS-2017/ |
| File cần tải | **`GeneratedLabelledFlows.zip`** (~1.2 GB, 8 CSV, 85 cột) |

KHÔNG tải `MachineLearningCSV.zip` (bản này nhóm chỉ giữ bản Kaggle tương đương làm
reference) và KHÔNG tải PCAPs (hàng chục GB, ngoài scope).

Helper: `preprocessing/download_data.py`

```bash
# Xem các bước tải thủ công (form UNB không tự động hóa được)
.venv/bin/python preprocessing/download_data.py --source unb

# Sau khi tải GeneratedLabelledFlows.zip về máy:
.venv/bin/python preprocessing/download_data.py --source unb \
  --zip ~/Downloads/GeneratedLabelledFlows.zip
# -> tự giải nén vào data/raw/cicids2017_trafficlabelling_v1/ + tự chạy verify

# Bản reference Kaggle (tùy chọn, cần kaggle CLI + ~/.kaggle/kaggle.json)
.venv/bin/python preprocessing/download_data.py --source kaggle
```

### Bản tham chiếu (REFERENCE ONLY)

- Kaggle `chethuhn/network-intrusion-dataset` (MachineLearningCVE, 79 cột) — đã có tại
  `data/raw/cicids2017_kaggle_v1/`. Dùng cho ML quick-start/đối chiếu. **Không** dùng
  làm nguồn phân tích chính, **không** import DB.

**Chỉ tải từ đúng hai nguồn trên.** Không trộn file từ nguồn khác.

## 3. Expected raw directories

```text
data/raw/
├── cicids2017_trafficlabelling_v1/   # ACTIVE — nguồn bàn giao (85 cột)
│   ├── Monday-WorkingHours.pcap_ISCX.csv
│   ├── Tuesday-WorkingHours.pcap_ISCX.csv
│   ├── Wednesday-workingHours.pcap_ISCX.csv
│   ├── Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv
│   ├── Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv
│   ├── Friday-WorkingHours-Morning.pcap_ISCX.csv
│   ├── Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv
│   └── Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv
└── cicids2017_kaggle_v1/             # REFERENCE — ML quick-start (79 cột), đã tải
```

Không đổi tên file. Nếu buộc phải đổi, cập nhật `configs/dataset_config.yaml` trước.

## 4. Integrity check

Cài đặt môi trường (Debian/Ubuntu chặn `pip install` system-wide — PEP 668):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Sau khi tải, chạy:

```bash
# Nguồn chính (TrafficLabelling)
.venv/bin/python preprocessing/verify_raw_files.py \
  --input data/raw/cicids2017_trafficlabelling_v1 --rows

# Bản tham chiếu (tùy chọn)
.venv/bin/python preprocessing/verify_raw_files.py \
  --variant machinelearning --input data/raw/cicids2017_kaggle_v1
```

Kết quả PASS nghĩa là: 8/8 file, schema nhất quán, đủ key fields
(Flow ID, Timestamp, Src/Dst IP, Src/Dst Port, Protocol, Label).
Báo cáo tự sinh: `reports/raw_file_verification_<variant>.md`.

## 5. Reproduce pipeline

```bash
# Profiling chất lượng raw
python preprocessing/profile_dataset.py \
  --input data/raw/cicids2017_trafficlabelling_v1 \
  --output reports/raw_profile

# Cleaning → clean dataset dùng chung
python preprocessing/clean_cicids2017.py \
  --input data/raw/cicids2017_trafficlabelling_v1 \
  --output data/processed/clean_cicids2017.parquet
```

(Hai script trên được xây ở Task 2/3 — xem README preprocessing.)

## 6. Processed & sample dataset (đã có sẵn sau khi chạy pipeline)

Sau khi chạy Task 2+3 (xem `preprocessing/README.md`):

```text
data/processed/clean_cicids2017.parquet   # 2,830,540 rows × 89 cols — SOURCE OF TRUTH
data/sample/cicids2017_sample.csv         # 31,193 rows, 15 nhãn — dùng thử code, commit được
```

**Quy tắc downstream:** Database / Analysis / ML / Dashboard chỉ đọc
`clean_cicids2017.parquet` (hoặc DB/sample). Không đọc raw CSV. Mọi rule
cleaning + số liệu before/after: `reports/cleaning_log.json`.

## 7. License / Citation

CIC-IDS2017 — Canadian Institute for Cybersecurity, UNB. Dùng cho mục đích nghiên cứu.
Xem citation đầy đủ trong `reports/dataset_scope.md` (mục 9).
Khi report/nộp bài, cite theo paper ICISSP 2018.
