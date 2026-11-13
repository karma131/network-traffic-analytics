# Nội dung thuyết trình FlowLens

Ngày đối chiếu: 08/11/2026. Nội dung lấy từ code và artifact trong repo sau merge model v2. Đây là bản nội dung và lời dẫn, chưa phải file PowerPoint.

## Mạch kể chuyện

Câu hỏi xuyên suốt: Từ hàng triệu network flow, làm thế nào biết lưu lượng thay đổi ra sao, đâu là hành vi cần điều tra và kết quả phát hiện tấn công đáng tin đến mức nào?

Đề xuất 24 slide chính cho khoảng 20–25 phút, cộng phần phụ lục để trả lời câu hỏi. Nếu chỉ có 15 phút, gộp 1–2, 5–6, 8–9, 11–12 và chuyển 22 sang phụ lục. Mỗi slide chỉ đưa nội dung ngắn và hình/bảng lên màn hình. Phần diễn giải dùng làm lời nói.

## Slide 1. FlowLens: phân tích lưu lượng mạng và đánh giá phát hiện tấn công

**Trên slide**
- Network Traffic Analytics, học phần Quản trị dữ liệu và trực quan hóa.
- CIC-IDS2017: 2,83 triệu flow qua 5 ngày thu thập.
- Sản phẩm: pipeline dữ liệu, tầng truy vấn, dashboard và đánh giá mô hình.

**Hình:** ảnh trang tổng quan FlowLens, có KPI và timeline. Chụp sau khi reset bộ lọc.

**Lời dẫn:** “Nhóm xây dựng một quy trình để đi từ dữ liệu mạng thô đến bằng chứng có thể kiểm tra và khám phá trên dashboard.”

## Slide 2. Người phân tích cần biết khi nào, ở đâu và vì sao traffic bất thường

**Trên slide**
| Câu hỏi của người dùng | Đầu ra của hệ thống |
|---|---|
| Lưu lượng tăng vào thời điểm nào? | Timeline và heatmap |
| IP, cổng và giao thức nào liên quan? | Bộ lọc và bảng xếp hạng |
| Đó là hoạt động bình thường hay tấn công? | Nhãn dữ liệu, đặc trưng flow và đánh giá ML |
| Có thể tin số liệu đến đâu? | Quality report, data contract và kiểm tra tổng hợp |

**Insight:** chỉ một con số lưu lượng tổng không đủ giải thích hành vi mạng.

**Lời dẫn:** Nêu tình huống một đỉnh dung lượng lớn: cần kiểm tra giờ, cặp IP và nhãn trước khi kết luận tấn công.

## Slide 3. Bài toán gồm phân tích lịch sử và phân loại flow

**Trên slide**
- Analytics: mô tả traffic theo thời gian, protocol, IP, port và loại tấn công.
- ML: đầu vào 66 đặc trưng flow, đầu ra điểm số và nhãn Benign/Attack theo ngưỡng.
- Tiêu chí: recall, FPR, precision, PR-AUC và recall từng loại tấn công.
- Dashboard hiện phân tích lịch sử và hiển thị kết quả ML đã xuất.

**Insight:** sản phẩm hỗ trợ điều tra và đánh giá. Chưa có thu thập realtime, suy luận trực tiếp hoặc chặn tấn công.

**Lời dẫn chuyển:** Muốn phân tích đúng, trước hết cần hiểu một dòng dữ liệu đại diện cho điều gì.

## Slide 4. Một dòng dữ liệu là một flow, không phải một packet

**Bảng lấy trực tiếp từ Parquet**, chỉ chọn một số cột:

| Thời gian năm 2017 | IP nguồn | IP đích | Cổng đích | Protocol | Duration µs | Nhãn |
|---|---|---|---:|---:|---:|---|
| 03/07 08:55:58 | 8.254.250.126 | 192.168.10.5 | 49188 | 6 | 4 | BENIGN |
| 07/07 13:05:00 | 172.16.0.1 | 192.168.10.50 | 80 | 6 | 5.021.059 | PortScan |
| 07/07 15:56:00 | 172.16.0.1 | 192.168.10.50 | 80 | 6 | 1.293.792 | DDoS |

**Chú thích:** Protocol 6 = TCP. Ba dòng minh họa không đại diện cho phân bố toàn dataset.

**Insight:** cùng TCP và cùng cổng 80 vẫn có thể mang các nhãn khác nhau. Một dòng riêng lẻ chưa đủ xác định quy luật.

