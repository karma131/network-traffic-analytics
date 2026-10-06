# Dataset Scope — CIC-IDS2017

> **Status:** ACTIVE — Option A được áp dụng. Nguồn chính thức: biến thể
> *GeneratedLabelledFlows (TrafficLabelling)* từ server UNB, đã verify 8/8 file.
> Bản Kaggle MachineLearningCVE chỉ còn vai trò tham chiếu/quick-start.
>
> Owner: Thu (TV1 — Data Preparation) · Last updated: 2026-10-06

## 1. Mục đích

Nhóm sử dụng CIC-IDS2017 để xây dựng pipeline phân tích network traffic, bao gồm:

- data preparation, profiling, cleaning có thể tái lập;
- exploratory traffic analysis (traffic modeling);
- time-series analysis (đã khả thi nhờ có Timestamp);
- phát hiện tấn công bằng machine learning (binary, mở rộng multi-class);
- trực quan hóa kết quả trên dashboard.

## 2. Dataset được chọn

| Mục | Giá trị |
|---|---|
| Dataset | **CIC-IDS2017** |
| Biến thể | **GeneratedLabelledFlows (TrafficLabelling)** — 85 cột |
| Unit of analysis | Network flow (CICFlowMeter) |
| Raw format used | CSV flow-level records |
| Primary task | Binary intrusion detection (Benign vs Attack) |
| Secondary task | Multi-class attack classification — quyết định sau profiling |

## 3. Nguồn và khả năng tái lập

### 3.1. Nguồn chính thức (dùng để citation + tải dữ liệu)

- Canadian Institute for Cybersecurity, University of New Brunswick
- Dataset page: https://www.unb.ca/cic/datasets/ids-2017.html
- Download: http://cicresearch.ca/CICDataset/CIC-IDS-2017/ (điền form đơn giản)
- File dùng: **`GeneratedLabelledFlows.zip`** — đã tải 2026-10-06, bởi Thu

### 3.2. Bản tham chiếu (không phải nguồn bàn giao)

- Kaggle mirror: `chethuhn/network-intrusion-dataset` (biến thể MachineLearningCVE, 79 cột)
- Vai trò: ML quick-start cho TV6 (Ánh) + đối chiếu label/feature. **Không** import DB,
  **không** dùng làm nguồn phân tích chính.
- Raw version identifier: `cicids2017_kaggle_v1` (đặt tại `data/raw/cicids2017_kaggle_v1/`)

### 3.3. Quy tắc một nguồn dữ liệu

- Chỉ biến thể TrafficLabelling là nguồn bàn giao (`data/raw/cicids2017_trafficlabelling_v1/`).
- Không trộn raw CSV từ mirror khác vào `data/raw/`.
- Không dùng bản CSV "đã clean" của bên thứ ba làm raw source.
- Toàn bộ cleaning do nhóm tự thực hiện bằng script có version.

## 4. Raw files in scope — ĐÃ XÁC MINH 2026-10-06

| # | File | Traffic scenario | Size (MB) | Real rows | Included |
|--:|---|---|---:|---:|:-:|
| 1 | `Monday-WorkingHours.pcap_ISCX.csv` | Benign traffic | 256.2 | 529,918 | Yes |
| 2 | `Tuesday-WorkingHours.pcap_ISCX.csv` | FTP-Patator, SSH-Patator | 166.6 | 445,909 | Yes |
| 3 | `Wednesday-workingHours.pcap_ISCX.csv` | DoS ×4, Heartbleed | 272.4 | 692,703 | Yes |
| 4 | `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv` | Web Attack ×3 | 87.8 | 170,366 ¹ | Yes |
| 5 | `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv` | Infiltration | 103.7 | 288,602 | Yes |
| 6 | `Friday-WorkingHours-Morning.pcap_ISCX.csv` | Bot | 71.9 | 191,033 | Yes |
| 7 | `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv` | PortScan | 97.2 | 286,467 | Yes |
| 8 | `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv` | DDoS | 91.6 | 225,745 | Yes |
| | **Tổng** | | **1,147.4** | **2,830,743** | 8/8 OK |

