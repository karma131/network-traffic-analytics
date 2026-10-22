# Data Contract — Query Library & Aggregate Layer (Mốc M2: Analytics Ready)

> **Owner:** Nam (TV3 — Query & Time-Series Aggregation)
> **Người nhận bàn giao:** Vũ (TV5 — EDA & Visualization), Ánh (TV6 — Interactive Dashboard), Tú (TV7 — Integration & Evaluation)
> **Nguồn dữ liệu gốc:** `data/processed/clean_cicids2017.parquet` → PostgreSQL `public.traffic_flows` (`2.830.540` dòng × `89` cột nguồn + `2` cột quản trị)

---

## 1. Tổng quan Kiến trúc Tầng Analytics & Aggregation

Để EDA và Interactive Dashboard không phải quét trực tiếp `2.830.540` dòng của bảng `public.traffic_flows` trên mỗi thao tác lọc, tầng Analytics cung cấp **9 Materialized Views đã đánh chỉ mục (`UNIQUE INDEX`)** cùng **bộ thư viện Python trả về `pandas.DataFrame` chuẩn hóa**:

```text
data/processed/clean_cicids2017.parquet (2.830.540 dòng, 89 cột)
        │
        ▼  (database/import_data.py — TV2 Hoàn)
PostgreSQL: public.traffic_flows (bảng gốc, 6 B-tree indexes)
        │
        ├──► Task 9 : database/sql/queries.sql + database/query_library.py
        │             (12 truy vấn chuẩn hóa + kiểm tra dữ liệu)
        │
        ├──► Task 10: database/sql/time_series_aggregates.sql + database/time_series.py
        │             ├── public.mv_ts_minute  (Grain: 1 phút  — bucket_minute)
        │             ├── public.mv_ts_hour    (Grain: 1 giờ   — bucket_hour)
        │             └── public.mv_ts_day     (Grain: 1 ngày  — bucket_day)
        │
        ├──► Task 11: database/sql/analytics_views.sql + database/analytics_views.py
        │             ├── public.mv_dim_protocol             (Grain: protocol)
        │             ├── public.mv_dim_attack_type          (Grain: attack_type — 15 lớp)
        │             ├── public.mv_dim_source_ip            (Grain: source_ip)
        │             ├── public.mv_dim_destination_ip       (Grain: destination_ip)
        │             ├── public.mv_dim_destination_port     (Grain: destination_port)
        │             └── public.mv_agg_hour_protocol_attack (Grain: bucket_hour × protocol × attack_type)
        │
        └──► Task 12: database/validate_aggregates.py + docs/data_contract.md
                      (Đối chiếu bảo toàn số liệu 100% giữa Clean Data ↔ Base Table ↔ 9 Views)
```

---

## 2. Bất biến Đối chiếu Dữ liệu (Validation Invariants)

Mọi bảng tổng hợp (`mv_ts_*`, `mv_dim_*`, `mv_agg_*`) đều phân hoạch đầy đủ bảng gốc `public.traffic_flows` và bắt buộc thỏa mãn các bất biến đối chiếu sau (kiểm tra tự động bằng `python database/validate_aggregates.py`):

| Chỉ số bất biến (Invariant) | Công thức trên các View tổng hợp | Giá trị chuẩn (Clean Dataset) |
|---|---|---:|
| Tổng số dòng (Flows) | `SUM(flow_count)` | **`2.830.540`** |
| Tổng số flow lành tính (`BENIGN`) | `SUM(benign_flow_count)` *(hoặc `FILTER (WHERE label_binary = 0)`)* | **`2.272.895`** (`80,30%`) |
| Tổng số flow tấn công (`ATTACK`) | `SUM(attack_flow_count)` *(hoặc `FILTER (WHERE label_binary = 1)`)* | **`557.645`** (`19,70%`) |
| Số lớp `attack_type` chuẩn hóa | `COUNT(DISTINCT attack_type)` | **`15`** lớp (1 Benign + 14 Attack) |
| Tổng gói tin chiều đi (`fwd_packets`) | `SUM(fwd_packets)` | Khớp 100% `SUM(total_fwd_packets)` của `public.traffic_flows` |
| Tổng gói tin chiều về (`bwd_packets`) | `SUM(bwd_packets)` | Khớp 100% `SUM(total_backward_packets)` của `public.traffic_flows` |
| Tổng gói tin 2 chiều (`total_packets`) | `SUM(total_packets)` | Khớp 100% `SUM(total_fwd_packets + total_backward_packets)` |
| Tổng byte 2 chiều (`total_bytes`) | `SUM(total_bytes)` | Khớp 100% `SUM(total_length_of_fwd_packets + total_length_of_bwd_packets)` |

