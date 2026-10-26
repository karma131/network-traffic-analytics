# Tổng quan và hướng dẫn chạy/build — Task 1–12

Tài liệu dành cho người cần cài đặt project, chạy từ raw data đến PostgreSQL,
hoặc sử dụng tầng truy vấn và tổng hợp sau khi merge nhánh
`query-timeseries-aggregation` vào `database-data-pipeline`.

## 1. Phạm vi và cách hiểu “build”

Project hiện tại là pipeline Python + PostgreSQL. Không có bước `npm build`,
web server hay dashboard hoàn chỉnh trong phạm vi Task 1–12. “Build” ở đây là:

1. Cài môi trường và thư viện Python.
2. Tạo hoặc tải processed dataset.
3. Tạo schema và nạp dữ liệu PostgreSQL.
4. Tạo 9 materialized view phục vụ analytics.
5. Chạy test và đối chiếu số liệu.

Merge code không tự tạo bảng/view trong PostgreSQL. Cần chạy các lệnh khởi tạo
trong tài liệu này trên từng môi trường.

## 2. Tổng quan Task 1–12

| Task | Nội dung | Code/tài liệu chính | Đầu ra và tiêu chí kiểm tra |
|---|---|---|---|
| 1 | Chốt nguồn, phạm vi và xác minh raw dataset | `configs/dataset_config.yaml`, `preprocessing/download_data.py`, `preprocessing/verify_raw_files.py`, `reports/dataset_scope.md` | Đúng biến thể TrafficLabelling; 8 CSV, 85 cột; báo cáo xác minh raw |
| 2 | Profiling chất lượng dữ liệu raw | `preprocessing/profile_dataset.py` | `reports/raw_profile/profile.json` và báo cáo profiling; thống kê missing, Inf, duplicate, timestamp, nhãn |
| 3 | Cleaning và chuẩn hóa | `preprocessing/clean_cicids2017.py` | Clean Parquet 89 cột, sample CSV, cleaning log |
| 4 | Data dictionary và quality report | `preprocessing/build_reports.py` | `reports/data_dictionary.md`, `reports/data_quality_report.md` |
| 5* | Thiết kế và khởi tạo database | `database/schema.sql` | `public.traffic_flows`: 89 cột nguồn + 2 cột quản trị, constraint và index |
| 6* | Nạp processed dataset theo batch | `database/import_data.py` | Dữ liệu trong PostgreSQL; transaction toàn lần import; chống trùng bằng `record_hash` |
| 7* | Kiểm tra importer và tính toàn vẹn | `tests/test_import_data.py`, `tests/postgres_rollback_check.py` | Kiểm tra schema, trường bắt buộc, hash, nạp lại và rollback |
| 8* | Tài liệu vận hành và bàn giao database | `database/database_documentation.md`, `.env.example` | Hướng dẫn kết nối, import, kiểm thử và quy ước dữ liệu |
| 9 | Query library | `database/query_library.py`, `database/sql/queries.sql` | 12 truy vấn chuẩn; API Python trả về DataFrame có kiểm tra tên/thứ tự cột |
| 10 | Tổng hợp chuỗi thời gian | `database/time_series.py`, `database/sql/time_series_aggregates.sql` | 3 materialized view theo phút, giờ, ngày |
| 11 | Tổng hợp theo chiều phân tích | `database/analytics_views.py`, `database/sql/analytics_views.sql` | 6 materialized view theo protocol, nhãn, IP, port và cube theo giờ |
| 12 | Đối chiếu aggregate và data contract | `database/validate_aggregates.py`, `docs/data_contract.md` | Báo cáo bảo toàn số liệu giữa bảng gốc và 9 view; hợp đồng dữ liệu downstream |

`*` Các nhóm chức năng thuộc phần database hiện đang được repo gộp dưới Task 5.

## 3. Luồng dữ liệu và thư mục