**Lời dẫn:** Flow chứa thống kê trao đổi mạng như duration, packet, byte và kích thước gói. Nhãn trên bảng là ground truth của dataset, không phải dự đoán trực tiếp của dashboard.

## Slide 5. Dữ liệu phân tích và dữ liệu ML có hai phạm vi khác nhau

**Trên slide**
| Phạm vi | Số dòng | Sử dụng |
|---|---:|---|
| CSV nguồn, kể cả dòng rỗng | 3.119.345 | Đầu vào preprocessing |
| Dữ liệu thật trước cleaning | 2.830.743 | Profiling |
| Parquet chuẩn | 2.830.540 | Database, EDA, dashboard traffic |
| Dữ liệu sau loại trùng phục vụ ML | 2.234.367 | Đánh giá model v2 |

**Insight:** các số tổng khác nhau có nguyên nhân và cần đi kèm tên phạm vi.

**Lời dẫn:** Raw có 85 cột, processed có 89 cột. Notebook ML loại thêm 596.173 dòng, tương đương 21,06%, theo 66 feature và nhãn nhị phân. Các flow khác thời gian vẫn có thể trùng theo tiêu chí ML này. Không coi đây là thêm 596.173 bản ghi thô lỗi.

**Nguồn:** `reports/cleaning_log.json`, `attack_detection/run_manifest.json`, notebook `notebook7704ce1ddf.ipynb`.

## Slide 6. Hiệu chỉnh timestamp ảnh hưởng trực tiếp đến kết luận theo thời gian

**Trên slide**
| Vấn đề | Xử lý | Kết quả |
|---|---|---:|
| Dòng rỗng | Loại bỏ | 288.602 dòng |
| Trùng toàn dòng raw | Loại bỏ | 203 dòng |
| Giá trị vô hạn | Chuyển thành missing | 4.376 ô |
| Giờ 12h thiếu AM/PM | Hiệu chỉnh theo quy tắc từng file | 1.471.553 dòng |

**Ví dụ:** giờ 02:00–03:00 của một số file được diễn giải thành 14:00–15:00 theo rule dataset.

**Insight:** timestamp sai làm đỉnh traffic rơi sai giờ và có thể làm sai ranh giới chia dữ liệu theo thời gian.

**Lời dẫn:** Sau cleaning không còn Inf, nhưng vẫn có 5.726 ô missing ở hai cột rate. Giá trị sentinel, protocol 0 và cột hằng được giữ kèm tài liệu để downstream xử lý theo mục đích. Timestamp giữ giờ dataset, không tự gán timezone.

**Hình:** `reports/eda/task1/figures/f1_6_quality_issues.png` hoặc bảng trước/sau rút gọn.

## Slide 7. Kiến trúc chia sẻ Parquet nhưng tách đường truy vấn và đường demo

**Sơ đồ kiến trúc cần đưa lên slide**

```mermaid
flowchart LR
    A[8 CSV TrafficLabelling] --> B[Verify / Profile / Clean]
    B --> P[Parquet chuẩn]
    B --> Q[Cleaning log / Data dictionary]
    P --> DB[PostgreSQL traffic_flows]
    DB --> MV[9 materialized view]
    MV --> SQL[Query và validation]
    P --> EDA[EDA / Biểu đồ / Insight]
    P --> ML[Notebook ML offline]
    ML --> ART[Registry / Metrics CSV / Recall CSV]
    P --> API[Python local HTTP API / pandas]
    ART --> API
    Q --> API
    API --> UI[FlowLens HTML / CSS / JavaScript]
```

**Insight:** dashboard hiện đọc trực tiếp Parquet và artifact ML. PostgreSQL là tầng quản trị và truy vấn đã triển khai, chưa nằm trên đường request hiện tại của dashboard.

**Lời dẫn:** Trình bày luồng dữ liệu thực tế. Việc tích hợp dashboard sang PostgreSQL có thể là bước mở rộng, cần thay tầng truy xuất dữ liệu.

## Slide 8. Database phải bảo toàn bản ghi trước khi tối ưu truy vấn

**Trên slide**
- Bảng `traffic_flows` chứa 89 cột nguồn cùng khóa và hash phục vụ quản trị.
- `flow_record_id` là khóa chính. `flow_id` nguồn không duy nhất.
- `record_hash` có ràng buộc unique để chống nạp trùng bản ghi.
- Import theo batch trong một transaction, lỗi thì rollback toàn lần import.

