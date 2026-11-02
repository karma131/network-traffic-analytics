# Visualization Specification — Dashboard & biểu đồ EDA

> **Owner:** Vũ (TV5 — EDA & Visualization)
> **Người dùng:** người dựng Dashboard, Integration & Evaluation
> **Dựa trên:** `docs/data_contract.md` (nguồn dữ liệu), `reports/eda/task1_distribution_quality.md`, `reports/eda/task2_trend_flow_protocol_anomaly.md` (lý do của từng quy tắc)
> **Hình mẫu:** `reports/eda/task1/figures/`, `reports/eda/task2/figures/` — tạo lại bằng `eda/distribution_quality.py`, `eda/trend_flow_anomaly.py`

Tài liệu này quy định **vẽ gì, lấy dữ liệu ở đâu và đọc thế nào cho đúng**. Mỗi biểu đồ có một mã (`P2.1` = trang 2, biểu đồ 1).

---

## 1. Bảy quy tắc bắt buộc

Mỗi quy tắc tránh một lỗi cụ thể đã thấy trong dữ liệu.

| # | Quy tắc | Nếu làm sai |
|---|---|---|
| R1 | Rate (`*_flow_packets_s`, `*_flow_bytes_s`) hiển thị **trung vị**, không dùng `avg_*` làm số chính | DoS Hulk hiện 182.510 packets/s trong khi trung vị là 0,16 |
| R2 | Không kết luận từ cờ TCP. Chỉ mô tả, luôn kèm ghi chú (mục 7) | Kết luận sai, ví dụ "PortScan dùng PSH" |
| R3 | `172.16.0.1` là IP nội bộ của firewall. Không gọi là "kẻ tấn công" | Người xem tưởng tìm ra máy tấn công |
| R4 | Không dùng `unique_source_ips` làm chỉ báo DDoS | DDoS chỉ hiện ra 2 IP nguồn do NAT |
| R5 | Không so sánh trực tiếp giờ 08h và 17h. Bỏ đi hoặc chia cho `active_minutes` | 08h trông như "yên tĩnh" dù chỉ có vài phút dữ liệu |
| R6 | Gộp cube bằng `eda.data.rollup_cube`. Không cộng `unique_*`, không trung bình lại `avg_*`, tính lại tỷ lệ từ số đếm | Sai số âm thầm: một IP bị đếm lặp qua các giờ |
| R7 | Bộ lọc chỉ đặt trên phần nó áp dụng được. Phần không lọc được ghi "Toàn bộ 5 ngày" | Người xem chọn Thứ 6 nhưng top IP vẫn là số cả tuần |

**Vì sao có R7:** các view `mv_dim_*` không có cột ngày, nên không lọc theo ngày được. Chỉ `mv_agg_hour_protocol_attack` lọc được theo ngày × giao thức × loại tấn công. Mức chi tiết nhỏ nhất của nó là giờ.

## 2. Màu sắc

Mọi giá trị nằm trong `eda/plots.py`. Không tự chọn màu khác. Các bảng màu dưới đây đã qua kiểm tra mô phỏng mù màu ở cả hai chế độ.

| Vai trò | Sáng | Tối |
|---|---|---|
| Benign | `#2a78d6` | `#3987e5` |
| Attack | `#e34948` | `#e66767` |
| Nền biểu đồ | `#fcfcfb` | `#1a1a19` |
| Chữ chính / phụ | `#0b0b0b` / `#52514e` | `#f0efec` / `#c3c2b7` |
| Lưới / trục | `#e1e0d9` / `#c3c2b7` | `#2c2c2a` / `#383835` |

**Bảy họ tấn công** (gộp từ 15 lớp theo `eda.data.ATTACK_FAMILY`):

| Họ | Gồm | Sáng | Tối |
|---|---|---|---|
| Benign | BENIGN | `#2a78d6` | `#3987e5` |
| DoS | DOS_HULK, DOS_GOLDENEYE, DOS_SLOWLORIS, DOS_SLOWHTTPTEST | `#eb6834` | `#d95926` |
| DDoS | DDOS | `#1baf7a` | `#199e70` |
| PortScan | PORTSCAN | `#eda100` | `#c98500` |
| Brute-force | FTP_PATATOR, SSH_PATATOR | `#e87ba4` | `#d55181` |
| Web attack | WEB_ATTACK_BRUTE_FORCE, WEB_ATTACK_XSS, WEB_ATTACK_SQL_INJECTION | `#008300` | `#008300` |
| Bot / Infiltration / Heartbleed | BOT, INFILTRATION, HEARTBLEED | `#6250d6` | `#9085e9` |

