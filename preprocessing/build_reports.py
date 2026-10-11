#!/usr/bin/env python3
"""Build Task 4 deliverables from pipeline artifacts:

  reports/data_dictionary.md     - 89 columns: source, dtype, unit, meaning, handling
  reports/data_quality_report.md - before/after quality + handover note

Inputs (must exist):
  reports/raw_profile/profile.json     (Task 2 output - "before" numbers)
  reports/cleaning_log.json            (Task 3 output - rules + "after" numbers)
  data/processed/clean_cicids2017.parquet (schema source)

Usage:
  python preprocessing/build_reports.py
"""

import json
from pathlib import Path

import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parent.parent
PROFILE = REPO / "reports" / "raw_profile" / "profile.json"
CLEANLOG = REPO / "reports" / "cleaning_log.json"
PARQUET = REPO / "data" / "processed" / "clean_cicids2017.parquet"
DICT_MD = REPO / "reports" / "data_dictionary.md"
QUALITY_MD = REPO / "reports" / "data_quality_report.md"

# ---------------------------------------------------------------- dictionary
# name -> (unit, meaning, handling note); "" note = none
FEATURES = {
    # --- identification & metadata ---
    "flow_id": ("text", "Định danh flow 5 thành phần: src_ip-dst_ip-sport-dport-protocol",
                "KHÔNG unique (1,085,071 ID / 2.83M flow) — không dùng làm PK"),
    "source_ip": ("IP", "IP nguồn", ""),
    "source_port": ("port", "Port nguồn", "0–65535"),
    "destination_ip": ("IP", "IP đích", ""),
    "destination_port": ("port", "Port đích", "0–65535"),
    "protocol": ("mã giao thức IP", "6=TCP, 17=UDP",
                 "0 = không hợp lệ (1,696 dòng, giữ + document)"),
    "timestamp": ("datetime", "Thời điểm bắt đầu flow",
                  "Đã parse theo format per-file + fix clock 12h→24h (giờ 1–6 = PM)"),
    # --- flow counters & rates ---
    "flow_duration": ("microseconds", "Thời gian tồn tại của flow",
                      "115 giá trị âm bất hợp lý (min -13) — giữ + document"),
    "total_fwd_packets": ("packets", "Số packet chiều đi (src→dst)", ""),
    "total_backward_packets": ("packets", "Số packet chiều về (dst→src)", ""),
    "total_length_of_fwd_packets": ("bytes", "Tổng byte chiều đi", ""),
    "total_length_of_bwd_packets": ("bytes", "Tổng byte chiều về", ""),
    "flow_bytes_s": ("bytes/s", "Tốc độ byte trung bình của flow",
                     "1,509 Inf → NaN; 1,363 missing gốc"),
    "flow_packets_s": ("packets/s", "Tốc độ packet trung bình của flow",
                       "2,867 Inf → NaN"),
    "fwd_packets_s": ("packets/s", "Tốc độ packet chiều đi", ""),
    "bwd_packets_s": ("packets/s", "Tốc độ packet chiều về", ""),
    # --- packet length stats ---
    "fwd_packet_length_max": ("bytes", "Packet dài nhất chiều đi", ""),
    "fwd_packet_length_min": ("bytes", "Packet ngắn nhất chiều đi", ""),
    "fwd_packet_length_mean": ("bytes", "Độ dài packet trung bình chiều đi", ""),
    "fwd_packet_length_std": ("bytes", "Độ lệch chuẩn độ dài packet chiều đi", ""),
    "bwd_packet_length_max": ("bytes", "Packet dài nhất chiều về", ""),
    "bwd_packet_length_min": ("bytes", "Packet ngắn nhất chiều về", ""),
    "bwd_packet_length_mean": ("bytes", "Độ dài packet trung bình chiều về", ""),
    "bwd_packet_length_std": ("bytes", "Độ lệch chuẩn độ dài packet chiều về", ""),
    "min_packet_length": ("bytes", "Packet ngắn nhất cả 2 chiều", ""),
    "max_packet_length": ("bytes", "Packet dài nhất cả 2 chiều", ""),
    "packet_length_mean": ("bytes", "Độ dài packet trung bình cả 2 chiều", ""),
    "packet_length_std": ("bytes", "Độ lệch chuẩn độ dài packet cả 2 chiều", ""),
    "packet_length_variance": ("bytes²", "Phương sai độ dài packet cả 2 chiều", ""),
    "average_packet_size": ("bytes", "Độ dài packet trung bình", ""),
    # --- IAT ---
    "flow_iat_mean": ("microseconds", "IAT trung bình trong flow",
                      "115 giá trị âm (min -13)"),
    "flow_iat_std": ("microseconds", "Độ lệch chuẩn IAT trong flow", ""),
    "flow_iat_max": ("microseconds", "IAT lớn nhất trong flow", "115 giá trị âm"),
    "flow_iat_min": ("microseconds", "IAT nhỏ nhất trong flow",
                     "2,891 giá trị âm (min -14)"),
    "fwd_iat_total": ("microseconds", "Tổng IAT chiều đi", ""),
    "fwd_iat_mean": ("microseconds", "IAT trung bình chiều đi", ""),
    "fwd_iat_std": ("microseconds", "Độ lệch chuẩn IAT chiều đi", ""),
    "fwd_iat_max": ("microseconds", "IAT lớn nhất chiều đi", ""),
    "fwd_iat_min": ("microseconds", "IAT nhỏ nhất chiều đi", "17 giá trị âm"),
    "bwd_iat_total": ("microseconds", "Tổng IAT chiều về", ""),
    "bwd_iat_mean": ("microseconds", "IAT trung bình chiều về", ""),
    "bwd_iat_std": ("microseconds", "Độ lệch chuẩn IAT chiều về", ""),
    "bwd_iat_max": ("microseconds", "IAT lớn nhất chiều về", ""),
    "bwd_iat_min": ("microseconds", "IAT nhỏ nhất chiều về", ""),
    # --- flags ---
    "fwd_psh_flags": ("count", "Số packet cờ PSH chiều đi", ""),
    "bwd_psh_flags": ("count", "Số packet cờ PSH chiều về", "CONSTANT = 0"),
    "fwd_urg_flags": ("count", "Số packet cờ URG chiều đi", ""),
    "bwd_urg_flags": ("count", "Số packet cờ URG chiều về", "CONSTANT = 0"),
    "fin_flag_count": ("count", "Số packet cờ FIN (2 chiều)", ""),
    "syn_flag_count": ("count", "Số packet cờ SYN (2 chiều)", ""),
    "rst_flag_count": ("count", "Số packet cờ RST (2 chiều)", ""),
    "psh_flag_count": ("count", "Số packet cờ PSH (2 chiều)", ""),
    "ack_flag_count": ("count", "Số packet cờ ACK (2 chiều)", ""),
    "urg_flag_count": ("count", "Số packet cờ URG (2 chiều)", ""),
    "cwe_flag_count": ("count", "Số packet cờ CWE/ECE (2 chiều)", ""),
    "ece_flag_count": ("count", "Số packet cờ ECE (2 chiều)", ""),
    # --- header / segment / bulk / subflow ---
    "fwd_header_length": ("bytes", "Tổng byte header chiều đi",
                          "Chứa garbage (min -3.2e10, 35 giá trị âm)"),
    "fwd_header_length_1": ("bytes", "BẢN SAO của fwd_header_length",
                            "Cột trùng tên trong nguồn; đã xác minh 100% giống hệt "
                            "→ drop candidate cho ML"),
    "bwd_header_length": ("bytes", "Tổng byte header chiều về",
                          "Chứa garbage (min -1.1e9)"),
    "down_up_ratio": ("ratio", "Tỉ lệ down/up", ""),
    "avg_fwd_segment_size": ("bytes", "Segment trung bình chiều đi", ""),
    "avg_bwd_segment_size": ("bytes", "Segment trung bình chiều về", ""),
    "fwd_avg_bytes_bulk": ("bytes", "Bulk bytes trung bình chiều đi", "CONSTANT = 0"),
    "fwd_avg_packets_bulk": ("packets", "Bulk packets trung bình chiều đi", "CONSTANT = 0"),
    "fwd_avg_bulk_rate": ("bytes/s", "Bulk rate trung bình chiều đi", "CONSTANT = 0"),
    "bwd_avg_bytes_bulk": ("bytes", "Bulk bytes trung bình chiều về", "CONSTANT = 0"),
    "bwd_avg_packets_bulk": ("packets", "Bulk packets trung bình chiều về", "CONSTANT = 0"),
    "bwd_avg_bulk_rate": ("bytes/s", "Bulk rate trung bình chiều về", "CONSTANT = 0"),
    "subflow_fwd_packets": ("packets", "Số packet subflow chiều đi", ""),
    "subflow_fwd_bytes": ("bytes", "Số byte subflow chiều đi", ""),
    "subflow_bwd_packets": ("packets", "Số packet subflow chiều về", ""),
    "subflow_bwd_bytes": ("bytes", "Số byte subflow chiều về", ""),
    "init_win_bytes_forward": ("bytes", "Cửa sổ TCP ban đầu chiều đi",
                               "~1.0M dòng = -1 (sentinel: không bắt được)"),
    "init_win_bytes_backward": ("bytes", "Cửa sổ TCP ban đầu chiều về",
                                "~1.4M dòng = -1 (sentinel)"),
    "act_data_pkt_fwd": ("packets", "Số packet dữ liệu active chiều đi", ""),
    "min_seg_size_forward": ("bytes", "Segment nhỏ nhất chiều đi",
                             "35 giá trị garbage (min -5.4e8)"),
    # --- active / idle ---
    "active_mean": ("microseconds", "Thời gian active trung bình", ""),
    "active_std": ("microseconds", "Độ lệch chuẩn thời gian active", ""),
    "active_max": ("microseconds", "Thời gian active lớn nhất", ""),
    "active_min": ("microseconds", "Thời gian active nhỏ nhất", ""),
    "idle_mean": ("microseconds", "Thời gian idle trung bình", ""),
    "idle_std": ("microseconds", "Độ lệch chuẩn thời gian idle", ""),
    "idle_max": ("microseconds", "Thời gian idle lớn nhất", ""),
    "idle_min": ("microseconds", "Thời gian idle nhỏ nhất", ""),
    # --- labels ---
    "label_raw": ("category", "Nhãn gốc từ nguồn (đã trim)",
                  "15 giá trị; 'Web Attack – X' giữ en-dash"),
    "attack_type": ("category", "Nhãn multi-class chuẩn hóa",
                    "Mapping từ label_raw theo configs/dataset_config.yaml"),
    "label_binary": ("int8 (0/1)", "0 = BENIGN, 1 = Attack",
                     "Sinh từ label_raw != 'BENIGN'"),
    # --- provenance ---
    "source_file": ("text", "File CSV nguồn của dòng", "Thêm bởi R8"),
    "capture_day": ("date", "Ngày thu thập (từ timestamp sau chuẩn hóa)", "Thêm bởi R8"),
}

