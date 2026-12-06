# Báo cáo EDA tổng hợp — 10 insight chính

> **Owner:** Vũ (TV5 — EDA & Visualization)
> **Dữ liệu:** CIC-IDS2017 TrafficLabelling, 2.830.540 flow, 03–07/07/2017
> **Chi tiết:** [Task 1](task1_distribution_quality.md) · [Task 2](task2_trend_flow_protocol_anomaly.md) · [Visualization spec](../../docs/visualization_spec.md)
> Các hình EDA được tạo cục bộ bằng lệnh trong tài liệu Task 1 và Task 2.

## Kết luận chính

Pipeline của nhóm chính xác: 9 view khớp 100% với bảng gốc. Dữ liệu đủ tốt để phân tích hành vi traffic và dựng dashboard. Tuy nhiên nhãn gốc có sai sót đã được giới nghiên cứu ghi nhận: khoảng **112.000 flow tấn công mang nhãn BENIGN**. Vì vậy nhóm cần nêu rõ giới hạn này khi báo cáo, nhất là với mọi kết quả ML.

## Tổng quan

| Chỉ số | Giá trị |
|---|---:|
| Flow | 2.830.540 |
| Benign / Attack | 2.272.895 (80,30%) / 557.645 (19,70%) |
| Số lớp | 15 (1 benign + 14 tấn công), gộp thành 7 họ |
| Packet / dung lượng | 55,9 triệu / 47,3 GB |
| IP nguồn / đích | 17.005 / 19.112 |
| Thời gian | 5 ngày làm việc, khoảng 08:42–17:10 |

---

## Về dữ liệu

### 1. Dữ liệu lệch lớp nặng

- 80,3% là benign. 4 lớp lớn nhất chiếm 94,7% số flow tấn công; 3 lớp hiếm nhất cộng lại chỉ có 68 flow.
- Tỷ lệ lớp lớn nhất so với nhỏ nhất là 206.627 : 1.

**Hàm ý:** accuracy không có ý nghĩa, cần dùng recall và F1 theo lớp.

**Phân bố 15 lớp:** `task1/figures/f1_1_class_distribution.png`

### 2. Mỗi ngày là một kịch bản tấn công riêng

- Thứ 2 hoàn toàn benign; mỗi họ tấn công chỉ xuất hiện trong một ngày.
- Thứ 4 (36,5% attack) và Thứ 6 (41,1%) chiếm phần lớn tấn công. Lượng benign khá ổn định, 414K–530K flow mỗi ngày.

**Hàm ý:** `capture_day` và `timestamp` gần như mã hóa luôn nhãn, nên không được dùng làm feature.

**Ngày × họ tấn công:** `task1/figures/f1_3_family_by_day.png`

### 3. Feature lệch mạnh, thưa và trùng lặp

- Trung vị skewness 5,7; 31/77 feature có hơn 50% giá trị bằng 0.
- 13 cột có thể bỏ ngay: 8 cột toàn 0 và 5 cột giống hệt cột khác. Còn lại 64 feature, trong đó vẫn có các cụm tương quan cao.

**Hàm ý:** biểu đồ cần thang log hoặc symlog; mô hình tuyến tính cần biến đổi log.

**Tương quan Spearman:** `task1/figures/f1_7_correlation_heatmap.png`

## Về hành vi traffic

### 4. Traffic bình thường có nhịp rõ, kèm vài điểm dễ gây nhầm

- Giờ trưa giảm mạnh: 230–400 flow/phút từ Thứ 3 đến Thứ 6, so với khoảng 600–1.500 ở các giờ khác.
- Một cặp máy (`192.168.10.15 → 13.107.4.50:80`) truyền khoảng 3,1 GB mỗi ngày, chiếm 32,8% dung lượng cả tuần. Đây là lý do cột 09h nổi bật ở biểu đồ dung lượng, không phải tấn công.

**Heatmap ngày × giờ:** `task2/figures/f2_2_hour_heatmaps.png`

### 5. Traffic và tấn công tập trung vào rất ít dịch vụ

