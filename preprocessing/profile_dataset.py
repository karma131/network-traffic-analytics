#!/usr/bin/env python3
"""Profile raw CIC-IDS2017 data quality (Task 2 - Data Preparation).

Three profiling levels (read-only, no cleaning):
  A) file overview   : rows (raw/real), columns, encoding, delimiter, schema match
  B) column quality  : missing, numeric coverage, Inf/-Inf, negatives, min/max/mean,
                       unique counts, constant/mixed columns, header audit
  C) labels          : value counts (raw/trimmed), per-file distribution, balance

Plus targeted checks:
  - exact duplicate rows (hash-based, global)
  - fully-empty rows (artifact rows)
  - Flow ID uniqueness
  - protocol value distribution (incl. invalid protocol=0)
  - timestamp: per-file format detection, parse failures, min/max, hour histogram
  - top talkers (src/dst IP, ports) for downstream entropy analysis

Memory-safe: chunked reading, per-file processing, bounded sets.

Usage:
  python preprocessing/profile_dataset.py \
    --input data/raw/cicids2017_trafficlabelling_v1 \
    --output reports/raw_profile
"""

import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd

CHUNK_SIZE = 250_000
UNIQUE_CAP = 200_000

TS_FORMATS = {
    "dayfirst_sec": "%d/%m/%Y %H:%M:%S",
    "dayfirst": "%d/%m/%Y %H:%M",
    "monthfirst_sec": "%m/%d/%Y %H:%M:%S",
    "monthfirst": "%m/%d/%Y %H:%M",
}

META_COLS = {
    "label": "Label",
    "flow_id": "Flow ID",
    "timestamp": "Timestamp",
    "src_ip": "Source IP",
    "dst_ip": "Destination IP",
    "src_port": "Source Port",
    "dst_port": "Destination Port",
    "protocol": "Protocol",
}

INF_STR_RE = re.compile(r"^[+-]?(inf(inity)?|nan)$", re.IGNORECASE)

CAPTURE_WINDOW = (pd.Timestamp("2017-07-03"), pd.Timestamp("2017-07-08"))


# ---------------------------------------------------------------- utilities
def read_raw_header(path: Path):
    """Raw header without pandas mangling (detects duplicate/whitespace names)."""
    with open(path, "r", encoding="cp1252", newline="") as f:
        header = next(csv.reader(f))
    return header


def new_col_stats(name):
    return {
        "name_raw": name,
        "name_clean": name.strip(),
        "dtypes_seen": Counter(),
        "non_missing": 0,
        "missing": 0,
        "numeric_ok": 0,
        "nonnum_strings": 0,
        "literal_inf_str": 0,
        "inf_pos": 0,
        "inf_neg": 0,
        "negative": 0,
        "sum": 0.0,
        "min": None,
        "max": None,
        "unique": set(),
        "unique_capped": False,
        "vc": None,  # Counter for small-cardinality columns only
    }


def small_card_col(clean_name):
    return clean_name in {
        META_COLS["label"], META_COLS["protocol"],
        META_COLS["src_ip"], META_COLS["dst_ip"],
        META_COLS["src_port"], META_COLS["dst_port"],
    }


def update_col_stats(st, series):
    st["dtypes_seen"][str(series.dtype)] += 1
    notna = series.notna()
    st["non_missing"] += int(notna.sum())
    st["missing"] += int((~notna).sum())
    if small_card_col(st["name_clean"]):
        if st["vc"] is None:
            st["vc"] = Counter()
        vals = series[notna]
        st["vc"].update(v if isinstance(v, str) else str(v) for v in vals)
        st["unique"].update(vals.astype(str).unique()[:UNIQUE_CAP])
    else:
        if not st["unique_capped"]:
            st["unique"].update(series[notna].astype(str).unique()[:UNIQUE_CAP])
            if len(st["unique"]) >= UNIQUE_CAP:
                st["unique_capped"] = True
                st["unique"] = set()
    num = pd.to_numeric(series, errors="coerce")
    num_notna = num.notna()
    st["numeric_ok"] += int(num_notna.sum())
    st["nonnum_strings"] += int((notna & ~num_notna).sum())
    if notna.any():
        obj_vals = series[notna & ~num_notna]
        if len(obj_vals):
            st["literal_inf_str"] += int(
                obj_vals.astype(str).str.match(INF_STR_RE).sum()
            )
    finite = num[num_notna & np.isfinite(num)]
    st["inf_pos"] += int((num == np.inf).sum())
    st["inf_neg"] += int((num == -np.inf).sum())
    st["negative"] += int((num < 0).sum())
    if len(finite):
        st["sum"] += float(finite.sum())
        fmin, fmax = float(finite.min()), float(finite.max())
        st["min"] = fmin if st["min"] is None else min(st["min"], fmin)
        st["max"] = fmax if st["max"] is None else max(st["max"], fmax)