```text
8 CSV raw CIC-IDS2017 TrafficLabelling — 85 cột
    → Verify / Profile                  [Task 1–2]
    → Clean Parquet — 89 cột             [Task 3]
    → Dictionary / Quality report       [Task 4]
    → PostgreSQL public.traffic_flows    [nhóm Task 5–8]
    → Query library                     [Task 9]
    → 3 time-series views               [Task 10]
    → 6 analytics views                 [Task 11]
    → Reconciliation / Data contract    [Task 12]
    → EDA / ML / Dashboard               [downstream]
```

| Đường dẫn | Vai trò |
|---|---|
| `configs/` | Phạm vi dataset, expected files, label mapping và quirks |
| `data/raw/` | Raw CSV; không commit |
| `data/processed/clean_cicids2017.parquet` | Source of truth cho database và downstream; không commit |
| `data/sample/cicids2017_sample.csv` | Sample phân tầng để kiểm tra nhanh; không đại diện tỷ lệ nhãn toàn bộ dataset |
| `preprocessing/` | Tải, verify, profile, clean, sinh báo cáo |
| `database/` | Schema, importer, API truy vấn và validator |
| `database/sql/` | SQL cho Task 9–11 |
| `tests/` | Unit test và script kiểm tra rollback PostgreSQL riêng |
| `reports/` | Kết quả profiling, cleaning, báo cáo chất lượng và validation |
| `docs/` | Hướng dẫn sử dụng và data contract |

## 4. Chuẩn bị môi trường

### 4.1. Yêu cầu

- Python 3.10 trở lên: mã nguồn sử dụng cú pháp type hint `X | None`.
- PostgreSQL 14 trở lên: SQL chuỗi thời gian sử dụng `date_bin`.
- Có `psql` hoặc công cụ SQL tương đương như pgAdmin.
- Có đủ RAM và dung lượng cho raw, Parquet, database, index, materialized view
  và file sort tạm. Kích thước Parquet không phản ánh tổng dung lượng cần dùng.

Các lệnh PowerShell bên dưới chạy từ **thư mục gốc repository**, không chạy
từ `docs/` hay `database/`.

### 4.2. Tạo virtual environment — Windows PowerShell

```powershell
python -m venv .venv
$Python = (Resolve-Path .\.venv\Scripts\python.exe).Path
$env:PYTHONUTF8 = "1"
& $Python -m pip install -r requirements.txt
```

Không cần activate venv. Khi mở terminal mới, khai báo lại biến `$Python`
và `$env:PYTHONUTF8`. UTF-8 giúp tránh lỗi `UnicodeEncodeError` khi script in
tiếng Việt hoặc ký hiệu trên Windows, đặc biệt khi redirect/capture output.
Nếu `.venv` đã tồn tại và hoạt động, chỉ cần khai báo biến và cài dependencies.

### 4.3. Linux/macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Trong các lệnh PowerShell phía dưới, thay `& $Python` bằng `.venv/bin/python`,
thay dấu `\` trong đường dẫn bằng `/`, và thay `& $Psql` bằng `psql`.

### 4.4. Cấu hình kết nối

Nếu chưa có `.env`, tạo từ template; giữ nguyên file cấu hình đang dùng nếu
nó đã tồn tại:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Điền thông tin PostgreSQL vào `.env`:

```dotenv
DATABASE_URL=postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/network_traffic
```

Cũng có thể dùng `postgresql+psycopg://` với driver psycopg 3 trong
`requirements.txt`. Percent-encode ký tự đặc biệt trong mật khẩu khi đặt vào
URL. Không commit `.env`. Biến `DATABASE_URL` đã khai báo trong môi trường
terminal có thể được ưu tiên hơn giá trị trong `.env`.

Các lệnh `psql` bên dưới kết nối độc lập bằng host/user/database được truyền
vào; `psql` không tự đọc `.env`. Cần bảo đảm chúng trỏ đến cùng database với
`DATABASE_URL`.