**Hình:** sơ đồ một bảng với 4 nhóm cột: định danh, thời gian, đặc trưng traffic, nhãn/provenance.

**Insight:** định danh một flow trong dữ liệu nguồn khác với định danh một bản ghi trong database.

**Giới hạn lời nói:** hash phụ thuộc biểu diễn kiểu dữ liệu. Khả năng chống trùng cần dùng nhất quán Parquet chuẩn.

## Slide 9. Chín bảng tổng hợp phục vụ các mức độ khám phá khác nhau

**Trên slide**
| Nhóm | Mức tổng hợp | Câu hỏi |
|---|---|---|
| Time series, 3 view | Phút, giờ, ngày | Khi nào có đỉnh? |
| Dimension, 5 view | Protocol, attack, IP nguồn/đích, port đích | Nhóm nào nổi bật? |
| Cube, 1 view | Giờ × protocol × attack | Những yếu tố nào cùng xuất hiện? |

**Insight:** tổng hợp giúp tái sử dụng số liệu. Distinct IP và tỷ lệ phải tính đúng mức tổng hợp.

**Ví dụ lời nói:** một IP xuất hiện ở hai giờ thì cộng distinct hai giờ sẽ đếm IP đó hai lần. Dashboard hiện tính distinct lại từ flow trong phạm vi lọc.

**Xác minh:** validator đối chiếu tổng flow, benign/attack, packet và byte. Không suy rộng thành mọi bucket và percentile đều đúng. Chưa có benchmark mới thì không đưa số tăng tốc truy vấn.

## Slide 10. Mất cân bằng lớp làm accuracy dễ tạo ấn tượng sai

**Trên slide**
- Benign: 2.272.895 flow, khoảng 80,30%.
- Attack: 557.645 flow, khoảng 19,70%.
- Heartbleed chỉ 11 flow, SQL Injection 21 và Infiltration 36 flow.

**Hình:** `reports/eda/task1/figures/f1_1_class_distribution.png`, ưu tiên thang log và ghi rõ trục.

**Insight:** luôn đoán Benign vẫn đạt 80,30% accuracy trên Parquet nhưng không bắt được tấn công nào.

**Lời dẫn:** accuracy vẫn có thông tin, nhưng không đủ để chọn model. Cần recall, FPR và phân tích từng lớp. Trong random test ML mới, Heartbleed không có mẫu, nên không có bằng chứng đánh giá lớp đó trên split này.

## Slide 11. Lịch thu thập gắn loại tấn công với từng ngày

**Trên slide**
- Ngày 03/07 chỉ có nhãn Benign.
- Tỷ lệ attack khoảng 36,5% ngày 05/07 và 41,1% ngày 07/07 theo báo cáo EDA.
- Các kịch bản tấn công phân bố theo lịch từng ngày.

**Hình:** `f1_2_binary_by_day.png` và `f1_3_family_by_day.png` trong `reports/eda/task1/figures/`. Nếu hai hình quá dày, chỉ giữ hình ngày × họ tấn công.

**Insight:** mô hình có thể học dấu vết lịch thu thập. Metadata thời gian cần tách khỏi feature dự đoán trong thiết kế hiện tại.

**Chuyển ý:** vì vậy đánh giá trên ngày chưa dùng để train cung cấp thông tin khác với chia ngẫu nhiên.

## Slide 12. Đỉnh dung lượng lớn có thể đến từ hoạt động benign

**Trên slide**
- Theo EDA, cặp `192.168.10.15` đến `13.107.4.50:80` truyền khoảng 3,1 GB mỗi ngày.
- Cặp này chiếm khoảng 32,8% dung lượng cả tuần và có nhãn benign.
- Đỉnh byte, đỉnh flow và đỉnh attack cần được xem riêng.

**Hình:** `reports/eda/task2/figures/f2_2_hour_heatmaps.png`.

**Insight:** “traffic cao” chưa đủ để gắn nhãn tấn công.

**Lời dẫn:** cho người nghe xem giờ nổi bật, rồi giải thích bằng cặp IP. Đây là ví dụ cụ thể về giá trị của bộ lọc liên kết. Các tỷ lệ trên thuộc báo cáo EDA toàn Parquet, không phải tập ML đã loại trùng.

## Slide 13. Cổng dịch vụ giúp thu hẹp phạm vi điều tra