**Quy tắc màu:**
- **Màu theo thực thể, không theo thứ hạng.** Khi lọc, các họ còn lại giữ nguyên màu.
- **Thứ tự cố định** như bảng trên. Không tạo màu thứ 8.
- **Không dùng màu làm tín hiệu duy nhất.** Ba màu aqua, vàng, hồng có độ tương phản dưới 3:1 ở chế độ sáng, nên luôn kèm nhãn chữ hoặc bảng số liệu.
- **Heatmap một hue, nhạt → đậm:** xanh dương cho số đếm, đỏ cho tỷ lệ attack. Ở chế độ tối, giá trị thấp phải chìm về màu nền.
- **Tương quan:** xanh ↔ xám ↔ đỏ, điểm giữa là xám.
- **Biểu đồ scatter tối đa 3 màu.** Nhiều lớp hơn thì dùng nhãn chữ trực tiếp như `P4.2`.

`reports/plot_charts.py` đang dùng màu riêng (`#26a69a`, `#ef8354`). Nếu hình đó vào báo cáo cuối, nên đổi sang bảng màu này.

## 3. Quy ước chung

| Chủ đề | Quy định |
|---|---|
| Số trên biểu đồ | Rút gọn: `2.83M`, `10.3K` (`eda.plots.fmt_count`) |
| Số trong bảng | Đầy đủ: `2.830.540` |
| Tỷ lệ | `19,70%`; lớp cực hiếm giữ đủ chữ số (`0,0004%`) |
| Dung lượng | GB, thời lượng theo µs/ms/s phù hợp |
| Thang trục | Số đếm lớp: log. Feature flow: symlog (do có 0 và −1). Tỷ lệ: tuyến tính 0–100% |
| Trục y | **Không bao giờ dùng hai trục y.** Hai đại lượng khác đơn vị thì tách hai panel |
| Thời gian | Không gắn múi giờ. Đơn vị nhỏ nhất đồng nhất là 1 phút |
| Nhiều ngày | Tách theo từng ngày, không vẽ liền vì có khoảng trống ban đêm 16 giờ |
| Giá trị 0 trên trục log | Để đứt đoạn (NaN), không nối đường qua |
| Chú giải | Có từ 2 series trở lên; từ 4 series trở xuống ghi thêm nhãn trực tiếp |
| Nhãn số | Chỉ ghi ở điểm quan trọng. Riêng biểu đồ bar xếp hạng và heatmap dạng bảng được ghi đủ |
| Đường lưới | Liền, mảnh, mờ. Không dùng nét đứt |

### Tương tác

`eda/plots.py` dùng matplotlib nên chỉ tạo ảnh tĩnh. Dashboard cần hover nên nên dựng lại bằng thư viện tương tác (ví dụ Plotly), giữ đúng các giá trị ở mục 2.

- **Biểu đồ đường:** đường dọc theo trục x, tooltip liệt kê mọi series tại thời điểm đó.
- **Bar và heatmap:** mỗi cột hoặc ô có tooltip riêng.
- **Tooltip chỉ là phần bổ sung.** Mỗi biểu đồ có một mục "Xem bảng số liệu" (ví dụ `st.expander` + `st.dataframe`).

### Xử lý dữ liệu đầu vào

- Gọi `eda.data.coerce_decimals(df)` sau mỗi truy vấn. View trả cột `NUMERIC` dạng `Decimal`, không vẽ trực tiếp được.
- `capture_day` trả về kiểu `date`; đổi sang chuỗi trước khi tra `eda.data.DAY_LABELS`.
- Dùng `get_ts_day`, **không** dùng `get_capture_day_summary` cho biểu đồ theo ngày: hàm sau trả 8 dòng theo file, Thứ 5 và Thứ 6 bị tách làm nhiều dòng.
- Bọc truy vấn bằng cache (ví dụ `st.cache_data`).

## 4. Danh mục biểu đồ

