# Báo cáo tiến độ FlowLens: giải thích bài toán và cách hệ thống hoạt động

Bản nội dung điều chỉnh theo yêu cầu giảng viên. 10 slide, khoảng 12–13 phút. Mục tiêu là giúp người nghe hiểu hệ thống, dùng dữ liệu và biểu đồ để dẫn tới nhận xét. Số liệu chi tiết để phụ lục.

## Slide 1. FlowLens hỗ trợ phân tích lưu lượng và dấu hiệu tấn công mạng

**Trên slide**
- Lưu lượng mạng gồm nhiều kết nối xảy ra liên tục giữa các thiết bị.
- Người phân tích cần biết lúc nào có thay đổi, kết nối nào liên quan và hành vi nào cần điều tra.
- FlowLens tổ chức dữ liệu lịch sử thành biểu đồ, bộ lọc và kết quả đánh giá mô hình.

**Hình:** một ảnh tổng quan dashboard đủ lớn, không chèn nhiều ảnh nhỏ.

**Lời nói gợi ý:** “Project của nhóm giải quyết bài toán phân tích lưu lượng mạng. Từ dữ liệu của nhiều kết nối, nhóm muốn giúp người dùng hiểu mạng hoạt động thế nào và xác định những hành vi cần xem xét thêm.”

**Người nghe cần hiểu:** hệ thống phục vụ ai và dùng để làm gì.

**Thời gian:** 45 giây.

## Slide 2. Vấn đề cần giải quyết: nhìn số tổng chưa biết điều gì đang xảy ra

**Trên slide**
| Vấn đề khi chỉ xem dữ liệu thô | Hệ thống hỗ trợ |
|---|---|
| Nhiều dòng dữ liệu, khó đọc từng kết nối | Tổng hợp và trực quan hóa |
| Thấy lưu lượng tăng nhưng chưa biết nguồn gốc | Lọc theo thời gian, IP, cổng và giao thức |
| Khó phân biệt hoạt động bình thường với dấu hiệu tấn công | Khám phá đặc trưng flow và đối chiếu nhãn |
| Chưa biết mô hình phát hiện tốt đến đâu | Xem đánh giá và các trường hợp bỏ sót/báo nhầm |

**Tình huống xuyên suốt:** “Một khoảng thời gian có lượng dữ liệu truyền tăng cao. Đó là truyền tải bình thường hay liên quan đến tấn công?”

**Lời nói gợi ý:** “Chỉ nhìn đỉnh biểu đồ, chúng ta chưa trả lời được. Cần xem thời điểm, cặp IP và đặc điểm các kết nối. Đây là quá trình hệ thống hỗ trợ.”

**Người nghe cần hiểu:** đầu ra là thông tin giúp kiểm tra và điều tra, không chỉ một biểu đồ đẹp.

**Thời gian:** 75 giây.

## Slide 3. Đầu vào là dữ liệu từng kết nối mạng

**Trên slide**
- Dùng CIC-IDS2017, dữ liệu lịch sử thu trong môi trường thử nghiệm có cả hoạt động bình thường và tấn công.
- Một dòng là một flow: bản ghi thống kê trao đổi mạng, không phải một packet riêng lẻ.
- Nhóm trường chính: thời gian, hai đầu kết nối, giao thức, thống kê truyền tải và nhãn.

**Bảng trích dữ liệu thật, chỉ giữ cột dễ hiểu**

| Thời điểm năm 2017 | IP nguồn | IP đích | Cổng đích | Nhãn dữ liệu |
|---|---|---|---|---|
| 03/07 08:55 | 8.254.250.126 | 192.168.10.5 | 49188 | Bình thường |
| 07/07 13:05 | 172.16.0.1 | 192.168.10.50 | 80 | Quét cổng |
| 07/07 15:56 | 172.16.0.1 | 192.168.10.50 | 80 | DDoS |

Thời gian rút gọn đến phút, nhãn dịch sang tiếng Việt để dễ đọc. Nguồn: `data/processed/clean_cicids2017.parquet`.