**Trên slide**
- Ba cổng DNS, HTTP và HTTPS chiếm khoảng 73,6% flow theo EDA.
- TCP có 1.829.351 flow, UDP có 999.493 flow, protocol 0 có 1.696 flow.
- 557.638/557.645 flow mang nhãn attack dùng TCP.
- Khoảng 61,9% flow tới cổng 80 mang nhãn attack theo EDA.

**Hình:** `f2_6_protocol.png` hoặc `f2_7_top_ports.png` trong `reports/eda/task2/figures/`.

**Insight:** ưu tiên khám phá TCP/cổng 80 hợp lý trong dataset này. Quy tắc chặn toàn bộ cổng 80 sẽ đồng thời ảnh hưởng lưu lượng bình thường.

**Lời dẫn:** port gợi ý dịch vụ, không bảo đảm ứng dụng thực tế. Các tỷ lệ không phải quy luật chung của mọi mạng.

## Slide 14. Một IP nguồn nổi bật chưa chứng minh đó là máy tấn công thật

**Trên slide**
- Báo cáo EDA ghi nhận 99,64% flow attack có IP nguồn `172.16.0.1`.
- Cùng tỷ lệ đó tập trung ở IP đích `192.168.10.50`.
- EDA diễn giải IP nguồn nổi bật là địa chỉ firewall trong topology dataset.

**Hình:** `reports/eda/task2/figures/f2_9_top_ips.png` và sơ đồ cặp IP trên dashboard.

**Insight:** cấu trúc thu thập/NAT có thể che danh tính máy gốc. Dashboard dùng nhãn “IP nguồn nổi bật”, không tự quy kết attacker.

**Lời dẫn:** không dùng IP làm đường tắt dự đoán trong bài toán hiện tại. Với dữ liệu mạng khác, địa chỉ nổi bật có thể thay đổi hoàn toàn.

## Slide 15. Ngưỡng theo số flow bỏ sót phần lớn phút có tấn công

**Trên slide**
- Thử nghiệm EDA đặt ngưỡng 3.768 flow/phút từ mức cao nhất ngày benign.
- Chỉ phát hiện 52/520 phút có attack, tương đương 10%.
- DDoS phát hiện 19/21 phút, DoS Hulk 18/21 phút.
- Brute-force, web attack và Slowloris không được phát hiện theo ngưỡng này.

**Hình:** `reports/eda/task2/figures/f2_8_volume_detection.png`.

**Insight:** cần khai thác đặc trưng hành vi flow để bổ sung cho giám sát lưu lượng.

**Lời dẫn:** nhấn mạnh đơn vị là PHÚT, không so sánh trực tiếp 10% này với recall theo FLOW của model. Đây là ngưỡng EDA trên dataset, chưa phải kiểm chứng vận hành độc lập.

## Slide 16. Hành vi flow cung cấp tín hiệu ngoài tổng lưu lượng

**Trên slide**
- EDA: PortScan có duration trung vị khoảng 47 µs.
- Một số DoS có duration tập trung gần timeout 120 giây.
- Tám feature toàn 0 và nhiều cặp feature trùng hoặc tương quan cao.
- Feature importance đã xuất: `packet_length_std` khoảng 8,20%, `avg_bwd_segment_size` khoảng 7,59%.

**Hình:** `reports/eda/task2/figures/f2_11_duration_ranges.png`. Bảng importance để phụ lục nếu thiếu chỗ.

**Insight:** phân bố kích thước gói và phản hồi hai chiều cung cấp tín hiệu cho mô hình. Importance không chứng minh quan hệ nhân quả.

**Lời dẫn:** tách 64 feature đề xuất trong EDA khỏi 66 feature thực tế của baseline ML mới. Khi mô tả model phải dùng feature contract 66 cột. Dấu vết công cụ tạo traffic có thể ảnh hưởng kết quả.

## Slide 17. Đánh giá model cần tách khả năng nội suy và chuyển sang ngày khác

**Trên slide**
| Protocol đánh giá | Train pool | Test |
|---|---|---|
| Random theo nhóm flow_id | 1.782.542 dòng | 451.825 dòng |
| Cross-day | 03–05/07, 1.422.320 dòng | 06–07/07, 812.047 dòng |

- Notebook giới hạn số dòng fit tối đa 600.000 mỗi split.
- Validation cross-day lấy 20% cuối mỗi ngày train, có gap 5 phút.
- Chọn ngưỡng bằng validation, đóng băng trước test.