Nguồn **Live** đọc từ view qua Python API. Nguồn **Tĩnh** đọc CSV hoặc hình sinh sẵn trong `reports/eda/`, vì view chưa có dữ liệu đó (xem mục 6).

### Trang 1 — Overview · không có bộ lọc · ghi "Toàn bộ 5 ngày"

| Mã | Câu hỏi | Nguồn | Dạng | Encoding | Lưu ý | Hình mẫu |
|---|---|---|---|---|---|---|
| P1.1 | Quy mô dữ liệu? | Live: `get_overview_kpis` | 6 thẻ số | `flow_count`, `attack_ratio_pct`, `total_packets`, `total_bytes`, `unique_source_ips`, `unique_destination_ips` | Không hiển thị `avg_flow_bytes_s`, `avg_flow_packets_s` (R1) | — |
| P1.2 | Lưu lượng từng ngày? | Live: `get_ts_day` | Cột chồng | x `bucket_day`, y `benign_flow_count` + `attack_flow_count`, ghi `attack_ratio_pct` trên đỉnh | Thứ 2 là 0% attack | `f1_2` |
| P1.3 | Ngày nào có đòn gì? | Live: `get_hour_protocol_attack_cube` → `rollup_cube` theo `capture_day` + họ | Heatmap có số | Hàng: ngày, cột: 7 họ, màu: `flow_count` (log) | Ô bằng 0 để trống. Đây là biểu đồ cho thấy rõ nhất kịch bản từng ngày | `f1_3` |
| P1.4 | Lệch lớp tới mức nào? | Live: `get_dim_attack_type` | Bar ngang xếp hạng, log | y `attack_type`, x `flow_count`, màu theo họ | Ghi số và `flow_share_pct` cuối cột | `f1_1` |

Trang này có một dòng cảnh báo cố định về giới hạn nhãn, nội dung ở mục 7.

### Trang 2 — Time-Series

| Mã | Câu hỏi | Nguồn | Dạng | Encoding | Bộ lọc | Lưu ý | Hình mẫu |
|---|---|---|---|---|---|---|---|
| P2.1 | Benign theo giờ có gì lạ? | Live: `get_ts_hour` | Heatmap có số | Hàng: ngày, cột: 09h–16h, màu: `benign_flow_count` / `active_minutes` | Không | Giờ trưa giảm; Thứ 5 15h cao bất thường | `f2_2` |
| P2.2 | Tấn công dồn vào giờ nào? | Live: `get_ts_hour` | Heatmap đỏ | Như trên, màu: `attack_ratio_pct` | Không | Ẩn số dưới 0,05 | `f2_2` |
| P2.3 | Dung lượng phân bố ra sao? | Live: `get_ts_hour` | Heatmap có số | Như trên, màu: `total_bytes` / 1e9 | Không | 09h cao do một cặp máy truyền 3,1 GB mỗi ngày, không phải tấn công | `f2_2` |
| P2.4 | Diễn biến từng phút của một ngày? | Live: `get_ts_minute(capture_day=…)` | Đường, trục y log | x `bucket_minute`, y `benign_flow_count`, `attack_flow_count`, đường ngang ngưỡng | Chọn ngày, đặt ngay trên biểu đồ | Ngưỡng = `flow_count` lớn nhất của Thứ 2 (3.768). Giá trị 0 để đứt đoạn. Ghi tên đòn lấy từ `unb_schedule.csv` | `f2_1` |
| P2.5 | Nhãn có khớp lịch UNB? | Tĩnh: `task2/tables/attack_activity_by_minute.csv`, `unb_schedule.csv` | Dải thời gian | y `attack_type`, x giờ, băng xám = lịch, vạch = phút có flow | Không | Bot kéo dài tới 12:59 là các lần kết nối sau khi máy điều khiển đã tắt | `f2_3` |

### Trang 3 — Traffic Characteristics · không có bộ lọc · ghi "Toàn bộ 5 ngày"

