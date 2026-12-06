BO SUNG DATA LINEAGE VAO TAI LIEU GOC

1. Slide (Beamer)
   - Tai lineage-slide-frame.tex va figures/data_lineage.png len Overleaf.
   - Chen \input{lineage-slide-frame.tex} sau slide demo Detection Engineering /
     Data Health, truoc slide Kiem thu va danh gia he thong.
   - Phan frame su dung theme cua slide goc, khong phai tai lieu doc lap.
   - Cap nhat so man hinh trong ket luan tu 7 thanh 8.
   - Giu nguyen bang thanh vien; slide moi ghi ro ba phan viec bo sung.

2. Bao cao
   - Tai sections/data_lineage.tex va assets/data_lineage.png len Overleaf.
   - Chen \input{sections/data_lineage.tex} vao chuong dashboard/truc quan hoa.
   - Can goi graphicx. Day la subsection, khong phai tai lieu doc lap.
   - Cap nhat cac cho tong hop so man hinh tu 7 thanh 8 neu co.

3. Cac ban PDF da ghep
   - slide-lineage.pdf: 27 trang, dua tren slide.pdf 26 trang moi cung cap.
   - bao-cao-lineage.pdf: 39 trang, giu nguyen main (6).pdf 37 trang va them
     hai trang phu luc. Chua chen lai vao chuong goc vi chua co nguon .tex day du.

4. Pham vi ky thuat
   Lineage khai bao cho 3 KPI va bieu do theo gio. Dashboard dang doc Parquet;
   SQL trong giao dien la cong thuc tuong duong, khong phai SQL da thuc thi.
   Khong tu phan tich toan bo SQL/Python, khong truy tung ban ghi ve CSV.

5. Phan cong
   Nam: database/metric_catalog.py, metadata va API trong dashboard/server.py.
   Vu: dashboard/lineage_visuals.js, dashboard/lineage.css.
   Anh: dashboard/lineage.js, tich hop navigation/bo loc/xuat JSON trong dashboard.

   Day la phan chia san pham, khong phai xac nhan tac gia cua commit.
