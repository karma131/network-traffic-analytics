# Hướng dẫn Chạy và Sử dụng Module Query & Time-Series Aggregation

Tài liệu hướng dẫn chi tiết cách khởi tạo, thực thi, kiểm thử và tích hợp 4 task thuộc vai trò **Query & Time-Series Aggregation **.

---

## 1. Danh mục các Task và Tệp thuộc phạm vi

| Task | Tên nhiệm vụ | Tệp SQL / Code Python | Tệp Unit Test | Deliverable |
|---|---|---|---|---|
| **Task 9** | Xây query library cơ bản | `database/sql/queries.sql`<br>`database/query_library.py` | `tests/test_query_library.py` | Bộ truy vấn chuẩn hóa (SQL + Python API) cho traffic tổng, protocol, source/destination IP & port, event/label, TCP flags, data quality |
| **Task 10** | Aggregate theo thời gian | `database/sql/time_series_aggregates.sql`<br>`database/time_series.py` | `tests/test_time_series.py` | 3 Materialized Views chuỗi thời gian: theo phút (`mv_ts_minute`), theo giờ (`mv_ts_hour`), theo ngày (`mv_ts_day`) |
| **Task 11** | Aggregate theo chiều phân tích | `database/sql/analytics_views.sql`<br>`database/analytics_views.py` | `tests/test_analytics_views.py` | 6 Materialized Views phân tích đa chiều (`mv_dim_protocol`, `mv_dim_attack_type`, `mv_dim_source_ip`, `mv_dim_destination_ip`, `mv_dim_destination_port`, `mv_agg_hour_protocol_attack`) |
| **Task 12** | Validate & Data Contract cho Dashboard | `database/validate_aggregates.py`<br>`docs/data_contract.md` | `tests/test_validate_aggregates.py` | Script đối chiếu bảo toàn số liệu giữa 9 bảng tổng hợp với `public.traffic_flows` + Tài liệu Data Contract cho Vũ (EDA) & Ánh (Dashboard) |

---

## 2. Chạy nhanh toàn bộ (Quick Start)

Khi bảng `public.traffic_flows` đã có dữ liệu và `.env` đã khai báo `DATABASE_URL`, bạn có thể khởi tạo toàn bộ **9 Materialized Views (Task 10 + Task 11)** và chạy **kiểm định đối chiếu số liệu (Task 12)** bằng 1 lệnh duy nhất:

```bash
.venv/bin/python database/validate_aggregates.py --apply-all --json-out reports/aggregate_validation_report.json
```

Chạy bộ Unit Tests của riêng phần Query & Aggregation (Task 9 → Task 12):

```bash
.venv/bin/python -m unittest \
  tests/test_query_library.py \
  tests/test_time_series.py \
  tests/test_analytics_views.py \
  tests/test_validate_aggregates.py -v
```

---

## 3. Hướng dẫn chi tiết từng Task

### 📌 Task 9: Query Library cơ bản (`database/sql/queries.sql` & `database/query_library.py`)

#### 3.1. Chạy từ Terminal (CLI)
```bash
# 1. Xem danh sách 12 truy vấn chuẩn hóa và các cột đầu ra (Output Schema Contract)
.venv/bin/python database/query_library.py --list

# 2. Thống kê tổng quan KPI toàn bộ lưu lượng (Overview KPIs)
.venv/bin/python database/query_library.py --query overview_kpis

# 3. Thống kê lưu lượng theo ngày thu thập và file CSV nguồn
.venv/bin/python database/query_library.py --query capture_day_summary

# 4. Thống kê theo giao thức (TCP, UDP, HOPOPT_OR_UNKNOWN)
.venv/bin/python database/query_library.py --query protocol_summary

# 5. Thống kê theo nhãn nhị phân (BENIGN vs ATTACK) và 15 lớp attack_type
.venv/bin/python database/query_library.py --query binary_label_summary
.venv/bin/python database/query_library.py --query attack_type_summary

# 6. Top IP nguồn, IP đích, cặp kết nối IP và cổng đích (tùy chỉnh số dòng qua --limit)
.venv/bin/python database/query_library.py --query top_source_ips --limit 10
.venv/bin/python database/query_library.py --query top_destination_ips --limit 10
.venv/bin/python database/query_library.py --query top_ip_pairs --limit 10
.venv/bin/python database/query_library.py --query top_destination_ports --limit 15

# 7. Thống kê phân phối thời lượng/tốc độ flow (Mean, Median P50, P95) và cờ TCP
.venv/bin/python database/query_library.py --query flow_feature_stats
.venv/bin/python database/query_library.py --query tcp_flag_summary

# 8. Kiểm tra chất lượng dữ liệu (NULL, giá trị âm, +/-Infinity, sentinel)
.venv/bin/python database/query_library.py --query data_quality_summary
```

