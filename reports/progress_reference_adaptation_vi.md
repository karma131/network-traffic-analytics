# Điều chỉnh báo cáo tiến độ FlowLens theo mẫu nhóm 8

Đã đọc toàn bộ 18 trang và xem bố cục PDF tham khảo. Tài liệu này đề xuất bố cục mới sau khi tham khảo, dùng làm dàn ý ưu tiên khi dựng slide. Bản `progress_slide_content_vi.md` cung cấp dữ liệu mẫu, lời dẫn và ví dụ chi tiết để lấy nội dung.

## Những điểm nên học từ mẫu

- Trang 2 xác định trọng tâm học phần trước khi đi sâu vào kỹ thuật. Với FlowLens, nêu rõ trọng tâm là quản trị dữ liệu và trực quan hóa, ML là phần đánh giá bổ sung.
- Trang 3 làm rõ tiến độ theo phân hệ và đầu ra. FlowLens nên có một slide tương tự, ghi “đã triển khai / đang kiểm tra / tiếp theo”, không tự gán tỷ lệ hoàn thành.
- Các trang 4–16 nối phương pháp với sản phẩm cụ thể. Mỗi phần của FlowLens nên cho thấy đầu vào, xử lý và đầu ra, kèm một minh họa.
- Trang 15 dùng biểu đồ để diễn giải một tình huống. Đây là cách phù hợp nhất để học: người nói chỉ vào bằng chứng rồi giải thích ý nghĩa.
- Trang 17–18 có bằng chứng kiểm tra và kế hoạch tiếp theo. FlowLens giữ hai ý này nhưng gộp ngắn để ưu tiên giải thích hệ thống.

Các câu chỉ đạo nằm trong PDF là nội dung tham khảo của nhóm khác, không phải yêu cầu mới áp dụng cho project. Không chuyển công nghệ, benchmark, số test hoặc cam kết của họ sang bài của mình.

## Những điểm cần điều chỉnh cho người nghe

- Mẫu dùng nhiều trang hai cột, các khối tiêu đề xanh và bảng tiến độ. Có thể học tính nhất quán, nhưng giảm chữ trong từng khối.
- Nhiều trang lặp lại lệnh terminal và đường dẫn sản phẩm. FlowLens đưa chúng xuống phụ lục, dùng màn hình hoặc hình đầu ra trên slide chính.
- Một số biểu đồ của mẫu nhỏ so với khối chữ. Slide EDA của FlowLens nên dành khoảng hai phần ba diện tích cho biểu đồ.
- Mẫu mô tả chi tiết chuyên môn từng người. FlowLens trước hết giải thích toàn hệ thống rồi mới dùng bảng phân công nếu cần.
- Các mệnh đề khẳng định tuyệt đối cần có bằng chứng và phạm vi. Dùng “kết quả bước đầu trên dataset” khi trình bày model.

## Dàn ý đề xuất: 11 slide trong khoảng 13 phút

### 1. Bài toán và người dùng, 1 phút

**Tiêu đề:** FlowLens hỗ trợ hiểu lưu lượng mạng và tìm hành vi cần điều tra.

Đặt tình huống: traffic tăng mạnh, người phân tích chưa biết do truyền dữ liệu bình thường hay tấn công. Hệ thống giúp xác định thời điểm, các kết nối liên quan và đặc điểm của chúng.

**Hình:** dashboard tổng quan. Trình bày tên đề tài, nhóm và học phần gọn trong phần mở đầu, tránh một trang bìa quá dài.

### 2. Đầu vào, đầu ra và giá trị của hệ thống, 1 phút

| Đầu vào | Hệ thống thực hiện | Người dùng nhận được |
|---|---|---|
| Các bản ghi network flow | Làm sạch, tổng hợp, phân tích | Biểu đồ thời gian và thống kê |
| Thông tin IP, cổng, giao thức | Liên kết và lọc các góc nhìn | Những kết nối cần xem kỹ |
| Đặc trưng flow và nhãn | Đánh giá mô hình offline | Hiểu khả năng phát hiện và điểm mù |

**Câu chốt:** hệ thống hỗ trợ kiểm tra và diễn giải dữ liệu lịch sử. Chưa thu thập realtime hoặc chặn tấn công.

### 3. Tiến độ và sản phẩm đã có, 45 giây

| Phân hệ | Đầu ra hiện có | Trạng thái cần nêu |
|---|---|---|
| Data preparation | Parquet, dictionary, quality report | Đã triển khai |
| Database | Schema, importer, query, aggregate | Đã có code, tổng hợp bằng chứng chạy |
| EDA | Bộ biểu đồ, báo cáo insight | Đã có kết quả bước đầu |
| ML | Metric, recall theo lớp, registry | Đã cập nhật baseline |
| Dashboard | Các màn hình và tương tác | Đã tích hợp, tiếp tục kiểm tra UI |

**Bố cục học từ trang 3 của mẫu:** bảng ngắn để thấy toàn cảnh. Không cần KPI số test hoặc phần trăm hoàn thành ở đầu bài.

### 4. Một dòng dữ liệu mô tả điều gì?, 90 giây

Dùng ba dòng dữ liệu thật trong bản nội dung chi tiết. Chỉ giữ thời gian, IP nguồn/đích, cổng và nhãn.

Giải thích flow là bản ghi thống kê trao đổi mạng. Nêu thêm duration, packet và byte bằng một chú thích, không hiển thị hàng chục cột.

