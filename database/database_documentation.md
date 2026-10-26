# Tài liệu Database và Data Pipeline

## 1. Mục đích và phạm vi

Module này tiếp nhận bộ dữ liệu network flow đã được tiền xử lý, lưu trữ tập
trung trong PostgreSQL và cung cấp các truy vấn SQL cho những module phân tích
phía sau. Module không đọc hoặc làm sạch dữ liệu raw. Nguồn dữ liệu đầu vào
chính thức là `data/processed/clean_cicids2017.parquet`, do module
Preprocessing tạo ra.

Phạm vi bao gồm thiết kế lược đồ quan hệ, nạp dữ liệu theo lô, kiểm tra hợp
đồng dữ liệu đầu vào, bảo đảm tính toàn vẹn giao dịch, chống nạp trùng khi
chạy lại và cung cấp truy vấn phục vụ phân tích. Module không triển khai thuật
toán traffic modeling, mô hình machine learning hoặc giao diện dashboard.

## 2. Kiến trúc luồng dữ liệu

```text
8 tệp CSV raw của CIC-IDS2017
        -> Profiling và Cleaning
        -> data/processed/clean_cicids2017.parquet (2.830.540 dòng, 89 cột)
        -> database/import_data.py (nạp theo batch trong một transaction)
        -> PostgreSQL: public.traffic_flows
        -> Truy vấn cho các module phân tích, ML và Dashboard
```

Tệp CSV mẫu trong `data/sample/` phục vụ kiểm tra nhanh và trao đổi schema.
Để nạp toàn bộ dữ liệu, sử dụng Parquet trong `data/processed/`.

## 3. Thiết kế lược đồ dữ liệu

Bảng `public.traffic_flows` lưu toàn bộ 89 trường của processed dataset, đồng
thời bổ sung hai trường phục vụ quản trị dữ liệu:

| Trường | Kiểu dữ liệu | Vai trò |
|---|---|---|
| `flow_record_id` | `BIGINT GENERATED ALWAYS AS IDENTITY` | Khóa chính thay thế do PostgreSQL sinh tự động. |
| `record_hash` | `CHAR(64)` | Giá trị SHA-256 do importer tính từ bản ghi đã chuẩn hóa; có ràng buộc `UNIQUE` để hỗ trợ nạp lặp an toàn. |

Trường `flow_id` của CIC-IDS2017 vẫn được lưu để truy xuất nguồn, nhưng không
được dùng làm khóa chính vì giá trị này không duy nhất trong tập dữ liệu.

Tên 89 cột nguồn được chuẩn hóa theo quy ước `snake_case`. Các kiểu dữ liệu
chính:

- `source_ip`, `destination_ip`: `TEXT` để bảo toàn địa chỉ IP dạng chuỗi.
- Các cổng và `protocol`: kiểu số nguyên.
- Các feature nguyên: `BIGINT`; feature có phần thập phân: `DOUBLE PRECISION`.
- `timestamp`: `TIMESTAMP WITHOUT TIME ZONE` vì processed dataset không xác
  nhận múi giờ.
- `capture_day`: `DATE`; các trường nhãn và thông tin provenance: `TEXT`.
- `label_binary`: số nguyên bị ràng buộc chỉ nhận giá trị `0` hoặc `1`.

Các feature có thể nhận `NULL`. Bước cleaning chuyển giá trị vô cực trong dữ
liệu nguồn thành `NULL`; những giá trị âm hoặc bất thường khác được giữ lại và
ghi nhận theo quy tắc preprocessing, không tự ý loại bỏ tại tầng database.

Các chỉ mục B-tree được tạo trên `timestamp`, tổ hợp
`(label_binary, timestamp)`, `attack_type`, `protocol`, `source_ip` và
`destination_ip` để hỗ trợ truy vấn thời gian, thống kê nhãn, giao thức và địa
chỉ IP.

`schema.sql` có thể chạy lặp để tạo bảng hoặc chỉ mục còn thiếu. Tuy nhiên,
`CREATE TABLE IF NOT EXISTS` không thực hiện migration khi định nghĩa một bảng
đã tồn tại thay đổi; thay đổi schema cần có migration phù hợp.

## 4. Cài đặt PostgreSQL trên Windows

Cài PostgreSQL 18 và xác nhận service đang chạy. Nếu `psql` chưa có trong
`PATH`, gọi executable bằng đường dẫn đầy đủ trong PowerShell:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" --version
```

Tạo database cho project một lần (bỏ qua nếu database đã tồn tại):

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h 127.0.0.1 -d postgres -c "CREATE DATABASE network_traffic;"
```

Từ thư mục gốc repository, khởi tạo bảng và chỉ mục:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h 127.0.0.1 -d network_traffic -f "database\schema.sql"
```

Kiểm tra cấu trúc bảng:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h 127.0.0.1 -d network_traffic -c "\d public.traffic_flows"
```

## 5. Cấu hình kết nối Python

Cài các thư viện phụ thuộc tại thư mục gốc repository:

```powershell
python -m pip install -r requirements.txt
```

Tạo tệp cấu hình cục bộ từ template và mở để khai báo thông tin kết nối:

```powershell
Copy-Item .env.example .env
notepad .env
```

Khai báo `DATABASE_URL` trong `.env`, ví dụ:

```text
DATABASE_URL=postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/network_traffic
```