---

## 3. Quy ước Chuẩn hóa Toàn cục (Naming, Datatype, Timezone & Quirk Rules)

### 3.1. Quy ước tên cột, kiểu dữ liệu và đơn vị (Standardized Column Dictionary)

Tất cả các câu truy vấn và Materialized Views dùng chung một bộ tên cột chuẩn để Ánh (Dashboard) và Vũ (EDA) có thể tái sử dụng hàm vẽ biểu đồ mà không cần đổi tên cột:

| Tên cột chuẩn | Kiểu PostgreSQL | Kiểu Pandas | Đơn vị | Định nghĩa / Quy tắc tính |
|---|---|---|---|---|
| `bucket_minute` | `TIMESTAMP WITHOUT TIME ZONE` | `datetime64[ns]` | timestamp | Đầu mỗi phút: `date_bin('1 minute', timestamp, '2000-01-01 00:00:00')` |
| `bucket_hour` | `TIMESTAMP WITHOUT TIME ZONE` | `datetime64[ns]` | timestamp | Đầu mỗi giờ: `date_trunc('hour', timestamp)` |
| `bucket_day` / `capture_day` | `DATE` | `object` (`date`) | `YYYY-MM-DD` | Ngày thu thập (`2017-07-03` → `2017-07-07`) |
| `protocol` | `INTEGER` | `int64` | mã IANA | `6`, `17`, `0` |
| `protocol_name` | `TEXT` | `object` (`str`) | tên giao thức | `6 → 'TCP'`, `17 → 'UDP'`, `0 → 'HOPOPT_OR_UNKNOWN'` |
| `label_binary` | `SMALLINT` | `int64` | `0` / `1` | `0 = BENIGN`, `1 = ATTACK` |
| `traffic_class` | `TEXT` | `object` (`str`) | nhãn nhị phân | `'BENIGN'` hoặc `'ATTACK'` |
| `attack_type` | `TEXT` | `object` (`str`) | 15 lớp chuẩn | `'BENIGN'`, `'DOS_HULK'`, `'PORTSCAN'`, `'DDOS'`, `'DOS_GOLDENEYE'`, `'FTP_PATATOR'`, `'SSH_PATATOR'`, `'DOS_SLOWLORIS'`, `'DOS_SLOWHTTPTEST'`, `'BOT'`, `'WEB_ATTACK_BRUTE_FORCE'`, `'WEB_ATTACK_XSS'`, `'INFILTRATION'`, `'WEB_ATTACK_SQL_INJECTION'`, `'HEARTBLEED'` |
| `destination_port` | `INTEGER` | `int64` | port (`0–65535`) | Cổng đích của flow |
| `service_name` | `TEXT` | `object` (`str`) | tên dịch vụ | `'HTTP'` (80), `'HTTPS'` (443), `'DNS'` (53), `'SSH'` (22), `'FTP'` (21), `'SMB'` (445), ..., `'OTHER'` |
| `flow_count` | `BIGINT` | `int64` | flows | Tổng số dòng (network flows) trong nhóm |
| `benign_flow_count` | `BIGINT` | `int64` | flows | Số flow có `label_binary = 0` |
| `attack_flow_count` | `BIGINT` | `int64` | flows | Số flow có `label_binary = 1` |
| `flow_share_pct` | `NUMERIC(6,2)` / `NUMERIC(7,4)` | `float64` / `Decimal` | `%` (`0–100`) | Tỷ trọng số flow của nhóm trên tổng số flow toàn bảng |
| `attack_ratio_pct` | `NUMERIC(6,2)` | `float64` / `Decimal` | `%` (`0–100`) | Tỷ lệ flow tấn công trong nội bộ nhóm (`100 * attack_flow_count / flow_count`) |
| `fwd_packets` | `BIGINT` | `int64` | packets | `SUM(total_fwd_packets)` |
| `bwd_packets` | `BIGINT` | `int64` | packets | `SUM(total_backward_packets)` |
| `total_packets` | `BIGINT` | `int64` | packets | `SUM(total_fwd_packets + total_backward_packets)` |
| `fwd_bytes` | `BIGINT` | `int64` | bytes | `SUM(total_length_of_fwd_packets)` |
| `bwd_bytes` | `BIGINT` | `int64` | bytes | `SUM(total_length_of_bwd_packets)` |
| `total_bytes` | `BIGINT` | `int64` | bytes | `SUM(total_length_of_fwd_packets + total_length_of_bwd_packets)` |
| `avg_flow_duration_us` | `NUMERIC` | `float64` / `Decimal` | microseconds ($\mu\text{s}$) | `AVG(flow_duration) FILTER (WHERE flow_duration >= 0)` |
| `median_flow_duration_us` | `DOUBLE PRECISION` | `float64` | microseconds ($\mu\text{s}$) | Trung vị (P50) của `flow_duration` (với `flow_duration >= 0`) |
| `p95_flow_duration_us` | `DOUBLE PRECISION` | `float64` | microseconds ($\mu\text{s}$) | Phân vị thứ 95 (P95) của `flow_duration` (với `flow_duration >= 0`) |
| `avg_flow_bytes_s` | `NUMERIC` | `float64` / `Decimal` | bytes/second | `AVG(flow_bytes_s)` (tự động bỏ qua `2.863` dòng `NULL` do `+Inf`) |
| `avg_flow_packets_s` | `NUMERIC` | `float64` / `Decimal` | packets/second | `AVG(flow_packets_s)` (tự động bỏ qua `2.863` dòng `NULL` do `+Inf`) |
| `avg_flow_iat_mean_us` | `NUMERIC` | `float64` / `Decimal` | microseconds ($\mu\text{s}$) | `AVG(flow_iat_mean) FILTER (WHERE flow_iat_mean >= 0)` |