## 5. Chọn đường chạy

### A. Chạy nhanh với processed dataset có sẵn

Dành cho người làm database, analytics hoặc dashboard:

```powershell
& $Python preprocessing/download_data.py --source processed
```

Kiểm tra có `data/processed/clean_cicids2017.parquet`, rồi chuyển đến mục 7.
Nếu file đã có và đúng nguồn, có thể bỏ qua bước tải.

Đường này không tái thực hiện Task 1–4. Nó sử dụng deliverable đã clean;
để kiểm chứng đầy đủ preprocessing, dùng đường B.

### B. Reproduce từ raw — Task 1–4

#### Task 1: Tải và xác minh nguồn

```powershell
& $Python preprocessing/download_data.py --source unb
```

Lệnh trên hiển thị hướng dẫn tải thủ công. Sau khi có
`GeneratedLabelledFlows.zip`, giải nén và verify bằng helper:

```powershell
& $Python preprocessing/download_data.py --source unb --zip "$HOME/Downloads/GeneratedLabelledFlows.zip"
& $Python preprocessing/verify_raw_files.py --input data/raw/cicids2017_trafficlabelling_v1 --rows
```

Thay đường dẫn ZIP nếu lưu ở nơi khác. Nguồn chính phải có Timestamp,
Protocol và IP; bản MachineLearningCVE/Kaggle 79 cột chỉ là reference, không
thay thế đầu vào chính. Xem thêm [Data guide](../data/README.md).

#### Task 2: Profile raw

```powershell
& $Python preprocessing/profile_dataset.py --input data/raw/cicids2017_trafficlabelling_v1 --output reports/raw_profile
```

Đầu ra quan trọng: `reports/raw_profile/profile.json`.

#### Task 3: Clean và chuẩn hóa

```powershell
& $Python preprocessing/clean_cicids2017.py --input data/raw/cicids2017_trafficlabelling_v1 --output data/processed/clean_cicids2017.parquet
```

Script xuất Parquet, sample và `reports/cleaning_log.json`. Các rule chính:

- Loại dòng rỗng và duplicate; chuẩn hóa tên cột về snake_case.
- Chuyển feature về numeric và Inf thành missing.
- Parse timestamp, hiệu chỉnh giờ 1–6 thành 13–18 theo rule R6 của dataset.
- Chuẩn hóa nhãn, bổ sung `source_file`, `capture_day`, `attack_type`, `label_binary`.
- Giữ lại giá trị âm/sentinel và cột hằng để downstream xử lý theo mục đích.

Đọc `validation` trong cleaning log, đặc biệt `rows_final`, `cols_final`,
`inf_remaining`, `unmapped_labels` và timestamp parse failures theo từng file.
Script có ghi log nhưng không tự chặn mọi trường hợp chất lượng dữ liệu lỗi.

#### Task 4: Build báo cáo bàn giao

```powershell
& $Python preprocessing/build_reports.py
```

Cần đồng thời có profile JSON, cleaning log và Parquet. Script cập nhật:

- `reports/data_dictionary.md`.
- `reports/data_quality_report.md`.

Nếu thay đổi logic cleaning, chạy lại cả cleaning và build reports để các
artifact bàn giao cùng phiên bản.

## 6. Số liệu chuẩn để đối chiếu

| Chỉ số | Giá trị chuẩn của processed dataset |
|---|---:|
| Flow | 2.830.540 |
| Cột nguồn | 89 |
| Benign (`label_binary = 0`) | 2.272.895 |
| Attack (`label_binary = 1`) | 557.645 |
| Lớp `attack_type` | 15, gồm BENIGN và 14 lớp attack |
| Ngày thu thập | 2017-07-03 đến 2017-07-07 |

Đây là số liệu kỳ vọng theo contract, không phải kết quả tự động xác nhận
cho mọi máy. Cần chạy các bước kiểm tra sau khi tải/nạp dữ liệu.