**Insight:** các protocol kiểm tra những tình huống tổng quát hóa khác nhau.

**Chú thích bắt buộc:** export vẫn dùng mã `random_stratified`, nhưng notebook thực tế dùng `GroupShuffleSplit` theo `flow_id`. Không gọi đây là phân tầng nhãn thông thường. Không khẳng định group split loại được mọi dạng leakage.

## Slide 18. Điểm gần hoàn hảo ở random split giảm rõ trên cross-day

**Trên slide**
| Model | Recall random group | Recall cross-day | PR-AUC cross-day |
|---|---:|---:|---:|
| CatBoost | 99,85% | 64,29% | 0,9249 |
| LightGBM | 99,86% | 72,09% | 0,8892 |
| Random Forest | 99,65% | 87,29% | 0,8972 |
| XGBoost | 99,86% | 74,58% | 0,9004 |

**Hình:** biểu đồ cặp recall hai split hoặc bảng trên. Dùng số đầy đủ từ `attack_detection/metrics_summary.csv` khi dựng chart.

**Insight:** điểm random split cao chưa bảo đảm hiệu quả trên các ngày khác. Bảng không đủ xác định toàn bộ nguyên nhân giảm điểm.

**Lời dẫn:** PR-AUC đo thứ hạng qua nhiều ngưỡng. Recall trong bảng đo tại ngưỡng đã chọn riêng cho mỗi model/split.

## Slide 19. Random Forest bắt nhiều attack hơn, CatBoost ít báo nhầm hơn

**Trên slide**, chỉ xét cross-day:

| Model | Recall | FPR | Precision | F1 |
|---|---:|---:|---:|---:|
| CatBoost | 64,29% | 1,71% | 88,08% | 0,7433 |
| LightGBM | 72,09% | 3,86% | 78,63% | 0,7522 |
| Random Forest | 87,29% | 4,86% | 77,96% | 0,8236 |
| XGBoost | 74,58% | 3,94% | 78,86% | 0,7666 |

**Insight:** quyết định chọn model phụ thuộc chi phí bỏ sót và ngân sách cảnh báo. Các model đang dùng điểm vận hành khác nhau.

**Lời dẫn:** không gọi CatBoost hay RF tốt nhất tuyệt đối. So sánh recall tại cùng FPR là đánh giá bổ sung cần làm. CatBoost có PR-AUC cao nhất, RF có recall/F1 cao nhất trong bảng này.

## Slide 20. Recall 87,29% tương ứng 16.976 attack vẫn bị bỏ sót

**Ma trận Random Forest cross-day**

| Thực tế / Dự đoán | Attack | Benign |
|---|---:|---:|
| Attack | TP = 116.618 | FN = 16.976 |
| Benign | FP = 32.978 | TN = 645.475 |

**Trên slide**
- Tổng test: 812.047 flow.
- Trong các cảnh báo, khoảng 22,04% là báo nhầm.
- Khoảng 4,86% flow benign bị cảnh báo.

**Insight:** 4,86% FPR và 22,04% cảnh báo sai có mẫu số khác nhau. Khối lượng cảnh báo cần được tính theo lượng traffic thực tế.

**Lời dẫn:** đây là số flow, không phải số sự cố, số phiên điều tra hay số máy bị tấn công.

## Slide 21. Recall tổng thể che khuất điểm mù Bot

**Trên slide**
| Attack trong cross-day test | Số flow | Recall RF |
|---|---:|---:|
| DDoS | 128.016 | 88,13% |
| PortScan | 1.958 | 86,41% |
| Web Brute Force | 1.470 | 96,46% |
| Bot | 1.441 | 0,00% |
| Web XSS | 652 | 98,47% |
| Infiltration | 36 | 86,11% |
| SQL Injection | 21 | 85,71% |

**Insight:** DDoS chiếm 95,82% attack trong test. Recall tổng phần lớn phản ánh hiệu quả trên DDoS. Cả 1.441 flow Bot đều bị bỏ sót.

**Hình:** bar chart recall theo attack, ghi số mẫu sát từng nhãn. Đánh dấu Bot và chú thích ít mẫu cho hai lớp cuối.

**Lời dẫn:** các loại attack ở test đều không xuất hiện trong train pool cross-day theo bảng composition. Kết quả cung cấp bằng chứng chuyển sang các loại attack khác trong cùng testbed, chưa chứng minh tổng quát ra mạng thực.