**Lời nói gợi ý:** “IP nguồn và IP đích cho biết hai đầu trao đổi. Cổng và giao thức mô tả cách kết nối. Ngoài các cột đang thấy, mỗi flow còn có thời lượng, số gói và dung lượng. Nhãn trong bảng do dataset cung cấp, không phải dashboard vừa dự đoán.”

**Nhận xét dẫn sang slide sau:** cùng cổng và IP vẫn có các nhãn khác nhau. Cần phân tích nhiều đặc trưng và nhiều dòng.

**Thời gian:** 90 giây.

## Slide 4. Dữ liệu cần được chuẩn hóa trước khi phân tích

**Trên slide**
| Vấn đề đầu vào | Cách xử lý | Ý nghĩa |
|---|---|---|
| Dòng rỗng, dòng trùng | Loại bỏ theo quy tắc | Tránh đếm sai |
| Tên cột, kiểu dữ liệu chưa đồng nhất | Chuẩn hóa schema | Các module dùng chung được |
| Timestamp có cách ghi dễ nhầm | Kiểm tra và hiệu chỉnh | Đặt traffic đúng thời điểm |
| Giá trị vô hạn hoặc thiếu | Chuẩn hóa missing và ghi báo cáo | Biết giới hạn khi tính toán |

**Đầu ra:** Parquet chuẩn, data dictionary và báo cáo chất lượng.

**Lời nói gợi ý:** “Nếu thời gian bị hiểu sai, đỉnh lưu lượng sẽ rơi sai giờ. Vì vậy nhóm không vẽ biểu đồ ngay từ CSV mà xây bước kiểm tra và chuẩn hóa trước.”

**Người nghe cần hiểu:** cleaning bảo đảm ý nghĩa của biểu đồ và giúp các thành viên dùng cùng dữ liệu.

**Thời gian:** 60 giây.

## Slide 5. Biểu đồ thời gian cho biết lúc nào cần xem kỹ

**Hình chính:** chọn một phần dễ đọc trong `reports/eda/task2/figures/f2_2_hour_heatmaps.png`, hoặc ảnh timeline của dashboard. Nếu dùng heatmap, giải thích hàng là ngày, cột là giờ và màu biểu thị đại lượng nào.

**Trên slide**
- Traffic thay đổi theo ngày và giờ.
- Đỉnh số kết nối có thể khác đỉnh dung lượng.
- Một số thời điểm có lượng truyền tải lớn nhưng mang nhãn bình thường.

**Cách trình bày:** chỉ vào một vùng nổi bật, mô tả điều nhìn thấy, rồi giải thích vì sao cần lọc tiếp theo IP và nhãn.

**Nhận xét:** “Lưu lượng tăng là tín hiệu để kiểm tra, chưa đủ kết luận tấn công.”

**Từ đó hệ thống làm gì?** Cho người dùng chọn thời gian và chuyển sang xem kết nối liên quan.

**Thời gian:** 90 giây.

## Slide 6. Phân tích theo IP, cổng và hành vi giúp giải thích vùng bất thường

**Hình chính:** `reports/eda/task2/figures/f2_7_top_ports.png` hoặc bảng top IP/port trong dashboard. Chỉ dùng một hình chính.

**Trên slide**
- IP nguồn/đích: những bên nào tham gia trao đổi?
- Cổng và giao thức: lưu lượng tập trung ở nhóm kết nối nào?
- Duration, packet và byte: các flow có đặc điểm gì?

**Ví dụ diễn giải:** “Nhiều kết nối rất ngắn tới nhiều cổng có thể là dấu hiệu cần xem xét quét cổng. Lượng byte lớn giữa một cặp IP cũng có thể là truyền dữ liệu bình thường.”

**Nhận xét:** kết hợp nhiều góc nhìn giúp đặt giả thuyết tốt hơn. Đây là gợi ý điều tra, không phải quy tắc đủ để khẳng định nhãn.

