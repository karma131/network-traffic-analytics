# EDA Task 1 — Phân bố & chất lượng dữ liệu

> **Owner:** Vũ (TV5 — EDA & Visualization) · **Ngày:** 2026-10-26
> **Nguồn:** `data/processed/clean_cicids2017.parquet` (2.830.540 flow × 89 cột, khớp 100% `reports/data_quality_report.md`)
> **Tái lập:** `python eda/distribution_quality.py` (~1 phút) → bảng trong `reports/eda/task1/tables/`, hình trong `reports/eda/task1/figures/`
> **Người dùng kết quả:** ML (chọn feature, chiến lược cân bằng lớp), Dashboard (quy ước màu, thang log, cảnh báo dữ liệu)

> **Lưu ý:** Task 2 phát hiện nhãn BENIGN lẫn khoảng 112.000 flow tấn công và các cột cờ TCP bị lỗi công cụ. Các so sánh Benign/Attack dưới đây giữ nguyên nhãn gốc. Chi tiết: `task2_trend_flow_protocol_anomaly.md`.

## Tóm tắt (TL;DR)

1. **Lệch lớp cực mạnh:** 80,30% benign; 4 lớp lớn nhất (DoS Hulk, PortScan, DDoS, DoS GoldenEye) chiếm 94,7% số flow tấn công; 3 lớp có < 40 flow (Infiltration 36, SQL Injection 21, Heartbleed 11). Accuracy không phải là thước đo phù hợp.
2. **Tấn công gắn chặt với ngày:** mỗi họ tấn công chỉ xuất hiện trong đúng một ngày (Thứ 2 hoàn toàn benign). `capture_day`/`timestamp` vì vậy **rò rỉ nhãn** nếu đưa vào mô hình, và việc chia train/test theo ngày sẽ cho ra những tập không có cùng loại tấn công.
3. **Feature lệch phải nặng và thưa:** trung vị skewness là 5,7; 31/77 feature có hơn 50% giá trị bằng 0. Biểu đồ phải dùng thang log/symlog, còn mô hình tuyến tính cần log-transform.
4. **Có 13 feature thừa:** 8 cột toàn số 0 cộng với 5 cặp cột giống hệt nhau từng dòng. Ngoài ra có 58 cặp tương quan |ρ| ≥ 0,95.
5. **Flow tấn công khác biệt rõ ở kích thước gói tin:** trung vị `packet_length_mean` là 6 byte so với 58,6 byte ở flow benign; `flow_bytes_s` là 144 B/s so với 5.151 B/s.
6. **Chất lượng:** sentinel `−1` ở `init_win_bytes_*` chiếm 35–51% số dòng; NaN và giá trị âm chỉ chiếm ≤ 0,1%. `flow_duration` bị chặn ở 120 s (timeout của CICFlowMeter).

---

## 1. Phân bố nhãn

**Phân bố 15 lớp:** `task1/figures/f1_1_class_distribution.png`

| Nhóm | Số flow | Tỷ lệ |
|---|---:|---:|
| BENIGN | 2.272.895 | 80,30% |
| ATTACK (14 lớp) | 557.645 | 19,70% |
| — 4 lớp lớn (DoS Hulk, PortScan, DDoS, GoldenEye) | 528.322 | 94,7% số attack |
| — 3 lớp < 40 flow (Infiltration, SQL Injection, Heartbleed) | 68 | 0,012% số attack |

Tỷ lệ chênh lệch giữa lớp lớn nhất và nhỏ nhất là **206.627 : 1** (BENIGN so với HEARTBLEED).

Để vẽ biểu đồ, nhóm gộp 15 lớp thành **7 họ tấn công**: Benign, DoS, DDoS, PortScan, Brute-force, Web attack, Bot/Infiltration/Heartbleed. Cách gộp này giữ số màu ≤ 8 (xem quy ước màu ở mục 6). Mapping nằm trong `eda/data.py::ATTACK_FAMILY`.