Nếu muốn chạy trực tiếp file SQL thuần qua `psql`:
```bash
psql -U postgres -h 127.0.0.1 -d network_traffic -P pager=off -f database/sql/queries.sql
```

#### 3.2. Sử dụng trong Python (trả về `pandas.DataFrame`)
```python
from database.query_library import (
    get_engine,
    get_overview_kpis,
    get_capture_day_summary,
    get_protocol_summary,
    get_binary_label_summary,
    get_attack_type_summary,
    get_top_source_ips,
    get_top_destination_ips,
    get_top_ip_pairs,
    get_top_destination_ports,
    get_flow_feature_stats,
    get_tcp_flag_summary,
    get_data_quality_summary,
)

engine = get_engine()
kpi_df = get_overview_kpis(engine)
proto_df = get_protocol_summary(engine)
attack_df = get_attack_type_summary(engine)
top_src_df = get_top_source_ips(engine, limit=20)
```

---

### 📌 Task 10: Aggregate theo thời gian (`database/sql/time_series_aggregates.sql` & `database/time_series.py`)

#### 3.1. Khởi tạo và làm mới 3 Materialized Views (`mv_ts_minute`, `mv_ts_hour`, `mv_ts_day`)
```bash
# Khởi tạo 3 Materialized Views và UNIQUE INDEX từ database/sql/time_series_aggregates.sql
.venv/bin/python database/time_series.py --apply

# Làm mới dữ liệu (REFRESH MATERIALIZED VIEW CONCURRENTLY)
.venv/bin/python database/time_series.py --refresh
```

#### 3.2. Truy vấn chuỗi thời gian từ Terminal (CLI)
```bash
# 1. Xem tổng hợp theo NGÀY (5 ngày thu thập: 2017-07-03 -> 2017-07-07)
.venv/bin/python database/time_series.py --grain day

# 2. Xem tổng hợp theo GIỜ (toàn bộ 5 ngày hoặc lọc riêng 1 ngày bằng --capture-day)
.venv/bin/python database/time_series.py --grain hour
.venv/bin/python database/time_series.py --grain hour --capture-day 2017-07-07

# 3. Xem tổng hợp theo PHÚT (lọc theo khoảng thời gian --start / --end và --limit)
.venv/bin/python database/time_series.py \
  --grain minute \
  --capture-day 2017-07-07 \
  --start "2017-07-07 15:30:00" \
  --end "2017-07-07 16:30:00" \
  --limit 30
```

#### 3.3. Sử dụng trong Python
```python
from database.query_library import get_engine
from database.time_series import get_ts_day, get_ts_hour, get_ts_minute

engine = get_engine()

# Tổng hợp theo ngày
df_day = get_ts_day(engine)

# Tổng hợp theo giờ trong ngày Thứ Tư (DoS & Heartbleed)
df_hour = get_ts_hour(engine, capture_day="2017-07-05")

# Tổng hợp theo phút trong khung giờ DDoS chiều Thứ Sáu
df_min = get_ts_minute(
    engine,
    capture_day="2017-07-07",
    start_time="2017-07-07 15:30:00",
    end_time="2017-07-07 17:00:00",
)
```

---

### 📌 Task 11: Aggregate theo chiều phân tích (`database/sql/analytics_views.sql` & `database/analytics_views.py`)

#### 3.1. Khởi tạo và làm mới 6 Materialized Views
1. `public.mv_dim_protocol` (Chiều giao thức)
2. `public.mv_dim_attack_type` (Chiều sự kiện / 15 lớp nhãn)
3. `public.mv_dim_source_ip` (Chiều địa chỉ IP nguồn)
4. `public.mv_dim_destination_ip` (Chiều địa chỉ IP đích)
5. `public.mv_dim_destination_port` (Chiều cổng đích / dịch vụ)
6. `public.mv_agg_hour_protocol_attack` (Cube đa chiều `bucket_hour × protocol × attack_type`)

