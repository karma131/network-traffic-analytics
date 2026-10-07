# Data Dictionary — clean_cicids2017

> Nguồn: CIC-IDS2017 TrafficLabelling (UNB) → clean pipeline (R1–R10) · Schema: **89 cột** · Tool sinh: `preprocessing/build_reports.py`

Cách đọc: `Kiểu` là dtype Parquet/pandas; cột giữ nguyên giá trị nguồn trừ các cột có ghi chú xử lý. Chi tiết rule: `reports/cleaning_log.json`.

**Tổng: 89 cột** (77 flow features + 7 metadata + `label_raw` từ nguồn, + `source_file`, `capture_day`, `attack_type`, `label_binary` thêm bởi pipeline)

## Provenance (thêm bởi pipeline)

| Cột clean | Cột nguồn | Kiểu | Đơn vị | Ý nghĩa | Ghi chú xử lý |
|---|---|---|---|---|---|
| `source_file` | `(mới)` | string | text | File CSV nguồn của dòng | Thêm bởi R8 |
| `capture_day` | `(mới)` | string | date | Ngày thu thập (từ timestamp sau chuẩn hóa) | Thêm bởi R8 |

## Flow identification & network metadata

| Cột clean | Cột nguồn | Kiểu | Đơn vị | Ý nghĩa | Ghi chú xử lý |
|---|---|---|---|---|---|
| `flow_id` | `flow_id` | string | text | Định danh flow 5 thành phần: src_ip-dst_ip-sport-dport-protocol | KHÔNG unique (1,085,071 ID / 2.83M flow) — không dùng làm PK |
| `source_ip` | `source_ip` | string | IP | IP nguồn |  |
| `source_port` | `source_port` | Int64/int64 | port | Port nguồn | 0–65535 |
| `destination_ip` | `destination_ip` | string | IP | IP đích |  |
| `destination_port` | `destination_port` | Int64/int64 | port | Port đích | 0–65535 |
| `protocol` | `protocol` | Int64/int64 | mã giao thức IP | 6=TCP, 17=UDP | 0 = không hợp lệ (1,696 dòng, giữ + document) |
| `timestamp` | `timestamp` | datetime64[us] | datetime | Thời điểm bắt đầu flow | Đã parse theo format per-file + fix clock 12h→24h (giờ 1–6 = PM) |

## Flow counters & rates

| Cột clean | Cột nguồn | Kiểu | Đơn vị | Ý nghĩa | Ghi chú xử lý |
|---|---|---|---|---|---|
| `flow_duration` | `flow_duration` | Int64/int64 | microseconds | Thời gian tồn tại của flow | 115 giá trị âm bất hợp lý (min -13) — giữ + document |
| `total_fwd_packets` | `total_fwd_packets` | Int64/int64 | packets | Số packet chiều đi (src→dst) |  |
| `total_backward_packets` | `total_backward_packets` | Int64/int64 | packets | Số packet chiều về (dst→src) |  |
| `total_length_of_fwd_packets` | `total_length_of_fwd_packets` | Int64/int64 | bytes | Tổng byte chiều đi |  |
| `total_length_of_bwd_packets` | `total_length_of_bwd_packets` | Int64/int64 | bytes | Tổng byte chiều về |  |
| `flow_bytes_s` | `flow_bytes_s` | float64 | bytes/s | Tốc độ byte trung bình của flow | 1,509 Inf → NaN; 1,363 missing gốc |
| `flow_packets_s` | `flow_packets_s` | float64 | packets/s | Tốc độ packet trung bình của flow | 2,867 Inf → NaN |
| `fwd_packets_s` | `fwd_packets_s` | float64 | packets/s | Tốc độ packet chiều đi |  |
| `bwd_packets_s` | `bwd_packets_s` | float64 | packets/s | Tốc độ packet chiều về |  |

## Packet length statistics