**Hàm ý cho ML:** dùng F1 macro, PR-AUC, recall theo từng lớp; dùng `class_weight` hoặc resampling; nên gộp 3 lớp siêu hiếm vào `OTHER_ATTACK` hoặc chỉ dùng để mô tả, đúng như `reports/dataset_scope.md` §6 đã dự kiến.

## 2. Phân bố theo ngày — mỗi ngày một kịch bản

**Benign/Attack theo ngày:** `task1/figures/f1_2_binary_by_day.png`

**Ngày × họ tấn công:** `task1/figures/f1_3_family_by_day.png`

| Ngày | Số flow | % attack | Họ tấn công |
|---|---:|---:|---|
| Thứ 2 (03/07) | 529.884 | 0,0% | — (benign hoàn toàn) |
| Thứ 3 (04/07) | 445.905 | 3,1% | Brute-force FTP/SSH |
| Thứ 4 (05/07) | 692.686 | 36,5% | DoS (Hulk, GoldenEye, slowloris, Slowhttptest) + Heartbleed |
| Thứ 5 (06/07) | 458.825 | 0,5% | Web attack + Infiltration |
| Thứ 6 (07/07) | 703.240 | 41,1% | DDoS, PortScan, Bot |

Lượng flow benign khá ổn định qua các ngày (414K–530K mỗi ngày). Tổng số flow của Thứ 4 và Thứ 6 cao hơn chủ yếu vì có thêm traffic tấn công.

**Hàm ý:**
- **ML:** không đưa `capture_day`, `timestamp`, `source_file` vào feature vì chúng mã hóa luôn nhãn. Nếu muốn đánh giá khả năng tổng quát sang loại tấn công chưa gặp, có thể chia train/test theo ngày, nhưng phải nói rõ đó là bài toán khác với chia ngẫu nhiên có phân tầng.
- **Dashboard:** bộ lọc ngày sẽ làm thay đổi hoàn toàn thành phần tấn công. Màu của từng họ phải cố định theo thực thể, không đổi theo thứ hạng.

## 3. Phân bố feature

**Histogram Benign vs Attack:** `task1/figures/f1_4_feature_histograms.png`

- **Lệch phải và đuôi dài:** trung vị skewness của 69 feature (không tính 8 cột constant) là **5,7**; một số cột vượt 200 (`total_fwd_packets` 244, `total_length_of_fwd_packets` 806).
- **Đa đỉnh:** phân bố thường có nhiều đỉnh rời rạc, nhất là ở attack. Các đỉnh nhọn trong `packet_length_mean`, `flow_bytes_s`, `init_win_bytes_forward` tương ứng với các công cụ tấn công sinh ra flow giống hệt nhau. Đây là tín hiệu tốt cho tree-based model.
- **Thưa:** 31/77 feature có hơn 50% giá trị bằng 0. Nhóm này gồm toàn bộ cờ TCP (`fin/syn/rst/psh/ack/urg/cwe/ece_flag_count`), nhóm `active_*`/`idle_*` (~80% bằng 0) và các `*_std`.
- **`flow_duration` bị chặn ở 120.000.000 µs (120 s):** đây là timeout của CICFlowMeter. Flow dài hơn bị cắt thành nhiều flow nên số flow không bằng số kết nối. `flow_id` (5-tuple) lặp lại ở 1.745.469 dòng, một phần do cơ chế cắt này, một phần do cùng cặp IP–port kết nối lại nhiều lần.

**Khác biệt Benign và Attack (trung vị):**

| Feature | Benign | Attack | Nhận xét |
|---|---:|---:|---|
| `flow_duration` (µs) | 30.997 | 317.822 | Attack dài hơn khoảng 10 lần do DoS slow/Hulk giữ kết nối |
| `packet_length_mean` (bytes) | 58,6 | 6,0 | Attack chủ yếu là gói nhỏ hoặc rỗng |
| `flow_bytes_s` | 5.151 | 144 | |
| `flow_packets_s` | 122 | 25 | |
| `init_win_bytes_forward` | 118 | 274 | Window size đặc trưng của công cụ tấn công |