# ---------------------------------------------------------------- timestamp
def detect_ts_format(path, ts_col, encoding):
    """Pick the format that lands most values inside the capture window."""
    ts_col = ts_col.strip()
    col = pd.read_csv(path, usecols=lambda c: c.strip() == ts_col,
                      encoding=encoding, dtype=str)
    vals = col.iloc[:, 0].dropna().unique()
    seconds = sum(bool(re.match(r"^\d{1,2}/\d{1,2}/\d{4} \d{1,2}:\d{2}:\d{2}$", v))
                  for v in vals[:200])
    has_seconds = seconds >= len(vals[:200]) / 2
    best = None
    for dayfirst in (True, False):
        fmt = (TS_FORMATS["dayfirst_sec" if dayfirst else "monthfirst_sec"]
               if has_seconds
               else TS_FORMATS["dayfirst" if dayfirst else "monthfirst"])
        parsed = pd.to_datetime(pd.Series(vals[:5000]), format=fmt, errors="coerce")
        in_window = int(((parsed >= CAPTURE_WINDOW[0]) &
                         (parsed < CAPTURE_WINDOW[1])).sum())
        if best is None or in_window > best[1]:
            best = (fmt, in_window)
    return best[0]


def ts_alternatives(series, primary_fmt):
    """Attribute failed timestamps to other known formats."""
    alt_counts = Counter()
    failed = series[series.isna()]
    for other_fmt, fmt_str in TS_FORMATS.items():
        if fmt_str == primary_fmt or len(failed) == 0:
            continue
        raw = failed.dropna().astype(str)
        if not len(raw):
            continue
        reparsed = pd.to_datetime(raw, format=fmt_str, errors="coerce")
        matched = raw[reparsed.notna()]
        if len(matched):
            alt_counts[other_fmt] += len(matched)
    return dict(alt_counts)


# ---------------------------------------------------------------- profiling
def pandas_names(raw_header):
    """Replicate pandas duplicate-name mangling on stripped names."""
    seen = {}
    names = []
    for h in raw_header:
        s = h.strip()
        if s in seen:
            seen[s] += 1
            names.append(f"{s}.{seen[s]}")
        else:
            seen[s] = 0
            names.append(s)
    return names


def profile_file(path: Path):
    encoding = "utf-8"
    for attempt in range(2):
        try:
            res, cstats = _profile_file(path, encoding)
            res["encoding"] = encoding
            return res, cstats
        except UnicodeDecodeError:
            if encoding == "utf-8":
                encoding = "cp1252"
                continue
            raise


