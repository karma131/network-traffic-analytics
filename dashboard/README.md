# FlowLens SOC — console giám sát an ninh mạng (dữ liệu lịch sử)

Giao diện sáng nền trắng kiểu SOC, thanh điều hướng bên trái, 7 màn hình. Dữ liệu là CIC-IDS2017 có nhãn,
phát lại như một luồng cảnh báo; đây không phải giám sát thời gian thực.
FlowLens mặc định đọc flow từ PostgreSQL. Kết quả đánh giá mô hình được đọc từ artifact đã lưu.

**Lớp SOC.** `soc.py` gom các flow có nhãn tấn công thành *incident* (cùng nhãn và IP nguồn, nghỉ quá
15 phút thì tách; 27 incident trên toàn bộ dữ liệu). Mỗi incident có mức độ (Critical/High/Medium/Low),
chiến thuật và kỹ thuật MITRE ATT&CK, vai trò tài sản và quy trình xử lý đề xuất. Mức độ lấy theo loại
tấn công, tăng một bậc khi từ 50.000 flow và giảm một bậc khi dưới 10 flow; ATT&CK và quy trình do nhóm gán
theo luật trong `soc.py`, không phải đầu ra mô hình. Trạng thái, checklist và ghi chú của analyst lưu
trong `localStorage` của trình duyệt.

## Khởi động

Chạy từ thư mục gốc repo bằng PowerShell:

Thiết lập `DATABASE_URL` trong `.env` và nạp dữ liệu vào `public.traffic_flows`
theo [hướng dẫn Task 5–8](../docs/project_guide_task_01_12.md). Server đọc 16 cột
từ bảng khi khởi động, sau đó lọc và tổng hợp bằng Python. Khởi động lại server
để đọc dữ liệu mới sau một lần import.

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

Có thể chạy bằng tệp Parquet trực tiếp để demo offline:

```powershell
& .\.venv\Scripts\python.exe -X utf8 dashboard/server.py --source parquet
```

Linux/macOS: thay `.venv\Scripts\python.exe` bằng `.venv/bin/python`.
Mở trực tiếp `index.html` bằng `file://` không kết nối được API.

## Các màn hình

| Màn hình | Tương tác và nội dung |
|---|---|
| Command Center | KPI incident theo mức độ, lưu lượng, dòng thời gian incident, luồng cảnh báo phát lại, kill chain ATT&CK, nguồn/đích hàng đầu, tình trạng phát hiện |
| Alert Queue | Hàng đợi incident: lọc mức độ/trạng thái, sắp xếp, ngăn chi tiết với ATT&CK, biểu đồ theo phút, quy trình, ghi chú; chuyển sang Threat Hunting đúng flow của incident |
| Network Traffic | Flow/Packets/Bytes; tổng hợp phút/giờ/ngày; heatmap chọn giờ; protocol và forward/backward bytes |
| Threat Hunting | Chọn nhãn, phân bố theo ngày, top IP/port; bảng flow thật, sắp xếp, phân trang và mở chi tiết |
| Asset Graph | Top 10/20/50 cặp có hướng; chọn node/cạnh, kéo nền, zoom; chuyển sang flow của cặp IP |
| Detection Engineering | Chọn 6 model, so sánh random/time split; recall từng nhãn, confusion matrix và bảng metric |
| Data Health | Pipeline, số liệu trước/sau cleaning và chọn từng vấn đề để xem giải thích |

Các bộ lọc ngày, protocol, nhãn, IP và cửa sổ thời gian áp dụng đồng thời.
Top IP và số IP duy nhất được tính lại trực tiếp từ flow trong phạm vi đó;
không cộng các số đếm distinct từ các giờ.
Command Center và Alert Queue dùng ngày, cửa sổ thời gian, nhãn và IP (bỏ qua protocol). Tab model và quality độc lập với bộ lọc flow; thanh bộ lọc được vô hiệu hóa và ghi rõ phạm vi.

Nút **Xuất CSV** xuất CSV theo bộ lọc: nhãn ở các trang tổng quan/tấn công,
timeline theo giờ ở trang lưu lượng, các cặp hiển thị ở trang kết nối IP,
metric ở trang mô hình và validation summary ở trang chất lượng.
Đây là báo cáo tổng hợp, không phải file export toàn bộ 2,83 triệu flow.
Các ghi chú kỹ thuật được thu gọn; mở “Về dữ liệu” khi cần xem cách diễn giải.

## Kịch bản demo khoảng 5 phút

1. **Command Center:** 27 incident (6 Critical, 12 High), mức đe dọa CRITICAL. Bấm ▶ ở Luồng cảnh báo để phát lại theo thời gian; chọn 05/07 để xem ngày DoS.
2. **Alert Queue:** mở INC-0006 (DoS Hulk, 231.072 flow), đổi trạng thái sang Đang điều tra, tick quy trình, chọn “Điều tra flow gốc”.
3. **Network Traffic:** chọn một ô heatmap, quan sát cửa sổ lọc và mở flow chi tiết.
   Xóa chip cửa sổ để quay lại. Kéo trên biểu đồ cũng tạo bộ lọc thời gian.
4. **Threat Hunting:** chọn PortScan, xem 158.930 flow; đổi sang TCP và xem cổng đích.
5. **Asset Graph:** đặt lại bộ lọc, chọn node/cạnh, chọn “Xem flow liên quan”.
6. **Detection Engineering:** so sánh Random Forest random/time; recall giảm từ 99,65% xuống khoảng 87,29%.
7. **Data Health:** chọn vấn đề timestamp và missing để giải thích nguồn gốc dữ liệu.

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