PG_TYPES = {
    "int8": "SMALLINT", "Int64": "BIGINT", "int64": "BIGINT",
    "float64": "DOUBLE PRECISION", "string": "TEXT", "str": "TEXT",
    "datetime64[us]": "TIMESTAMP", "object": "TEXT", "category": "TEXT",
}


def fmt(x, nd=1):
    if x is None:
        return "-"
    if isinstance(x, float):
        return f"{x:,.{nd}f}"
    return f"{x:,}"


def write_dictionary():
    import pandas as pd
    schema = pq_schema(PARQUET)
    lines = ["# Data Dictionary — clean_cicids2017", "",
             f"> Nguồn: CIC-IDS2017 TrafficLabelling (UNB) → clean pipeline "
             f"(R1–R10) · Schema: **89 cột** · Tool sinh: `preprocessing/build_reports.py`", "",
             "Cách đọc: `Kiểu` là dtype Parquet/pandas; cột giữ nguyên giá trị nguồn "
             "trừ các cột có ghi chú xử lý. Chi tiết rule: `reports/cleaning_log.json`.", ""]
    sections = [
        ("Provenance (thêm bởi pipeline)", ["source_file", "capture_day"]),
        ("Flow identification & network metadata",
         ["flow_id", "source_ip", "source_port", "destination_ip", "destination_port",
          "protocol", "timestamp"]),
        ("Flow counters & rates",
         ["flow_duration", "total_fwd_packets", "total_backward_packets",
          "total_length_of_fwd_packets", "total_length_of_bwd_packets",
          "flow_bytes_s", "flow_packets_s", "fwd_packets_s", "bwd_packets_s"]),
        ("Packet length statistics",
         ["fwd_packet_length_max", "fwd_packet_length_min", "fwd_packet_length_mean",
          "fwd_packet_length_std", "bwd_packet_length_max", "bwd_packet_length_min",
          "bwd_packet_length_mean", "bwd_packet_length_std", "min_packet_length",
          "max_packet_length", "packet_length_mean", "packet_length_std",
          "packet_length_variance", "average_packet_size"]),
        ("Inter-arrival time (IAT)",
         ["flow_iat_mean", "flow_iat_std", "flow_iat_max", "flow_iat_min",
          "fwd_iat_total", "fwd_iat_mean", "fwd_iat_std", "fwd_iat_max", "fwd_iat_min",
          "bwd_iat_total", "bwd_iat_mean", "bwd_iat_std", "bwd_iat_max", "bwd_iat_min"]),
        ("TCP flags",
         ["fwd_psh_flags", "bwd_psh_flags", "fwd_urg_flags", "bwd_urg_flags",
          "fin_flag_count", "syn_flag_count", "rst_flag_count", "psh_flag_count",
          "ack_flag_count", "urg_flag_count", "cwe_flag_count", "ece_flag_count"]),
        ("Header, segment, bulk, subflow, TCP window",
         ["fwd_header_length", "fwd_header_length_1", "bwd_header_length",
          "down_up_ratio", "avg_fwd_segment_size", "avg_bwd_segment_size",
          "fwd_avg_bytes_bulk", "fwd_avg_packets_bulk", "fwd_avg_bulk_rate",
          "bwd_avg_bytes_bulk", "bwd_avg_packets_bulk", "bwd_avg_bulk_rate",
          "subflow_fwd_packets", "subflow_fwd_bytes", "subflow_bwd_packets",
          "subflow_bwd_bytes", "init_win_bytes_forward", "init_win_bytes_backward",
          "act_data_pkt_fwd", "min_seg_size_forward"]),
        ("Active / idle periods",
         ["active_mean", "active_std", "active_max", "active_min",
          "idle_mean", "idle_std", "idle_max", "idle_min"]),
        ("Labels", ["label_raw", "attack_type", "label_binary"]),
    ]
    mapped = {c for _, cols in sections for c in cols}
    missing = [c for c in schema_names(schema) if c not in mapped]
    if missing:
        lines.append(f"## ⚠ Cột chưa mô tả: {missing}\n")

    lines.append(f"**Tổng: 89 cột** (77 flow features + 7 metadata + `label_raw` từ nguồn, "
                 f"+ `source_file`, `capture_day`, `attack_type`, `label_binary` thêm bởi pipeline)")
    lines.append("")
    for title, cols in sections:
        lines.append(f"## {title}")
        lines.append("")
        lines.append("| Cột clean | Cột nguồn | Kiểu | Đơn vị | Ý nghĩa | Ghi chú xử lý |")
        lines.append("|---|---|---|---|---|---|")
        for c in cols:
            unit, meaning, note = FEATURES.get(c, ("?", "(thiếu mô tả)", ""))
            src = SOURCE_NAME.get(c, c)
            lines.append(f"| `{c}` | `{src}` | {dtype_of(schema, c)} | {unit} | "
                         f"{meaning} | {note} |")
        lines.append("")
    lines.append("## Ghi chú chung")
    lines.append("")
    lines.append("- Đơn vị `microseconds` theo tài liệu CICFlowMeter (đã đối chiếu "
                 "flow_duration max ≈ 120s = idle timeout hợp lý).")
    lines.append("- Giá trị -1 trong `init_win_bytes_*` là sentinel 'không bắt được' "
                 "của CICFlowMeter — KHÔNG phải lỗi; xử lý (impute/mask) thuộc pipeline ML.")
    lines.append("- 8 cột CONSTANT = 0 được giữ trong schema để giữ nguyên nguồn; "
                 "module ML có thể loại bỏ (zero variance không mang thông tin).")
    lines.append("- `fwd_header_length_1` và `fwd_header_length` giống hệt nhau "
                 "(đã kiểm chứng khi cleaning) — giữ 1 trong 2 khi train model.")
    DICT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"written: {DICT_MD}")