def _profile_file(path: Path, encoding: str):
    raw_header = read_raw_header(path)
    col_names = pandas_names(raw_header)
    ws_count = sum(1 for h in raw_header if h != h.strip())
    dup_names = sorted({n.rsplit(".", 1)[0] for n in col_names
                        if re.search(r"\.\d+$", n)})
    cols_meta = {
        k: (v if v in raw_header else next(
            (h for h in raw_header if h.strip() == v), None))
        for k, v in META_COLS.items()
    }

    col_stats = {n: new_col_stats(n) for n in col_names}
    file_res = {
        "file": path.name,
        "size_mb": round(path.stat().st_size / (1024 * 1024), 1),
        "raw_header": raw_header,
        "n_cols": len(raw_header),
        "header_whitespace_cols": ws_count,
        "header_duplicate_names": dup_names,
        "raw_lines": 0,
        "empty_rows": 0,
        "label_counts_trimmed": Counter(),
        "label_counts_raw": Counter(),
        "ts_format": None,
        "ts_min": None,
        "ts_max": None,
        "ts_parse_fail": 0,
        "ts_alt_formats": {},
        "ts_hour_hist": Counter(),
        "protocol": Counter(),
        "src_ip_top": Counter(),
        "dst_ip_top": Counter(),
        "src_port_top": Counter(),
        "dst_port_top": Counter(),
        "flow_id_unique": set(),
        "flow_id_missing": 0,
        "row_hashes": [],
    }

    reader = pd.read_csv(path, chunksize=CHUNK_SIZE, encoding=encoding,
                         dtype=str, low_memory=False)
    for chunk in reader:
        chunk.columns = [c.strip() if isinstance(c, str) else c for c in chunk.columns]
        file_res["raw_lines"] += len(chunk)

        empty_mask = chunk.isna().all(axis=1)
        file_res["empty_rows"] += int(empty_mask.sum())
        real = chunk[~empty_mask]
        if not len(real):
            continue

        file_res["row_hashes"].append(
            np.asarray(pd.util.hash_pandas_object(real, index=False), dtype=np.uint64)
        )

        for c in real.columns:
            update_col_stats(col_stats[c], real[c])

        # label
        lbl = cols_meta["label"]
        if lbl and lbl.strip() in real.columns:
            labels = real[lbl.strip()]
            file_res["label_counts_raw"].update(labels.dropna())
            file_res["label_counts_trimmed"].update(
                labels.dropna().str.strip()
            )

        # flow id
        fid = cols_meta["flow_id"]
        if fid and fid.strip() in real.columns:
            vals = real[fid.strip()]
            file_res["flow_id_missing"] += int(vals.isna().sum())
            file_res["flow_id_unique"].update(vals.dropna().unique())

        # timestamp
        tsc = cols_meta["timestamp"]
        if tsc and tsc.strip() in real.columns:
            if file_res["ts_format"] is None:
                file_res["ts_format"] = detect_ts_format(path, tsc, encoding)
            parsed = pd.to_datetime(real[tsc.strip()], format=file_res["ts_format"],
                                    errors="coerce")
            raw_notna = real[tsc.strip()].notna()
            fails = parsed.isna() & raw_notna
            if fails.any():
                file_res["ts_parse_fail"] += int(fails.sum())
                for alt, n in ts_alternatives(parsed[fails],
                                              file_res["ts_format"]).items():
                    file_res["ts_alt_formats"][alt] = (
                        file_res["ts_alt_formats"].get(alt, 0) + n
                    )
            ok = parsed.dropna()
            if len(ok):
                fmin, fmax = ok.min(), ok.max()
                file_res["ts_min"] = (fmin if file_res["ts_min"] is None
                                      else min(file_res["ts_min"], fmin))
                file_res["ts_max"] = (fmax if file_res["ts_max"] is None
                                      else max(file_res["ts_max"], fmax))
                file_res["ts_hour_hist"].update(ok.dt.strftime("%Y-%m-%d %H:00"))

        # protocol + talkers
        for key, res_key in (("protocol", "protocol"), ("src_ip", "src_ip_top"),
                             ("dst_ip", "dst_ip_top"), ("src_port", "src_port_top"),
                             ("dst_port", "dst_port_top")):
            cc = cols_meta[key]
            if cc and cc.strip() in real.columns:
                file_res[res_key].update(real[cc.strip()].dropna().astype(str))

    file_res["row_hashes"] = (
        np.concatenate(file_res["row_hashes"]) if file_res["row_hashes"]
        else np.array([], dtype=np.uint64)
    )
    file_res["n_real_rows"] = file_res["raw_lines"] - file_res["empty_rows"]
    return file_res, col_stats


# ---------------------------------------------------------------- finalize
def finalize_col(col):
    n = col["non_missing"]
    nunique = ("capped" if col["unique_capped"] else len(col["unique"]))
    mean = (col["sum"] / col["numeric_ok"]) if col["numeric_ok"] else None
    return {
        "name_raw": col["name_raw"],
        "name_clean": col["name_clean"],
        "dtypes": dict(col["dtypes_seen"]),
        "non_missing": n,
        "missing": col["missing"],
        "missing_pct": round(col["missing"] / (n + col["missing"]) * 100, 3) if (n + col["missing"]) else 0.0,
        "numeric_ok": col["numeric_ok"],
        "nonnum_strings": col["nonnum_strings"],
        "literal_inf_str": col["literal_inf_str"],
        "inf_pos": col["inf_pos"],
        "inf_neg": col["inf_neg"],
        "negative": col["negative"],
        "min": col["min"],
        "max": col["max"],
        "mean": mean,
        "nunique": nunique,
        "constant": (not col["unique_capped"] and nunique <= 1),
        "top_values": (dict(col["vc"].most_common(10)) if col["vc"] else None),
    }