| Mã | Câu hỏi | Nguồn | Dạng | Encoding | Lưu ý | Hình mẫu |
|---|---|---|---|---|---|---|
| P3.1 | Giao thức nào mang traffic và tấn công? | Live: `get_dim_protocol` | 2 panel bar ngang | Trái: `benign_flow_count` + `attack_flow_count`. Phải: `total_bytes` | **Không dùng donut:** bar so sánh tốt hơn, và `HOPOPT_OR_UNKNOWN` sẽ không nhìn thấy. `HOPOPT_OR_UNKNOWN` là các flow `protocol = 0`, không phải giao thức thật | `f2_6` |
| P3.2 | Cổng nào bị nhắm tới? | Live: `get_dim_destination_port(limit=15)` | 2 panel cùng thứ tự | Trái: `flow_count` (log). Phải: `attack_ratio_pct` | Tỷ lệ vài % ở các cổng như 88, 389, 465 chỉ do PortScan quét đều 1.000 cổng | `f2_7` |
| P3.3 | IP nào tập trung traffic? | Live: `get_dim_source_ip(limit=10)`, `get_dim_destination_ip(limit=10)` | 2 panel bar chồng | y IP, x `benign_flow_count` + `attack_flow_count` | Ghi chú `172.16.0.1` là firewall, `192.168.10.50` là web server nạn nhân (R3) | `f2_9` |

### Trang 4 — Performance & Flow · không có bộ lọc · ghi "Toàn bộ 5 ngày"

| Mã | Câu hỏi | Nguồn | Dạng | Encoding | Lưu ý | Hình mẫu |
|---|---|---|---|---|---|---|
| P4.1 | Flow của mỗi lớp dài bao lâu? | Live: `get_dim_attack_type` | Dải P50–P95 | y `attack_type`, x `median_flow_duration_us` → `p95_flow_duration_us` (log), màu theo họ | Có mốc chặn 120 s do timeout của CICFlowMeter | `f2_11` |
| P4.2 | Mỗi lớp có "vân tay" gì? | Tĩnh: `task2/tables/class_medians_vs_view_means.csv` | Scatter | x `median_flow_duration_us` (log), y `median_packet_length_mean` (symlog), màu Benign/Attack, nhãn chữ từng điểm | Không dùng 7 màu cho scatter | `f2_4` |
| P4.3 | Vì sao không dùng trung bình rate? | Tĩnh: như P4.2 | Bảng | `avg_flow_packets_s`, `median_flow_packets_s`, `mean_over_median_packets_s` | Minh họa cho R1 | — |
| P4.4 | Tỷ lệ cờ TCP theo lớp? | Live: `get_dim_attack_type`; tỷ lệ = `total_*_flags` / `flow_count` | Heatmap có số | Hàng: lớp, cột: SYN, FIN, RST, PSH, ACK | **Bắt buộc** kèm ghi chú R2 (mục 7). Có thể bỏ nếu thiếu chỗ | `f2_5` |

`get_flow_feature_stats` trong data contract chỉ trả 2 dòng Benign/Attack, nên chỉ dùng làm số tổng quan. Các cột `avg_flow_*` của nó cũng chịu R1.

### Trang 5 — Attack & Anomaly · hai tab

**Tab "Phân tích tấn công"** — bộ lọc một hàng phía trên: ngày, giao thức, loại tấn công. Mọi biểu đồ trong tab đều đổi theo.

| Mã | Câu hỏi | Nguồn | Dạng | Encoding | Lưu ý | Hình mẫu |
|---|---|---|---|---|---|---|
| P5.1 | Lưu lượng theo giờ trong phạm vi lọc? | Live: `get_hour_protocol_attack_cube(…)` → `rollup_cube` theo `bucket_hour` + họ | Cột chồng theo giờ | x `bucket_hour`, y `flow_count`, màu theo họ | Màu giữ nguyên khi lọc | — |
| P5.2 | Chi tiết từng lớp? | Như P5.1, `rollup_cube` theo `attack_type` | Bảng | `attack_type`, `flow_count`, `total_packets`, `total_bytes`, `attack_ratio_pct` | Không có cột `unique_*`, `avg_*` (R6) | — |

**Tab "Độ tin cậy dữ liệu"** — không có bộ lọc, ghi "Toàn bộ 5 ngày".

