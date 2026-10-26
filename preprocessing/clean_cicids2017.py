#!/usr/bin/env python3
"""Clean CIC-IDS2017 TrafficLabelling (Task 3 - Data Preparation).

Cleaning rules (all logged to reports/cleaning_log.json):
  R1  drop fully-empty rows (all columns NaN)            [288,602 expected]
  R2  drop exact duplicate rows (all 85 columns equal;
      within-file then across files)                     [203 expected]
  R3  column names: strip whitespace -> snake_case
      (pandas-mangled duplicate -> *_1)
  R4  numeric coercion: object columns -> numeric, non-parsable -> NaN
  R5  +Inf/-Inf -> NaN (counted per column)             [4,376 expected]
  R6  timestamp: per-file format parse + 12-hour clock fix
      (recorded hour 1-6 = PM -> +12h; verified vs UNB attack schedule)
  R7  label: trim -> label_raw; label_binary (BENIGN=0, attack=1);
      attack_type via configs/dataset_config.yaml -> label_mapping
  R8  provenance columns: source_file, capture_day
  R9  invalid negatives & constant columns: KEPT as-is, documented
      (no silent value edits; final handling belongs to analysis/ML)
  R10 integral-valued numeric columns -> Int64; timestamp -> datetime64

Output:
  data/processed/clean_cicids2017.parquet   (deliverable source of truth)
  data/sample/cicids2017_sample.csv         (stratified, committable)
  reports/cleaning_log.json                 (reproducibility log)

Usage:
  python preprocessing/clean_cicids2017.py \
    --input data/raw/cicids2017_trafficlabelling_v1 \
    --output data/processed/clean_cicids2017.parquet
"""

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from profile_dataset import META_COLS, detect_ts_format

CONFIG = Path(__file__).resolve().parent.parent / "configs" / "dataset_config.yaml"


# ---------------------------------------------------------------- helpers
def to_snake(name: str) -> str:
    s = re.sub(r"[^0-9a-zA-Z]+", "_", name.strip())
    return re.sub(r"_+", "_", s).strip("_").lower()


def load_yaml(path: Path):
    try:
        import yaml
    except ImportError:
        return None
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def read_with_fallback(path: Path):
    """Read whole file; fall back to cp1252 when utf-8 hits bad bytes."""
    for enc in ("utf-8", "cp1252"):
        try:
            df = pd.read_csv(path, encoding=enc, low_memory=False)
            return df, enc
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"cannot decode {path}")


def fix_dtypes(df: pd.DataFrame, stats: dict):
    """Integral float columns -> nullable Int64; record final dtypes."""
    for c in df.columns:
        col = df[c]
        if pd.api.types.is_float_dtype(col) and col.notna().any():
            v = col.dropna()
            if (v == v.astype("int64")).all():
                try:
                    df[c] = col.astype("Int64")
                except (TypeError, ValueError, OverflowError):
                    pass
    stats["dtypes_final"] = {c: str(t) for c, t in df.dtypes.items()}