**Boxplot theo họ tấn công:** `task1/figures/f1_5_box_by_family.png`

Mỗi họ tấn công có "vân tay" riêng:
- **PortScan:** 1 packet chiều đi, duration khoảng 50 µs, packets/s rất cao (~4×10⁴), phân bố cực hẹp.
- **DoS:** duration tiến sát mốc timeout 120 s (trung vị khoảng 10⁸ µs), packets/s rất thấp. Đây là hành vi giữ kết nối của slowloris, Slowhttptest và Hulk.
- **DDoS:** khoảng 3–5 packet chiều đi, gói lớn (trung vị khoảng 10³ byte), duration 1–10 s.
- **Web attack:** hơn một nửa có `packet_length_mean = 0`, tức hộp P25–P75 dồn về 0.

## 4. Chất lượng dữ liệu

**Vấn đề chất lượng:** `task1/figures/f1_6_quality_issues.png`

| Vấn đề | Số dòng | % | Khuyến nghị xử lý |
|---|---:|---:|---|
| `init_win_bytes_backward = −1` | 1.441.352 | 50,92% | Sentinel nghĩa là "không quan sát được". Tạo cờ `*_missing` rồi thay bằng NaN hoặc 0; **không** coi −1 là giá trị số |
| `init_win_bytes_forward = −1` | 1.001.189 | 35,37% | Như trên |
| `flow_id` lặp lại | 1.745.469 | 61,67% | Không dùng làm khóa; DB đã dùng `flow_record_id` và `record_hash` |
| `flow_bytes_s`, `flow_packets_s` = NaN | 2.863 | 0,10% | Đúng bằng số flow có `flow_duration = 0` (vốn là +Inf); bỏ qua khi tính rate |
| `protocol = 0`, `destination_port = 0` | 1.696 | 0,06% | Lọc khi phân tích giao thức |
| `flow_iat_min < 0` | 2.891 | 0,10% | Lỗi đồng hồ; loại khỏi thống kê |
| `flow_duration`, `flow_iat_mean/max`, `flow_packets_s` < 0 | 115 | 0,004% | Loại khỏi thống kê (data contract đã lọc `>= 0`) |
| `*_header_length`, `min_seg_size_forward` < 0 | 22–35 | ≤ 0,001% | Lỗi tràn số; loại hoặc clip |

**Độ phân giải timestamp:** Thứ 2 có giây (98,55% số dòng có giây ≠ 0), còn Thứ 3–6 chỉ ghi đến phút. Vì vậy **1 phút là độ phân giải nhỏ nhất dùng được đồng nhất cho cả 5 ngày**, khớp với `mv_ts_minute`. Khung giờ thu thập mỗi ngày khoảng 08:42–17:10, không có dữ liệu ban đêm.

## 5. Tương quan và feature thừa

**Tương quan Spearman:** `task1/figures/f1_7_correlation_heatmap.png`

Tính trên mẫu ngẫu nhiên đều 300.000 flow (seed 42), dùng Spearman vì dữ liệu lệch nặng. Các feature được sắp theo cụm (hierarchical, average linkage trên 1 − |ρ|).

**Có thể loại 13 cột mà không mất thông tin:**
- **8 cột constant (toàn 0):** `bwd_psh_flags`, `bwd_urg_flags`, `fwd_avg_bytes_bulk`, `fwd_avg_packets_bulk`, `fwd_avg_bulk_rate`, `bwd_avg_bytes_bulk`, `bwd_avg_packets_bulk`, `bwd_avg_bulk_rate`.
- **5 cột giống hệt cột khác từng dòng** (đã kiểm tra trên toàn bộ 2,83 triệu dòng):

