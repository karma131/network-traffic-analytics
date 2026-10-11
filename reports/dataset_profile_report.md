# Dataset Profile Report — CIC-IDS2017 (TrafficLabelling)

> Generated: 2026-10-06 · Input: `data/raw/cicids2017_trafficlabelling_v1` · Tool: `preprocessing/profile_dataset.py` (read-only)

## 1. File overview (Mức A)

| File | Size (MB) | Cols | Raw lines | Empty rows | Real rows | Timestamp format |
|---|---:|---:|---:|---:|---:|---|
| Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv | 91.6 | 85 | 225,745 | 0 | 225,745 | %d/%m/%Y %H:%M |
| Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv | 97.2 | 85 | 286,467 | 0 | 286,467 | %d/%m/%Y %H:%M |
| Friday-WorkingHours-Morning.pcap_ISCX.csv | 71.9 | 85 | 191,033 | 0 | 191,033 | %d/%m/%Y %H:%M |
| Monday-WorkingHours.pcap_ISCX.csv | 256.2 | 85 | 529,918 | 0 | 529,918 | %d/%m/%Y %H:%M:%S |
| Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv | 103.7 | 85 | 288,602 | 0 | 288,602 | %d/%m/%Y %H:%M |
| Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv | 87.8 | 85 | 458,968 | 288,602 | 170,366 | %d/%m/%Y %H:%M |
| Tuesday-WorkingHours.pcap_ISCX.csv | 166.6 | 85 | 445,909 | 0 | 445,909 | %d/%m/%Y %H:%M |
| Wednesday-workingHours.pcap_ISCX.csv | 272.4 | 85 | 692,703 | 0 | 692,703 | %d/%m/%Y %H:%M |
| **Tổng** | | | **3,119,345** | **288,602** | **2,830,743** | |

## 2. Header & column quality (Mức B)

- Cột có khoảng trắng đầu/cuối tên: 70/85 cột mỗi file (tổng 560 trên 8 file)
- Cột trùng tên (pandas mangle thành `.1`): ['Fwd Header Length']

