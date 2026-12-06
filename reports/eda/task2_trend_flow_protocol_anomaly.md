# EDA Task 2 — Trend, flow, protocol & anomaly

> **Owner:** Vũ (TV5 — EDA & Visualization)
> **Nguồn:** 9 materialized view trong PostgreSQL (đã validate PASS, xem `docs/data_contract.md`); parquet chỉ dùng khi view không đủ chi tiết
> **Tái lập:** `python eda/trend_flow_anomaly.py` (~10 giây, cần PostgreSQL) → bảng trong `reports/eda/task2/tables/`, hình trong `reports/eda/task2/figures/`
> **Người dùng kết quả:** Dashboard (Ánh), ML, Integration & Evaluation (Tú), Query layer (Nam)

## Tóm tắt (TL;DR)

1. **Nhãn BENIGN lẫn khoảng 112.000 flow tấn công (4,9% số benign).** Gồm hai nhóm: các đợt quét ngày Thứ 5 mà [Liu et al. (2022)](https://intrusion-detection.distrinet-research.be/CNS2022/CICIDS2017.html) đã xác nhận và gán lại nhãn, và flow bị đảo chiều trong lúc bị tấn công (mục 6). Số attack thực tế cao hơn khoảng 20%.
2. **IP gần như quyết định nhãn:** 99,64% flow tấn công đi từ một IP (`172.16.0.1`, địa chỉ nội bộ của firewall) và 99,64% đi tới một IP (`192.168.10.50`). Không được đưa IP vào mô hình.
3. **Các view không cho biết số nguồn tấn công thật:** DDoS từ 3 máy chỉ hiện ra là một IP nguồn vì đi qua NAT. Số IP nguồn gần như không đổi khi bị tấn công.
4. **Theo dõi lưu lượng chỉ bắt được 10% số phút có tấn công:** DDoS và DoS Hulk lộ rõ, còn mọi đòn nhỏ (brute-force, web attack, Slowloris, Heartbleed…) hoàn toàn chìm trong nền benign.
5. **Giá trị trung bình của rate trong các view gây hiểu nhầm:** DoS Hulk có trung bình 182.510 packets/s nhưng trung vị chỉ 0,16. Dashboard nên dùng trung vị.
6. **Cột cờ TCP bị lỗi công cụ đã được ghi nhận:** CICFlowMeter chỉ đếm cờ ở gói đầu tiên của flow. Không nên diễn giải các cột này theo nghĩa đen.

---

## 1. Xu hướng theo thời gian

**Traffic theo phút:** `task2/figures/f2_1_minute_timeline.png`

**Heatmap ngày × giờ:** `task2/figures/f2_2_hour_heatmaps.png`

Heatmap chỉ gồm các giờ đủ 60 phút (09h–16h). Giờ 08h và 17h chỉ có vài phút dữ liệu nên so sánh trực tiếp sẽ sai; nếu hiển thị thì cần chia cho `active_minutes`.

**Nền benign khá đều, với ba điểm đáng chú ý:**
- **Giờ trưa giảm mạnh:** 12h từ Thứ 3 đến Thứ 6 chỉ có 230–400 flow/phút, so với khoảng 600–1.500 ở các giờ khác. Riêng Thứ 2 không giảm rõ (966).
- **Thứ 5 lúc 15h tăng gấp đôi (2.156 flow/phút):** đây là ô benign cao nhất của cả tuần, và nó không phải traffic bình thường (xem mục 6).
- **Dung lượng dồn vào 09h do một cặp máy duy nhất:** `192.168.10.15 → 13.107.4.50:80` truyền khoảng 3,10 GB **mỗi ngày**, chỉ qua 8–13 flow. Riêng cặp này chiếm 15,5/47,3 GB (32,8%) tổng dung lượng cả tuần. Mức gần như giống hệt nhau mỗi ngày gợi ý đây là tác vụ tự động hoặc được kịch bản hóa trong testbed.

**Tấn công nặng nhất tập trung trong vài giờ:** Thứ 4 lúc 10h (76,0% flow là attack), Thứ 6 lúc 14h (72,4%), 15h (42,1%) và 16h (60,7%).

**Phút bị tấn công khác phút thường thế nào** (trung vị, `tables/attack_vs_normal_minutes.csv`):

| Chỉ số | Phút không có attack | Phút ≥ 50% attack | Tỷ lệ |
|---|---:|---:|---:|
| Flow | 725 | 9.360 | ×12,9 |
| Packet | 9.601 | 76.993 | ×8,0 |
| Byte | 4,4 MB | 60,2 MB | ×13,8 |
| IP nguồn khác nhau | 72 | 80,5 | ×1,1 |

Flow, packet và byte đều tăng khoảng 8–14 lần, trong khi số IP nguồn gần như giữ nguyên. Điều này khớp với việc tấn công đi qua NAT (mục 5).

## 2. Nhãn tấn công so với lịch của UNB

**So sánh với lịch UNB:** `task2/figures/f2_3_attack_windows.png`

Đối chiếu từng lớp với [lịch công bố của UNB](https://www.unb.ca/cic/datasets/ids-2017.html), nới ±2 phút vì lịch này không chính xác đến từng phút ([Engelen et al., 2021](https://lirias.kuleuven.be/retrieve/713070)).

- **Khớp tốt:** 10/14 lớp có ít nhất 99,9% flow nằm trong lịch, và WEB_ATTACK_BRUTE_FORCE đạt 99,67%. Vì đây là kiểm chứng độc lập, nó cũng xác nhận rule đổi giờ 12h → 24h (R6) của bước cleaning là đúng.
- **SSH_PATATOR (87,5%):** bắt đầu 14:09 và kết thúc 15:11, lệch khoảng 10 phút so với lịch 14:00–15:00.
- **BOT (75,3%):** lịch kết thúc 11:02 nhưng nhãn kéo dài tới 12:59, xem bên dưới.
- **INFILTRATION (75,0%):** chỉ có 36 flow, 9 flow ngoài lịch nên tỷ lệ này không có nhiều ý nghĩa.

**Bot vẫn cố gọi về máy điều khiển theo nhịp đều sau khi lịch kết thúc.** Sau 11:10, 5 máy nhiễm vẫn gọi về `205.174.165.73:8080` (IP Kali của kẻ tấn công theo UNB). Số flow rất đều: 3 máy đúng 66 flow, 2 máy 131–132 flow (gấp đôi). Từ 11:30 đến 13:00, toàn mạng giữ đúng 42 flow mỗi 10 phút. Liu et al. xác định đây là các lần kết nối sau khi máy điều khiển đã tắt và gán chúng là "Attempted", tức không còn là botnet đang hoạt động. Dù vậy, **tính chu kỳ** vẫn là dấu hiệu phát hiện được kể cả khi lưu lượng rất nhỏ.

**PortScan cho thấy tác dụng của firewall:** 365 flow khi firewall bật (13:50–14:30), so với 158.558 flow sau khi tắt, trong đó 138.493 flow chỉ trong 14:50–15:00.

## 3. Đặc trưng flow theo lớp

**Dấu vân tay từng lớp:** `task2/figures/f2_4_class_fingerprints.png`

Biểu đồ đặt trung vị thời lượng cạnh trung vị kích thước gói. Hai feature này được chọn vì không tương quan nhiều với nhau, còn `flow_packets_s` gần như là nghịch đảo của `flow_duration` (Task 1, ρ = −0,98).

- **Các nhóm hành vi tách khá rõ:** PortScan (cực ngắn, gói 2 byte), benign và Bot (khoảng 30–70 ms), nhóm vài giây (DDoS, FTP/SSH-Patator, web attack), và nhóm giữ kết nối lâu (DoS, Infiltration, Heartbleed, 10–120 s).
- **Riêng Web brute-force, XSS và Slowhttptest có trung vị gói = 0 byte.**
- **Trung vị 0 byte không phải là "tấn công không có dữ liệu":** nghiên cứu của Engelen cho thấy phần lớn flow Web Brute Force và XSS thật ra **không mang payload**, tức là các kết nối chưa thực hiện được đòn tấn công nhưng vẫn bị gán nhãn theo IP và thời gian.

### Trung bình rate trong view gây hiểu nhầm

| Lớp | `avg_flow_packets_s` (view) | Trung vị | Trung bình / trung vị |
|---|---:|---:|---:|
| DOS_HULK | 182.510 | 0,16 | ×1.121.500 |
| DOS_SLOWHTTPTEST | 22.236 | 0,11 | ×200.479 |
| FTP_PATATOR | 115.889 | 3,2 | ×36.229 |
| BENIGN | 64.697 | 122,5 | ×528 |
| PORTSCAN | 62.691 | 42.553 | ×1,5 |

Nguyên nhân: rate = số gói / thời lượng, nên flow rất ngắn cho ra rate khổng lồ. Ví dụ 19,9% flow DoS Hulk có từ 100.000 packets/s trở lên, nhưng trung vị của nhóm đó chỉ là 2 gói trong 3 µs. Đọc theo trung bình thì Hulk trông như lũ gói, còn trung vị lại cho thấy đa số flow gần như đứng yên.

Bảng đầy đủ: `tables/class_medians_vs_view_means.csv`.

### Cột cờ TCP không đáng tin

**Tỷ lệ cờ TCP theo lớp:** `task2/figures/f2_5_tcp_flags.png`

- **PortScan: 100% PSH, 0% SYN/FIN/RST.** UNB ghi nhận các kiểu quét Nmap như `sS` (SYN), `sF` (FIN), `sX` (Xmas), `sN` (Null), `sA` (ACK). Các kiểu này gửi những tổ hợp cờ khác nhau nên không thể cho ra đúng một mẫu PSH.
- **Gói UDP cũng không khớp:** UNB có kiểu quét `sU` (UDP), nhưng cả bộ dữ liệu chỉ có đúng 1 flow attack dùng UDP.
- **RST gần như không xuất hiện ở lớp nào,** dù quét cổng đáng ra phải sinh rất nhiều RST.
- Task 1 cũng cho thấy `fwd_psh_flags` giống hệt `syn_flag_count` từng dòng, một điều khó xảy ra nếu cả hai đều đo đúng thứ chúng mang tên.

**Nguyên nhân đã được ghi nhận:** [tài liệu của Engelen et al.](https://intrusion-detection.distrinet-research.be/WTMC2021/extended_doc.html) cho biết CICFlowMeter chỉ tăng bộ đếm cờ ở gói đầu tiên của flow, nên mọi giá trị trong CIC-IDS2017 chỉ là 0 hoặc 1 (khớp với Task 1), và các cột `fwd/bwd_psh_flags`, `fwd/bwd_urg_flags` cũng đếm sai. Lỗi này giải thích vì sao các cột cờ không phản ánh cả flow, nhưng chưa tự nó giải thích đầy đủ mẫu "100% PSH".

Khuyến nghị: **coi các cột cờ là feature số thuần túy, không diễn giải thành "flow này có gói SYN"**. Tỷ lệ cờ vẫn có thể giúp phân biệt lớp, nên ML có thể giữ lại.

## 4. Giao thức và cổng

**Giao thức:** `task2/figures/f2_6_protocol.png`

**Top cổng đích:** `task2/figures/f2_7_top_ports.png`

- **Tấn công gần như chỉ qua TCP:** 557.638/557.645 flow attack là TCP. UDP chiếm 35,3% số flow nhưng chỉ 0,7% dung lượng.
- **Dịch vụ tập trung mạnh:** 3 cổng (DNS 53, HTTP 80, HTTPS 443) chiếm 73,6% số flow, trên tổng cộng 53.805 cổng đích.
- **HTTP là mục tiêu chính:** 61,9% flow tới cổng 80 là attack, vì mọi đòn DoS, DDoS và web đều nhắm vào đó. Cùng cách đọc, FTP (60,5%), HTTP-ALT 8080 (51,2%, phần lớn là Bot) và SSH (36,2%) cũng cao vì là mục tiêu của brute-force và Bot.
- **DNS và HTTPS gần như sạch** (0,02% và 0,05%).
- **Các cổng như 88, 389, 465 có tỷ lệ attack vài phần trăm chỉ vì PortScan:** Nmap quét đúng 1.000 cổng, trung bình 159 flow mỗi cổng. Tỷ lệ này phản ánh việc quét, không phải tấn công nhắm vào dịch vụ đó.
- **`protocol = 0` (1.696 flow)** có tổng byte bằng 0, thời lượng trung vị 115 s, và đều có `destination_port = 0`. Đây không phải giao thức thật, nên lọc bỏ khi phân tích.

## 5. Địa chỉ IP

**Top IP nguồn và đích:** `task2/figures/f2_9_top_ips.png`

- `172.16.0.1` phát ra 555.640 flow attack (99,64%), còn `192.168.10.50` nhận 555.629 flow attack (99,64%).
- Theo UNB, `172.16.0.1` là **địa chỉ nội bộ của firewall**, còn `192.168.10.50` là web server nạn nhân. Mọi đòn từ ngoài vào đều đi qua NAT nên mang cùng một IP nguồn.

**Hệ quả:**
- **DDoS hiện ra như một IP nguồn.** UNB ghi có 3 máy tấn công, nhưng `mv_dim_attack_type` chỉ thấy 2 IP nguồn, và một trong hai chỉ có 3 flow. Vì vậy `unique_source_ips` **không** phát hiện được DDoS trong bộ dữ liệu này.
- **"Top Attacker IP" trên Dashboard thật ra là firewall,** không phải kẻ tấn công. Nên ghi chú rõ để người xem không hiểu sai.
- **Với ML, IP là rò rỉ nhãn:** mô hình chỉ cần học "nguồn là `172.16.0.1`" là đạt điểm rất cao mà không học được hành vi tấn công. Phải bỏ IP. Kết hợp với `capture_day`/`timestamp` (Task 1), danh sách cột cần loại gồm: `flow_id`, `source_ip`, `destination_ip`, `timestamp`, `capture_day`, `source_file`.

## 6. Lỗi nhãn — khoảng 112.000 flow

**Bằng chứng lỗi nhãn:** `task2/figures/f2_10_label_suspects.png`

Theo Engelen et al. (2021), nhãn của CIC-IDS2017 được gán **chỉ dựa vào IP nguồn/đích và khung thời gian**, không xét nội dung flow, và flow bị đảo chiều có thể bị gán nhầm thành benign. Dữ liệu của nhóm cho thấy hai kiểu sai lệch.

### Nhóm A — Các đòn ngày Thứ 5 bị bỏ sót (64.061 flow) — đã được công bố

UNB mô tả bước 2 của Infiltration: máy Vista `192.168.10.8` thực hiện portscan và Nmap vào mọi máy khác. EDA của nhóm phát hiện đợt quét này từ dữ liệu, và [Liu et al. (2022)](https://intrusion-detection.distrinet-research.be/CNS2022/CICIDS2017.html) đã gán lại nhãn cho chính các khung này:

| Khung của Liu et al. (UTC) | Giờ trong dữ liệu (UTC−3) | Luồng | Nhãn đúng | Flow đang là BENIGN |
|---|---|---|---|---:|
| 17:00:31–17:00:45 | 14:00 | firewall → `192.168.10.51` | Portscan | 956 |
| 17:33:30–17:34:04 | 14:33–14:34 | Vista → `192.168.10.5` | Portscan | 2.025 |
| 18:05:14–18:46:04 | 15:05–15:46 | Vista → các máy nội bộ | Portscan | 61.049 |
| 17:53:36–20:02:19 | 14:53–17:02 | MAC → Kali | Infiltration | 31 |

Độ lệch 3 giờ được kiểm chứng bằng chính dữ liệu: luồng MAC → Kali chạy 14:53–17:02, trùng hoàn toàn với khung đã đổi giờ. Toàn bộ flow trong các khung này đều đang mang nhãn BENIGN (`tables/published_relabel_windows.csv`).

So với giờ bình thường cùng ngày, đợt quét rất khác biệt:

| Chỉ số (flow từ `192.168.10.8`) | 13h | 14:50–15:50 |
|---|---:|---:|
| Số flow | 3.855 | **69.664** |
| Cổng đích khác nhau | 16 | **1.110** |
| Thời lượng trung vị | 30.988 µs | **50 µs** |

Thời lượng 50 µs và khoảng 1.000 cổng gần giống hệt PortScan ngày Thứ 6 (47 µs, 1.000 cổng), lớp vốn được gán nhãn tấn công.

### Nhóm B — Flow chiều ngược trong lúc bị tấn công (47.876 flow) — cơ chế đã công bố, số lượng là ước lượng

Có 47.876 flow nhãn BENIGN đi **từ** máy nạn nhân (`192.168.10.50`, `.51`) **về** IP firewall. Trong đó:
- 40.092 flow có cổng nguồn 80, tức là đi ra từ web server. Các flow này có vẻ là phần của kết nối do bên ngoài mở ra, nhưng bị ghi ngược chiều.
- **44.882 flow (93,7%) nằm đúng trong lịch tấn công**, trong khi lịch này chỉ chiếm khoảng 25% thời gian làm việc từ Thứ 3 đến Thứ 6.
- Ngày Thứ 6: 32.298/32.304 flow nằm trong lịch tấn công. Hình bên phải cho thấy đường benign chạy song song với DDoS và tắt cùng lúc.

Cơ chế được [mô tả chi tiết](https://intrusion-detection.distrinet-research.be/WTMC2021/extended_doc.html): khi một TCP appendix bị timeout, flow tiếp theo của cùng kết nối có thể bị đảo chiều, và logic gán nhãn sẽ coi nó là benign.

### Mức độ chắc chắn

- **Nhóm A:** khung thời gian và luồng do Liu et al. công bố. Con số 64.061 là **chặn trên**, vì họ còn lọc thêm theo gói tin, điều nhóm không làm được khi không có PCAP.
- **Nhóm B:** cơ chế đã công bố, nhưng con số 47.876 là ước lượng của nhóm theo IP và thời gian. Tài liệu không có số lượng để đối chiếu, và một phần có thể là traffic bình thường.

**Quy mô:** 111.937 flow tương đương 4,9% số BENIGN, hoặc 20% số ATTACK hiện tại.

### Số flow cũng bị thổi phồng bởi công cụ

CICFlowMeter kết thúc flow ngay ở gói FIN đầu tiên, làm phần còn lại của kết nối thành một flow riêng ("TCP appendix"), chiếm 25,9% toàn bộ dữ liệu theo Engelen et al. Vì vậy số flow **không** bằng số kết nối. So sánh bản gốc với bản họ đã sửa:

| Lớp | Bản gốc | Sau khi sửa |
|---|---:|---:|
| BENIGN | 2.271.326 | 1.823.964 |
| DoS Hulk | 230.124 | 159.048 |
| DDoS | 128.022 | 95.123 |
| FTP-Patator | 7.934 | 3.984 |
| SSH-Patator | 5.898 | 2.988 |


## 7. Phát hiện bất thường theo lưu lượng

Thử một cách đơn giản nhất mà Dashboard có thể làm: **cảnh báo khi số flow trong một phút vượt mức cao nhất của Thứ 2** (ngày không có tấn công), tức 3.768 flow/phút.

**Tỷ lệ phát hiện theo lớp:** `task2/figures/f2_8_volume_detection.png`

- **Bắt được 52/520 phút có tấn công (10%),** chỉ 7/1.447 phút báo động thừa.
- **Chỉ các đòn ồ ạt lộ ra:** DDoS 19/21 phút, DoS Hulk 18/21, PortScan 10/27. Toàn bộ FTP/SSH-Patator, Web attack, Slowloris, Slowhttptest, Heartbleed và GoldenEye đều 0.
- **5/7 phút "báo động thừa" là Thứ 5 lúc 15h,** đúng đợt quét của nhóm A. Nói cách khác, phần lớn "báo nhầm" thực chất là tấn công chưa được gán nhãn. 4 phút tính cho INFILTRATION cũng là do đợt quét này, không phải do 36 flow Infiltration.

Kết luận không phụ thuộc vào cách chọn ngưỡng (`tables/volume_threshold_sensitivity.csv`):

| Ngưỡng | Flow/phút | Phút attack bắt được | Tỷ lệ | Phút báo thừa (Thứ 5 15h) |
|---|---:|---:|---:|---:|
| P99 của Thứ 2 | 3.011 | 63 | 12,1% | 23 (10) |
| **Max của Thứ 2 (dùng chính)** | 3.768 | 52 | 10,0% | 7 (5) |
| 1,5 × max | 5.652 | 43 | 8,3% | 0 |
| 2 × max | 7.536 | 41 | 7,9% | 0 |

Ở mọi ngưỡng, tỷ lệ chỉ từ 8–12%. Đây cũng là lý do cần ML dùng đặc trưng flow, thay vì chỉ theo dõi lưu lượng.

Lưu ý: đây là phép đo mô tả, tính theo **phút** chứ không theo flow, và ngưỡng lấy từ một ngày nên chưa tính đến khác biệt giữa các ngày. Nó không phải là một mô hình phát hiện đã được đánh giá.

## 8. Khuyến nghị

**ML:**
- Loại khỏi feature: `flow_id`, `source_ip`, `destination_ip`, `timestamp`, `capture_day`, `source_file`. Cân nhắc loại cả `source_port`.
- Đánh giá độ nhạy: huấn luyện và chấm điểm cả khi có và không có khoảng 112.000 flow trên. Một phần "dự đoán sai" có thể là lỗi nhãn.
- Không đọc độ chính xác cao trên các lớp Web attack như năng lực phát hiện thật, vì phần lớn flow của các lớp này không có payload.

**Dashboard (Ánh):**
- Rate: hiển thị trung vị, không dùng `avg_flow_packets_s` / `avg_flow_bytes_s` làm số chính.
- Trang 4 (TCP flags): không diễn giải cờ theo nghĩa đen; nên ghi chú hoặc bỏ khỏi phần kết luận.
- "Top Attacker IP": ghi chú `172.16.0.1` là firewall NAT.
- `unique_source_ips`: không dùng làm chỉ báo DDoS.
- Biểu đồ theo giờ: chia cho `active_minutes` hoặc bỏ 08h/17h.
- Thêm cảnh báo nhỏ về lỗi nhãn ở Trang 5 để người xem không coi nhãn là tuyệt đối.

**Query layer (Nam):** hai đề xuất nếu còn thời gian:
- Thêm `median_flow_packets_s`, `median_flow_bytes_s` vào `mv_dim_attack_type`.
- Thêm view theo phút × `attack_type`. Hiện `mv_agg_hour_protocol_attack` chỉ đến mức giờ, nên hình F2.3 và phần bằng chứng phải đọc từ parquet.

**Cần cả nhóm quyết định:** có giữ nguyên nhãn gốc không, hay thử [bản đã sửa của Liu et al. (2022)](https://intrusion-detection.distrinet-research.be/CNS2022/index.html)? Bản này được sinh lại từ PCAP nên không chỉ đổi nhãn: dòng, cột và timestamp đều khác, phải làm lại cleaning, schema, import và view. Đổi bộ dữ liệu là việc lớn, không nên quyết định riêng ở phần EDA. Phương án tối thiểu là giữ nguyên dữ liệu nhưng công bố rõ các giới hạn này trong báo cáo cuối.

## 9. Giới hạn

- Không có PCAP nên không kiểm tra được ở mức gói tin.
- Mô tả mạng và lịch tấn công lấy từ trang UNB; trang này có vài lỗi đánh máy (ví dụ "14:11 – 13:13"), và lịch không chính xác đến từng phút.
- Các so sánh theo trung vị bỏ qua `flow_duration < 0` và NaN.
- Bộ dữ liệu là testbed: lịch làm việc, giờ trưa, cặp truyền 3,10 GB có thể là kết quả của kịch bản sinh traffic, không đại diện cho mạng thật.

## Nguồn tham khảo

- UNB CIC, *Intrusion Detection Evaluation Dataset (CIC-IDS2017)*: https://www.unb.ca/cic/datasets/ids-2017.html
- G. Engelen, V. Rimmer, W. Joosen, *Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study*, IEEE SPW 2021: https://lirias.kuleuven.be/retrieve/713070
- Liu, Engelen, Lynar, Essam, Joosen, *Error Prevalence in NIDS datasets: A Case Study on CIC-IDS-2017 and CSE-CIC-IDS-2018*, IEEE CNS 2022: https://intrusion-detection.distrinet-research.be/CNS2022/index.html
- Lanvin et al., *Errors in the CICIDS2017 dataset and the significant differences in detection performances it makes*, CRiSIS 2022: https://hal.archives-ouvertes.fr/hal-03775466

## Phụ lục — các file sinh ra

| File trong `task2/tables/` | Nội dung |
|---|---|
| `hourly_trend.csv`, `benign_flows_per_minute.csv` | Xu hướng theo giờ |
| `attack_vs_normal_minutes.csv` | So sánh phút tấn công và phút thường |
| `attack_window_compliance.csv` | Đối chiếu từng lớp với lịch UNB |
| `bot_beacon_after_schedule.csv` | Nhịp liên lạc của Bot |
| `class_medians_vs_view_means.csv` | Trung vị so với trung bình của view |
| `tcp_flag_rates.csv` | Tỷ lệ cờ theo lớp |
| `protocol_summary.csv`, `top_destination_ports.csv`, `top_source_ips.csv`, `top_destination_ips.csv` | Giao thức, cổng, IP |
| `volume_detection_recall.csv`, `volume_threshold_sensitivity.csv`, `flagged_minutes_without_attack.csv` | Phát hiện theo lưu lượng |
| `reverse_flows_by_day.csv` | Flow chiều ngược theo ngày |
| `published_relabel_windows.csv` | Flow trong các khung Liu et al. đã gán lại nhãn |
