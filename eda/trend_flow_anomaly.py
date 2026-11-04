#!/usr/bin/env python3
"""EDA Task 2 — Trend / flow / protocol / anomaly (TV5 — EDA & Visualization).

Dùng 9 materialized view (docs/data_contract.md) cho mọi số tổng hợp, chỉ đọc parquet ở
những chỗ view không đủ độ chi tiết (trung vị theo lớp, phút × attack_type, flow nghi lỗi nhãn):
  A) trend    : heatmap ngày × giờ, timeline theo phút, phút tấn công so với phút thường
  B) schedule : phút có nhãn tấn công so với lịch UNB
  C) flow     : dấu vân tay từng lớp, trung bình so với trung vị của rate, cờ TCP
  D) protocol : giao thức, cổng đích, IP nguồn/đích
  E) anomaly  : ngưỡng lưu lượng = flow/phút lớn nhất của Thứ 2 (không có tấn công), recall theo lớp
  F) nhãn     : flow nghi lỗi nhãn (máy quét Thứ 5, flow đảo chiều về firewall)

Cần PostgreSQL đang chạy và đã tạo view (database/validate_aggregates.py --apply-all).

Usage:
  python eda/trend_flow_anomaly.py --output reports/eda/task2
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from database.analytics_views import (  # noqa: E402
    get_dim_attack_type,
    get_dim_destination_ip,
    get_dim_destination_port,
    get_dim_protocol,
    get_dim_source_ip,
)
from database.query_library import get_engine  # noqa: E402
from database.time_series import get_ts_day, get_ts_hour, get_ts_minute  # noqa: E402
from eda import plots  # noqa: E402
from eda.data import ATTACK_FAMILY, DAY_LABELS, DEFAULT_PARQUET, coerce_decimals, load_columns  # noqa: E402

# Lịch tấn công công bố tại https://www.unb.ca/cic/datasets/ids-2017.html.
# PortScan gộp các đợt liền nhau thành 3 khung (firewall bật, hai đợt lẻ, firewall tắt).
UNB_SCHEDULE = [
    ("FTP_PATATOR", "2017-07-04", "09:20", "10:20"),
    ("SSH_PATATOR", "2017-07-04", "14:00", "15:00"),
    ("DOS_SLOWLORIS", "2017-07-05", "09:47", "10:10"),
    ("DOS_SLOWHTTPTEST", "2017-07-05", "10:14", "10:35"),
    ("DOS_HULK", "2017-07-05", "10:43", "11:00"),
    ("DOS_GOLDENEYE", "2017-07-05", "11:10", "11:23"),
    ("HEARTBLEED", "2017-07-05", "15:12", "15:32"),
    ("WEB_ATTACK_BRUTE_FORCE", "2017-07-06", "09:20", "10:00"),
    ("WEB_ATTACK_XSS", "2017-07-06", "10:15", "10:35"),
    ("WEB_ATTACK_SQL_INJECTION", "2017-07-06", "10:40", "10:42"),
    ("INFILTRATION", "2017-07-06", "14:19", "14:21"),
    ("INFILTRATION", "2017-07-06", "14:33", "14:35"),
    ("INFILTRATION", "2017-07-06", "14:53", "15:00"),
    ("INFILTRATION", "2017-07-06", "15:04", "15:45"),
    ("BOT", "2017-07-07", "10:02", "11:02"),
    ("PORTSCAN", "2017-07-07", "13:55", "14:24"),
    ("PORTSCAN", "2017-07-07", "14:33", "14:35"),
    ("PORTSCAN", "2017-07-07", "14:51", "15:29"),
    ("DDOS", "2017-07-07", "15:56", "16:16"),
]
WINDOW_TOLERANCE_MIN = 2  # lịch UNB không chính xác tới từng phút (Engelen et al., 2021)

FIREWALL_INTERNAL_IP = "172.16.0.1"
VICTIM_SERVERS = ["192.168.10.50", "192.168.10.51"]
SCANNER_IP = "192.168.10.8"
SCAN_START, SCAN_END = "2017-07-06 14:50:00", "2017-07-06 15:50:00"

# Khung gán lại nhãn của Liu et al. (CNS 2022), đổi từ UTC sang giờ dữ liệu (UTC-3), làm tròn theo phút.
# https://intrusion-detection.distrinet-research.be/CNS2022/CICIDS2017.html
PUBLISHED_RELABELS = [
    ("Portscan: firewall → 192.168.10.51", FIREWALL_INTERNAL_IP, "192.168.10.51", "2017-07-06 14:00:00", "2017-07-06 14:00:00"),
    ("Portscan: Vista → 192.168.10.5", SCANNER_IP, "192.168.10.5", "2017-07-06 14:33:00", "2017-07-06 14:34:00"),
    ("Portscan: Vista → các máy nội bộ", SCANNER_IP, "internal", "2017-07-06 15:05:00", "2017-07-06 15:46:00"),
    ("Infiltration: MAC → Kali", "192.168.10.25", "205.174.165.73", "2017-07-06 14:53:00", "2017-07-06 17:02:00"),
]

FULL_HOURS = list(range(9, 17))  # 08h và 17h chỉ có vài phút dữ liệu
FLAG_COLUMNS = {"syn_flag_count": "SYN", "fin_flag_count": "FIN", "rst_flag_count": "RST",
                "psh_flag_count": "PSH", "ack_flag_count": "ACK"}
LABEL_OFFSETS = {  # chỉnh tay để nhãn không chồng nhau trên F2.4
    "DOS_SLOWHTTPTEST": (-98, 8), "DOS_HULK": (8, -3), "DOS_GOLDENEYE": (8, 6), "DOS_SLOWLORIS": (-84, 6),
    "WEB_ATTACK_BRUTE_FORCE": (-135, -3), "WEB_ATTACK_XSS": (-90, 10), "WEB_ATTACK_SQL_INJECTION": (-150, 6),
    "FTP_PATATOR": (-72, -3), "SSH_PATATOR": (-78, -6), "HEARTBLEED": (-68, -3), "INFILTRATION": (-68, 7),
}


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def minute_of_day(ts: pd.Series) -> pd.Series:
    return ts.dt.hour * 60 + ts.dt.minute


# --- A) Trend ----------------------------------------------------------------------
def hour_matrix(hourly: pd.DataFrame, values: pd.Series) -> np.ndarray:
    frame = hourly.assign(value=values)
    pivot = frame.pivot(index="capture_day", columns="hour_of_day", values="value")
    return pivot.reindex(columns=FULL_HOURS).to_numpy(dtype=float)


def compare_attack_minutes(minutes: pd.DataFrame) -> pd.DataFrame:
    """So sánh phút bị tấn công nặng (>= 50% flow là attack) với phút có 0 attack."""
    groups = {"Phút >= 50% attack": minutes["attack_ratio_pct"] >= 50,
              "Phút không có attack": minutes["attack_flow_count"] == 0}
    rows = []
    for name, mask in groups.items():
        part = minutes[mask]
        rows.append({
            "nhom": name,
            "so_phut": len(part),
            "median_flow_count": part["flow_count"].median(),
            "median_total_packets": part["total_packets"].median(),
            "median_total_bytes": part["total_bytes"].median(),
            "median_unique_source_ips": part["unique_source_ips"].median(),
            "median_unique_destination_ips": part["unique_destination_ips"].median(),
        })
    return pd.DataFrame(rows)


# --- B) Schedule -------------------------------------------------------------------
def schedule_table() -> pd.DataFrame:
    frame = pd.DataFrame(UNB_SCHEDULE, columns=["attack_type", "day", "start", "end"])
    frame["start_ts"] = pd.to_datetime(frame["day"] + " " + frame["start"])
    frame["end_ts"] = pd.to_datetime(frame["day"] + " " + frame["end"])
    frame["start_min"] = minute_of_day(frame["start_ts"])
    frame["end_min"] = minute_of_day(frame["end_ts"])
    return frame


def window_compliance(attacks: pd.DataFrame, schedule: pd.DataFrame) -> pd.DataFrame:
    """Tỷ lệ flow mang nhãn nằm trong lịch UNB (nới ± WINDOW_TOLERANCE_MIN phút)."""
    tolerance = pd.Timedelta(minutes=WINDOW_TOLERANCE_MIN)
    rows = []
    for attack, part in attacks.groupby("attack_type"):
        inside = pd.Series(False, index=part.index)
        for row in schedule[schedule["attack_type"] == attack].itertuples():
            inside |= part["timestamp"].between(row.start_ts - tolerance, row.end_ts + tolerance)
        outside = part[~inside]
        rows.append({
            "attack_type": attack,
            "flow_count": len(part),
            "first_seen": part["timestamp"].min(),
            "last_seen": part["timestamp"].max(),
            "active_minutes": part["timestamp"].dt.floor("min").nunique(),
            "in_window_pct": round(100 * float(inside.mean()), 2),
            "outside_flows": len(outside),
        })
    return pd.DataFrame(rows).sort_values("first_seen").reset_index(drop=True)


# --- C) Flow -----------------------------------------------------------------------
def class_medians(path: Path) -> pd.DataFrame:
    cols = ["attack_type", "flow_duration", "packet_length_mean", "flow_packets_s"]
    df = load_columns(cols, path).drop(columns="attack_family")
    df["flow_duration"] = df["flow_duration"].astype("float64").where(lambda s: s >= 0)
    df["flow_packets_s"] = df["flow_packets_s"].where(lambda s: s >= 0)
    out = df.groupby("attack_type").median()
    return out.rename(columns={"flow_duration": "median_flow_duration_us",
                               "packet_length_mean": "median_packet_length_mean",
                               "flow_packets_s": "median_flow_packets_s"}).reset_index()


def flag_rates(path: Path) -> pd.DataFrame:
    df = load_columns(["attack_type", *FLAG_COLUMNS], path).drop(columns="attack_family")
    # Các cột *_flag_count chỉ nhận 0/1 (xem feature_profile Task 1) nên trung bình là tỷ lệ flow.
    rates = df.astype({c: "float64" for c in FLAG_COLUMNS}).groupby("attack_type").mean()
    return rates.rename(columns=FLAG_COLUMNS)


# --- E) Anomaly --------------------------------------------------------------------
def threshold_sensitivity(monday_counts: pd.Series, evaluated: pd.DataFrame) -> pd.DataFrame:
    """Kết quả với nhiều mức ngưỡng, để kết luận không phụ thuộc vào một con số được chọn."""
    max_flows = float(monday_counts.max())
    candidates = {"P99 Thứ 2": float(monday_counts.quantile(0.99)), "Max Thứ 2 (dùng chính)": max_flows,
                  "1,5 × max Thứ 2": 1.5 * max_flows, "2 × max Thứ 2": 2 * max_flows}
    has_attack = evaluated["attack_flow_count"] > 0
    rows = []
    for name, threshold in candidates.items():
        flagged = evaluated["flow_count"] > threshold
        scan_hour = (evaluated["capture_day"] == "2017-07-06") & (evaluated["bucket_minute"].dt.hour == 15)
        rows.append({
            "nguong": name,
            "flows_per_minute": round(threshold),
            "phut_vuot_nguong": int(flagged.sum()),
            "phut_co_attack": int((flagged & has_attack).sum()),
            "phut_khong_attack": int((flagged & ~has_attack).sum()),
            "trong_do_thu5_15h": int((flagged & ~has_attack & scan_hour).sum()),
            "ty_le_phut_attack_bat_duoc_pct": round(100 * float((flagged & has_attack).sum() / has_attack.sum()), 1),
        })
    return pd.DataFrame(rows)


def volume_recall(minutes: pd.DataFrame, attacks: pd.DataFrame) -> pd.DataFrame:
    flagged = set(minutes.loc[minutes["flagged"], "bucket_minute"])
    active = attacks.assign(bucket=attacks["timestamp"].dt.floor("min"))[["attack_type", "bucket"]].drop_duplicates()
    active["flagged"] = active["bucket"].isin(flagged)
    out = active.groupby("attack_type")["flagged"].agg(attack_minutes="size", flagged_minutes="sum").reset_index()
    out["recall_pct"] = (100 * out["flagged_minutes"] / out["attack_minutes"]).round(1)
    out["attack_family"] = out["attack_type"].map(ATTACK_FAMILY)
    return out


# --- F) Nhãn -----------------------------------------------------------------------
def scanner_evidence(flows: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    day = flows[(flows["capture_day"] == "2017-07-06") & (flows["source_ip"] == SCANNER_IP)]
    per_minute = day.groupby(day["timestamp"].dt.floor("min")).size().rename("flow_count").reset_index()
    per_minute["minute_of_day"] = minute_of_day(per_minute["timestamp"])
    scan = day[day["timestamp"].between(SCAN_START, SCAN_END)]
    before = day[day["timestamp"].between("2017-07-06 13:00:00", "2017-07-06 13:59:59")]
    facts = {
        "scan_window": [SCAN_START, SCAN_END],
        "flows": len(scan),
        "benign_labelled": int((scan["label_binary"] == 0).sum()),
        "infiltration_labelled": int((scan["attack_type"] == "INFILTRATION").sum()),
        "unique_destination_ips": int(scan["destination_ip"].nunique()),
        "unique_destination_ports": int(scan["destination_port"].nunique()),
        "median_flow_duration_us": float(scan["flow_duration"].astype("float64").median()),
        "baseline_13h_flows": len(before),
        "baseline_13h_unique_destination_ports": int(before["destination_port"].nunique()),
    }
    return per_minute, facts


def published_relabel_counts(flows: pd.DataFrame) -> pd.DataFrame:
    """Đếm flow đang mang nhãn BENIGN trong các khung mà Liu et al. đã gán lại là tấn công.

    Là chặn trên: họ còn lọc thêm theo gói tin, điều không làm được khi chỉ có dữ liệu flow.
    """
    rows = []
    for name, source, destination, start, end in PUBLISHED_RELABELS:
        mask = (flows["source_ip"] == source) & flows["timestamp"].between(start, end)
        if destination == "internal":
            # Traffic nền tới web server bị họ loại khỏi đợt quét.
            mask &= flows["destination_ip"].str.startswith("192.168.10.") & (flows["destination_ip"] != "192.168.10.50")
        else:
            mask &= flows["destination_ip"] == destination
        rows.append({"khung": name, "tu": start, "den": end, "flows": int(mask.sum()),
                     "dang_mang_nhan_benign": int((mask & (flows["label_binary"] == 0)).sum())})
    return pd.DataFrame(rows)


def reverse_flow_evidence(flows: pd.DataFrame, schedule: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Flow từ máy nạn nhân về IP firewall (nơi mọi đòn từ ngoài đi qua) mang nhãn BENIGN."""
    reverse = flows[(flows["destination_ip"] == FIREWALL_INTERNAL_IP) & flows["source_ip"].isin(VICTIM_SERVERS)
                    & (flows["label_binary"] == 0)]
    tolerance = pd.Timedelta(minutes=WINDOW_TOLERANCE_MIN)
    inside = pd.Series(False, index=reverse.index)
    for row in schedule.itertuples():
        inside |= reverse["timestamp"].between(row.start_ts - tolerance, row.end_ts + tolerance)
    by_day = reverse.groupby("capture_day").agg(flows=("timestamp", "size")).reset_index()
    by_day["trong_lich_tan_cong"] = inside.groupby(reverse["capture_day"]).sum().to_numpy()

    friday = flows[flows["capture_day"] == "2017-07-07"]
    ddos = friday[friday["attack_type"] == "DDOS"]
    rev_friday = reverse[reverse["capture_day"] == "2017-07-07"]
    series = pd.concat([
        ddos.groupby(ddos["timestamp"].dt.floor("min")).size().rename("attack_flows"),
        rev_friday.groupby(rev_friday["timestamp"].dt.floor("min")).size().rename("reverse_flows"),
    ], axis=1).sort_index()
    # Đủ mọi phút: phút không có flow phải để trống, không nối đường qua.
    series = series.reindex(pd.date_range("2017-07-07 15:00", "2017-07-07 17:00", freq="min"))
    series = series.rename_axis("bucket").reset_index()
    series["minute_of_day"] = minute_of_day(series["bucket"])
    facts = {
        "flows": len(reverse),
        "inside_attack_schedule": int(inside.sum()),
        "from_source_port_80": int((reverse["source_port"] == 80).sum()),
        "share_of_attack_flows_pct": round(100 * len(reverse) / int((flows["label_binary"] == 1).sum()), 2),
    }
    return series, by_day, facts