**Từ đó hệ thống làm gì?** Liên kết bộ lọc và cho mở flow cụ thể để kiểm tra. IP nổi bật không tự xác định máy tấn công gốc, đặc biệt khi có NAT/firewall.

**Lời dẫn sang ML:** “Các thống kê giúp giải thích hành vi. Nhóm tiếp tục đánh giá mô hình có thể khai thác những đặc trưng này để phân loại flow hay không.”

**Thời gian:** 90 giây.

## Slide 7. Mô hình hỗ trợ phân loại nhưng vẫn cần xem lỗi

**Sơ đồ nhỏ:** Đặc trưng flow → Điểm dự đoán → So với ngưỡng → Benign hoặc Attack.

**Trên slide**
- So sánh các mô hình học có giám sát và một baseline phát hiện bất thường.
- Đánh giá cả chia ngẫu nhiên theo nhóm flow và chia theo ngày.
- Kết quả cho thấy khả năng phát hiện giảm khi chuyển sang ngày khác.
- Có sự đánh đổi giữa bỏ sót tấn công và cảnh báo nhầm.

**Bảng dễ hiểu, không cần bảng metric dài**
| Câu hỏi đánh giá | Ý nghĩa |
|---|---|
| Bắt được bao nhiêu attack? | Recall |
| Bao nhiêu benign bị báo nhầm? | FPR |
| Những loại attack nào bị bỏ sót? | Recall theo từng loại |

**Một ví dụ đủ cụ thể:** RF có recall tổng tương đối cao nhưng vẫn bỏ sót Bot trong tập kiểm tra theo ngày. Để số chi tiết ở phụ lục.

**Nhận xét:** không chọn model chỉ từ một chỉ số tổng.

**Lời nói gợi ý:** “Hiện dashboard trình bày kết quả đánh giá đã lưu. Nhóm chưa triển khai dự đoán trực tiếp cho từng flow người dùng đang xem.”

**Thời gian:** 90 giây.

## Slide 8. Kiến trúc hệ thống nối dữ liệu với các màn hình khám phá

```mermaid
flowchart LR
    A[CSV nguồn] --> B[Kiểm tra và làm sạch]
    B --> C[Parquet chuẩn]
    C --> D[PostgreSQL và truy vấn tổng hợp]
    C --> E[EDA và biểu đồ]
    C --> F[Huấn luyện, đánh giá ML offline]
    C --> G[Python local API]
    F --> H[Kết quả model đã xuất]
    H --> G
    B --> Q[Báo cáo chất lượng]
    Q --> G
    G --> I[Dashboard trên trình duyệt]
```

**Cách giải thích trong 3 bước**
1. CSV đi qua kiểm tra và làm sạch, tạo bộ dữ liệu chuẩn.
2. Các nhánh database, EDA và ML dùng dữ liệu theo mục đích riêng.
3. Python API phục vụ dữ liệu lưu lượng và kết quả ML cho giao diện.

**Chú thích quan trọng:** dashboard hiện đọc Parquet trực tiếp. PostgreSQL là nhánh quản trị/truy vấn riêng, chưa nằm trên đường request của dashboard. Biểu đồ EDA là đầu ra phân tích, không phải ảnh mà API phải đọc để vẽ UI.

**Công nghệ ghi nhỏ dưới sơ đồ:** Python/pandas, Parquet, PostgreSQL, scikit-learn và các thư viện boosting, HTML/CSS/JavaScript.

**Người nghe cần hiểu:** thành phần nào nhận dữ liệu, xử lý gì và đưa kết quả cho ai.

**Thời gian:** 90 giây.

## Slide 9. Phiên bản hiện tại đã cho phép khám phá dữ liệu từ tổng quan đến flow

**Hình:** một ảnh dashboard có đánh dấu các vị trí chính.