### 3.2. Quy ước Timezone, Timestamp Bucket và Caveat Dữ liệu

1. **Timezone:** Giữ nguyên `TIMESTAMP WITHOUT TIME ZONE` theo giờ thu thập tại testbed UNB (đã được chuẩn hóa 12h → 24h ở bước cleaning R6). Khi truyền tham số lọc `start_time` / `end_time` từ Dashboard, luôn dùng `datetime` không gắn `tzinfo` (hoặc chuỗi ISO `'YYYY-MM-DD HH:MM:SS'`).
2. **Độ phân giải thời gian (Resolution):** File Thứ Hai (`Monday`) có giây, còn Thứ Ba → Thứ Sáu (`Tuesday`–`Friday`) chỉ có độ phân giải đến phút (`:00` giây). Vì vậy **`public.mv_ts_minute` (1 phút) là độ mịn nhỏ nhất đồng nhất trên cả 5 ngày**.
3. **Khung giờ thu thập (Working Hours):** Dữ liệu chỉ thu thập trong giờ hành chính (`~08:55` đến `~17:04`) từ Thứ Hai `2017-07-03` đến Thứ Sáu `2017-07-07`. Khoảng đêm giữa hai ngày không có dòng dữ liệu nào. Khi vẽ biểu đồ chuỗi thời gian nhiều ngày trên Dashboard, khuyến nghị lọc theo từng `capture_day` hoặc dùng trục thời gian dạng category/facet theo ngày để tránh khoảng trống ban đêm dài 16 tiếng.
4. **Xử lý giá trị dị biệt (Quirk Handling):**
   * `flow_duration < 0` (`115` dòng) và `flow_iat_mean < 0` (`115` dòng): Các dòng này vẫn được đếm trong `flow_count` để bảo toàn tổng số flow, nhưng bị loại khỏi phép tính trung bình/trung vị/P95 (`FILTER (WHERE flow_duration >= 0)`).
   * `flow_bytes_s` và `flow_packets_s` là `NULL` (`2.863` dòng do chuyển từ `+Inf` khi `flow_duration = 0`): Hàm `AVG(...)` trong SQL tự động bỏ qua `NULL`.

---

## 4. Đặc tả Chi tiết 9 Bảng Tổng hợp (Materialized Views Catalog)

### 4.1. Nhóm Time-Series Aggregation (`database/sql/time_series_aggregates.sql` — Task 10)