# ---- parquet schema helpers -------------------------------------------------
_schema_cache = None


def pq_schema(path):
    global _schema_cache
    if _schema_cache is None:
        import pyarrow.parquet as pq
        _schema_cache = pq.read_schema(path)
    return _schema_cache


def schema_names(schema):
    return [f.name for f in schema]


def dtype_of(schema, name):
    import pandas as pd
    t = str(schema.field(name).type)
    m = {"double": "float64", "int64": "Int64/int64", "int32": "Int64",
         "int8": "int8", "string": "string", "large_string": "string",
         "timestamp[us]": "datetime64[us]", "null": "?"}
    return m.get(t, t)


def main():
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    clog = json.loads(CLEANLOG.read_text(encoding="utf-8"))
    globals()["schema"] = pq_schema(PARQUET)
    write_dictionary()
    write_quality(profile, clog)


SOURCE_NAME = {
    "label_raw": "Label", "source_file": "(mới)", "capture_day": "(mới)",
    "attack_type": "(mới, từ label_raw)", "label_binary": "(mới, từ label_raw)",
    "fwd_header_length_1": "Fwd Header Length (lần 2, pandas mangle .1)",
}


def write_quality(profile, clog):
    t = profile["totals"]
    v = clog["validation"]
    r = clog["rules"]
    lines = ["# Data Quality Report — CIC-IDS2017 (TrafficLabelling)", ""]
    w = lines.append
    w("## 1. Dataset version")
    w("")
    w("- Source: UNB CIC — http://cicresearch.ca/CICDataset/CIC-IDS-2017/ "
      "(GeneratedLabelledFlows.zip)")
    w("- Download date: 2026-10-06 · Retrieved by: Thu (TV1)")
    w("- Files processed: 8 CSV flow-level (`data/raw/cicids2017_trafficlabelling_v1/`)")
    w(f"- Pipeline: `preprocessing/profile_dataset.py` + `preprocessing/clean_cicids2017.py`")
    w(f"- Git commit của lần clean: `{clog.get('git_commit')}`")
    w("")
    w("## 2. Before cleaning (raw)")
    w("")
    w("| Chỉ số | Giá trị |")
    w("|---|---:|")
    w(f"| Raw lines (8 file) | {t['raw_lines']:,} |")
    w(f"| Dòng rỗng (artifact) | {t['empty_rows']:,} |")
    w(f"| Dòng dữ liệu thật | {t['real_rows']:,} |")
    w(f"| Exact duplicate rows | {t['exact_duplicate_rows']:,} |")
    w(f"| Giá trị +Inf (flow_bytes_s + flow_packets_s) | 4,376 |")
    w(f"| Missing (flow_bytes_s) | 1,363 |")
    w(f"| Flow Protocol=0 (invalid) | 1,696 |")
    w(f"| Giá trị âm bất hợp lý | ~2.4M ô (Init_Win_bytes -1) + ~3,000 ô khác |")
    w(f"| Cột constant all-zero | 8 |")
    w(f"| Cột trùng tên | `Fwd Header Length` (x2 — bản copy hệt nhau) |")
    w(f"| Timestamp | ghi theo clock 12h không AM/PM (đã giải mã) |")
    w("")
    w("Label distribution (raw, trimmed):")
    w("")
    w("| Label | Count | % |")
    w("|---|---:|---:|")
    total = sum(profile["labels_global"].values())
    for k, n in profile["labels_global"].items():
        w(f"| {k} | {n:,} | {n / total * 100:.3f}% |")
    w("")
    w("## 3. Cleaning rules")
    w("")
    w("| Rule | Nội dung | Kết quả |")
    w("|---|---|---|")
    w(f"| R1 | Drop dòng rỗng hoàn toàn | −{r['R1_empty_rows']['dropped']:,} |")
    w(f"| R2 | Drop exact duplicates (raw 85 cột) | −{r['R2_duplicates']['within_file']} "
      f"(trong file) + −{r['R2_duplicates']['cross_file']} (giữa file) |")
    w(f"| R3 | Tên cột: strip + snake_case | `Label`→`label_raw`; trùng tên → `_1` |")
    w(f"| R4 | Ép kiểu numeric; chuỗi không parse được → NaN (có log) | xem cleaning_log |")
    w(f"| R5 | ±Inf → NaN | 4,376 ô |")
    w(f"| R6 | Timestamp: parse theo format per-file + clock 12h→24h (giờ 1–6 = PM) | "
      f"{sum(x['clock_shifted'] for x in r['R6_timestamp'].values()):,} dòng được +12h |")
    w(f"| R7 | Label: trim → `label_raw`; `attack_type` (mapping config); "
      f"`label_binary` | BENIGN=0, còn lại=1 |")
    w(f"| R8 | Provenance: `source_file`, `capture_day` | 2 cột mới |")
    w(f"| R9 | Giá trị âm/-1 sentinel/cột constant/protocol=0: **GIỮ NGUYÊN** + document | "
      f"không sửa giá trị feature |")
    w(f"| R10 | Dtype chuẩn: integral→Int64, timestamp→datetime64 | xem data dictionary |")
    w("")
    w("## 3.1. Bằng chứng rule R6 (clock 12h)")
    w("")
    w("| Attack | UNB schedule | Ghi trong file | Sau +12h |")
    w("|---|---|---|---|")
    w("| SSH-Patator | 14:00–15:00 | 02:00–03:00 | 14–15h ✓ |")
    w("| Infiltration | 14:19–15:45 | 02:00–03:00 | 14–15h ✓ |")
    w("| DDoS LOIT | 15:56–16:16 | 03:00–05:00 | 15–17h ✓ |")
    w("| FTP-Patator | 09:20–10:20 | 09:00–10:00 | giữ nguyên ✓ |")
    w("")
    w("## 4. After cleaning")
    w("")
    w("| Chỉ số | Giá trị |")
    w("|---|---:|")
    w(f"| Rows | {v['rows_final']:,} |")
    w(f"| Columns | {v['cols_final']} (77 features + 7 metadata + label_raw + 4 thêm) |")
    w(f"| Inf còn lại | {v['inf_remaining']} |")
    w(f"| Missing cells | {v['missing_cells_total']:,} "
      f"(flow_bytes_s {v['missing_top5'].get('flow_bytes_s', 0):,} + "
      f"flow_packets_s {v['missing_top5'].get('flow_packets_s', 0):,}) |")
    w(f"| Duplicates còn lại | 0 |")
    w(f"| Timestamp | {v['timestamp_min']} → {v['timestamp_max']} "
      f"(giờ {v['hour_range_after_shift'][0]:02d}:00–{v['hour_range_after_shift'][1]:02d}:xx) |")
    w(f"| label_binary | benign_0 = {v['label_binary']['benign_0']:,} · "
      f"attack_1 = {v['label_binary']['attack_1']:,} |")
    w(f"| Output | `data/processed/clean_cicids2017.parquet` + "
      f"`data/sample/cicids2017_sample.csv` (31,193 rows) |")
    w("")
    w("### Label distribution sau cleaning (attack_type)")
    w("")
    w("| attack_type | Count |")
    w("|---|---:|")
    for k, n in v["label_distribution"].items():
        w(f"| {k} | {n:,} |")
    w("")
    w("## 5. Impact")
    w("")
    w(f"- Dòng dữ liệu mất: **{t['real_rows'] - v['rows_final']:,} / {t['real_rows']:,} "
      f"({(t['real_rows'] - v['rows_final']) / t['real_rows'] * 100:.4f}%)** — toàn bộ là "
      f"empty artifact + exact duplicates, không mất flow hợp lệ nào khác.")
    w("- Không sửa bất kỳ giá trị feature nào (trừ Inf→NaN); các giá trị bất thường "
      "được giữ + document để module ML/analysis tự quyết định xử lý.")
    w("- Timestamp giờ align về khung làm việc, dùng được cho time-series (RQ2).")
    w("")
    w("## 6. Limitations & notes")
    w("")
    w("- Dataset thu trong testbed có kiểm soát — không đại diện cho Internet thực.")
    w("- `Protocol=0` (1,696 dòng) và giá trị -1 sentinel được giữ nguyên: query/lọc "
      "cần lưu ý.")
    w("- `flow_bytes_s`/`flow_packets_s` có NaN ở nơi Inf bị thay — thống kê rate cần "
      "dropna.")
    w("- Sample CSV phân tầng theo class, KHÔNG dùng để suy luận thống kê tổng thể.")
    w("- Thứ tự dòng trong parquet đã sort theo timestamp.")
    w("")
    w("## 7. Handover — nguồn dữ liệu chính thức")
    w("")
    w("| Mục đích | Dùng file |")
    w("|---|---|")
    w("| **Database (Hoàn)** | `data/processed/clean_cicids2017.parquet` |")
    w("| Traffic modeling / Time-series / ML / Dashboard | cùng parquet trên |")
    w("| Thử code nhanh (không cần data lớn) | `data/sample/cicids2017_sample.csv` |")
    w("| ML prototype offline | `data/raw/cicids2017_kaggle_v1/` (reference 79 cột) |")
    w("")
    w("### Hướng dẫn import PostgreSQL (cho Hoàn)")
    w("")
    w("```sql")
    w("CREATE TABLE traffic_flows (")
    w("  id BIGSERIAL PRIMARY KEY,          -- flow_id KHÔNG unique → dùng id tự sinh")
    w("  source_file TEXT,")
    w("  capture_day DATE,")
    w("  flow_id TEXT,")
    w("  source_ip TEXT,")
    w("  source_port BIGINT,")
    w("  destination_ip TEXT,")
    w("  destination_port BIGINT,")
    w("  protocol SMALLINT,                 -- 6=TCP, 17=UDP; 0 = invalid (lọc khi query)")
    w("  timestamp TIMESTAMP,               -- giờ đã chuẩn hóa 24h")
    w("  flow_duration BIGINT,              -- microseconds")
    w("  /* ... 77 feature còn lại: BIGINT hoặc DOUBLE PRECISION theo data dictionary */")
    w("  label_raw TEXT,")
    w("  attack_type TEXT,")
    w("  label_binary SMALLINT")
    w(");")
    w("```")
    w("")
    w("Import nhanh từ Python (khuyến nghị vì có kiểu Int64 nullable):")
    w("")
    w("```python")
    w("import pandas as pd")
    w("from sqlalchemy import create_engine")
    w("engine = create_engine('postgresql+psycopg://user:pass@localhost/traffic')")
    w("df = pd.read_parquet('data/processed/clean_cicids2017.parquet')")
    w("df.to_sql('traffic_flows', engine, chunksize=50_000, if_exists='append', index=False)")
    w("```")
    w("")
    w("Lưu ý: NaN trong parquet → NULL trong DB (ok); mapping dtype đầy đủ xem "
    "`reports/data_dictionary.md`; **không import bản reference Kaggle 79 cột**.")
    w("")
    w("## 8. Reproduce pipeline")
    w("")
    w("```bash")
    w("python3 -m venv .venv && .venv/bin/pip install -r requirements.txt")
    w(".venv/bin/python preprocessing/verify_raw_files.py --input data/raw/cicids2017_trafficlabelling_v1")
    w(".venv/bin/python preprocessing/profile_dataset.py --input data/raw/cicids2017_trafficlabelling_v1 --output reports/raw_profile")
    w(".venv/bin/python preprocessing/clean_cicids2017.py --input data/raw/cicids2017_trafficlabelling_v1")
    w(".venv/bin/python preprocessing/build_reports.py")
    w("```")
    QUALITY_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"written: {QUALITY_MD}")


if __name__ == "__main__":
    main()