**Trên slide**
- Chọn ngày hoặc thời gian cần xem.
- Lọc theo nhãn, giao thức và IP.
- Xem thống kê, kết nối liên quan và chi tiết flow.
- Mở tab model và chất lượng để hiểu giới hạn kết quả.

**Nếu demo:** chỉ thực hiện một luồng, chọn một khoảng thời gian, lọc một nhóm flow rồi mở chi tiết. Không đi qua mọi màn hình.

**Tiến độ ngắn:** pipeline, module truy vấn, EDA, kết quả model và dashboard local đã có. Nhóm đã tích hợp kết quả model mới và thực hiện kiểm tra backend/render cơ bản.

**Lời nói gợi ý:** “Đây là cách người dùng thực hiện quá trình mà các slide trước mô tả: phát hiện vùng đáng chú ý, thu hẹp phạm vi và kiểm tra bản ghi.”

**Thời gian:** 90 giây.

## Slide 10. Bước tiếp theo là kiểm chứng sâu hơn và hoàn thiện luồng sử dụng

**Trên slide**
| Đã có | Công việc tiếp theo |
|---|---|
| Dữ liệu chuẩn và báo cáo chất lượng | Rà soát các trường hợp nhãn hoặc giá trị đáng nghi |
| Phân tích và baseline ML | Phân tích lớp bị bỏ sót, cải thiện thiết kế validation |
| Dashboard tích hợp | Kiểm tra bộ lọc, export và kịch bản demo |
| Database/query modules | Tổng hợp bằng chứng chạy và đo hiệu năng phù hợp |

**Phạm vi hiện tại:** dữ liệu lịch sử, chưa thu thập realtime, chưa tự động chặn tấn công.

**Câu kết:** “Ở giai đoạn này, nhóm đã kết nối được dữ liệu, phân tích và giao diện. Công việc tiếp theo tập trung vào kiểm chứng kết quả và giúp người dùng diễn giải đúng những gì hệ thống hiển thị.”

**Thời gian:** 60 giây.

## Nguyên tắc dựng và trình bày

- Mỗi slide trả lời một câu hỏi, một hình chính, khoảng 3–4 ý ngắn.
- Với bảng dữ liệu: giải thích một dòng và vài cột, không đọc toàn bảng.
- Với biểu đồ: nói trục là gì, điều gì nổi bật, từ đó cần kiểm tra gì.
- Với kiến trúc: đi theo đường di chuyển của dữ liệu, không chỉ đọc tên công nghệ.
- Tránh bảng metric nhiều chữ số. Dùng số khi nó làm rõ một nhận xét.
- Gọi kết quả hiện tại là kết quả bước đầu và nêu việc cần kiểm chứng tiếp.
- Tập trung một tình huống xuyên suốt thay vì liệt kê mọi chức năng.

## Thời lượng

Tổng mục tiêu: 13 phút. Nếu cần 10 phút, rút slide 3, 5, 6, 7, 8 và 9 mỗi slide 30 giây. Nếu 15 phút gồm hỏi đáp, giữ phần nói khoảng 12–13 phút.

## Phụ lục: chỉ mở khi được hỏi

- Parquet traffic: 2.830.540 flow. Tập ML sau loại trùng: 2.234.367 flow, 66 feature.
- Random Forest cross-day: recall 87,29%, FPR 4,86%. CatBoost: recall 64,29%, FPR 1,71%.
- Bot trong cross-day test: 1.441 flow, RF không phát hiện được mẫu nào. DDoS chiếm 95,82% attack của tập test này.
- Cross-day validation ít mẫu attack, cần kiểm tra độ ổn định khi chọn ngưỡng.
- Export dùng tên `random_stratified`, nhưng notebook thực tế chia theo nhóm `flow_id`.
- Các số trên lấy từ `attack_detection/metrics_summary.csv`, `per_attack_recall.csv`, `split_composition.csv` và notebook mới.
- Biểu đồ và nhận xét EDA lấy từ `reports/eda/eda_final_insights.md`, `reports/eda/task1/` và `reports/eda/task2/`.