| Mã | Câu hỏi | Nguồn | Dạng | Encoding | Lưu ý | Hình mẫu |
|---|---|---|---|---|---|---|
| P5.3 | Theo dõi lưu lượng bắt được gì? | Tĩnh: `task2/tables/volume_detection_recall.csv`, `volume_threshold_sensitivity.csv` | Bar ngang + bảng | x `recall_pct`, ghi `flagged_minutes` / `attack_minutes`, màu theo họ | Là phép đo mô tả, không phải mô hình | `f2_8` |
| P5.4 | Nhãn sai ở đâu? | Tĩnh: hình `f2_10`, `task2/tables/published_relabel_windows.csv`, `reverse_flows_by_day.csv` | Hình + bảng | — | Phân biệt rõ phần đã công bố và phần ước lượng | `f2_10` |
| P5.5 | Chất lượng dữ liệu? | Live: `get_data_quality_summary` | Bảng | `null_flow_bytes_s`, `negative_flow_duration_rows`, `protocol_zero_rows`, `sentinel_init_win_fwd_rows`, `sentinel_init_win_bwd_rows` | Hình tham khảo đầy đủ hơn: `f1_6` | `f1_6` |

## 5. Phạm vi bộ lọc

| Trang | Bộ lọc | Lý do |
|---|---|---|
| 1, 3, 4 | Không | Dùng `mv_dim_*`, không có cột ngày |
| 2 | Chọn ngày, chỉ cho `P2.4` | Heatmap vốn đã hiển thị đủ 5 ngày |
| 5, tab 1 | Ngày × giao thức × loại tấn công | Cube hỗ trợ đủ ba chiều |
| 5, tab 2 | Không | Dữ liệu tĩnh |

## 6. Các dữ liệu view chưa có

Dashboard vẫn chạy được bằng CSV tĩnh. Nếu có thời gian, đây là đề xuất cho tầng query:

| Thiếu | Dùng tạm | Đề xuất |
|---|---|---|
| Trung vị rate và kích thước gói theo lớp | `class_medians_vs_view_means.csv` | Thêm `median_flow_packets_s`, `median_flow_bytes_s`, `median_packet_length_mean` vào `mv_dim_attack_type` |
| Hoạt động theo phút × `attack_type` | `attack_activity_by_minute.csv` | View mới theo phút × `attack_type` |
| Top IP, cổng theo ngày | Ghi "Toàn bộ 5 ngày" | Thêm `capture_day` vào `mv_dim_*` nếu thực sự cần |

CSV tĩnh đã nằm trong repo, chạy lại bằng `python eda/trend_flow_anomaly.py` khi dữ liệu nguồn đổi.

## 7. Nội dung ghi chú cố định

Dùng nguyên văn để nhất quán.

**Giới hạn nhãn** (trang 1 và tab Độ tin cậy):
> Nhãn của CIC-IDS2017 được gán theo IP và khung thời gian. Khoảng 112.000 flow tấn công đang mang nhãn BENIGN (khoảng 4,9%), nên số Attack thực tế cao hơn số hiển thị.

**Cờ TCP** (`P4.4`):
> CICFlowMeter chỉ đếm cờ ở gói đầu tiên của flow, nên bảng này không cho biết hành vi cờ thực tế của tấn công.

**IP** (`P3.3`):
> `172.16.0.1` là địa chỉ nội bộ của firewall. Mọi đòn từ ngoài đi qua NAT nên đều mang IP này, không phải IP của máy tấn công.

**Số flow** (trang 1):
> Một flow không tương đương một kết nối: CICFlowMeter có thể cắt một kết nối thành nhiều flow.

## 8. Tiêu chí nghiệm thu

- [ ] Tổng flow trên trang 1 bằng 2.830.540; Benign 2.272.895; Attack 557.645
- [ ] Đổi bộ lọc ở trang 5: tổng ở `P5.1` và `P5.2` luôn bằng nhau
- [ ] Bỏ một họ khỏi bộ lọc: các họ còn lại giữ nguyên màu
- [ ] Không biểu đồ nào có hai trục y
- [ ] Không hiển thị `avg_flow_packets_s` như số chính, trừ bảng minh họa `P4.3`
- [ ] Phần không lọc được có ghi "Toàn bộ 5 ngày"
- [ ] Đủ 4 ghi chú ở mục 7
- [ ] Mỗi biểu đồ có bảng số liệu đi kèm
- [ ] Chế độ tối dùng bảng màu tối, không tự đảo màu
- [ ] `P5.3`, `P5.4` ghi rõ là phân tích mô tả, không phải kết quả mô hình
