# FlowLens — dashboard local theo thiết kế Stitch

Giao diện 6 màn hình, dùng bộ màu và bố cục của ZIP prototype. Nội dung minh họa
trong prototype đã thay bằng Parquet và kết quả đánh giá có sẵn trong repo.
Không cần PostgreSQL, file model `.joblib`, npm, Tailwind CDN hoặc Internet lúc demo.

## Khởi động

Chạy từ thư mục gốc repo bằng PowerShell:

```powershell
& .\.venv\Scripts\python.exe -X utf8 dashboard/server.py
```

Mở **http://127.0.0.1:8050**. Dừng bằng `Ctrl+C` trong terminal đang chạy server.
Đổi cổng bằng `--port 8051` nếu cổng 8050 đang được sử dụng.

Nếu chưa có môi trường hoặc dữ liệu:

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe preprocessing/download_data.py --source processed
```

Linux/macOS: thay `.venv\Scripts\python.exe` bằng `.venv/bin/python`.
Mở trực tiếp `index.html` bằng `file://` không kết nối được API.

## Các màn hình

| Màn hình | Tương tác và nội dung |
|---|---|
| Tổng quan | KPI, biểu đồ theo thời gian, donut nhãn, top attack và IP đích; chọn nhãn/IP để lọc |
| Lưu lượng | Flow/Packets/Bytes; tổng hợp phút/giờ/ngày; heatmap chọn giờ; protocol và forward/backward bytes |
| Phân tích tấn công | Chọn nhãn, phân bố theo ngày, top IP/port; bảng flow thật, sắp xếp, phân trang và mở chi tiết |
| Kết nối IP | Top 10/20/50 cặp có hướng; chọn node/cạnh, kéo nền, zoom; chuyển sang flow của cặp IP |
| Đánh giá mô hình | Chọn 6 model, so sánh random/time split; recall từng nhãn, confusion matrix và bảng metric |
| Chất lượng dữ liệu | Pipeline, số liệu trước/sau cleaning và chọn từng vấn đề để xem giải thích |

Các bộ lọc ngày, protocol, nhãn, IP và cửa sổ thời gian áp dụng đồng thời.
Top IP và số IP duy nhất được tính lại trực tiếp từ flow trong phạm vi đó;
không cộng các số đếm distinct từ các giờ.
Tab model và quality độc lập với bộ lọc flow; thanh bộ lọc được vô hiệu hóa và ghi rõ phạm vi.

Nút **Xuất CSV** xuất CSV theo bộ lọc: nhãn ở các trang tổng quan/tấn công,
timeline theo giờ ở trang lưu lượng, các cặp hiển thị ở trang kết nối IP,
metric ở trang mô hình và validation summary ở trang chất lượng.
Đây là báo cáo tổng hợp, không phải file export toàn bộ 2,83 triệu flow.
Các ghi chú kỹ thuật được thu gọn; mở “Về dữ liệu” khi cần xem cách diễn giải.

## Kịch bản demo khoảng 5 phút

1. **Tổng quan:** 2.830.540 flow, 19,70% attack. Chọn 05/07 rồi quay về toàn bộ 5 ngày.
2. **Lưu lượng:** chọn một ô heatmap, quan sát cửa sổ lọc và mở flow chi tiết.
   Xóa chip cửa sổ để quay lại. Kéo trên biểu đồ cũng tạo bộ lọc thời gian.
3. **Tấn công:** chọn PortScan, xem 158.930 flow; đổi sang TCP và xem cổng đích.
4. **Kết nối IP:** đặt lại bộ lọc, chọn node/cạnh, chọn “Xem flow liên quan”.
5. **Mô hình:** so sánh Random Forest random/time; recall giảm từ 99,65% xuống khoảng 87,29%.
6. **Chất lượng:** chọn vấn đề timestamp và missing để giải thích nguồn gốc dữ liệu.

## Nguồn và giới hạn

- `data/processed/clean_cicids2017.parquet`: nguồn mọi số liệu lưu lượng.
- `attack_detection/registry.json` và `attack_detection/evaluation_report.md`: metric, per-attack recall,
  confusion counts từ `attack_detection/metrics_summary.csv`; recall theo nhãn từ
  `attack_detection/per_attack_recall.csv`, số mẫu test từ `attack_detection/split_summary.csv`. Dashboard không train hay chạy inference model.
- `reports/cleaning_log.json`, tùy chọn `reports/eda/task1/summary.json`: chất lượng dữ liệu.
- `stitch-reference/`: 6 HTML/screenshot gốc và DESIGN.md để đối chiếu thiết kế.

Server chỉ lắng nghe `127.0.0.1`, dùng cho demo local. Dữ liệu được nạp vào RAM lúc
khởi động; thời gian tải và RAM phụ thuộc máy. Thống kê bộ lọc được cache tối đa 12 phạm vi.
Đây là dữ liệu lịch sử 2017, không realtime và không có bản đồ địa lý. Sơ đồ chỉ hiển thị
các cặp đứng đầu, có ghi tỷ lệ bao phủ; IP không tự xác định vai trò thiết bị/attacker.
Timestamp giữ nguyên giờ dataset, không gắn timezone. Biểu đồ tách các ngày thu thập.

## Kiểm tra

```powershell
node --check dashboard/app.js
& .\.venv\Scripts\python.exe -m unittest discover -s tests -p test_dashboard.py -v
```