- 3 cổng (DNS, HTTP, HTTPS) chiếm 73,6% số flow, trong tổng số 53.805 cổng đích.
- Gần như toàn bộ tấn công đi qua TCP (557.638/557.645). UDP chiếm 35,3% số flow nhưng chỉ 0,7% dung lượng.
- 61,9% flow tới cổng 80 là attack, trong khi DNS và HTTPS gần như sạch.

**Top cổng đích:** `task2/figures/f2_7_top_ports.png`

### 6. Mỗi loại tấn công có hình dạng flow riêng

- PortScan cực ngắn (trung vị 47 µs). DoS giữ kết nối lâu, sát mốc timeout 120 s. Benign có dải rất rộng.
- Một phần dấu hiệu này đến từ công cụ tấn công và cách tạo flow, không hẳn là bản chất của đòn tấn công, nên có thể không tổng quát ra mạng thật.

**Thời lượng flow theo lớp:** `task2/figures/f2_11_duration_ranges.png`

## Về phát hiện tấn công

### 7. Một IP mang gần như toàn bộ nhãn tấn công

- 99,64% flow tấn công đi từ `172.16.0.1`, là địa chỉ nội bộ của firewall, và 99,64% đi tới web server `192.168.10.50`.
- Do NAT, DDoS từ 3 máy chỉ hiện ra như một IP nguồn. Số IP nguồn gần như không đổi khi bị tấn công (72 → 80,5).

**Hàm ý:** IP không được dùng làm feature; "Top Attacker" trên dashboard thực chất là firewall.

**Top IP:** `task2/figures/f2_9_top_ips.png`

### 8. Theo dõi lưu lượng chỉ thấy các đòn ồ ạt

- Khi đặt ngưỡng bằng mức cao nhất của ngày sạch (3.768 flow/phút), chỉ 52/520 phút có tấn công được phát hiện (10%). Đổi ngưỡng thì tỷ lệ này vẫn trong khoảng 8–12%.
- DDoS (19/21 phút) và DoS Hulk (18/21) lộ rõ, còn brute-force, web attack và Slowloris đều 0.

**Hàm ý:** cần dùng đặc trưng flow, không thể chỉ dựa vào lưu lượng.

**Phát hiện theo lưu lượng:** `task2/figures/f2_8_volume_detection.png`

## Về độ tin cậy

### 9. Nhãn BENIGN lẫn khoảng 112.000 flow tấn công

Nhãn gốc được gán theo IP và khung giờ, không xét nội dung flow.

| Nhóm | Số flow | Mức độ chắc chắn |
|---|---:|---|
| A. Các đợt quét và Infiltration bị bỏ sót ngày Thứ 5 | tối đa 64.061 | Khung thời gian do Liu et al. (2022) công bố; khớp dữ liệu sau khi đổi múi giờ |
| B. Flow bị ghi ngược chiều trong lúc tấn công | khoảng 47.876 | Cơ chế đã công bố; con số là ước lượng của nhóm |

Tổng cộng khoảng 4,9% số benign, tương đương 20% số attack hiện tại. EDA phát hiện được chuyện này từ chính dữ liệu: flow từ `192.168.10.8` tăng từ 3.855 lên 69.664 trong một giờ, với hơn 1.100 cổng đích, nhưng gần như toàn bộ vẫn là BENIGN.

**Bằng chứng lỗi nhãn:** `task2/figures/f2_10_label_suspects.png`

### 10. Lỗi nhãn không làm hỏng mô hình, nhưng che mất điểm mù của nó

Thử nghiệm nhanh bằng Random Forest, phân loại Benign/Attack, 64 feature, không dùng IP và timestamp:

| Kịch bản | Precision | Recall | F1 |
|---|---:|---:|---:|
| Train nhãn gốc, chấm nhãn gốc | 0,995 | 0,998 | 0,996 |
| Train nhãn gốc, chấm nhãn đã sửa | 0,997 | 0,833 | 0,908 |
| Train và chấm theo nhãn đã sửa | 0,990 | 0,991 | 0,990 |