## 7. Khởi tạo và nạp database — nhóm Task 5–8

### 7.1. Tạo database và schema

Khai báo đường dẫn `psql`. Ví dụ dưới đây dùng PostgreSQL 18 trên Windows;
thay đường dẫn theo bản cài thực tế, hoặc đặt `$Psql = "psql"` nếu có trong PATH.

```powershell
$Psql = "C:\Program Files\PostgreSQL\18\bin\psql.exe"
& $Psql -U postgres -h localhost -d postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE network_traffic;"
& $Psql -U postgres -h localhost -d network_traffic -v ON_ERROR_STOP=1 -f database/schema.sql
```

Chỉ chạy `CREATE DATABASE` khi database chưa tồn tại. Schema tạo bảng, các
constraint và index. `flow_record_id` là khóa chính; `record_hash` là SHA-256
để chống nạp trùng. `flow_id` nguồn không duy nhất nên không dùng làm khóa chính.

`CREATE TABLE IF NOT EXISTS` không migrate cấu trúc bảng cũ khi schema thay đổi.

### 7.2. Dry-run và import

```powershell
& $Python database/import_data.py --input data/processed/clean_cicids2017.parquet --dry-run
& $Python database/import_data.py --input data/processed/clean_cicids2017.parquet --batch-size 10000
```

Dry-run vẫn cần bảng đích và kết nối database để đối chiếu schema. Nó kiểm tra
đầu vào nhưng không thực hiện INSERT, nên không thay thế kiểm tra constraint
và ép kiểu thực tế khi ghi PostgreSQL.

Importer đọc theo batch, nhưng toàn lần import dùng một transaction. Nếu
bất kỳ batch nào lỗi, toàn transaction rollback. Chỉ kiểm tra kết quả hoàn tất
sau khi tiến trình báo `done`; dữ liệu chưa commit có thể chưa thấy ở kết nối khác.

### 7.3. Kiểm tra dữ liệu sau import

Chạy SQL sau trong pgAdmin hoặc `psql`:

```sql
SELECT
    COUNT(*) AS total_flows,
    COUNT(*) FILTER (WHERE label_binary = 0) AS benign,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack,
    COUNT(DISTINCT attack_type) AS attack_types,
    COUNT(*) FILTER (
        WHERE source_ip IS NULL OR destination_ip IS NULL
    ) AS missing_ip
FROM public.traffic_flows;
```

Kỳ vọng: số liệu như mục 6 và `missing_ip = 0`. Có thể chạy lại cùng lệnh import
trên **cùng file** để kiểm tra `inserted = 0` và số dòng không tăng.

Hash hiện phụ thuộc biểu diễn kiểu số: `80` và `80.0` có thể cho hash khác
nhau. Nên dùng nhất quán Parquet chuẩn; không coi nạp qua CSV và Parquet là
đã được bảo đảm chống trùng tương đương.

## 8. Task 9 — Chạy query library

### 8.1. CLI

```powershell
& $Python database/query_library.py --list
& $Python database/query_library.py --query overview_kpis
& $Python database/query_library.py --query capture_day_summary
& $Python database/query_library.py --query protocol_summary
& $Python database/query_library.py --query binary_label_summary
& $Python database/query_library.py --query attack_type_summary
& $Python database/query_library.py --query top_source_ips --limit 10
& $Python database/query_library.py --query top_destination_ips --limit 10
& $Python database/query_library.py --query top_ip_pairs --limit 10
& $Python database/query_library.py --query top_destination_ports --limit 15
& $Python database/query_library.py --query flow_feature_stats
& $Python database/query_library.py --query tcp_flag_summary
& $Python database/query_library.py --query data_quality_summary
```

Task 9 đọc bảng gốc, không yêu cầu tạo materialized view. Các truy vấn
`top_*` hỗ trợ `--limit` từ 1 đến 10.000. Có thể chạy cả file SQL trực tiếp:

