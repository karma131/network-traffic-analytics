# Sườn báo cáo LaTeX

`main.tex` chứa trang bìa, mục lục đã chốt, các đề mục trống và bảng phân công 7 thành viên. Phần 5 (Trực quan hóa dữ liệu) đã có nội dung; các phần còn lại chưa có nội dung báo cáo.

## Biên dịch

Trên Overleaf: tải toàn bộ thư mục này (gồm `assets/`), chọn `main.tex` làm tài liệu chính và compiler **XeLaTeX**.

Trên máy có TeX Live hoặc MiKTeX, chạy từ thư mục này:

```powershell
xelatex main.tex
xelatex main.tex
```

Hoặc dùng Tectonic:

```powershell
tectonic main.tex
```

Điền thông tin học phần, lớp, giảng viên, số nhóm, thời gian và 7 thành viên trong khối thông tin đầu `main.tex`. Tên thành viên được dùng chung cho trang bìa và bảng phân công. Viết nội dung dưới từng comment tương ứng; mục lục và số trang cập nhật khi biên dịch.

Logo trong `assets/hust-logo.png` được trích từ trang bìa PDF mẫu do người dùng cung cấp. Bố cục dùng A4, phông Times, tiêu đề xanh, đầu trang tên học phần/số nhóm và số trang ở giữa chân trang. Thông tin học phần và tên đề tài là giá trị tạm, có thể thay trong khối thông tin.
