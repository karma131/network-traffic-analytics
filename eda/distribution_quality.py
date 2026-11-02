#!/usr/bin/env python3
"""EDA Task 1 — Phân bố & chất lượng dữ liệu (TV5 — EDA & Visualization).

Đọc clean parquet (source of truth) theo từng cột, sinh bảng số liệu + biểu đồ:
  A) phân bố nhãn  : 15 lớp attack_type, benign/attack theo ngày, ngày × họ tấn công
  B) profile feature: min/percentile/max, % zero, âm, -1 sentinel, skew, unique, outlier
  C) phân bố feature: histogram Benign vs Attack, boxplot theo họ tấn công
  D) chất lượng     : NaN, giá trị âm, sentinel, cột constant, protocol=0, flow_id trùng,
                      độ phân giải timestamp
  E) tương quan     : Spearman trên mẫu ngẫu nhiên đều, cặp |ρ| cao, cột trùng hệt nhau

Usage:
  python eda/distribution_quality.py \
    --input data/processed/clean_cicids2017.parquet \
    --output reports/eda/task1
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from eda import plots  # noqa: E402
from eda.data import (  # noqa: E402
    ATTACK_FAMILY,
    DAY_LABELS,
    DEFAULT_PARQUET,
    FAMILY_ORDER,
    feature_columns,
    load_columns,
)

HIST_FEATURES = {
    "flow_duration": "µs",
    "total_fwd_packets": "packets",
    "total_backward_packets": "packets",
    "total_length_of_fwd_packets": "bytes",
    "flow_bytes_s": "bytes/s",
    "flow_packets_s": "packets/s",
    "packet_length_mean": "bytes",
    "flow_iat_mean": "µs",
    "init_win_bytes_forward": "bytes (−1 = không có)",
}
BOX_FEATURES = ["flow_duration", "flow_packets_s", "total_fwd_packets", "packet_length_mean"]
SENTINEL_FEATURES = ["init_win_bytes_forward", "init_win_bytes_backward"]
HIGH_CORR_THRESHOLD = 0.95


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# --- A) Labels ---------------------------------------------------------------------
def label_tables(labels: pd.DataFrame) -> dict[str, pd.DataFrame]:
    total = len(labels)
    classes = (
        labels.groupby(["attack_type", "label_binary"], observed=True).size().rename("flow_count").reset_index()
    )
    classes["attack_family"] = classes["attack_type"].map(ATTACK_FAMILY)
    classes["flow_share_pct"] = (100 * classes["flow_count"] / total).round(4)
    classes = classes.sort_values("flow_count", ascending=False).reset_index(drop=True)

    by_day = (
        labels.groupby("capture_day")
        .agg(flow_count=("label_binary", "size"), attack_flow_count=("label_binary", "sum"))
        .reset_index()
    )
    by_day["benign_flow_count"] = by_day["flow_count"] - by_day["attack_flow_count"]
    by_day["attack_ratio_pct"] = (100 * by_day["attack_flow_count"] / by_day["flow_count"]).round(2)
    by_day["day_label"] = by_day["capture_day"].map(DAY_LABELS)

    family_day = (
        labels.pivot_table(index="capture_day", columns="attack_family", values="label_binary",
                           aggfunc="size", fill_value=0, observed=False)
        .reindex(columns=FAMILY_ORDER, fill_value=0)
    )
    family_day.index = family_day.index.map(DAY_LABELS)

    class_day = labels.pivot_table(index="attack_type", columns="capture_day", values="label_binary",
                                   aggfunc="size", fill_value=0)
    return {"class_distribution": classes, "by_day": by_day, "family_by_day": family_day, "class_by_day": class_day}


def timestamp_resolution(labels: pd.DataFrame) -> pd.DataFrame:
    has_seconds = labels["timestamp"].dt.second.ne(0)
    out = (
        labels.assign(has_seconds=has_seconds)
        .groupby("capture_day")
        .agg(flow_count=("has_seconds", "size"), rows_with_seconds=("has_seconds", "sum"),
             first_flow=("timestamp", "min"), last_flow=("timestamp", "max"))
        .reset_index()
    )
    out["rows_with_seconds_pct"] = (100 * out["rows_with_seconds"] / out["flow_count"]).round(2)
    return out


# --- B/C) Feature profile + distributions ---------------------------------------------
def profile_feature(values: pd.Series, label_binary: pd.Series) -> dict:
    s = values.astype("float64")
    valid = s.dropna()
    q = valid.quantile([0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]).to_numpy() if len(valid) else [np.nan] * 7
    iqr = q[4] - q[2]
    if iqr > 0:
        outlier = ((valid < q[2] - 1.5 * iqr) | (valid > q[4] + 1.5 * iqr)).mean()
    else:
        outlier = (valid != q[3]).mean()
    n_unique = int(valid.nunique())
    benign = s[label_binary == 0]
    attack = s[label_binary == 1]
    return {
        "dtype": str(values.dtype),
        "missing": int(s.isna().sum()),
        "zero_pct": round(100 * float((valid == 0).mean()), 3),
        "negative_count": int((valid < 0).sum()),
        "minus_one_count": int((valid == -1).sum()),
        "min": valid.min(),
        "p01": q[0],
        "p25": q[2],
        "p50": q[3],
        "p75": q[4],
        "p99": q[6],
        "max": valid.max(),
        "mean": valid.mean(),
        "std": valid.std(),
        "skew": round(float(valid.skew()), 2) if n_unique > 1 else 0.0,
        "n_unique": n_unique,
        "is_constant": n_unique <= 1,
        "tukey_outlier_pct": round(100 * float(outlier), 3),
        "benign_median": benign.median(),
        "attack_median": attack.median(),
    }


def feature_histogram(values: pd.Series, label_binary: pd.Series, unit: str) -> dict:
    s = values.astype("float64")
    # Giữ -1 (sentinel hợp lệ), bỏ giá trị < -1 (lỗi đo, đã thống kê ở quality_issues)
    # để vài chục dòng âm không kéo trục x tới -10^9.
    valid = s.notna() & (s >= -1)
    edges = plots.symlog_bins(float(s[valid].min()), float(s[valid].max()))
    out = {"edges": edges, "unit": unit}
    for name, code in (("benign", 0), ("attack", 1)):
        part = s[valid & (label_binary == code)].to_numpy()
        counts, _ = np.histogram(part, bins=edges)
        out[name] = counts / max(counts.sum(), 1)
    return out


def family_box_stats(values: pd.Series, family: pd.Series) -> list[dict]:
    stats = []
    for fam in FAMILY_ORDER:
        part = values[family == fam].astype("float64").dropna()
        p5, p25, p50, p75, p95 = part.quantile([0.05, 0.25, 0.5, 0.75, 0.95]).to_numpy()
        stats.append({"label": plots.FAMILY_LABELS[fam], "family": fam, "whislo": p5, "q1": p25,
                      "med": p50, "q3": p75, "whishi": p95})
    return stats


# --- D) Quality issues ----------------------------------------------------------------
def quality_issues(profile: pd.DataFrame, meta: pd.DataFrame, total_rows: int) -> pd.DataFrame:
    rows = []
    for col in profile.index[profile["missing"] > 0]:
        rows.append((f"{col} = NaN (gốc +Inf)", int(profile.at[col, "missing"]), "bỏ qua khi tính rate"))
    for col in SENTINEL_FEATURES:
        rows.append((f"{col} = −1 (sentinel)", int(profile.at[col, "minus_one_count"]), "coi là 'không có'"))
    other_neg = profile.drop(index=SENTINEL_FEATURES)
    other_neg = other_neg[other_neg["negative_count"] > 0]
    for col, n in other_neg["negative_count"].items():
        rows.append((f"{col} < 0", int(n), "loại khỏi thống kê"))
    rows.append(("protocol = 0 (không hợp lệ)", int((meta["protocol"] == 0).sum()), "lọc khi phân tích giao thức"))
    rows.append(("flow_duration = 0", int(meta["flow_duration_zero"].sum()), "nguyên nhân rate = Inf"))
    rows.append(("destination_port = 0", int((meta["destination_port"] == 0).sum()), "giữ nguyên"))
    dup_flow_id = total_rows - int(meta["flow_id"].nunique())
    rows.append(("flow_id lặp lại (không unique)", dup_flow_id, "không dùng làm khóa"))
    return pd.DataFrame(rows, columns=["issue", "rows", "handling"])


# --- E) Correlation -------------------------------------------------------------------
def correlation(path: Path, features: list[str], n_rows: int, seed: int) -> pd.DataFrame:
    df = load_columns(features, path)
    if n_rows < len(df):
        df = df.sample(n=n_rows, random_state=seed)
    corr = df.astype("float64").corr(method="spearman")
    dist = 1 - corr.abs().fillna(0).to_numpy()
    np.fill_diagonal(dist, 0)
    order = leaves_list(linkage(squareform(dist, checks=False), method="average"))
    cols = corr.columns[order]
    return corr.loc[cols, cols]


def high_corr_pairs(corr: pd.DataFrame, threshold: float) -> pd.DataFrame:
    cols = corr.columns
    pairs = []
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            r = corr.iat[i, j]
            if abs(r) >= threshold:
                pairs.append((cols[i], cols[j], round(float(r), 4)))
    out = pd.DataFrame(pairs, columns=["feature_a", "feature_b", "spearman_rho"])
    return out.sort_values("spearman_rho", key=np.abs, ascending=False).reset_index(drop=True)


def identical_columns(path: Path, pairs: pd.DataFrame) -> pd.DataFrame:
    """Kiểm tra trên toàn bộ dữ liệu: cặp nào giống hệt nhau từng dòng."""
    candidates = pairs[pairs["spearman_rho"].abs() >= 0.999]
    rows = []
    for a, b in zip(candidates["feature_a"], candidates["feature_b"]):
        df = pd.read_parquet(path, columns=[a, b])
        rows.append((a, b, bool(df[a].astype("float64").equals(df[b].astype("float64")))))
    return pd.DataFrame(rows, columns=["feature_a", "feature_b", "identical_full_data"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", type=Path, default=DEFAULT_PARQUET)
    ap.add_argument("--output", type=Path, default=REPO_ROOT / "reports" / "eda" / "task1")
    ap.add_argument("--corr-sample", type=int, default=300_000, help="số dòng mẫu ngẫu nhiên cho Spearman")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    # Console Windows mặc định cp1258/cp1252 không in được tiếng Việt có dấu.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    fig_dir, tab_dir = args.output / "figures", args.output / "tables"
    tab_dir.mkdir(parents=True, exist_ok=True)
    plots.apply_style()

    # A) Labels
    log("A) đọc nhãn + metadata")
    meta = load_columns(["attack_type", "label_binary", "capture_day", "timestamp", "protocol",
                         "destination_port", "flow_id"], args.input)
    total_rows = len(meta)
    label_bin = meta["label_binary"]
    family = meta["attack_family"]
    tables = label_tables(meta)
    ts_res = timestamp_resolution(meta)
    tables["class_distribution"].to_csv(tab_dir / "class_distribution.csv", index=False)
    tables["by_day"].to_csv(tab_dir / "binary_by_day.csv", index=False)
    tables["family_by_day"].to_csv(tab_dir / "family_by_day.csv")
    tables["class_by_day"].to_csv(tab_dir / "class_by_day.csv")
    ts_res.to_csv(tab_dir / "timestamp_resolution.csv", index=False)
    plots.save_figure(plots.plot_class_distribution(tables["class_distribution"], total_rows),
                      fig_dir / "f1_1_class_distribution.png")
    plots.save_figure(plots.plot_binary_by_day(tables["by_day"]), fig_dir / "f1_2_binary_by_day.png")
    plots.save_figure(plots.plot_family_day_heatmap(tables["family_by_day"]), fig_dir / "f1_3_family_by_day.png")

    # B/C) Feature profile, histograms, boxplots
    features = feature_columns(args.input)
    log(f"B/C) profile {len(features)} feature")
    profile, hists, boxes = {}, {}, {}
    for i, col in enumerate(features, 1):
        values = pd.read_parquet(args.input, columns=[col])[col]
        profile[col] = profile_feature(values, label_bin)
        if col == "flow_duration":
            meta["flow_duration_zero"] = values.eq(0).to_numpy()
        if col in HIST_FEATURES:
            hists[col] = feature_histogram(values, label_bin, HIST_FEATURES[col])
        if col in BOX_FEATURES:
            boxes[col] = family_box_stats(values, family)
        if i % 10 == 0:
            log(f"   {i}/{len(features)}")
    profile = pd.DataFrame.from_dict(profile, orient="index")
    profile.index.name = "feature"
    profile.to_csv(tab_dir / "feature_profile.csv")
    hists = {k: hists[k] for k in HIST_FEATURES}
    boxes = {k: boxes[k] for k in BOX_FEATURES}
    plots.save_figure(plots.plot_feature_histograms(hists), fig_dir / "f1_4_feature_histograms.png")
    plots.save_figure(plots.plot_box_by_family(boxes), fig_dir / "f1_5_box_by_family.png")

    # D) Quality
    log("D) chất lượng dữ liệu")
    issues = quality_issues(profile, meta, total_rows)
    issues.to_csv(tab_dir / "quality_issues.csv", index=False)
    constant_cols = profile.index[profile["is_constant"]].tolist()
    plots.save_figure(plots.plot_quality_issues(issues, total_rows), fig_dir / "f1_6_quality_issues.png")

    # E) Correlation
    log(f"E) Spearman trên mẫu {args.corr_sample:,} dòng")
    usable = [c for c in features if c not in constant_cols]
    corr = correlation(args.input, usable, args.corr_sample, args.seed)
    corr.round(4).to_csv(tab_dir / "spearman_correlation.csv")
    pairs = high_corr_pairs(corr, HIGH_CORR_THRESHOLD)
    pairs.to_csv(tab_dir / "high_correlation_pairs.csv", index=False)
    identical = identical_columns(args.input, pairs)
    identical.to_csv(tab_dir / "identical_feature_pairs.csv", index=False)
    plots.save_figure(
        plots.plot_correlation_heatmap(
            corr, f"Tương quan Spearman giữa {len(usable)} feature (mẫu ngẫu nhiên {args.corr_sample:,} flow, "
                  "sắp xếp theo cụm)"),
        fig_dir / "f1_7_correlation_heatmap.png",
    )

    summary = {
        "total_rows": total_rows,
        "n_features": len(features),
        "constant_features": constant_cols,
        "features_with_missing": profile.index[profile["missing"] > 0].tolist(),
        "features_with_negative": profile.index[profile["negative_count"] > 0].tolist(),
        "high_corr_pairs": int(len(pairs)),
        "identical_pairs": identical.loc[identical["identical_full_data"], ["feature_a", "feature_b"]]
        .values.tolist(),
        "median_skew": float(profile.loc[usable, "skew"].median()),
        "features_zero_majority": profile.index[profile["zero_pct"] > 50].tolist(),
        "corr_sample_rows": args.corr_sample,
        "seed": args.seed,
    }
    (args.output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"xong → {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