| Cột clean | Cột nguồn | Kiểu | Đơn vị | Ý nghĩa | Ghi chú xử lý |
|---|---|---|---|---|---|
| `fwd_packet_length_max` | `fwd_packet_length_max` | Int64/int64 | bytes | Packet dài nhất chiều đi |  |
| `fwd_packet_length_min` | `fwd_packet_length_min` | Int64/int64 | bytes | Packet ngắn nhất chiều đi |  |
| `fwd_packet_length_mean` | `fwd_packet_length_mean` | float64 | bytes | Độ dài packet trung bình chiều đi |  |
| `fwd_packet_length_std` | `fwd_packet_length_std` | float64 | bytes | Độ lệch chuẩn độ dài packet chiều đi |  |
| `bwd_packet_length_max` | `bwd_packet_length_max` | Int64/int64 | bytes | Packet dài nhất chiều về |  |
| `bwd_packet_length_min` | `bwd_packet_length_min` | Int64/int64 | bytes | Packet ngắn nhất chiều về |  |
| `bwd_packet_length_mean` | `bwd_packet_length_mean` | float64 | bytes | Độ dài packet trung bình chiều về |  |
| `bwd_packet_length_std` | `bwd_packet_length_std` | float64 | bytes | Độ lệch chuẩn độ dài packet chiều về |  |
| `min_packet_length` | `min_packet_length` | Int64/int64 | bytes | Packet ngắn nhất cả 2 chiều |  |
| `max_packet_length` | `max_packet_length` | Int64/int64 | bytes | Packet dài nhất cả 2 chiều |  |
| `packet_length_mean` | `packet_length_mean` | float64 | bytes | Độ dài packet trung bình cả 2 chiều |  |
| `packet_length_std` | `packet_length_std` | float64 | bytes | Độ lệch chuẩn độ dài packet cả 2 chiều |  |
| `packet_length_variance` | `packet_length_variance` | float64 | bytes² | Phương sai độ dài packet cả 2 chiều |  |
| `average_packet_size` | `average_packet_size` | float64 | bytes | Độ dài packet trung bình |  |

## Inter-arrival time (IAT)

| Cột clean | Cột nguồn | Kiểu | Đơn vị | Ý nghĩa | Ghi chú xử lý |
|---|---|---|---|---|---|
| `flow_iat_mean` | `flow_iat_mean` | float64 | microseconds | IAT trung bình trong flow | 115 giá trị âm (min -13) |
| `flow_iat_std` | `flow_iat_std` | float64 | microseconds | Độ lệch chuẩn IAT trong flow |  |
| `flow_iat_max` | `flow_iat_max` | Int64/int64 | microseconds | IAT lớn nhất trong flow | 115 giá trị âm |
| `flow_iat_min` | `flow_iat_min` | Int64/int64 | microseconds | IAT nhỏ nhất trong flow | 2,891 giá trị âm (min -14) |
| `fwd_iat_total` | `fwd_iat_total` | Int64/int64 | microseconds | Tổng IAT chiều đi |  |
| `fwd_iat_mean` | `fwd_iat_mean` | float64 | microseconds | IAT trung bình chiều đi |  |
| `fwd_iat_std` | `fwd_iat_std` | float64 | microseconds | Độ lệch chuẩn IAT chiều đi |  |
| `fwd_iat_max` | `fwd_iat_max` | Int64/int64 | microseconds | IAT lớn nhất chiều đi |  |
| `fwd_iat_min` | `fwd_iat_min` | Int64/int64 | microseconds | IAT nhỏ nhất chiều đi | 17 giá trị âm |
| `bwd_iat_total` | `bwd_iat_total` | Int64/int64 | microseconds | Tổng IAT chiều về |  |
| `bwd_iat_mean` | `bwd_iat_mean` | float64 | microseconds | IAT trung bình chiều về |  |
| `bwd_iat_std` | `bwd_iat_std` | float64 | microseconds | Độ lệch chuẩn IAT chiều về |  |
| `bwd_iat_max` | `bwd_iat_max` | Int64/int64 | microseconds | IAT lớn nhất chiều về |  |
| `bwd_iat_min` | `bwd_iat_min` | Int64/int64 | microseconds | IAT nhỏ nhất chiều về |  |