```powershell
& $Psql -U postgres -h localhost -d network_traffic -v ON_ERROR_STOP=1 -P pager=off -f database/sql/queries.sql
```

Đường dẫn hiện tại là `database/sql/queries.sql`; đường dẫn cũ
`database/queries.sql` không còn dùng sau refactor.

### 8.2. Python API

Chạy từ gốc repo hoặc đặt script ở gốc để import được package `database`:

```python
from database.query_library import get_engine, get_overview_kpis, get_top_source_ips

engine = get_engine()
try:
    print(get_overview_kpis(engine))
    print(get_top_source_ips(engine, limit=10))
finally:
    engine.dispose()
```

## 9. Task 10 — Tổng hợp chuỗi thời gian

### 9.1. Tạo 3 materialized view

```powershell
& $Python database/time_series.py --apply
```

| View | Grain | Khóa bucket |
|---|---|---|
| `public.mv_ts_minute` | Phút | `bucket_minute` |
| `public.mv_ts_hour` | Giờ | `bucket_hour` |
| `public.mv_ts_day` | Ngày | `bucket_day` |

Các view lưu số flow benign/attack, tỷ lệ attack, packet, byte, rate trung bình
và số IP khác nhau. View giờ/ngày có thêm các thống kê như median/P95 duration.

### 9.2. Preview kết quả từ terminal

```powershell
& $Python database/time_series.py --grain day
& $Python database/time_series.py --grain hour --capture-day 2017-07-07
& $Python database/time_series.py --grain minute --capture-day 2017-07-07 --start "2017-07-07 15:30:00" --end "2017-07-07 16:30:00" --limit 30
```

Quy ước cần giữ khi tích hợp:

- Timestamp không có timezone; không tự đổi sang UTC hoặc giờ máy người dùng.
- Với phút/giờ, bộ lọc bucket dùng khoảng `[start, end)`; ngày bao gồm cả ngày kết thúc.
- Bộ lọc áp dụng lên bucket đã tổng hợp, không cắt lại raw flow trong một bucket.
  Dùng mốc phút/giờ tròn nếu cần khoảng hiển thị tương ứng chính xác.
- Chỉ có bucket có dữ liệu; không tự sinh bucket rỗng hoặc điền 0 cho ban đêm.
- `avg_flow_bytes_s` là trung bình rate của các flow, không đồng nghĩa tổng
  byte của bucket chia cho số giây của bucket.

## 10. Task 11 — Tổng hợp theo chiều phân tích

### 10.1. Tạo 6 materialized view

```powershell
& $Python database/analytics_views.py --apply
```

| Dimension CLI | View | Phạm vi |
|---|---|---|
| `protocol` | `public.mv_dim_protocol` | Toàn dataset theo protocol |
| `attack_type` | `public.mv_dim_attack_type` | Toàn dataset theo attack type và nhãn nhị phân |
| `source_ip` | `public.mv_dim_source_ip` | Toàn dataset theo IP nguồn |
| `destination_ip` | `public.mv_dim_destination_ip` | Toàn dataset theo IP đích |
| `destination_port` | `public.mv_dim_destination_port` | Toàn dataset theo port đích |
| `hour_protocol_attack` | `public.mv_agg_hour_protocol_attack` | Giờ × protocol × attack type/nhãn |

### 10.2. Preview kết quả từ terminal

```powershell
& $Python database/analytics_views.py --dimension protocol
& $Python database/analytics_views.py --dimension attack_type --label-binary 1
& $Python database/analytics_views.py --dimension source_ip --order-by-attack --limit 15
& $Python database/analytics_views.py --dimension destination_ip --order-by-attack --limit 15
& $Python database/analytics_views.py --dimension destination_port --limit 20
& $Python database/analytics_views.py --dimension hour_protocol_attack --capture-day 2017-07-07 --protocol 6 --attack-type DDOS --limit 20
```