| Cột | Missing % | Numeric % | Inf | -Inf | <0 | Min | Max | Mean | Unique |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Flow ID` | 0.0 | 0.0 |  |  |  | - | - | - | capped |
| `Source IP` | 0.0 | 0.0 |  |  |  | - | - | - | 17,005 |
| `Source Port` | 0.0 | 100.0 |  |  |  | 0 | 6.554e+04 | 4.113e+04 | 64,640 |
| `Destination IP` | 0.0 | 0.0 |  |  |  | - | - | - | 19,112 |
| `Destination Port` | 0.0 | 100.0 |  |  |  | 0 | 6.554e+04 | 8,071 | 53,805 |
| `Protocol` | 0.0 | 100.0 |  |  |  | 0 | 17 | 9.88 | 3 |
| `Timestamp` | 0.0 | 0.0 |  |  |  | - | - | - | 27,965 |
| `Flow Duration` | 0.0 | 100.0 |  |  | 115 | -13 | 1.2e+08 | 1.479e+07 | capped |
| `Total Fwd Packets` | 0.0 | 100.0 |  |  |  | 1 | 2.198e+05 | 9.361 | 1,432 |
| `Total Backward Packets` | 0.0 | 100.0 |  |  |  | 0 | 2.919e+05 | 10.39 | 1,747 |
| `Total Length of Fwd Packets` | 0.0 | 100.0 |  |  |  | 0 | 1.29e+07 | 549.3 | 25,510 |
| `Total Length of Bwd Packets` | 0.0 | 100.0 |  |  |  | 0 | 6.555e+08 | 1.616e+04 | 80,712 |
| `Fwd Packet Length Max` | 0.0 | 100.0 |  |  |  | 0 | 2.482e+04 | 207.6 | 8,658 |
| `Fwd Packet Length Min` | 0.0 | 100.0 |  |  |  | 0 | 2,325 | 18.71 | 557 |
| `Fwd Packet Length Mean` | 0.0 | 100.0 |  |  |  | 0 | 5,941 | 58.2 | 111,514 |
| `Fwd Packet Length Std` | 0.0 | 100.0 |  |  |  | 0 | 7,126 | 68.91 | capped |
| `Bwd Packet Length Max` | 0.0 | 100.0 |  |  |  | 0 | 1.953e+04 | 870.8 | 8,627 |
| `Bwd Packet Length Min` | 0.0 | 100.0 |  |  |  | 0 | 2,896 | 41.05 | 985 |
| `Bwd Packet Length Mean` | 0.0 | 100.0 |  |  |  | 0 | 5,800 | 305.9 | 156,716 |
| `Bwd Packet Length Std` | 0.0 | 100.0 |  |  |  | 0 | 8,195 | 335.3 | capped |
| `Flow Bytes/s` | 0.048 | 100.0 | 1509 |  | 85 | -2.61e+08 | 2.071e+09 | 1.491e+06 | capped |
| `Flow Packets/s` | 0.0 | 100.0 | 2867 |  | 115 | -2e+06 | 4e+06 | 7.078e+04 | capped |
| `Flow IAT Mean` | 0.0 | 100.0 |  |  | 115 | -13 | 1.2e+08 | 1.298e+06 | capped |
| `Flow IAT Std` | 0.0 | 100.0 |  |  |  | 0 | 8.48e+07 | 2.919e+06 | capped |
| `Flow IAT Max` | 0.0 | 100.0 |  |  | 115 | -13 | 1.2e+08 | 9.182e+06 | capped |
| `Flow IAT Min` | 0.0 | 100.0 |  |  | 2891 | -14 | 1.2e+08 | 1.624e+05 | 165,269 |
| `Fwd IAT Total` | 0.0 | 100.0 |  |  |  | 0 | 1.2e+08 | 1.448e+07 | capped |
| `Fwd IAT Mean` | 0.0 | 100.0 |  |  |  | 0 | 1.2e+08 | 2.61e+06 | capped |
| `Fwd IAT Std` | 0.0 | 100.0 |  |  |  | 0 | 8.46e+07 | 3.267e+06 | capped |
| `Fwd IAT Max` | 0.0 | 100.0 |  |  |  | 0 | 1.2e+08 | 9.043e+06 | capped |
| `Fwd IAT Min` | 0.0 | 100.0 |  |  | 17 | -12 | 1.2e+08 | 1.022e+06 | 128,552 |
| `Bwd IAT Total` | 0.0 | 100.0 |  |  |  | 0 | 1.2e+08 | 9.894e+06 | capped |
| `Bwd IAT Mean` | 0.0 | 100.0 |  |  |  | 0 | 1.2e+08 | 1.806e+06 | capped |
| `Bwd IAT Std` | 0.0 | 100.0 |  |  |  | 0 | 8.442e+07 | 1.486e+06 | capped |
| `Bwd IAT Max` | 0.0 | 100.0 |  |  |  | 0 | 1.2e+08 | 4.685e+06 | capped |
| `Bwd IAT Min` | 0.0 | 100.0 |  |  |  | 0 | 1.2e+08 | 9.673e+05 | 72,622 |
| `Fwd PSH Flags` | 0.0 | 100.0 |  |  |  | 0 | 1 | 0.04645 | 2 |
| `Bwd PSH Flags` | 0.0 | 100.0 |  |  |  | 0 | 0 | 0 | 1 |
| `Fwd URG Flags` | 0.0 | 100.0 |  |  |  | 0 | 1 | 0.0001113 | 2 |
| `Bwd URG Flags` | 0.0 | 100.0 |  |  |  | 0 | 0 | 0 | 1 |
| `Fwd Header Length` | 0.0 | 100.0 |  |  | 35 | -3.221e+10 | 4.645e+06 | -2.6e+04 | 3,771 |
| `Bwd Header Length` | 0.0 | 100.0 |  |  | 22 | -1.074e+09 | 5.838e+06 | -2,273 | 3,945 |
| `Fwd Packets/s` | 0.0 | 100.0 |  |  |  | 0 | 3e+06 | 6.387e+04 | capped |
| `Bwd Packets/s` | 0.0 | 100.0 |  |  |  | 0 | 2e+06 | 6,995 | capped |
| `Min Packet Length` | 0.0 | 100.0 |  |  |  | 0 | 1,448 | 16.43 | 354 |
| `Max Packet Length` | 0.0 | 100.0 |  |  |  | 0 | 2.482e+04 | 950.4 | 9,973 |
| `Packet Length Mean` | 0.0 | 100.0 |  |  |  | 0 | 3,337 | 171.9 | capped |
| `Packet Length Std` | 0.0 | 100.0 |  |  |  | 0 | 4,732 | 295 | capped |
| `Packet Length Variance` | 0.0 | 100.0 |  |  |  | 0 | 2.24e+07 | 4.862e+05 | capped |
| `FIN Flag Count` | 0.0 | 100.0 |  |  |  | 0 | 1 | 0.03538 | 2 |
| `SYN Flag Count` | 0.0 | 100.0 |  |  |  | 0 | 1 | 0.04645 | 2 |
| `RST Flag Count` | 0.0 | 100.0 |  |  |  | 0 | 1 | 0.0002423 | 2 |
| `PSH Flag Count` | 0.0 | 100.0 |  |  |  | 0 | 1 | 0.2981 | 2 |
| `ACK Flag Count` | 0.0 | 100.0 |  |  |  | 0 | 1 | 0.3158 | 2 |
| `URG Flag Count` | 0.0 | 100.0 |  |  |  | 0 | 1 | 0.09482 | 2 |
| `CWE Flag Count` | 0.0 | 100.0 |  |  |  | 0 | 1 | 0.0001113 | 2 |
| `ECE Flag Count` | 0.0 | 100.0 |  |  |  | 0 | 1 | 0.0002434 | 2 |
| `Down/Up Ratio` | 0.0 | 100.0 |  |  |  | 0 | 156 | 0.6835 | 41 |
| `Average Packet Size` | 0.0 | 100.0 |  |  |  | 0 | 3,893 | 192 | capped |
| `Avg Fwd Segment Size` | 0.0 | 100.0 |  |  |  | 0 | 5,941 | 58.2 | 100,319 |
| `Avg Bwd Segment Size` | 0.0 | 100.0 |  |  |  | 0 | 5,800 | 305.9 | 148,864 |
| `Fwd Header Length.1` | 0.0 | 100.0 |  |  | 35 | -3.221e+10 | 4.645e+06 | -2.6e+04 | 3,771 |
| `Fwd Avg Bytes/Bulk` | 0.0 | 100.0 |  |  |  | 0 | 0 | 0 | 1 |
| `Fwd Avg Packets/Bulk` | 0.0 | 100.0 |  |  |  | 0 | 0 | 0 | 1 |
| `Fwd Avg Bulk Rate` | 0.0 | 100.0 |  |  |  | 0 | 0 | 0 | 1 |
| `Bwd Avg Bytes/Bulk` | 0.0 | 100.0 |  |  |  | 0 | 0 | 0 | 1 |
| `Bwd Avg Packets/Bulk` | 0.0 | 100.0 |  |  |  | 0 | 0 | 0 | 1 |
| `Bwd Avg Bulk Rate` | 0.0 | 100.0 |  |  |  | 0 | 0 | 0 | 1 |
| `Subflow Fwd Packets` | 0.0 | 100.0 |  |  |  | 1 | 2.198e+05 | 9.361 | 1,432 |
| `Subflow Fwd Bytes` | 0.0 | 100.0 |  |  |  | 0 | 1.287e+07 | 549.3 | 17,928 |
| `Subflow Bwd Packets` | 0.0 | 100.0 |  |  |  | 0 | 2.919e+05 | 10.39 | 1,747 |
| `Subflow Bwd Bytes` | 0.0 | 100.0 |  |  |  | 0 | 6.555e+08 | 1.616e+04 | 64,738 |
| `Init_Win_bytes_forward` | 0.0 | 100.0 |  |  | 1001189 | -1 | 6.554e+04 | 6,990 | 12,151 |
| `Init_Win_bytes_backward` | 0.0 | 100.0 |  |  | 1441552 | -1 | 6.554e+04 | 1,989 | 13,112 |
| `act_data_pkt_fwd` | 0.0 | 100.0 |  |  |  | 0 | 2.136e+05 | 5.418 | 1,093 |
| `min_seg_size_forward` | 0.0 | 100.0 |  |  | 35 | -5.369e+08 | 138 | -2,742 | 28 |
| `Active Mean` | 0.0 | 100.0 |  |  |  | 0 | 1.1e+08 | 8.155e+04 | capped |
| `Active Std` | 0.0 | 100.0 |  |  |  | 0 | 7.42e+07 | 4.113e+04 | capped |
| `Active Max` | 0.0 | 100.0 |  |  |  | 0 | 1.1e+08 | 1.532e+05 | capped |
| `Active Min` | 0.0 | 100.0 |  |  |  | 0 | 1.1e+08 | 5.83e+04 | 197,103 |
| `Idle Mean` | 0.0 | 100.0 |  |  |  | 0 | 1.2e+08 | 8.316e+06 | capped |
| `Idle Std` | 0.0 | 100.0 |  |  |  | 0 | 7.69e+07 | 5.038e+05 | 197,995 |
| `Idle Max` | 0.0 | 100.0 |  |  |  | 0 | 1.2e+08 | 8.696e+06 | 153,892 |
| `Idle Min` | 0.0 | 100.0 |  |  |  | 0 | 1.2e+08 | 7.92e+06 | capped |
| `Label` | 0.0 | 0.0 |  |  |  | - | - | - | 15 |

**Cột constant:** ['Bwd PSH Flags', 'Bwd URG Flags', 'Fwd Avg Bytes/Bulk', 'Fwd Avg Packets/Bulk', 'Fwd Avg Bulk Rate', 'Bwd Avg Bytes/Bulk', 'Bwd Avg Packets/Bulk', 'Bwd Avg Bulk Rate']

## 3. Label analysis (Mức C)

- Label có whitespace variant: không

| Label | Count | % |
|---|---:|---:|
| BENIGN | 2,273,097 | 80.300% |
| DoS Hulk | 231,073 | 8.163% |
| PortScan | 158,930 | 5.614% |
| DDoS | 128,027 | 4.523% |
| DoS GoldenEye | 10,293 | 0.364% |
| FTP-Patator | 7,938 | 0.280% |
| SSH-Patator | 5,897 | 0.208% |
| DoS slowloris | 5,796 | 0.205% |
| DoS Slowhttptest | 5,499 | 0.194% |
| Bot | 1,966 | 0.069% |
| Web Attack – Brute Force | 1,507 | 0.053% |
| Web Attack – XSS | 652 | 0.023% |
| Infiltration | 36 | 0.001% |
| Web Attack – Sql Injection | 21 | 0.001% |
| Heartbleed | 11 | 0.000% |
| **Tổng** | **2,830,743** | 100% |

- Benign:Attack = 80.3% : 19.7%

### Per-file label distribution

| File | Breakdown |
|---|---|
| Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv | BENIGN: 97,718, DDoS: 128,027 |
| Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv | BENIGN: 127,537, PortScan: 158,930 |
| Friday-WorkingHours-Morning.pcap_ISCX.csv | BENIGN: 189,067, Bot: 1,966 |
| Monday-WorkingHours.pcap_ISCX.csv | BENIGN: 529,918 |
| Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv | BENIGN: 288,566, Infiltration: 36 |
| Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv | BENIGN: 168,186, Web Attack – Brute Force: 1,507, Web Attack – XSS: 652, Web Attack – Sql Injection: 21 |
| Tuesday-WorkingHours.pcap_ISCX.csv | BENIGN: 432,074, FTP-Patator: 7,938, SSH-Patator: 5,897 |
| Wednesday-workingHours.pcap_ISCX.csv | BENIGN: 440,031, DoS slowloris: 5,796, DoS Slowhttptest: 5,499, DoS Hulk: 231,073, DoS GoldenEye: 10,293, Heartbleed: 11 |

## 4. Timestamp analysis

| File | Format | Min | Max | Parse fail | Alt formats |
|---|---|---|---|---:|---|
| Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv | %d/%m/%Y %H:%M | 2017-07-07 03:30:00 | 2017-07-07 05:02:00 | 0 | - |
| Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv | %d/%m/%Y %H:%M | 2017-07-07 01:00:00 | 2017-07-07 03:29:00 | 0 | - |
| Friday-WorkingHours-Morning.pcap_ISCX.csv | %d/%m/%Y %H:%M | 2017-07-07 08:59:00 | 2017-07-07 12:59:00 | 0 | - |
| Monday-WorkingHours.pcap_ISCX.csv | %d/%m/%Y %H:%M:%S | 2017-07-03 01:00:01 | 2017-07-03 12:59:58 | 0 | - |
| Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv | %d/%m/%Y %H:%M | 2017-07-06 01:00:00 | 2017-07-06 05:04:00 | 0 | - |
| Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv | %d/%m/%Y %H:%M | 2017-07-06 08:59:00 | 2017-07-06 12:59:00 | 0 | - |
| Tuesday-WorkingHours.pcap_ISCX.csv | %d/%m/%Y %H:%M | 2017-07-04 01:00:00 | 2017-07-04 12:59:00 | 0 | - |
| Wednesday-workingHours.pcap_ISCX.csv | %d/%m/%Y %H:%M | 2017-07-05 01:00:00 | 2017-07-05 12:59:00 | 0 | - |

### 4.1. Clock-shift evidence (kết luận quan trọng)

Các file dùng **giờ 12h không ghi AM/PM**. Đối chiếu với attack schedule UNB:

| Attack | UNB schedule | Giờ ghi trong file | Sau +12h |
|---|---|---|---|
| SSH-Patator (Tue) | 14:00–15:00 | 02:00–03:00 | 14–15h ✓ |
| Infiltration (Thu PM) | 14:19–15:45 | 02:00–03:00 | 14–15h ✓ |
| DDoS LOIT (Fri) | 15:56–16:16 | 03:00–05:00 | 15–17h ✓ |
| FTP-Patator (Tue) | 09:20–10:20 | 09:00–10:00 | giữ nguyên ✓ |

**Rule cleaning:** giờ ghi 1–6 là PM (+12h); giờ 7–12 là AM. Sau khi áp dụng, mọi ngày align về khung làm việc 08:00–17:00 khớp schedule UNB.

## 5. Network metadata

- Protocol: {'6': 1829554, '17': 999493, '0': 1696}
- Flow ID unique (global): 1,085,071 / 2,830,743 real rows → **KHÔNG dùng làm primary key**

### Top 5 source IPs (toàn dataset)
- `172.16.0.1`: 541,936
- `192.168.10.3`: 298,990
- `192.168.10.8`: 213,152
- `192.168.10.5`: 170,110
- `192.168.10.9`: 152,536

### Top 5 destination IPs
- `192.168.10.3`: 685,451
- `192.168.10.50`: 570,551
- `192.168.10.1`: 294,077
- `192.168.10.25`: 70,906
- `192.168.10.5`: 56,425

## 6. Duplicates & artifacts

- Exact duplicate rows (toàn bộ 85 cột giống hệt): **203**
- Empty rows (artifact): **288,602**

## 7. Key findings → cleaning rules đề xuất

1. Drop empty rows (artifact Thursday-Morning).
2. Chuẩn hóa tên cột: strip + snake_case; rename `Fwd Header Length` trùng.
3. `Infinity` → NaN ở Flow Bytes/s / Flow Packets/s; quyết định drop/keep theo rule.
4. `Protocol=0` → invalid; xử lý theo rule có log.
5. Timestamp: parse theo format per-file + **clock-shift 12h→24h (giờ 1–6 = PM)**; kiểm chứng bằng attack schedule UNB.
6. Exact duplicates (203): drop và log.
7. `label_raw` giữ nguyên + trim; sinh `label_binary`, `attack_type`.
8. Giá trị âm bất hợp lý (Init_Win_bytes -1: ~2.4M ô; Flow Duration -13; IAT âm): giữ nguyên + đánh flag, KHÔNG drop hàng loạt — quyết định cuối thuộc pipeline ML/analysis.
9. 8 cột constant (all-zero): giữ trong schema clean + đánh dấu, để module ML tự quyết định loại bỏ.