Nếu mật khẩu chứa ký tự dành riêng trong URL, cần percent-encode ký tự đó.
Tệp `.env` được loại trừ khỏi Git; không commit hoặc chia sẻ tệp này và không
đưa mật khẩu thật vào mã nguồn.

## 6. Kiểm tra và nạp dữ liệu

Chạy kiểm tra toàn bộ dữ liệu mà không ghi vào database:

```powershell
python database\import_data.py --input data\processed\clean_cicids2017.parquet --dry-run
```

Sau khi dry-run thành công, thực hiện import:

```powershell
python database\import_data.py --input data\processed\clean_cicids2017.parquet
```

Importer đối chiếu tập cột nguồn với schema của bảng đích, kiểm tra các trường
bắt buộc và đọc Parquet hoặc CSV theo batch. Kích thước batch mặc định là
10.000 dòng và có thể đổi bằng `--batch-size`.

Toàn bộ một lần chạy nằm trong một transaction: nếu phát sinh lỗi, transaction
bị rollback. Bản ghi không hợp lệ làm import dừng; importer không âm thầm bỏ
qua. Mệnh đề `ON CONFLICT (record_hash) DO NOTHING` hỗ trợ idempotency: chạy
lại cùng dữ liệu sẽ không tạo thêm bản ghi trùng theo khóa hash.

Kiểm tra số dòng và tính đầy đủ của hai trường IP:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h 127.0.0.1 -d network_traffic -P pager=off -c "SELECT COUNT(*) AS total_flows, COUNT(*) FILTER (WHERE source_ip IS NULL OR destination_ip IS NULL) AS rows_missing_ip FROM public.traffic_flows;"
```

Kết quả đã xác minh trên môi trường project: `total_flows = 2.830.540` và
`rows_missing_ip = 0`. Phân bố nhãn gồm 15 lớp và có tổng số dòng bằng
2.830.540. Chạy lại importer cho kết quả `inserted = 0`, xác nhận cơ chế nạp
lặp không tạo thêm dòng.

## 7. Truy vấn phân tích

Các truy vấn mẫu nằm trong `database/queries.sql`. Tệp bao gồm tổng số flow,
tổng packet/byte, phân bố theo nhãn và protocol, thống kê feature, tần suất
địa chỉ IP, tổng hợp time-series theo phút, tập feature/label phục vụ attack
detection và truy vấn kiểm tra chất lượng dữ liệu.

Có thể mở tệp trong pgAdmin hoặc thực thi từ thư mục gốc repository:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h 127.0.0.1 -d network_traffic -P pager=off -f "database\queries.sql"
```

Các module downstream có thể truy vấn trực tiếp `public.traffic_flows`; không
cần đọc hoặc tiền xử lý lại raw CSV. Tập feature thực tế dùng cho mô hình cần
được thống nhất với thành viên phụ trách Attack Detection.

## 8. Kiểm thử

Chạy unit test của importer từ thư mục gốc repository:

```powershell
python -m unittest discover -s tests -v
```

Sáu unit test hiện có kiểm tra việc chuẩn bị bản ghi, schema cột thiếu/thừa,
trường bắt buộc và tính ổn định của `record_hash`. Các kiểm tra vận hành đã
thực hiện trên PostgreSQL gồm kết nối, tạo schema, import đầy đủ, đối chiếu số
dòng, phân bố nhãn và chạy lại để xác nhận idempotency.

Kiểm thử rollback trên một database riêng (không tác động `network_traffic`):

```powershell
python tests\postgres_rollback_check.py
```

Script sử dụng thông tin kết nối trong `.env`, tạo `network_traffic_test` nếu
chưa tồn tại, khởi tạo schema và từ chối chạy nếu bảng test đã có dữ liệu.
Script nạp một batch hợp lệ trước, sau đó cố ý đưa vào batch có `source_ip`
NULL để kích hoạt lỗi. Kết quả đạt yêu cầu khi importer báo lỗi dự kiến và
bảng test vẫn có 0 dòng. Database test rỗng được giữ lại để kiểm tra; script
không xóa database đó.

## 9. Giả định và giới hạn

- Schema database phụ thuộc processed Parquet hiện tại. Khi data contract thay
  đổi, cần cập nhật đồng bộ `schema.sql`, importer, truy vấn và tài liệu này.
- `flow_id` không duy nhất; `flow_record_id` là surrogate key của database.
- Timestamp không mang thông tin múi giờ. Phân tích theo thời gian cần tuân
  thủ quy tắc hiệu chỉnh đồng hồ và các giới hạn đã ghi trong tài liệu
  preprocessing.
- Tên feature được giữ nguyên sau chuẩn hóa; tài liệu này không tự xác nhận
  đơn vị vật lý của duration hoặc rate ngoài định nghĩa của nguồn CIC-IDS2017.
- `record_hash` dùng để chống nạp trùng các bản ghi processed có biểu diễn
  canonical tương đương. Hash không khẳng định rằng các flow có feature giống
  nhau luôn là cùng một sự kiện mạng; quy tắc loại duplicate của dataset thuộc
  module preprocessing.
- Kết quả kiểm tra trong tài liệu chỉ phản ánh những lệnh đã chạy và quan sát
  được; không thay thế việc kiểm tra lại sau mỗi lần thay đổi dữ liệu hoặc
  schema.