Mỗi dimension chỉ nhận bộ lọc có cột tương ứng. Ví dụ, `capture_day` chỉ dùng
cho cube; không thể lấy “top source IP trong ngày” bằng view IP hiện tại.

## 11. Task 12 — Validate và data contract

### 11.1. Khởi tạo cả 9 view và đối chiếu lần đầu

Sau khi import đầy đủ bảng gốc:

```powershell
& $Python database/validate_aggregates.py --apply-all --json-out reports/aggregate_validation_report.json
```

Nếu đã chạy `--apply` riêng ở Task 10 và 11, chỉ cần:

```powershell
& $Python database/validate_aggregates.py --json-out reports/aggregate_validation_report.json
```

Kỳ vọng terminal báo `OVERALL VALIDATION RESULT: PASS`, exit code 0; JSON có
`overall_passed: true` và đủ 9 view có `passed: true`.

Validator kiểm tra:

- Tổng flow, benign, attack và số lớp nhãn của bảng gốc so với contract.
- 9 metric bảo toàn: `flow_count`, `benign_flow_count`, `attack_flow_count`,
  `fwd_packets`, `bwd_packets`, `total_packets`, `fwd_bytes`, `bwd_bytes`, `total_bytes`.
- Thời gian truy vấn đối chiếu trên bảng gốc và từng view.

Validation so sánh **tổng** của view với bảng gốc; không chứng minh từng bucket,
median/P95 hay mọi feature đều đúng. Nó cũng không đọc Parquet để so từng dòng
với database. Thời gian đối chiếu không thay thế benchmark toàn bộ dashboard.

### 11.2. Kiểm tra với sample

Nên dùng database riêng có cùng schema nếu muốn import sample. Các lệnh Python
đọc `DATABASE_URL`, vì vậy phải cấu hình đúng database thử nghiệm trước khi chạy:

```powershell
& $Python database/import_data.py --input data/sample/cicids2017_sample.csv
& $Python database/validate_aggregates.py --apply-all --allow-partial-dataset
```

`--allow-partial-dataset` cho phép thiếu số dòng chuẩn nhưng vẫn yêu cầu
aggregate khớp bảng gốc. Không dùng sample để kết luận về tỷ lệ nhãn toàn dataset.

### 11.3. Sau khi dữ liệu nguồn thay đổi

Materialized view không tự cập nhật sau import. Làm mới cả hai nhóm rồi validate:

```powershell
& $Python database/time_series.py --refresh
& $Python database/analytics_views.py --refresh
& $Python database/validate_aggregates.py --json-out reports/aggregate_validation_report.json
```

`--apply-all` tạo những view còn thiếu; nó không refresh hoặc thay định nghĩa
view đã tồn tại. Thay SQL định nghĩa view cần có bước migration được xem xét riêng.
Refresh hiện chạy lần lượt, không tạo một snapshot nguyên tử chung cho cả 9 view.

Chi tiết schema đầu ra, đơn vị và quy tắc tích hợp:
[Data contract](data_contract.md).

## 12. Kiểm thử và tiêu chí hoàn thành

### 12.1. Unit test — không cần PostgreSQL

```powershell
& $Python -m unittest discover -s tests -v
```

Bộ test hiện có 30 test cho importer và Task 9–12. Test kiểm tra helper,
schema đầu ra, cấu trúc SQL, bộ lọc và logic đối chiếu; không tự tạo database,
không tự import toàn dataset và không chứng minh SQL đã chạy thành công trên máy.

### 12.2. Kiểm tra rollback — cần PostgreSQL

```powershell
& $Python tests/postgres_rollback_check.py
```

Script yêu cầu `.env` trỏ tới `network_traffic`, có processed Parquet và role
có quyền CREATEDB. Nó tạo/dùng `network_traffic_test`, tạo schema, từ chối chạy
nếu bảng test đã có dữ liệu, rồi thử import có batch lỗi. Kỳ vọng transaction
rollback và bảng test còn 0 dòng; database thử nghiệm được giữ lại.