def clean_file(path: Path, label_map: dict):
    encoding = None
    for enc in ("utf-8", "cp1252"):
        try:
            df = pd.read_csv(path, encoding=enc, low_memory=False)
            encoding = enc
            break
        except UnicodeDecodeError:
            continue
    if encoding is None:
        raise RuntimeError(f"cannot decode {path}")

    st = {"file": path.name, "encoding": encoding, "rows_in": len(df)}

    # R3 column names
    df.columns = [to_snake(c) for c in df.columns]
    df = df.rename(columns={"label": "label_raw"})

    # R1 empty rows
    empty_mask = df.isna().all(axis=1)
    st["empty_rows_dropped"] = int(empty_mask.sum())
    df = df[~empty_mask].copy()

    # R4 numeric coercion on object columns (except true string columns)
    str_cols = {"flow_id", "source_ip", "destination_ip", "timestamp", "label_raw"}
    coerced = Counter()
    for c in df.columns:
        if c in str_cols or df[c].dtype != object:
            continue
        num = pd.to_numeric(df[c], errors="coerce")
        n_bad = int((df[c].notna() & num.isna()).sum())
        if n_bad:
            coerced[c] = n_bad
        df[c] = num
    st["nonnumeric_coerced"] = dict(coerced)

    # R5 Inf -> NaN
    inf_counts = Counter()
    for c in df.columns:
        if pd.api.types.is_numeric_dtype(df[c]):
            m = np.isinf(df[c].to_numpy(dtype="float64", na_value=np.nan))
            if m.any():
                inf_counts[c] = int(m.sum())
                df.loc[m, c] = np.nan
    st["inf_to_nan"] = dict(inf_counts)

    # R2 dedupe hash (raw 85 columns, before derived columns)
    df["__rowhash"] = pd.util.hash_pandas_object(df, index=False).to_numpy()
    before = len(df)
    df = df.drop_duplicates(subset="__rowhash", keep="first")
    st["dup_within_file_dropped"] = before - len(df)

    # R6 timestamp + 12h clock fix
    fmt = detect_ts_format(path, " Timestamp", encoding)
    ts = pd.to_datetime(df["timestamp"], format=fmt, errors="coerce")
    st["ts_parse_fail"] = int(ts.isna().sum())
    shift_mask = ts.dt.hour.between(1, 6)
    st["ts_clock_shifted_rows"] = int(shift_mask.sum())
    ts = ts.where(~shift_mask, ts + pd.Timedelta(hours=12))
    df["timestamp"] = ts

    # R8 provenance
    df["source_file"] = path.name
    df["capture_day"] = ts.dt.strftime("%Y-%m-%d")

    # R7 labels
    df["label_raw"] = df["label_raw"].astype("string").str.strip()
    df["attack_type"] = df["label_raw"].map(label_map)
    st["label_unmapped"] = int(df["attack_type"].isna().sum())
    df["label_binary"] = (df["label_raw"] != "BENIGN").astype("int8")

    # R10 dtypes
    fix_dtypes(df, st)

    st["rows_out"] = len(df)
    st["ts_format"] = fmt
    st["ts_min"] = str(df["timestamp"].min())
    st["ts_max"] = str(df["timestamp"].max())
    st["ts_hour_min"] = int(df["timestamp"].dt.hour.min())
    st["ts_hour_max"] = int(df["timestamp"].dt.hour.max())
    st["label_counts"] = {k: int(v) for k, v in
                          df["attack_type"].value_counts().items()}
    return df, st


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Clean CIC-IDS2017 TrafficLabelling")
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", default="data/processed/clean_cicids2017.parquet")
    ap.add_argument("--sample", default="data/sample/cicids2017_sample.csv")
    ap.add_argument("--log", default="reports/cleaning_log.json")
    ap.add_argument("--sample-cap", type=int, default=3000,
                    help="max rows per attack_type in the sample CSV")
    args = ap.parse_args()

    in_dir = Path(args.input)
    files = sorted(in_dir.glob("*.csv"))
    if not files:
        sys.exit(f"ERROR: no CSV files in {in_dir}")

    cfg = load_yaml(CONFIG) or {}
    label_map = cfg.get("label_mapping") or {
        "BENIGN": "BENIGN", "DoS Hulk": "DOS_HULK", "DoS GoldenEye": "DOS_GOLDENEYE",
        "DoS slowloris": "DOS_SLOWLORIS", "DoS Slowhttptest": "DOS_SLOWHTTPTEST",
        "FTP-Patator": "FTP_PATATOR", "SSH-Patator": "SSH_PATATOR", "Bot": "BOT",
        "PortScan": "PORTSCAN", "DDoS": "DDOS", "Infiltration": "INFILTRATION",
        "Heartbleed": "HEARTBLEED", "Web Attack – Brute Force": "WEB_ATTACK_BRUTE_FORCE",
        "Web Attack – XSS": "WEB_ATTACK_XSS",
        "Web Attack – Sql Injection": "WEB_ATTACK_SQL_INJECTION",
    }

    frames, file_stats = [], []
    for i, f in enumerate(files, 1):
        print(f"[{i}/{len(files)}] cleaning {f.name} ...", flush=True)
        df, st = clean_file(f, label_map)
        st["label_unmapped"] = int(df["attack_type"].isna().sum())
        frames.append(df)
        file_stats.append(st)
        print(f"    rows {st['rows_in']:,} -> {st['rows_out']:,} | "
              f"empty {st['empty_rows_dropped']:,} | dup {st['dup_within_file_dropped']} | "
              f"shifted {st['ts_clock_shifted_rows']:,} | {st['ts_min']} -> {st['ts_max']}")

    # chronological concat
    frames.sort(key=lambda d: d["timestamp"].min())
    full = pd.concat(frames, ignore_index=True)
    del frames

    # R2 global cross-file dedupe
    n_before = len(full)
    full = full.drop_duplicates(subset="__rowhash", keep="first")
    cross_dup = n_before - len(full)

    # drop helper + sort
    full = full.drop(columns="__rowhash").sort_values(
        ["timestamp", "source_file"], kind="stable").reset_index(drop=True)

    # R2 note: duplicated column fwd_header_length_1 identical check
    dup_col_identical = None
    if {"fwd_header_length", "fwd_header_length_1"} <= set(full.columns):
        a = full["fwd_header_length"]
        b = full["fwd_header_length_1"]
        dup_col_identical = bool((a.eq(b) | (a.isna() & b.isna())).all())

    # validation
    log = {
        "generated_on": date.today().isoformat(),
        "script": "preprocessing/clean_cicids2017.py",
        "input_dir": str(in_dir),
        "output_parquet": args.output,
        "sample_csv": args.sample,
        "git_commit": None,
        "rules": {
            "R1_empty_rows": {"dropped": int(sum(s["empty_rows_dropped"]
                                                 for s in file_stats))},
            "R2_duplicates": {"within_file": int(sum(s["dup_within_file_dropped"]
                                                     for s in file_stats)),
                              "cross_file": int(cross_dup)},
            "R3_column_names": "strip + snake_case; pandas-mangled duplicate -> _1",
            "R4_numeric_coercion": {s["file"]: s["nonnumeric_coerced"]
                                    for s in file_stats if s["nonnumeric_coerced"]},
            "R5_inf_to_nan": {s["file"]: s["inf_to_nan"]
                              for s in file_stats if s["inf_to_nan"]},
            "R6_timestamp": {s["file"]: {"format": s["ts_format"],
                                         "clock_shifted": s["ts_clock_shifted_rows"],
                                         "parse_fail": s["ts_parse_fail"]}
                             for s in file_stats},
            "R7_label_mapping": label_map,
            "R9_kept_as_is": ["invalid negatives (Init_Win_bytes -1, negative IAT/"
                              "duration, garbage Header Length)", "constant columns",
                              "protocol=0 rows"],
        },
        "validation": {},
        "per_file": file_stats,
    }
    try:
        log["git_commit"] = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True,
            text=True, cwd=Path(__file__).parent.parent).stdout.strip() or None
    except Exception:
        pass

    inf_after = 0
    for c in full.columns:
        if pd.api.types.is_numeric_dtype(full[c]):
            inf_after += int(np.isinf(
                full[c].to_numpy(dtype="float64", na_value=np.nan)).sum())
    miss_after = int(full.isna().sum().sum())
    log["validation"] = {
        "rows_final": len(full),
        "cols_final": full.shape[1],
        "inf_remaining": inf_after,
        "missing_cells_total": miss_after,
        "missing_top5": {c: int(v) for c, v in
                         full.isna().sum().sort_values(ascending=False).head(5).items()},
        "label_distribution": {k: int(v) for k, v in
                               full["attack_type"].value_counts().items()},
        "label_binary": {"benign_0": int((full["label_binary"] == 0).sum()),
                         "attack_1": int((full["label_binary"] == 1).sum())},
        "timestamp_min": str(full["timestamp"].min()),
        "timestamp_max": str(full["timestamp"].max()),
        "hour_range_after_shift": [int(full["timestamp"].dt.hour.min()),
                                   int(full["timestamp"].dt.hour.max())],
        "duplicate_col_identical": dup_col_identical,
        "unmapped_labels": int(full["attack_type"].isna().sum()),
    }

    # write outputs
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    print(f"\nWriting {out} ...", flush=True)
    full.to_parquet(out, index=False, compression="snappy")

    sample = (full.groupby("attack_type", group_keys=False)
              .apply(lambda g: g.sample(min(len(g), args.sample_cap),
                                        random_state=42))
              .sort_values("timestamp").reset_index(drop=True))
    spath = Path(args.sample)
    spath.parent.mkdir(parents=True, exist_ok=True)
    sample.to_csv(spath, index=False)

    lpath = Path(args.log)
    lpath.parent.mkdir(parents=True, exist_ok=True)
    lpath.write_text(json.dumps(log, indent=2, ensure_ascii=False, default=str),
                     encoding="utf-8")

    v = log["validation"]
    print(f"\n=== CLEANING DONE ===")
    print(f"rows: {v['rows_final']:,} | cols: {v['cols_final']}")
    print(f"duplicates dropped: within-file "
          f"{log['rules']['R2_duplicates']['within_file']}, "
          f"cross-file {log['rules']['R2_duplicates']['cross_file']}")
    print(f"inf remaining: {v['inf_remaining']} | missing cells: "
          f"{v['missing_cells_total']:,}")
    print(f"timestamp: {v['timestamp_min']} -> {v['timestamp_max']} | "
          f"hours {v['hour_range_after_shift']}")
    print(f"fwd_header_length columns identical: {dup_col_identical}")
    print(f"parquet: {out} ({out.stat().st_size / 1e6:.1f} MB)")
    print(f"sample : {spath} ({spath.stat().st_size / 1e6:.1f} MB, "
          f"{len(sample):,} rows)")
    print(f"log    : {lpath}")


if __name__ == "__main__":
    main()