def bot_beacon(flows: pd.DataFrame) -> pd.DataFrame:
    """Flow BOT sau khi lịch UNB kết thúc (11:02): mỗi máy nhiễm gọi về C2 theo nhịp đều."""
    late = flows[(flows["attack_type"] == "BOT") & (flows["timestamp"] >= "2017-07-07 11:10:00")]
    return (late.groupby(["source_ip", "destination_ip", "destination_port"]).size().rename("flows")
            .reset_index().sort_values("flows", ascending=False))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", type=Path, default=DEFAULT_PARQUET)
    ap.add_argument("--output", type=Path, default=REPO_ROOT / "reports" / "eda" / "task2")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    fig_dir, tab_dir = args.output / "figures", args.output / "tables"
    tab_dir.mkdir(parents=True, exist_ok=True)
    plots.apply_style()
    engine = get_engine()

    log("đọc views")
    daily = coerce_decimals(get_ts_day(engine))
    hourly = coerce_decimals(get_ts_hour(engine))
    minutes = coerce_decimals(get_ts_minute(engine))
    protocols = coerce_decimals(get_dim_protocol(engine))
    attack_dim = coerce_decimals(get_dim_attack_type(engine))
    sources = coerce_decimals(get_dim_source_ip(engine, limit=10))
    destinations = coerce_decimals(get_dim_destination_ip(engine, limit=10))
    ports = coerce_decimals(get_dim_destination_port(engine, limit=15))
    all_sources = coerce_decimals(get_dim_source_ip(engine, limit=100, order_by_attack=True))
    all_destinations = coerce_decimals(get_dim_destination_ip(engine, limit=100, order_by_attack=True))
    all_ports = coerce_decimals(get_dim_destination_port(engine, limit=100))

    for frame in (hourly, minutes):
        frame["capture_day"] = frame["capture_day"].astype(str)
    days = [DAY_LABELS[d] for d in sorted(hourly["capture_day"].unique())]

    log("đọc parquet (các cột view không có)")
    flows = load_columns(["timestamp", "capture_day", "source_ip", "destination_ip", "source_port", "destination_port",
                          "attack_type", "label_binary", "flow_duration"], args.input)
    attacks = flows[flows["label_binary"] == 1]
    schedule = schedule_table()

    # A) Trend
    log("A) trend")
    hour_full = hourly[hourly["hour_of_day"].isin(FULL_HOURS)]
    benign_per_min = hour_matrix(hour_full, hour_full["benign_flow_count"] / hour_full["active_minutes"])
    attack_share = hour_matrix(hour_full, hour_full["attack_ratio_pct"])
    gigabytes = hour_matrix(hour_full, hour_full["total_bytes"] / 1e9)
    hourly.to_csv(tab_dir / "hourly_trend.csv", index=False)
    pd.DataFrame(benign_per_min, index=days, columns=FULL_HOURS).round(1).to_csv(tab_dir / "benign_flows_per_minute.csv")
    plots.save_figure(plots.plot_hour_heatmaps(
        [
            {"values": benign_per_min, "title": "Flow Benign mỗi phút (trung bình trong giờ)",
             "cmap": plots.SEQUENTIAL_CMAP, "fmt": lambda v: f"{v:,.0f}"},
            {"values": attack_share, "title": "Tỷ lệ flow Attack (%)", "cmap": plots.SEQUENTIAL_RED_CMAP,
             "fmt": lambda v: f"{v:.1f}" if v >= 0.05 else ""},
            {"values": gigabytes, "title": "Tổng dung lượng (GB mỗi giờ)", "cmap": plots.SEQUENTIAL_CMAP,
             "fmt": lambda v: f"{v:.1f}"},
        ], days, FULL_HOURS), fig_dir / "f2_2_hour_heatmaps.png")

    minutes["day_label"] = minutes["capture_day"].map(DAY_LABELS)
    minutes["minute_of_day"] = minute_of_day(minutes["bucket_minute"])
    compare_attack_minutes(minutes).to_csv(tab_dir / "attack_vs_normal_minutes.csv", index=False)

    # E) Anomaly (cần trước F2.1 để vẽ ngưỡng)
    log("E) anomaly")
    monday = minutes[minutes["capture_day"] == "2017-07-03"]
    threshold = float(monday["flow_count"].max())
    minutes["flagged"] = minutes["flow_count"] > threshold
    evaluated = minutes[minutes["capture_day"] != "2017-07-03"]
    sensitivity = threshold_sensitivity(monday["flow_count"], evaluated)
    sensitivity.to_csv(tab_dir / "volume_threshold_sensitivity.csv", index=False)
    recall = volume_recall(minutes, attacks)
    recall.to_csv(tab_dir / "volume_detection_recall.csv", index=False)
    plots.save_figure(plots.plot_volume_detection(recall), fig_dir / "f2_8_volume_detection.png")
    false_alarms = evaluated[evaluated["flagged"] & (evaluated["attack_flow_count"] == 0)]
    false_alarms.groupby(["capture_day", false_alarms["bucket_minute"].dt.hour.rename("hour")]).size().rename(
        "flagged_minutes_without_attack").reset_index().to_csv(tab_dir / "flagged_minutes_without_attack.csv", index=False)

    annotations = {
        DAY_LABELS["2017-07-04"]: [(590, "FTP-Patator"), (870, "SSH-Patator")],
        DAY_LABELS["2017-07-05"]: [(620, "Slowloris · Slowhttptest"), (700, "Hulk · GoldenEye"), (922, "Heartbleed")],
        DAY_LABELS["2017-07-06"]: [(580, "Web attacks"), (920, "Infiltration · máy Vista quét mạng")],
        DAY_LABELS["2017-07-07"]: [(632, "Bot"), (900, "PortScan"), (976, "DDoS")],
    }
    plots.save_figure(plots.plot_minute_timeline(minutes, threshold, annotations),
                      fig_dir / "f2_1_minute_timeline.png")

    # B) Schedule
    log("B) lịch tấn công")
    compliance = window_compliance(attacks, schedule)
    compliance.to_csv(tab_dir / "attack_window_compliance.csv", index=False)
    # Hai bảng tĩnh cho Dashboard: chưa có view phút × attack_type (xem docs/visualization_spec.md).
    schedule[["attack_type", "day", "start", "end", "start_min", "end_min"]].to_csv(tab_dir / "unb_schedule.csv", index=False)
    (attacks.groupby(["capture_day", attacks["timestamp"].dt.floor("min").rename("bucket_minute"), "attack_type"],
                     observed=True)
     .size().rename("flow_count").reset_index()
     .to_csv(tab_dir / "attack_activity_by_minute.csv", index=False))
    activity = (attacks.assign(minute_of_day=minute_of_day(attacks["timestamp"]))
                [["attack_type", "attack_family", "minute_of_day"]].drop_duplicates())
    order = compliance["attack_type"].tolist()
    plots.save_figure(plots.plot_attack_windows(activity, schedule, order), fig_dir / "f2_3_attack_windows.png")

    # C) Flow
    log("C) flow")
    medians = class_medians(args.input)
    medians["label_offset"] = medians["attack_type"].map(lambda a: LABEL_OFFSETS.get(a, (8, 3)))
    plots.save_figure(plots.plot_class_fingerprints(medians), fig_dir / "f2_4_class_fingerprints.png")
    rate_compare = attack_dim[["attack_type", "flow_count", "avg_flow_packets_s", "avg_flow_bytes_s"]].merge(
        medians.drop(columns="label_offset"), on="attack_type")
    rate_compare["mean_over_median_packets_s"] = (
        rate_compare["avg_flow_packets_s"] / rate_compare["median_flow_packets_s"].replace(0, np.nan)).round(1)
    rate_compare.to_csv(tab_dir / "class_medians_vs_view_means.csv", index=False)
    attack_dim["attack_family"] = attack_dim["attack_type"].map(ATTACK_FAMILY)
    plots.save_figure(plots.plot_duration_ranges(attack_dim), fig_dir / "f2_11_duration_ranges.png")
    rates = flag_rates(args.input).reindex(attack_dim["attack_type"])
    rates.round(4).to_csv(tab_dir / "tcp_flag_rates.csv")
    plots.save_figure(plots.plot_flag_heatmap(rates), fig_dir / "f2_5_tcp_flags.png")

    # D) Protocol / port / IP
    log("D) protocol, cổng, IP")
    protocols.to_csv(tab_dir / "protocol_summary.csv", index=False)
    ports.to_csv(tab_dir / "top_destination_ports.csv", index=False)
    sources.to_csv(tab_dir / "top_source_ips.csv", index=False)
    destinations.to_csv(tab_dir / "top_destination_ips.csv", index=False)
    plots.save_figure(plots.plot_protocol(protocols), fig_dir / "f2_6_protocol.png")
    plots.save_figure(plots.plot_top_ports(ports), fig_dir / "f2_7_top_ports.png")
    plots.save_figure(plots.plot_top_ips(sources, destinations), fig_dir / "f2_9_top_ips.png")

    # F) Nhãn nghi lỗi
    log("F) flow nghi lỗi nhãn")
    per_minute, scanner_facts = scanner_evidence(flows)
    reverse_series, reverse_by_day, reverse_facts = reverse_flow_evidence(flows, schedule)
    reverse_by_day.to_csv(tab_dir / "reverse_flows_by_day.csv", index=False)
    relabels = published_relabel_counts(flows)
    relabels.to_csv(tab_dir / "published_relabel_windows.csv", index=False)
    beacon = bot_beacon(flows)
    beacon.to_csv(tab_dir / "bot_beacon_after_schedule.csv", index=False)
    scan_spans = schedule[(schedule["attack_type"] == "INFILTRATION") & (schedule["start"] != "14:19")]
    spans = list(zip(scan_spans["start_min"], scan_spans["end_min"]))
    plots.save_figure(plots.plot_label_suspects(per_minute, spans, reverse_series),
                      fig_dir / "f2_10_label_suspects.png")

    total_attack = int(attack_dim.loc[attack_dim["label_binary"] == 1, "flow_count"].sum())
    total_flows = int(daily["flow_count"].sum())
    top_ports_share = float(all_ports["flow_count"].nlargest(3).sum() / total_flows * 100)
    pair = flows.loc[(flows["source_ip"] == "192.168.10.15") & (flows["destination_ip"] == "13.107.4.50"), "capture_day"]
    summary = {
        "volume_threshold_flows_per_minute": threshold,
        "flagged_attack_minutes": int((evaluated["flagged"] & (evaluated["attack_flow_count"] > 0)).sum()),
        "flagged_minutes_without_attack": len(false_alarms),
        "evaluated_minutes_without_attack": int((evaluated["attack_flow_count"] == 0).sum()),
        "evaluated_minutes_with_attack": int((evaluated["attack_flow_count"] > 0).sum()),
        "top_attacker_ip": all_sources.iloc[0]["source_ip"],
        "top_attacker_share_pct": round(100 * float(all_sources.iloc[0]["attack_flow_count"]) / total_attack, 2),
        "top_target_ip": all_destinations.iloc[0]["destination_ip"],
        "top_target_share_pct": round(100 * float(all_destinations.iloc[0]["attack_flow_count"]) / total_attack, 2),
        "top3_ports_flow_share_pct": round(top_ports_share, 2),
        "scanner": scanner_facts,
        "published_relabel_benign_flows": int(relabels["dang_mang_nhan_benign"].sum()),
        "reverse_flows": reverse_facts,
        "daily_transfer_pair_flows": pair.value_counts().sort_index().to_dict(),
    }
    (args.output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str),
                                              encoding="utf-8")
    log(f"xong → {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