## Slide 22. Ngưỡng validation chưa bảo đảm ngân sách cảnh báo trên test

**Trên slide**
- Chính sách chọn ngưỡng: thử FPR 2%, 1%, 0,5%, 0,1% và chọn mục tiêu chặt nhất đạt recall validation ≥70%.
- Cross-day validation chỉ có 11 mẫu attack, theo các số đếm xuất trong báo cáo.
- RF: validation recall 36,36%, không đạt mục tiêu, test recall 87,29%.
- RF: validation FPR khoảng 2%, test FPR 4,86%.

**Insight:** ngưỡng nhạy với phân bố validation. Với 11 attack, chỉ một mẫu đổi kết quả đã làm recall thay đổi khoảng 9,09 điểm phần trăm.

**Lời dẫn:** `validation_target_met=False` phải được giữ trong diễn giải. Không nói model đã đạt mọi tiêu chí vì test recall cao. Cần validation nhiều ngày hơn và phân tích độ ổn định, không tinh chỉnh ngưỡng trên test hiện tại.

## Slide 23. Dashboard nối số tổng với flow cụ thể để kiểm tra giả thuyết

**Kịch bản demo 90–120 giây**
1. Overview: xác nhận tổng 2.830.540 flow và tỷ lệ attack 19,70%.
2. Traffic: chọn một ngày/giờ nổi bật, so sánh flows và bytes.
3. Attack/IP: chọn nhãn hoặc cặp IP rồi mở một flow thực tế.
4. Models: xem RF hai split, đổi CatBoost, xem Bot và confusion matrix.
5. Quality: mở giải thích timestamp hoặc missing.

**Insight:** người xem có thể kiểm tra giả thuyết bằng bộ lọc và đối chiếu dữ liệu gốc.

**Hình:** một ảnh dashboard đủ lớn, dùng đánh số vị trí thao tác. Không ghép cả sáu màn hình thành ảnh nhỏ.

**Lưu ý:** tab model độc lập bộ lọc flow, số dòng ML khác số dòng traffic. Dashboard không dự đoán trực tiếp flow vừa mở.

## Slide 24. Kết quả có giá trị khi đi cùng phạm vi và điểm mù

**Trên slide**
- Pipeline tạo bộ dữ liệu có schema, provenance và báo cáo cleaning để tái lập.
- EDA chỉ ra đỉnh lưu lượng benign và các tấn công ít biểu hiện qua volume.
- RF đạt recall cross-day 87,29%, đồng thời bỏ sót toàn bộ Bot và báo nhầm 4,86% benign.
- FlowLens hỗ trợ khám phá dữ liệu và đối chiếu kết quả đã lưu.

**Bước tiếp theo:** mở rộng validation theo ngày, so sánh model tại cùng FPR, đánh giá thêm dữ liệu khác và kết nối dashboard với tầng database khi cần mở rộng.

**Câu kết lời nói:** “Nhóm không chỉ trình bày một điểm số model. Nhóm trình bày dữ liệu tạo ra điểm số đó, cách đo và những hành vi mà model vẫn bỏ sót.”

## Phụ lục A. Isolation Forest là baseline anomaly còn yếu tại điểm vận hành đã chọn

- Cross-day: recall 0,208%, precision 0,954%, FPR 4,253%.
- Infiltration: phát hiện 75% của 36 mẫu, nhưng không phát hiện DDoS.
- Isolation Forest đóng vai trò tín hiệu bổ sung cần kiểm chứng. Không chứng minh có thể thay thế classifier.
- Phân biệt hiệu quả trên một lớp ít mẫu với hiệu quả toàn tập.

Nguồn: `attack_detection/metrics_summary.csv`, `per_attack_recall.csv`.

## Phụ lục B. Nhãn đáng nghi giới hạn cách diễn giải chất lượng model

- EDA có bằng chứng các flow quét cổng nhưng mang nhãn BENIGN.
- Một thử nghiệm riêng của nhóm dùng 1 triệu dòng, 64 feature, nhãn hiệu chỉnh theo giả thuyết.
- RF train/chấm nhãn gốc: recall khoảng 0,998. Giữ model, chấm theo nhãn hiệu chỉnh: khoảng 0,833.
- Đây là sensitivity analysis theo nhãn do nhóm hiệu chỉnh, không phải ground truth đã xác nhận hoặc kết quả của baseline v2.