¹ File chứa thêm 288,602 dòng rỗng (artifact của bản gốc) → cleaning sẽ drop.
Chi tiết schema/delimiter/encoding: `reports/raw_file_verification_trafficlabelling.md`.

### 4.1. Label distribution (đã đếm trên dữ liệu thật — khớp bản ML)

| Label (raw) | Count | % | Ghi chú |
|---|---:|---:|---|
| BENIGN | 2,273,097 | 80.30% | |
| DoS Hulk | 231,073 | 8.16% | |
| PortScan | 158,930 | 5.61% | |
| DDoS | 128,027 | 4.52% | |
| DoS GoldenEye | 10,293 | 0.36% | |
| FTP-Patator | 7,938 | 0.28% | |
| SSH-Patator | 5,897 | 0.21% | |
| DoS slowloris | 5,796 | 0.20% | |
| DoS Slowhttptest | 5,499 | 0.19% | |
| Bot | 1,966 | 0.07% | |
| Web Attack – Brute Force | 1,507 | 0.05% | en-dash (U+2013) trong label |
| Web Attack – XSS | 652 | 0.02% | như trên |
| Infiltration | 36 | 0.001% | quá hiếm |
| Web Attack – Sql Injection | 21 | 0.001% | quá hiếm |
| Heartbleed | 11 | 0.0004% | quá hiếm |

Benign:Attack ≈ 80.3 : 19.7. Ba lớp (Heartbleed, SQL Injection, Infiltration)
**không đủ mẫu để đánh giá multi-class standalone** → theo mục 6 sẽ gộp hoặc chỉ mô tả.

## 5. Scope decision

- Team dùng **đủ 8 file CSV flow-level** của biến thể TrafficLabelling (nguồn UNB
  chính thức) làm raw source duy nhất, identifier: `cicids2017_trafficlabelling_v1`.
- Raw **PCAP không nằm trong scope bắt buộc** do chi phí lưu trữ/xử lý lớn; PCAP chỉ là
  hướng mở rộng khi cần tái trích xuất feature hoặc phân tích packet-level.
- Sau cleaning, team tạo **một** clean dataset chính thức:
  `data/processed/clean_cicids2017.parquet` — source of truth cho Database, Analysis,
  ML và Dashboard. Downstream modules **không đọc trực tiếp raw CSV**.
- Module Mininet (RQ3 — congestion) là **thực nghiệm độc lập**, tự sinh dữ liệu,
  không thay thế và không trộn với dataset này.

## 6. Label strategy

| Cột | Định nghĩa |
|---|---|
| `label_raw` | Nhãn gốc sau khi trim whitespace (giữ nguyên en-dash) |
| `label_binary` | `BENIGN = 0`; mọi attack label khác `= 1` |
| `attack_type` | Nhãn multi-class chuẩn hóa: `BENIGN, FTP_PATATOR, SSH_PATATOR, DOS_HULK, DOS_GOLDENEYE, DOS_SLOWLORIS, DOS_SLOWHTTPTEST, HEARTBLEED, WEB_ATTACK_BRUTE_FORCE, WEB_ATTACK_XSS, WEB_ATTACK_SQL_INJECTION, INFILTRATION, BOT, PORTSCAN, DDOS` (mapping cuối chốt sau profiling) |

Multi-class: không cam kết đánh giá standalone cho các lớp cực hiếm (Heartbleed, Infiltration, SQL Injection…); tùy profiling, có thể gộp vào `OTHER_ATTACK` hoặc chỉ dùng để mô tả.

## 7. Verification results — TrafficLabelling, 2026-10-06

Đã xác minh trên header + toàn bộ 8 file thật (`preprocessing/verify_raw_files.py --variant trafficlabelling`):