| Tên View | Grain (Khóa chính `UNIQUE INDEX`) | Các cột đầu ra chính | Mục đích sử dụng |
|---|---|---|---|
| `public.mv_ts_minute` | `(bucket_minute)` | `bucket_minute`, `capture_day`, `flow_count`, `benign_flow_count`, `attack_flow_count`, `attack_ratio_pct`, `fwd_packets`, `bwd_packets`, `total_packets`, `fwd_bytes`, `bwd_bytes`, `total_bytes`, `avg_flow_duration_us`, `avg_flow_bytes_s`, `avg_flow_packets_s`, `unique_source_ips`, `unique_destination_ips` | Biểu đồ đường (Line/Area Chart) chi tiết từng phút trong 1 ngày hoặc trong khung giờ diễn ra tấn công (DDoS, PortScan, DoS Hulk). |
| `public.mv_ts_hour` | `(bucket_hour)` | `bucket_hour`, `capture_day`, `hour_of_day`, `flow_count`, `benign_flow_count`, `attack_flow_count`, `attack_ratio_pct`, `fwd_packets`, `bwd_packets`, `total_packets`, `fwd_bytes`, `bwd_bytes`, `total_bytes`, `avg_flow_duration_us`, `median_flow_duration_us`, `p95_flow_duration_us`, `avg_flow_bytes_s`, `avg_flow_packets_s`, `unique_source_ips`, `unique_destination_ips`, `active_minutes` | Biểu đồ xu hướng theo giờ trên toàn bộ 5 ngày; Heatmap theo `(capture_day, hour_of_day)`. |
| `public.mv_ts_day` | `(bucket_day)` | `bucket_day`, `day_name`, `flow_count`, `benign_flow_count`, `attack_flow_count`, `attack_ratio_pct`, `fwd_packets`, `bwd_packets`, `total_packets`, `fwd_bytes`, `bwd_bytes`, `total_bytes`, `avg_flow_duration_us`, `median_flow_duration_us`, `p95_flow_duration_us`, `avg_flow_bytes_s`, `avg_flow_packets_s`, `unique_source_ips`, `unique_destination_ips`, `distinct_attack_types`, `active_minutes`, `first_flow_at`, `last_flow_at` | Biểu đồ cột (Stacked Bar Chart) tổng quan 5 ngày Thứ Hai → Thứ Sáu trên trang Overview. |

### 4.2. Nhóm Multi-Dimensional Analytics (`database/sql/analytics_views.sql` — Task 11)