## TCP flags

| Cột clean | Cột nguồn | Kiểu | Đơn vị | Ý nghĩa | Ghi chú xử lý |
|---|---|---|---|---|---|
| `fwd_psh_flags` | `fwd_psh_flags` | Int64/int64 | count | Số packet cờ PSH chiều đi |  |
| `bwd_psh_flags` | `bwd_psh_flags` | Int64/int64 | count | Số packet cờ PSH chiều về | CONSTANT = 0 |
| `fwd_urg_flags` | `fwd_urg_flags` | Int64/int64 | count | Số packet cờ URG chiều đi |  |
| `bwd_urg_flags` | `bwd_urg_flags` | Int64/int64 | count | Số packet cờ URG chiều về | CONSTANT = 0 |
| `fin_flag_count` | `fin_flag_count` | Int64/int64 | count | Số packet cờ FIN (2 chiều) |  |
| `syn_flag_count` | `syn_flag_count` | Int64/int64 | count | Số packet cờ SYN (2 chiều) |  |
| `rst_flag_count` | `rst_flag_count` | Int64/int64 | count | Số packet cờ RST (2 chiều) |  |
| `psh_flag_count` | `psh_flag_count` | Int64/int64 | count | Số packet cờ PSH (2 chiều) |  |
| `ack_flag_count` | `ack_flag_count` | Int64/int64 | count | Số packet cờ ACK (2 chiều) |  |
| `urg_flag_count` | `urg_flag_count` | Int64/int64 | count | Số packet cờ URG (2 chiều) |  |
| `cwe_flag_count` | `cwe_flag_count` | Int64/int64 | count | Số packet cờ CWE/ECE (2 chiều) |  |
| `ece_flag_count` | `ece_flag_count` | Int64/int64 | count | Số packet cờ ECE (2 chiều) |  |

## Header, segment, bulk, subflow, TCP window

| Cột clean | Cột nguồn | Kiểu | Đơn vị | Ý nghĩa | Ghi chú xử lý |
|---|---|---|---|---|---|
| `fwd_header_length` | `fwd_header_length` | Int64/int64 | bytes | Tổng byte header chiều đi | Chứa garbage (min -3.2e10, 35 giá trị âm) |
| `fwd_header_length_1` | `Fwd Header Length (lần 2, pandas mangle .1)` | Int64/int64 | bytes | BẢN SAO của fwd_header_length | Cột trùng tên trong nguồn; đã xác minh 100% giống hệt → drop candidate cho ML |
| `bwd_header_length` | `bwd_header_length` | Int64/int64 | bytes | Tổng byte header chiều về | Chứa garbage (min -1.1e9) |
| `down_up_ratio` | `down_up_ratio` | Int64/int64 | ratio | Tỉ lệ down/up |  |
| `avg_fwd_segment_size` | `avg_fwd_segment_size` | float64 | bytes | Segment trung bình chiều đi |  |
| `avg_bwd_segment_size` | `avg_bwd_segment_size` | float64 | bytes | Segment trung bình chiều về |  |
| `fwd_avg_bytes_bulk` | `fwd_avg_bytes_bulk` | Int64/int64 | bytes | Bulk bytes trung bình chiều đi | CONSTANT = 0 |
| `fwd_avg_packets_bulk` | `fwd_avg_packets_bulk` | Int64/int64 | packets | Bulk packets trung bình chiều đi | CONSTANT = 0 |
| `fwd_avg_bulk_rate` | `fwd_avg_bulk_rate` | Int64/int64 | bytes/s | Bulk rate trung bình chiều đi | CONSTANT = 0 |
| `bwd_avg_bytes_bulk` | `bwd_avg_bytes_bulk` | Int64/int64 | bytes | Bulk bytes trung bình chiều về | CONSTANT = 0 |
| `bwd_avg_packets_bulk` | `bwd_avg_packets_bulk` | Int64/int64 | packets | Bulk packets trung bình chiều về | CONSTANT = 0 |
| `bwd_avg_bulk_rate` | `bwd_avg_bulk_rate` | Int64/int64 | bytes/s | Bulk rate trung bình chiều về | CONSTANT = 0 |
| `subflow_fwd_packets` | `subflow_fwd_packets` | Int64/int64 | packets | Số packet subflow chiều đi |  |
| `subflow_fwd_bytes` | `subflow_fwd_bytes` | Int64/int64 | bytes | Số byte subflow chiều đi |  |
| `subflow_bwd_packets` | `subflow_bwd_packets` | Int64/int64 | packets | Số packet subflow chiều về |  |
| `subflow_bwd_bytes` | `subflow_bwd_bytes` | Int64/int64 | bytes | Số byte subflow chiều về |  |
| `init_win_bytes_forward` | `init_win_bytes_forward` | Int64/int64 | bytes | Cửa sổ TCP ban đầu chiều đi | ~1.0M dòng = -1 (sentinel: không bắt được) |
| `init_win_bytes_backward` | `init_win_bytes_backward` | Int64/int64 | bytes | Cửa sổ TCP ban đầu chiều về | ~1.4M dòng = -1 (sentinel) |
| `act_data_pkt_fwd` | `act_data_pkt_fwd` | Int64/int64 | packets | Số packet dữ liệu active chiều đi |  |
| `min_seg_size_forward` | `min_seg_size_forward` | Int64/int64 | bytes | Segment nhỏ nhất chiều đi | 35 giá trị garbage (min -5.4e8) |