### 12.3. Checklist nghiệm thu pipeline

- [ ] Raw đúng nguồn hoặc processed Parquet đúng artifact bàn giao.
- [ ] Khi reproduce raw: verify, profile, clean và build reports hoàn tất.
- [ ] Bảng gốc có số dòng/nhãn đúng mục 6; import lại cùng file không thêm dòng.
- [ ] Unit test pass; rollback integration check pass nếu thực hiện.
- [ ] Task 9 trả được các bảng KPI, nhãn, IP và port.
- [ ] Cả 3 view Task 10 và 6 view Task 11 tồn tại, truy vấn được.
- [ ] Task 12 báo PASS và lưu JSON đối chiếu.
- [ ] Sau khi đổi dữ liệu: refresh cả hai nhóm view và validate lại.

## 13. Xử lý lỗi thường gặp

| Hiện tượng | Kiểm tra/cách xử lý |
|---|---|
| Thiếu module Python | Dùng đúng `.venv` và cài `requirements.txt` bằng chính interpreter đó |
| `UnicodeEncodeError` khi in hướng dẫn/log | Trên PowerShell đặt `$env:PYTHONUTF8 = "1"`, hoặc gọi Python với `-X utf8` trước tên script |
| `DATABASE_URL is not set` | Kiểm tra `.env` ở gốc repo hoặc biến môi trường terminal |
| Connection refused / authentication failed | Kiểm tra PostgreSQL service, host, port, role, mật khẩu và database |
| Không có `public.traffic_flows` | Chạy `database/schema.sql` trên đúng database |
| Missing/unexpected columns khi import | Dùng processed Parquet 89 cột; không đưa raw 85 cột hoặc Kaggle 79 cột vào importer |
| `relation public.mv_ts_minute does not exist` hoặc thiếu view khác | Chạy `--apply` tương ứng hoặc `validate_aggregates.py --apply-all` |
| Validation FAIL với sample | Dùng database thử nghiệm và `--allow-partial-dataset` |
| Validation FAIL sau import | Kiểm tra số dòng bảng gốc, refresh cả hai nhóm view, rồi đối chiếu lại |
| Không tìm thấy file SQL | Dùng đường dẫn `database/sql/`, chạy lệnh từ gốc repo |
| `out of memory` khi aggregate | Kiểm tra RAM và cấu hình `work_mem`; giảm parallelism hoặc dùng cấu hình phiên riêng phù hợp. Giảm `--limit` chỉ giảm kết quả trả về, không nhất thiết giảm chi phí aggregate |
| `No space left on device` | Kiểm tra ổ chứa PostgreSQL, temp và file output; sort/index/view có thể dùng nhiều dung lượng ngoài Parquet. Bổ sung dung lượng rồi chạy lại bước lỗi và validate |
| Query view trả dữ liệu cũ | Chạy `--refresh`; `--apply` với `IF NOT EXISTS` không cập nhật view có sẵn |

Không mặc định tất cả view đã chạy thành công chỉ vì code đã merge hoặc unit
test pass. Đặc biệt, lỗi thiếu RAM/dung lượng có thể làm dở quá trình tạo view;
cần kiểm tra trạng thái database trước khi chạy lại.

## 14. Các tài liệu liên quan

- [README tổng quan](../README.md).
- [Nguồn dữ liệu và tải dataset](../data/README.md).
- [Preprocessing](../preprocessing/README.md).
- [Dataset scope](../reports/dataset_scope.md).
- [Data dictionary](../reports/data_dictionary.md).
- [Quality report](../reports/data_quality_report.md).
- [Database và importer](../database/database_documentation.md).
- [Hướng dẫn chi tiết Task 9–12](query_timeseries_aggregation_guide.md).
- [Data contract cho downstream](data_contract.md).