| Tên View | Grain (Khóa chính `UNIQUE INDEX`) | Các cột đầu ra chính | Mục đích sử dụng |
|---|---|---|---|
| `public.mv_dim_protocol` | `(protocol)` | `protocol`, `protocol_name`, `flow_count`, `flow_share_pct`, `benign_flow_count`, `attack_flow_count`, `attack_ratio_pct`, `fwd_packets`, `bwd_packets`, `total_packets`, `avg_packets_per_flow`, `fwd_bytes`, `bwd_bytes`, `total_bytes`, `avg_bytes_per_flow`, `avg_flow_duration_us`, `median_flow_duration_us`, `p95_flow_duration_us`, `avg_flow_bytes_s`, `avg_flow_packets_s`, `avg_packet_length_mean`, `unique_source_ips`, `unique_destination_ips` | Biểu đồ tròn/cột (Donut/Bar) cơ cấu giao thức `TCP` vs `UDP` vs `HOPOPT_OR_UNKNOWN` và tỷ lệ tấn công theo giao thức. |
| `public.mv_dim_attack_type` | `(attack_type)` | `attack_type`, `label_binary`, `traffic_class`, `flow_count`, `flow_share_pct`, `fwd_packets`, `bwd_packets`, `total_packets`, `avg_packets_per_flow`, `fwd_bytes`, `bwd_bytes`, `total_bytes`, `avg_bytes_per_flow`, `avg_flow_duration_us`, `median_flow_duration_us`, `p95_flow_duration_us`, `avg_flow_bytes_s`, `avg_flow_packets_s`, `avg_flow_iat_mean_us`, `total_syn_flags`, `total_ack_flags`, `total_psh_flags`, `total_rst_flags`, `total_fin_flags`, `unique_source_ips`, `unique_destination_ips`, `unique_destination_ports`, `first_seen_at`, `last_seen_at` | Bảng xếp hạng 15 lớp `attack_type`, phân tích đặc trưng hành vi tấn công (duration, IAT, cờ TCP SYN/ACK/PSH/RST/FIN). |
| `public.mv_dim_source_ip` | `(source_ip)` | `source_ip`, `flow_count`, `flow_share_pct`, `benign_flow_count`, `attack_flow_count`, `attack_ratio_pct`, `fwd_packets`, `bwd_packets`, `total_packets`, `fwd_bytes`, `bwd_bytes`, `total_bytes`, `avg_flow_duration_us`, `avg_flow_bytes_s`, `avg_flow_packets_s`, `unique_destination_ips`, `unique_destination_ports`, `distinct_attack_types`, `first_seen_at`, `last_seen_at` | Top Talkers (IP nguồn gửi nhiều traffic nhất) và Top Attacker IPs (`--order-by-attack`). |
| `public.mv_dim_destination_ip` | `(destination_ip)` | `destination_ip`, `flow_count`, `flow_share_pct`, `benign_flow_count`, `attack_flow_count`, `attack_ratio_pct`, `fwd_packets`, `bwd_packets`, `total_packets`, `fwd_bytes`, `bwd_bytes`, `total_bytes`, `avg_flow_duration_us`, `avg_flow_bytes_s`, `avg_flow_packets_s`, `unique_source_ips`, `unique_destination_ports`, `distinct_attack_types`, `first_seen_at`, `last_seen_at` | Top Victim / Target Servers (IP đích nhận nhiều flow hoặc bị tấn công nhiều nhất). |
| `public.mv_dim_destination_port` | `(destination_port)` | `destination_port`, `service_name`, `flow_count`, `flow_share_pct`, `benign_flow_count`, `attack_flow_count`, `attack_ratio_pct`, `fwd_packets`, `bwd_packets`, `total_packets`, `fwd_bytes`, `bwd_bytes`, `total_bytes`, `avg_flow_duration_us`, `avg_flow_bytes_s`, `avg_flow_packets_s`, `unique_source_ips`, `unique_destination_ips`, `distinct_attack_types` | Phân tích lưu lượng và tỷ lệ tấn công theo cổng đích/dịch vụ (`80=HTTP`, `443=HTTPS`, `53=DNS`, `22=SSH`, `21=FTP`...). |
| `public.mv_agg_hour_protocol_attack` | `(bucket_hour, protocol, attack_type)` | `bucket_hour`, `capture_day`, `protocol`, `protocol_name`, `attack_type`, `label_binary`, `traffic_class`, `flow_count`, `fwd_packets`, `bwd_packets`, `total_packets`, `fwd_bytes`, `bwd_bytes`, `total_bytes`, `avg_flow_duration_us`, `avg_flow_bytes_s`, `avg_flow_packets_s`, `avg_flow_iat_mean_us`, `total_syn_flags`, `total_ack_flags`, `total_psh_flags`, `total_rst_flags`, `total_fin_flags`, `unique_source_ips`, `unique_destination_ips` | **Cube tương tác đa chiều** cho Dashboard: hỗ trợ lọc đồng thời theo `capture_day` + `protocol` + `attack_type` mà không cần quét bảng gốc. |

---

## 5. Mapping Trang Dashboard / Biểu đồ EDA & Ví dụ Truy vấn Mẫu

### 5.1. Trang 1 — Overview (Tổng quan hệ thống)
* **KPI Cards (Tổng số flow, % Attack, Tổng Packets, Tổng Bytes, Số IP nguồn/đích):**
  ```python
  from database.query_library import get_engine, get_overview_kpis
  engine = get_engine()
  kpi_df = get_overview_kpis(engine)
  ```
* **Biểu đồ lưu lượng Benign vs Attack theo 5 ngày thu thập (`mv_ts_day`):**
  ```python
  from database.time_series import get_ts_day
  daily_df = get_ts_day(engine)
  ```
  ```sql
  SELECT bucket_day, day_name, flow_count, benign_flow_count, attack_flow_count,
         attack_ratio_pct, total_packets, total_bytes
  FROM public.mv_ts_day
  ORDER BY bucket_day;
  ```