**Câu chốt:** một cột riêng lẻ chưa đủ giải thích hành vi. Nhãn trên bảng là nhãn dataset.

### 5. Từ CSV thô đến dữ liệu có thể phân tích, 1 phút

Bố cục hai cột: bên trái vấn đề đầu vào, bên phải cách xử lý và đầu ra.

- Dòng rỗng/trùng: loại theo quy tắc.
- Tên cột/kiểu dữ liệu: chuẩn hóa.
- Timestamp: kiểm tra cách diễn giải giờ.
- Missing/Inf: xử lý có ghi log.

**Câu chốt:** chuẩn hóa dữ liệu giúp biểu đồ có ý nghĩa và các module dùng cùng schema. Có thể nêu ví dụ timestamp sai làm traffic rơi sai giờ, không cần đưa số dòng hiệu chỉnh.

### 6. Kiến trúc hệ thống và đường đi của dữ liệu, 90 giây

Dùng sơ đồ trong bản nội dung chi tiết. Nhấn rõ:

1. Raw qua cleaning tạo Parquet chuẩn.
2. Database, EDA và ML dùng chung nguồn dữ liệu này.
3. Dashboard nhận dữ liệu qua Python API, đọc Parquet và kết quả ML đã xuất.

**Câu chốt:** PostgreSQL hiện là nhánh quản trị/truy vấn riêng, chưa nằm trên đường request dashboard. Không vẽ mọi thành phần thành một chuỗi bắt buộc nếu code thực tế không chạy như vậy.

### 7. Biểu đồ thời gian chỉ ra vùng cần điều tra, 90 giây

**Hình lớn:** timeline hoặc heatmap lưu lượng theo ngày/giờ.

Trình bày đúng thứ tự: trục/màu biểu thị gì, vùng nào nổi bật, người dùng cần kiểm tra gì tiếp.

**Insight:** đỉnh dung lượng có thể đến từ hoạt động mang nhãn benign.

**Từ đó:** hệ thống cần cho chọn thời gian rồi khám phá cặp IP và nhóm flow liên quan.

### 8. Phân tích sâu hơn giúp giải thích vùng bất thường, 90 giây

**Hình lớn:** top port/IP hoặc duration theo loại attack. Chỉ chọn một hình.

**Insight:** số kết nối, dung lượng và thời lượng phản ánh các hành vi khác nhau. Theo dõi volume đơn thuần có thể bỏ sót tấn công ít gây tăng traffic.

**Từ đó:** kết hợp bộ lọc, chi tiết flow và đặc trưng thống kê thay vì kết luận từ một đỉnh biểu đồ. Địa chỉ nổi bật không tự xác định máy attacker gốc.

### 9. Đánh giá model cho thấy cả khả năng phát hiện và giới hạn, 75 giây

Chỉ dùng một bảng nhỏ hoặc một hình so sánh. Giải thích recall là bắt được attack, FPR là báo nhầm benign.

- Thay ngày kiểm tra làm kết quả thay đổi.
- RF có recall cao hơn tại ngưỡng đang dùng, CatBoost có FPR thấp hơn.
- Model vẫn có loại attack bị bỏ sót, ví dụ Bot.

**Câu chốt:** đây là kết quả bước đầu để phân tích và lựa chọn model. Không dành nhiều thời gian cho thuật toán hay bảng metric đầy đủ.

### 10. Người dùng khám phá từ tổng quan đến flow, 1 phút

Một ảnh dashboard hoặc demo rất ngắn: chọn thời gian, lọc IP/nhãn, mở flow.

Nói rõ các biểu đồ cập nhật theo bộ lọc, tab model hiển thị kết quả offline và có phạm vi đánh giá riêng.

**Câu chốt:** sản phẩm hiện tại đã thể hiện luồng sử dụng mà bài trình bày vừa mô tả.

### 11. Những phần cần hoàn thiện tiếp, 1 phút

| Công việc | Mục đích |
|---|---|
| Kiểm tra chất lượng và phạm vi dữ liệu | Diễn giải số liệu nhất quán |
| Rà soát validation và lớp bị bỏ sót | Có cơ sở chọn model |
| Kiểm tra UI, filter và export | Demo ổn định |
| Tổng hợp kiểm chứng database/query | Chứng minh phần quản trị dữ liệu |

Kết thúc bằng điều nhóm cần góp ý: cách đánh giá theo thời gian, mức độ chi tiết của dashboard hoặc phạm vi công việc tiếp theo. Không tự đặt lịch hoặc phân công chưa được nhóm thống nhất.

## Phân bổ thời gian

Tổng khoảng 13 phút. Nếu 15 phút bao gồm hỏi đáp, giữ nội dung chính trong 12–13 phút. Nếu cần 10 phút, rút mỗi slide 4–9 khoảng 30 giây.

## Checklist trước khi dựng slide

- Có giải thích bài toán trước khi giới thiệu công nghệ.
- Có dữ liệu thật và giải thích được ý nghĩa một dòng.
- Mỗi biểu đồ có câu nhận xét và hệ quả cho thiết kế/phân tích.
- Kiến trúc thể hiện đúng đường đọc dữ liệu của dashboard.
- Có slide tiến độ và kế hoạch, không chỉ giới thiệu sản phẩm.
- Có ảnh/bằng chứng đầu ra, không dùng danh sách file thay cho sản phẩm.
- Không dùng số liệu hoặc công nghệ của nhóm tham khảo làm kết quả của nhóm mình.