**Insight:** metric phụ thuộc nhãn đánh giá. Không dùng con số “112.000 flow sai nhãn” như số ground truth đã được xác minh độc lập.

Hình: `reports/eda/task2/figures/f2_10_label_suspects.png`. Nguồn: `reports/eda/eda_final_insights.md`, `reports/eda/task4/label_impact.json`.

## Phụ lục C. Lựa chọn biểu đồ và thang đo

| Dữ liệu | Biểu đồ | Lý do |
|---|---|---|
| Attack có lớp hiếm | Bar ngang, thang log | Hiển thị cả lớp lớn và nhỏ |
| Chuỗi thời gian | Line chart theo từng ngày | Tránh nối qua khoảng không thu thập |
| Giờ × ngày | Heatmap | Nhận diện lịch hoạt động |
| Feature lệch phải | Histogram log, boxplot | Giảm ảnh hưởng cực trị |
| Model × split | Grouped bar hoặc bảng | So sánh cùng metric |
| Recall từng attack | Bar có ghi n_test | Không che điểm mù bởi số tổng |

Giữ màu benign/attack nhất quán. Đơn vị phải ghi rõ: flow, packet, byte, µs hoặc phút. Thống kê rate trung bình của các flow khác với tổng byte chia độ dài bucket.

## Phụ lục D. Các câu hỏi phản biện nên chuẩn bị

**Vì sao không dùng accuracy làm chỉ số chính?** Mất cân bằng lớp cho phép baseline đoán benign đạt accuracy cao nhưng recall attack bằng 0.

**RF hay CatBoost tốt hơn?** RF tốt hơn về recall tại ngưỡng đang chọn. CatBoost có PR-AUC và precision cao hơn, FPR thấp hơn. Cần cùng ngân sách FPR để so sánh công bằng hơn.

**Có chứng minh leakage không?** Chưa. Group split và loại metadata giảm một số nguy cơ. Chênh lệch split còn phụ thuộc loại tấn công, phân bố dữ liệu và cách hiệu chỉnh ngưỡng.

**Vì sao 2,83 triệu và 2,23 triệu cùng tồn tại?** Đây là hai tập theo hai mục đích. ML loại trùng theo feature+target, khác quy tắc trùng toàn dòng raw.

**Có realtime hoặc chặn tấn công không?** Phiên bản hiện tại xử lý lịch sử và hiển thị artifact ML. Chưa có collector, inference service hoặc enforcement.

**Chín view có chứng minh mọi query đúng không?** Validator so sánh các tổng bảo toàn. Cần kiểm tra bổ sung ở từng bucket, filter và percentile.

**Đã chứng minh tổng quát ra mạng thật chưa?** Chưa. Train/test vẫn trong một testbed CIC-IDS2017. Cần dữ liệu ngoài miền và kiểm chứng vận hành.

## Phụ lục E. Nguồn để dựng slide và tái kiểm tra

| Nội dung | Nguồn trong repo |
|---|---|
| Data contract, cleaning | `configs/dataset_config.yaml`, `reports/cleaning_log.json` |
| Schema 89 cột | `reports/data_dictionary.md` |
| Sample thực tế | `data/processed/clean_cicids2017.parquet`, chọn cột như slide 4 |
| EDA và biểu đồ | `reports/eda/eda_final_insights.md`, `reports/eda/task1/`, `reports/eda/task2/` |
| Kiến trúc database | `database/schema.sql`, `database/sql/`, `database/import_data.py` |
| Kiến trúc dashboard | `dashboard/server.py`, `dashboard/app.js` |
| Metric và confusion | `attack_detection/metrics_summary.csv` |
| Recall từng attack | `attack_detection/per_attack_recall.csv` |
| Cỡ mẫu và phân bố split | `attack_detection/split_summary.csv`, `split_composition.csv` |
| Protocol và group split thực tế | `notebooks/notebook7704ce1ddf.ipynb` |
| Manifest, ngưỡng | `attack_detection/run_manifest.json`, `registry.json` |

Kiểm tra nhất quán trước khi trình chiếu: metric mới ngày 08/11/2026, không dùng RF cũ 99,83%/28%; slide traffic dùng 2.830.540 dòng, slide ML dùng 2.234.367 dòng; số lượng dòng train pool khác số lượng fit tối đa 600.000. Kết quả EDA là số liệu của toàn Parquet và có thể được làm tròn.