- [x] 8/8 file OK, không file lỗi, schema **nhất quán** giữa 8 file
- [x] **85 cột** (7 metadata + 77 features + Label), delimiter `,`
- [x] **Có đủ metadata cho mọi RQ:** `Flow ID`, `Timestamp`, `Source/Destination IP`,
      `Source/Destination Port`, `Protocol` → RQ1 + RQ2 khả thi
- [x] Protocol values: `6` (TCP) 1,829,554 · `17` (UDP) 999,493 · `0` 1,696 (invalid → cleaning)
- [x] Tổng dòng thật 2,830,743 = khớp chính xác bản ML (cùng flows, thêm metadata)
- [x] Label distribution khớp 100% bản ML (mục 4.1)

### 7.1. Quirks đã xác nhận — input cho cleaning rules

1. **288,602 dòng rỗng** trong Thursday-Morning (artifact) → drop fully-empty rows.
2. **1,696 flow `Protocol = 0`** (invalid) → xử lý theo rule, log số lượng.
3. **Timestamp 2 format**: Monday `DD/MM/YYYY HH:MM:SS`; 7 file còn lại `M/D/YYYY H:MM`
   (không giây) → chuẩn hóa về một datetime format khi cleaning.
4. **File Infilteration: timestamp đáng ngờ** (hiện ~1:00 AM, trong khi attack được ghi
   nhận 14:19–15:45) → kiểm tra kỹ ở Task 2 profiling trước khi dùng cho time-series.
5. **`Flow ID` không unique** (1,085,071 ID / 2,830,743 flows) → không dùng làm DB
   primary key (lưu ý bắt buộc cho Hoàn).
6. Cột `Fwd Header Length` **trùng tên 2 lần** → rename có kiểm soát khi cleaning.
7. Thursday-Morning chứa **byte cp1252** (en-dash trong label Web Attack) → đọc file
   với encoding fallback (cp1252/latin-1).
8. Tên cột có **khoảng trắng đầu dòng** → strip + snake_case khi cleaning.

### 7.2. Quyết định đã chốt (data scope)

Ngày 2026-10-06, sau khi phát hiện bản Kaggle MachineLearningCVE thiếu
Timestamp/Protocol/IP, TV1 đã tải, verify và đề xuất chuyển sang biến thể
TrafficLabelling của cùng dataset (một dataset identity, một nguồn tải chính thức).
Bản ML giữ lại làm reference (`configs/dataset_config.yaml` → `reference_versions`).

## 8. Known limitations

- Dataset được thu thập trong môi trường testbed có kiểm soát, không phải Internet thực → không claim là hiệu năng production network.
- Timestamp file Infilteration không đáng tin → time-series cho Thursday afternoon cần thận trọng.
- Các lớp attack hiếm (Heartbleed=11, SQL Injection=21, Infiltration=36) làm multi-class evaluation không đáng tin nếu giữ nguyên.
- Bản CSV không chứa packet payload; mọi phân tích ở mức flow.
- Mất cân bằng lớp nghiêm trọng (80.3% benign) → evaluation cần Recall/F1, không chỉ Accuracy.
- `Flow ID` không unique; flow có thể xuất hiện nhiều dòng (biflow/case đặc biệt) → phải dedupe có rule.

## 9. Citation

Iman Sharafaldin, Arash Habibi Lashkari, and Ali A. Ghorbani,
"Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic
Characterization," *ICISSP*, 2018.

## 10. Lịch sử thay đổi

| Date | Version | Change | By |
|---|---|---|---|
| 2026-10-06 | DRAFT v1 | Khởi tạo scope dựa trên mô tả nguồn (Kaggle ML variant) | Thu |
| 2026-10-06 | DRAFT v2 | Verify bản ML: 2,830,743 rows; phát hiện thiếu timestamp/protocol/IP | Thu |
| 2026-10-06 | DRAFT v3 | Thử nghiệm thành công biến thể TrafficLabelling; khuyến nghị Option A | Thu |
| 2026-10-06 | **v4 ACTIVE** | Chuyển nguồn sang TrafficLabelling (85 cột); cập nhật toàn bộ scope, quirks cho cleaning; bản ML chuyển thành reference | Thu |
