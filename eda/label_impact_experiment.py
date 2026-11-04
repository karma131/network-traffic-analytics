#!/usr/bin/env python3
"""Lỗi nhãn ảnh hưởng baseline ML bao nhiêu? (TV5 — thử nghiệm cho báo cáo EDA).

Random Forest phân loại Benign/Attack, bỏ IP/timestamp và 13 cột thừa (Task 1). Ba kịch bản:
  1) train nhãn gốc, chấm nhãn gốc     — con số thường được báo cáo
  2) train nhãn gốc, chấm nhãn đã sửa  — mô hình đó thực sự bắt được bao nhiêu
  3) train và chấm đều theo nhãn đã sửa

"Nhãn đã sửa" chuyển sang Attack các flow nhóm A (khung Liu et al.) và nhóm B (chiều ngược
về firewall), xem reports/eda/task2_trend_flow_protocol_anomaly.md mục 6. Đây chỉ là phép đo
nhanh một lần chạy (một seed, mẫu 1 triệu dòng, chưa tinh chỉnh), không phải baseline chính thức.

Usage:
  python eda/label_impact_experiment.py --output reports/eda/task4/label_impact.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from eda.data import DEFAULT_PARQUET, feature_columns  # noqa: E402
from eda.trend_flow_anomaly import FIREWALL_INTERNAL_IP, PUBLISHED_RELABELS, VICTIM_SERVERS  # noqa: E402

REDUNDANT_FEATURES = {
    "bwd_psh_flags", "bwd_urg_flags", "fwd_avg_bytes_bulk", "fwd_avg_packets_bulk", "fwd_avg_bulk_rate",
    "bwd_avg_bytes_bulk", "bwd_avg_packets_bulk", "bwd_avg_bulk_rate", "subflow_fwd_packets",
    "subflow_bwd_packets", "fwd_header_length_1", "fwd_psh_flags", "fwd_urg_flags",
}
MIN_CLASS_FOR_STRATA = 50


def suspect_masks(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    group_a = pd.Series(False, index=df.index)
    for _name, source, destination, start, end in PUBLISHED_RELABELS:
        mask = (df["source_ip"] == source) & df["timestamp"].between(start, end)
        if destination == "internal":
            mask &= df["destination_ip"].str.startswith("192.168.10.") & (df["destination_ip"] != "192.168.10.50")
        else:
            mask &= df["destination_ip"] == destination
        group_a |= mask
    benign = df["label_binary"] == 0
    group_b = (df["destination_ip"] == FIREWALL_INTERNAL_IP) & df["source_ip"].isin(VICTIM_SERVERS) & benign
    return (group_a & benign).to_numpy(), group_b.to_numpy()


def evaluate(model, x_test, y_true, group_a, group_b) -> dict:
    prob = model.predict_proba(x_test)[:, 1]
    pred = (prob >= 0.5).astype(int)
    return {
        "precision": round(float(precision_score(y_true, pred)), 4),
        "recall": round(float(recall_score(y_true, pred)), 4),
        "f1": round(float(f1_score(y_true, pred)), 4),
        "pr_auc": round(float(average_precision_score(y_true, prob)), 4),
        "benign_flagged": int((pred[y_true == 0] == 1).sum()),
        "group_a_flagged_pct": round(100 * float(pred[group_a].mean()), 1),
        "group_b_flagged_pct": round(100 * float(pred[group_b].mean()), 1),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", type=Path, default=DEFAULT_PARQUET)
    ap.add_argument("--output", type=Path, default=REPO_ROOT / "reports" / "eda" / "task4" / "label_impact.json")
    ap.add_argument("--sample", type=int, default=1_000_000)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    features = [c for c in feature_columns(args.input) if c not in REDUNDANT_FEATURES]
    df = pd.read_parquet(args.input, columns=["timestamp", "source_ip", "destination_ip", "attack_type", "label_binary",
                                              *features])
    group_a, group_b = suspect_masks(df)
    x = df[features].astype("float32").replace([np.inf, -np.inf], np.nan).fillna(-2).to_numpy()
    y_original = df["label_binary"].to_numpy()
    y_corrected = y_original.copy()
    y_corrected[group_a | group_b] = 1

    counts = df["attack_type"].map(df["attack_type"].value_counts())
    strata = df["attack_type"].where(counts >= MIN_CLASS_FOR_STRATA, "RARE").to_numpy()
    keep, _ = train_test_split(np.arange(len(df)), train_size=args.sample, stratify=strata, random_state=args.seed)
    train, test = train_test_split(keep, test_size=0.25, stratify=strata[keep], random_state=args.seed)

    def fit(labels: np.ndarray) -> RandomForestClassifier:
        model = RandomForestClassifier(n_estimators=40, max_depth=22, n_jobs=-1, random_state=args.seed,
                                       class_weight="balanced_subsample")
        return model.fit(x[train], labels[train])

    a_test, b_test = group_a[test], group_b[test]
    original = fit(y_original)
    corrected = fit(y_corrected)
    result = {
        "sample_rows": args.sample,
        "seed": args.seed,
        "n_features": len(features),
        "group_a_in_test": int(a_test.sum()),
        "group_b_in_test": int(b_test.sum()),
        "train_original_score_original": evaluate(original, x[test], y_original[test], a_test, b_test),
        "train_original_score_corrected": evaluate(original, x[test], y_corrected[test], a_test, b_test),
        "train_corrected_score_corrected": evaluate(corrected, x[test], y_corrected[test], a_test, b_test),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