```bash
# Khởi tạo cả 6 Materialized Views và các chỉ mục
.venv/bin/python database/analytics_views.py --apply

# Làm mới dữ liệu
.venv/bin/python database/analytics_views.py --refresh
```

#### 3.2. Truy vấn các chiều phân tích từ Terminal (CLI)
```bash
# 1. Tổng hợp theo giao thức
.venv/bin/python database/analytics_views.py --dimension protocol

# 2. Tổng hợp theo loại tấn công (toàn bộ 15 lớp hoặc chỉ lấy 14 lớp tấn công bằng --label-binary 1)
.venv/bin/python database/analytics_views.py --dimension attack_type
.venv/bin/python database/analytics_views.py --dimension attack_type --label-binary 1

# 3. Tổng hợp theo IP nguồn (sắp xếp theo tổng flow hoặc theo số flow tấn công --order-by-attack)
.venv/bin/python database/analytics_views.py --dimension source_ip --limit 15
.venv/bin/python database/analytics_views.py --dimension source_ip --order-by-attack --limit 15

# 4. Tổng hợp theo IP đích
.venv/bin/python database/analytics_views.py --dimension destination_ip --order-by-attack --limit 15

# 5. Tổng hợp theo cổng đích / dịch vụ
.venv/bin/python database/analytics_views.py --dimension destination_port --limit 20

# 6. Truy vấn Cube tương tác đa chiều (lọc kết hợp ngày + giao thức + loại tấn công)
.venv/bin/python database/analytics_views.py \
  --dimension hour_protocol_attack \
  --capture-day 2017-07-07 \
  --protocol 6 \
  --limit 20
```

#### 3.3. Sử dụng trong Python
```python
from database.query_library import get_engine
from database.analytics_views import (
    get_dim_protocol,
    get_dim_attack_type,
    get_dim_source_ip,
    get_dim_destination_ip,
    get_dim_destination_port,
    get_hour_protocol_attack_cube,
)

engine = get_engine()
proto_df = get_dim_protocol(engine)
attacks_df = get_dim_attack_type(engine, label_binary=1)
top_attackers_df = get_dim_source_ip(engine, limit=20, order_by_attack=True)
top_targets_df = get_dim_destination_ip(engine, limit=20, order_by_attack=True)
top_ports_df = get_dim_destination_port(engine, limit=20)
cube_df = get_hour_protocol_attack_cube(engine, capture_day="2017-07-07", protocol=6)
```

---

### 📌 Task 12: Validate đối chiếu số liệu & Data Contract (`database/validate_aggregates.py` & `docs/data_contract.md`)

#### 3.1. Chạy script đối chiếu số liệu
Script kiểm tra tự động:
* Bảng gốc `public.traffic_flows` khớp với các bất biến của Clean Dataset (`2.830.540` dòng = `2.272.895` Benign + `557.645` Attack, đủ `15` lớp `attack_type`).
* Cả **9 Materialized Views** (3 view từ Task 10 + 6 view từ Task 11) đều khớp 100% với bảng gốc trên cả 9 metric: `flow_count`, `benign_flow_count`, `attack_flow_count`, `fwd_packets`, `bwd_packets`, `total_packets`, `fwd_bytes`, `bwd_bytes`, `total_bytes`.
* Đo và in thời gian thực thi truy vấn (`ms`) của từng view.

```bash
# Chạy đối chiếu và in bảng kết quả ra terminal
.venv/bin/python database/validate_aggregates.py

# Hoặc vừa khởi tạo cả 9 views vừa đối chiếu và lưu kết quả ra file JSON
.venv/bin/python database/validate_aggregates.py --apply-all --json-out reports/aggregate_validation_report.json
```

#### 3.2. Tài liệu Data Contract bàn giao cho Vũ (EDA) và Ánh (Dashboard)
* Xem chi tiết đặc tả từ điển cột, kiểu dữ liệu, đơn vị tính, quy ước timezone/timestamp bucket và câu query mẫu cho 5 trang Dashboard tại: [`docs/data_contract.md`](data_contract.md).