## Active / idle periods

| Cột clean | Cột nguồn | Kiểu | Đơn vị | Ý nghĩa | Ghi chú xử lý |
|---|---|---|---|---|---|
| `active_mean` | `active_mean` | float64 | microseconds | Thời gian active trung bình |  |
| `active_std` | `active_std` | float64 | microseconds | Độ lệch chuẩn thời gian active |  |
| `active_max` | `active_max` | Int64/int64 | microseconds | Thời gian active lớn nhất |  |
| `active_min` | `active_min` | Int64/int64 | microseconds | Thời gian active nhỏ nhất |  |
| `idle_mean` | `idle_mean` | float64 | microseconds | Thời gian idle trung bình |  |
| `idle_std` | `idle_std` | float64 | microseconds | Độ lệch chuẩn thời gian idle |  |
| `idle_max` | `idle_max` | Int64/int64 | microseconds | Thời gian idle lớn nhất |  |
| `idle_min` | `idle_min` | Int64/int64 | microseconds | Thời gian idle nhỏ nhất |  |

## Labels

| Cột clean | Cột nguồn | Kiểu | Đơn vị | Ý nghĩa | Ghi chú xử lý |
|---|---|---|---|---|---|
| `label_raw` | `Label` | string | category | Nhãn gốc từ nguồn (đã trim) | 15 giá trị; 'Web Attack – X' giữ en-dash |
| `attack_type` | `(mới, từ label_raw)` | string | category | Nhãn multi-class chuẩn hóa | Mapping từ label_raw theo configs/dataset_config.yaml |
| `label_binary` | `(mới, từ label_raw)` | int8 | int8 (0/1) | 0 = BENIGN, 1 = Attack | Sinh từ label_raw != 'BENIGN' |

## Ghi chú chung

- Đơn vị `microseconds` theo tài liệu CICFlowMeter (đã đối chiếu flow_duration max ≈ 120s = idle timeout hợp lý).
- Giá trị -1 trong `init_win_bytes_*` là sentinel 'không bắt được' của CICFlowMeter — KHÔNG phải lỗi; xử lý (impute/mask) thuộc pipeline ML.
- 8 cột CONSTANT = 0 được giữ trong schema để giữ nguyên nguồn; module ML có thể loại bỏ (zero variance không mang thông tin).
- `fwd_header_length_1` và `fwd_header_length` giống hệt nhau (đã kiểm chứng khi cleaning) — giữ 1 trong 2 khi train model.