| Giữ | Bỏ (trùng hệt) |
|---|---|
| `total_fwd_packets` | `subflow_fwd_packets` |
| `total_backward_packets` | `subflow_bwd_packets` |
| `fwd_header_length` | `fwd_header_length_1` |
| `syn_flag_count` | `fwd_psh_flags` |
| `cwe_flag_count` | `fwd_urg_flags` |

**58 cặp có |ρ| ≥ 0,95** (`tables/high_correlation_pairs.csv`), tạo thành các cụm lớn:
- nhóm kích thước gói: `*_packet_length_mean/max`, `avg_*_segment_size`, `average_packet_size`, `subflow_*_bytes`
- nhóm thời gian: `flow_duration`, `flow_iat_max`, `fwd/bwd_iat_total/mean/max`
- nhóm `active_*`/`idle_*`
- nhóm tốc độ: `flow_packets_s` và `fwd_packets_s` (ρ = 0,997), đều tương quan nghịch với `flow_iat_mean` (ρ = −0,996)

**Hàm ý cho ML:** sau khi bỏ 13 cột còn lại 64 feature. Với mô hình tuyến tính hoặc khoảng cách, nên chọn tiếp mỗi cụm một đại diện. Tree-based model chịu được đa cộng tuyến, nhưng feature importance sẽ bị chia đều trong cụm nên cần cẩn thận khi diễn giải.

## 6. Quy ước trực quan (áp dụng cho các task sau và Dashboard)

Định nghĩa trong `eda/plots.py`. Palette đã kiểm tra bằng validator CVD (mô phỏng mù màu).

| Vai trò | Màu | Ghi chú |
|---|---|---|
| Benign | `#2a78d6` (xanh dương) | Cố định ở mọi biểu đồ |
| Attack | `#e34948` (đỏ) | Cặp Benign/Attack đạt mọi tiêu chí CVD |
| 7 họ tấn công | xanh dương · cam · aqua · vàng · hồng · xanh lá · tím | Màu theo thực thể, không đổi khi lọc. Aqua/vàng/hồng có contrast < 3:1 nên luôn kèm nhãn chữ hoặc bảng |
| Độ lớn (heatmap) | một hue xanh dương, nhạt → đậm | Thang log khi dải giá trị > 2 bậc |
| Tương quan | xanh ↔ xám ↔ đỏ | Điểm giữa trung tính |

Quy tắc trục: feature flow dùng **symlog** (do có 0 và −1); số đếm lớp dùng **log**.

## 7. Giới hạn

- Tương quan tính trên mẫu 300K (khoảng 10,6% dữ liệu). Các cặp |ρ| ≥ 0,999 đã được kiểm tra lại trên toàn bộ dữ liệu.
- Boxplot dùng râu P5–P95 và không vẽ outlier (Tukey outlier chiếm 10–24% ở nhiều feature do đuôi dài; xem `feature_profile.csv`).
- Dataset thu trong testbed nên các "vân tay" tấn công phản ánh công cụ cụ thể (LOIC, Hulk, slowloris…), không nhất thiết tổng quát ra Internet thật.

## Phụ lục — các file sinh ra

| File | Nội dung |
|---|---|
| `task1/tables/class_distribution.csv` | 15 lớp: count, %, họ tấn công |
| `task1/tables/binary_by_day.csv`, `family_by_day.csv`, `class_by_day.csv` | Phân bố theo ngày |
| `task1/tables/feature_profile.csv` | 77 feature: missing, % zero, âm, −1, percentile, skew, unique, outlier %, trung vị benign/attack |
| `task1/tables/quality_issues.csv` | Bảng vấn đề chất lượng |
| `task1/tables/timestamp_resolution.csv` | Độ phân giải timestamp theo ngày |
| `task1/tables/spearman_correlation.csv` | Ma trận ρ (69 × 69) |
| `task1/tables/high_correlation_pairs.csv`, `identical_feature_pairs.csv` | Cặp tương quan cao / trùng hệt |
| `task1/summary.json` | Số liệu tóm tắt máy đọc được |