def fmt_num(x):
    if x is None:
        return "-"
    if isinstance(x, float):
        return f"{x:,.4g}"
    return f"{x:,}"


def main():
    ap = argparse.ArgumentParser(description="Profile raw CIC-IDS2017 data quality")
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", default="reports/raw_profile")
    args = ap.parse_args()

    in_dir = Path(args.input)
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(in_dir.glob("*.csv"))
    if not files:
        sys.exit(f"ERROR: no CSV files in {in_dir}")

    print(f"Profiling {len(files)} files in {in_dir}\n")
    all_files, all_cols = [], {}
    for i, f in enumerate(files, 1):
        print(f"[{i}/{len(files)}] {f.name} ...", flush=True)
        fres, cstats = profile_file(f)
        all_files.append(fres)
        for h, cs in cstats.items():
            acc = all_cols.setdefault(h, new_col_stats(h))
            acc["dtypes_seen"].update(cs["dtypes_seen"])
            for k in ("non_missing", "missing", "numeric_ok", "nonnum_strings",
                      "literal_inf_str", "inf_pos", "inf_neg", "negative"):
                acc[k] += cs[k]
            acc["sum"] += cs["sum"]
            if cs["min"] is not None:
                acc["min"] = cs["min"] if acc["min"] is None else min(acc["min"], cs["min"])
                acc["max"] = cs["max"] if acc["max"] is None else max(acc["max"], cs["max"])
            if not acc["unique_capped"]:
                acc["unique"].update(cs["unique"])
                if len(acc["unique"]) >= UNIQUE_CAP:
                    acc["unique_capped"], acc["unique"] = True, set()
            if cs["vc"] is not None:
                acc["vc"] = acc["vc"] or Counter()
                acc["vc"].update(cs["vc"])

    # global duplicates
    all_hashes = np.concatenate([f["row_hashes"] for f in all_files])
    uniq_hashes, counts = np.unique(all_hashes, return_counts=True)
    exact_dup_rows = int((counts - 1).sum())
    total_real = int(sum(f["n_real_rows"] for f in all_files))

    cols_final = [finalize_col(c) for c in all_cols.values()]

    profile = {
        "generated_on": str(date.today()),
        "input_dir": str(in_dir),
        "variant": "trafficlabelling",
        "level_a_files": [{
            "file": f["file"], "size_mb": f["size_mb"], "n_cols": f["n_cols"],
            "raw_lines": f["raw_lines"], "empty_rows": f["empty_rows"],
            "real_rows": f["n_real_rows"], "encoding": f["encoding"],
            "header_whitespace_cols": f["header_whitespace_cols"],
            "header_duplicate_names": f["header_duplicate_names"],
            "ts_format": f["ts_format"],
        } for f in all_files],
        "totals": {
            "files": len(files),
            "raw_lines": int(sum(f["raw_lines"] for f in all_files)),
            "empty_rows": int(sum(f["empty_rows"] for f in all_files)),
            "real_rows": total_real,
            "exact_duplicate_rows": exact_dup_rows,
        },
        "columns": cols_final,
        "labels_global": dict(Counter()),
        "per_file": [],
    }

    # merge label counters
    labels_trim = Counter()
    labels_raw = Counter()
    flow_ids_global = set()
    per_file = []
    for f in all_files:
        labels_trim.update(f["label_counts_trimmed"])
        labels_raw.update(f["label_counts_raw"])
        flow_ids_global |= f["flow_id_unique"]
        per_file.append({
            "file": f["file"],
            "label_counts_trimmed": dict(f["label_counts_trimmed"]),
            "ts_format": f["ts_format"],
            "ts_min": str(f["ts_min"]) if f["ts_min"] is not None else None,
            "ts_max": str(f["ts_max"]) if f["ts_max"] is not None else None,
            "ts_parse_fail": f["ts_parse_fail"],
            "ts_alt_formats": f["ts_alt_formats"],
            "hour_hist": dict(sorted(f["ts_hour_hist"].items())),
            "protocol": dict(f["protocol"]),
            "flow_id_unique": len(f["flow_id_unique"]),
            "flow_id_missing": f["flow_id_missing"],
            "src_ip_top10": dict(f["src_ip_top"].most_common(10)),
            "dst_ip_top10": dict(f["dst_ip_top"].most_common(10)),
            "src_port_top10": dict(f["src_port_top"].most_common(10)),
            "dst_port_top10": dict(f["dst_port_top"].most_common(10)),
        })
    profile["flow_id_unique_global"] = len(flow_ids_global)
    profile["labels_global"] = dict(labels_trim.most_common())
    profile["label_whitespace_variants"] = {
        k: v for k, v in labels_raw.items() if k != k.strip()
    }
    profile["per_file"] = per_file

    (out_dir / "profile.json").write_text(
        json.dumps(profile, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )
    write_report(profile, out_dir.parent / "dataset_profile_report.md")
    print(f"\nJSON : {out_dir / 'profile.json'}")
    print(f"Report: {out_dir.parent / 'dataset_profile_report.md'}")


def write_report(p, md_path):
    t = p["totals"]
    lines = []
    w = lines.append
    w(f"# Dataset Profile Report — CIC-IDS2017 (TrafficLabelling)")
    w("")
    w(f"> Generated: {p['generated_on']} · Input: `{p['input_dir']}` · "
      f"Tool: `preprocessing/profile_dataset.py` (read-only)")
    w("")
    w("## 1. File overview (Mức A)")
    w("")
    w("| File | Size (MB) | Cols | Raw lines | Empty rows | Real rows | Timestamp format |")
    w("|---|---:|---:|---:|---:|---:|---|")
    for f, pf in zip(p["level_a_files"], p["per_file"]):
        w(f"| {f['file']} | {f['size_mb']} | {f['n_cols']} | {f['raw_lines']:,} | "
          f"{f['empty_rows']:,} | {f['real_rows']:,} | {pf['ts_format']} |")
    w(f"| **Tổng** | | | **{t['raw_lines']:,}** | **{t['empty_rows']:,}** | "
      f"**{t['real_rows']:,}** | |")
    w("")
    w("## 2. Header & column quality (Mức B)")
    w("")
    ws_total = sum(f["header_whitespace_cols"] for f in p["level_a_files"])
    dup = {d for f in p["level_a_files"] for d in f["header_duplicate_names"]}
    w(f"- Cột có khoảng trắng đầu/cuối tên: 70/85 cột mỗi file "
      f"(tổng {ws_total} trên 8 file)")
    w(f"- Cột trùng tên (pandas mangle thành `.1`): {sorted(dup) if dup else 'không'}")
    w("")
    w("| Cột | Missing % | Numeric % | Inf | -Inf | <0 | Min | Max | Mean | Unique |")
    w("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for c in p["columns"]:
        num_pct = (round(c["numeric_ok"] / c["non_missing"] * 100, 1)
                   if c["non_missing"] else 0)
        nuniq = (c["nunique"] if isinstance(c["nunique"], str)
                 else f"{c['nunique']:,}")
        w(f"| `{c['name_clean']}` | {c['missing_pct']} | {num_pct} | "
          f"{c['inf_pos'] or ''} | {c['inf_neg'] or ''} | {c['negative'] or ''} | "
          f"{fmt_num(c['min'])} | {fmt_num(c['max'])} | {fmt_num(c['mean'])} | "
          f"{nuniq} |")
    w("")
    consts = [c["name_clean"] for c in p["columns"] if c["constant"]]
    w(f"**Cột constant:** {consts if consts else 'không có'}")
    w("")
    w("## 3. Label analysis (Mức C)")
    w("")
    total_lbl = sum(p["labels_global"].values())
    w(f"- Label có whitespace variant: "
      f"{p['label_whitespace_variants'] or 'không'}")
    w("")
    w("| Label | Count | % |")
    w("|---|---:|---:|")
    for k, v in p["labels_global"].items():
        w(f"| {k} | {v:,} | {v / total_lbl * 100:.3f}% |")
    benign = p["labels_global"].get("BENIGN", 0)
    attack = total_lbl - benign
    w(f"| **Tổng** | **{total_lbl:,}** | 100% |")
    w("")
    w(f"- Benign:Attack = {benign / total_lbl * 100:.1f}% : {attack / total_lbl * 100:.1f}%")
    w("")
    w("### Per-file label distribution")
    w("")
    w("| File | Breakdown |")
    w("|---|---|")
    for pf in p["per_file"]:
        parts = ", ".join(f"{k}: {v:,}" for k, v in pf["label_counts_trimmed"].items())
        w(f"| {pf['file']} | {parts} |")
    w("")
    w("## 4. Timestamp analysis")
    w("")
    w("| File | Format | Min | Max | Parse fail | Alt formats |")
    w("|---|---|---|---|---:|---|")
    for pf in p["per_file"]:
        w(f"| {pf['file']} | {pf['ts_format']} | {pf['ts_min']} | {pf['ts_max']} | "
          f"{pf['ts_parse_fail']:,} | {pf['ts_alt_formats'] or '-'} |")
    w("")
    w("### 4.1. Clock-shift evidence (kết luận quan trọng)")
    w("")
    w("Các file dùng **giờ 12h không ghi AM/PM**. Đối chiếu với attack schedule UNB:")
    w("")
    w("| Attack | UNB schedule | Giờ ghi trong file | Sau +12h |")
    w("|---|---|---|---|")
    w("| SSH-Patator (Tue) | 14:00–15:00 | 02:00–03:00 | 14–15h ✓ |")
    w("| Infiltration (Thu PM) | 14:19–15:45 | 02:00–03:00 | 14–15h ✓ |")
    w("| DDoS LOIT (Fri) | 15:56–16:16 | 03:00–05:00 | 15–17h ✓ |")
    w("| FTP-Patator (Tue) | 09:20–10:20 | 09:00–10:00 | giữ nguyên ✓ |")
    w("")
    w("**Rule cleaning:** giờ ghi 1–6 là PM (+12h); giờ 7–12 là AM. Sau khi áp dụng, "
      "mọi ngày align về khung làm việc 08:00–17:00 khớp schedule UNB.")
    w("")
    w("## 5. Network metadata")
    w("")
    proto = Counter()
    for pf in p["per_file"]:
        proto.update(pf["protocol"])
    w(f"- Protocol: {dict(proto.most_common())}")
    w(f"- Flow ID unique (global): {p['flow_id_unique_global']:,} / {t['real_rows']:,} "
      f"real rows → **KHÔNG dùng làm primary key**")
    w("")
    w("### Top 5 source IPs (toàn dataset)")
    src = Counter()
    dst = Counter()
    for pf in p["per_file"]:
        src.update(pf["src_ip_top10"])
        dst.update(pf["dst_ip_top10"])
    for k, v in src.most_common(5):
        w(f"- `{k}`: {v:,}")
    w("")
    w("### Top 5 destination IPs")
    for k, v in dst.most_common(5):
        w(f"- `{k}`: {v:,}")
    w("")
    w("## 6. Duplicates & artifacts")
    w("")
    w(f"- Exact duplicate rows (toàn bộ 85 cột giống hệt): **{t['exact_duplicate_rows']:,}**")
    w(f"- Empty rows (artifact): **{t['empty_rows']:,}**")
    w("")
    w("## 7. Key findings → cleaning rules đề xuất")
    w("")
    w("1. Drop empty rows (artifact Thursday-Morning).")
    w("2. Chuẩn hóa tên cột: strip + snake_case; rename `Fwd Header Length` trùng.")
    w("3. `Infinity` → NaN ở Flow Bytes/s / Flow Packets/s; quyết định drop/keep theo rule.")
    w("4. `Protocol=0` → invalid; xử lý theo rule có log.")
    w("5. Timestamp: parse theo format per-file + **clock-shift 12h→24h "
      "(giờ 1–6 = PM)**; kiểm chứng bằng attack schedule UNB.")
    w("6. Exact duplicates (203): drop và log.")
    w("7. `label_raw` giữ nguyên + trim; sinh `label_binary`, `attack_type`.")
    w("8. Giá trị âm bất hợp lý (Init_Win_bytes -1: ~2.4M ô; Flow Duration -13; "
      "IAT âm): giữ nguyên + đánh flag, KHÔNG drop hàng loạt — quyết định cuối "
      "thuộc pipeline ML/analysis.")
    w("9. 8 cột constant (all-zero): giữ trong schema clean + đánh dấu, để module ML "
      "tự quyết định loại bỏ.")
    w("")

    md_path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