### 5.2. Trang 2 — Time-Series Analysis (Phân tích chuỗi thời gian)
* **Biểu đồ chuỗi thời gian theo giờ trên toàn bộ tuần hoặc theo ngày được chọn:**
  ```python
  from database.time_series import get_ts_hour, get_ts_minute
  # Toàn bộ tuần theo giờ:
  hourly_df = get_ts_hour(engine)
  # Drill-down theo từng phút trong ngày Thứ Sáu (2017-07-07 — PortScan & DDoS):
  friday_min_df = get_ts_minute(
      engine,
      capture_day="2017-07-07",
      start_time="2017-07-07 13:00:00",
      end_time="2017-07-07 17:05:00",
  )
  ```
  ```sql
  SELECT bucket_minute, flow_count, benign_flow_count, attack_flow_count,
         total_packets, total_bytes, avg_flow_bytes_s
  FROM public.mv_ts_minute
  WHERE capture_day = DATE '2017-07-07'
    AND bucket_minute >= TIMESTAMP '2017-07-07 13:00:00'
    AND bucket_minute <  TIMESTAMP '2017-07-07 17:05:00'
  ORDER BY bucket_minute;
  ```

### 5.3. Trang 3 — Traffic Characteristics (Giao thức, IP Nguồn/Đích, Cổng dịch vụ)
* **Cơ cấu giao thức (`TCP`, `UDP`, `HOPOPT_OR_UNKNOWN`):**
  ```python
  from database.analytics_views import (
      get_dim_protocol,
      get_dim_source_ip,
      get_dim_destination_ip,
      get_dim_destination_port,
  )
  proto_df = get_dim_protocol(engine)
  top_src_df = get_dim_source_ip(engine, limit=20)
  top_attackers_df = get_dim_source_ip(engine, limit=20, order_by_attack=True)
  top_dst_df = get_dim_destination_ip(engine, limit=20)
  top_ports_df = get_dim_destination_port(engine, limit=20)
  ```

### 5.4. Trang 4 — Performance & Congestion (Thời lượng Flow, Tốc độ & Cờ TCP)
* **So sánh phân phối Duration (Mean, Median P50, P95), Packet/s, Byte/s và Cờ TCP:**
  ```python
  from database.query_library import get_flow_feature_stats, get_tcp_flag_summary
  perf_stats_df = get_flow_feature_stats(engine)
  tcp_flags_df = get_tcp_flag_summary(engine)
  ```
  ```sql
  SELECT attack_type, flow_count, avg_flow_duration_us, median_flow_duration_us,
         p95_flow_duration_us, avg_flow_iat_mean_us,
         total_syn_flags, total_ack_flags, total_psh_flags, total_rst_flags
  FROM public.mv_dim_attack_type
  ORDER BY flow_count DESC;
  ```

### 5.5. Trang 5 — Attack & Anomaly Analysis (Phân tích 15 lớp tấn công & Bộ lọc chéo)
* **Bảng phân rã 15 lớp `attack_type` và bộ lọc tương tác đa chiều `(Ngày × Giao thức × Loại tấn công)`:**
  ```python
  from database.analytics_views import get_dim_attack_type, get_hour_protocol_attack_cube
  # Chỉ lấy 14 lớp tấn công (label_binary = 1):
  attacks_df = get_dim_attack_type(engine, label_binary=1)

  # Lọc chéo theo ngày + giao thức TCP (6) trên Cube:
  cube_df = get_hour_protocol_attack_cube(
      engine,
      capture_day="2017-07-05",
      protocol=6,
  )
  ```

---

## 6. Quy trình Khởi tạo, Làm mới và Kiểm định (Runbook)

Sau khi đã nạp dữ liệu vào `public.traffic_flows` (bước của Hoàn – TV2), chỉ cần chạy một lệnh duy nhất để khởi tạo toàn bộ **9 Materialized Views** và kiểm định đối chiếu số liệu:

```bash
# Khởi tạo toàn bộ 9 Materialized Views (Task 10 + Task 11) và chạy kiểm định đối chiếu (Task 12)
.venv/bin/python database/validate_aggregates.py --apply-all --json-out reports/aggregate_validation_report.json
```

Khi cần làm mới dữ liệu trong các Materialized Views:

```bash
.venv/bin/python database/time_series.py --refresh
.venv/bin/python database/analytics_views.py --refresh
```