- Với nhãn gốc, điểm số rất cao nhưng mô hình chỉ báo attack ở 1,9% flow nhóm A và 0% nhóm B.
- Train lại bằng nhãn đã sửa, tỷ lệ này tăng lên 94,1% và 98,2%. Đổi lại số benign bị báo nhầm tăng từ 131 lên 613.

**Giới hạn:** chỉ một lần chạy, một seed, mẫu 1 triệu dòng, chưa tinh chỉnh. Nhãn "đã sửa" do nhóm tự gán theo IP và thời gian, nên recall 0,833 có thể hơi bi quan. Đây là phép đo mức độ ảnh hưởng, không phải baseline chính thức. Tái lập: `python eda/label_impact_experiment.py`.

---

## Khuyến nghị

**Dữ liệu:** giữ nguyên bộ dữ liệu hiện tại và nêu rõ giới hạn nhãn. Bản sửa của Liu et al. được sinh lại từ PCAP, nên đổi sang sẽ phải làm lại gần hết pipeline, không phù hợp với thời gian còn lại.

**Dashboard:** làm theo [visualization spec](../../docs/visualization_spec.md), đặc biệt là:
- Dùng trung vị cho rate. DoS Hulk có trung bình 182.510 packets/s, nhưng trung vị chỉ 0,16.
- Không kết luận từ cờ TCP, vì CICFlowMeter chỉ đếm cờ ở gói đầu tiên của flow.
- Bộ lọc ngày chỉ áp dụng cho dữ liệu từ cube.

**ML (nếu nhóm thực hiện):**
- Bỏ `flow_id`, `source_ip`, `destination_ip`, `timestamp`, `capture_day`, `source_file`, và 13 cột thừa.
- Báo cáo recall và F1 theo lớp.
- Báo cáo cả điểm với nhãn gốc lẫn nhãn đã sửa.

## Danh mục biểu đồ

| Mã spec | Trang | File |
|---|---|---|
| P1.2 | Overview | `task1/figures/f1_2_binary_by_day.png` |
| P1.3 | Overview | `task1/figures/f1_3_family_by_day.png` |
| P1.4 | Overview | `task1/figures/f1_1_class_distribution.png` |
| P2.1–P2.3 | Time-Series | `task2/figures/f2_2_hour_heatmaps.png` |
| P2.4 | Time-Series | `task2/figures/f2_1_minute_timeline.png` |
| P2.5 | Time-Series | `task2/figures/f2_3_attack_windows.png` |
| P3.1 | Traffic | `task2/figures/f2_6_protocol.png` |
| P3.2 | Traffic | `task2/figures/f2_7_top_ports.png` |
| P3.3 | Traffic | `task2/figures/f2_9_top_ips.png` |
| P4.1 | Performance | `task2/figures/f2_11_duration_ranges.png` |
| P4.2 | Performance | `task2/figures/f2_4_class_fingerprints.png` |
| P4.4 | Performance | `task2/figures/f2_5_tcp_flags.png` |
| P5.3 | Attack | `task2/figures/f2_8_volume_detection.png` |
| P5.4 | Attack | `task2/figures/f2_10_label_suspects.png` |
| P5.5 | Attack | `task1/figures/f1_6_quality_issues.png` |

Hình chỉ dùng cho báo cáo: `f1_4` (histogram), `f1_5` (boxplot theo họ), `f1_7` (tương quan).

## Nguồn tham khảo

- UNB CIC, *CIC-IDS2017*: https://www.unb.ca/cic/datasets/ids-2017.html
- Sharafaldin, Lashkari, Ghorbani, *Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization*, ICISSP 2018
- Engelen, Rimmer, Joosen, *Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study*, IEEE SPW 2021: https://lirias.kuleuven.be/retrieve/713070
- Liu, Engelen, Lynar, Essam, Joosen, *Error Prevalence in NIDS datasets*, IEEE CNS 2022: https://intrusion-detection.distrinet-research.be/CNS2022/index.html
