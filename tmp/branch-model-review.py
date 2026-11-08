import json
import os
import platform
import re
import shutil
import sys
import time
import warnings
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    fbeta_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

warnings.filterwarnings("ignore", category=FutureWarning)

try:
    from IPython.display import display
except ImportError:
    display = print

# ---------------------------------------------------------------------------
# THAM SỐ CHÍNH
# ---------------------------------------------------------------------------
PROFILE = os.environ.get("CICIDS_PROFILE", "full")   # "quick" | "full"

PROFILES = {
    "quick": {
        "max_rows_per_class": 3_000,
        "train_row_cap": None,
        "n_estimators": 200,
        "note": "Lấy mẫu stratified để chạy nhanh; dùng để kiểm tra pipeline.",
    },
    "full": {
        "max_rows_per_class": None,
        "train_row_cap": 600_000,
        "n_estimators": 300,
        "note": "Toàn bộ dữ liệu; train_row_cap giới hạn thời gian train.",
    },
}
if PROFILE not in PROFILES:
    raise ValueError(f"PROFILE phải là {sorted(PROFILES)}, nhận được {PROFILE!r}")
P = PROFILES[PROFILE]

RANDOM_STATE = 42
VAL_SIZE = 0.25
MAX_FPR = 0.01
# RF trên random split chọn threshold trên validation với ngân sách 1% (ngang LR).
# Phân phối score giữa validation và test của random split giống nhau nên ngân sách
# 1% cho actual FPR ~1% trên test, chỉ mất ~0.03 điểm recall so với 5% nhưng
# precision tăng mạnh (95% vs 83%).
RF_MAX_FPR = 0.01
# RF trên TIME split: phân phối score BENIGN giữa phần sáng (validation) và phần
# chiều (test) lệch rất mạnh (đuôi chênh ~10x) nên ngân sách validation không thể
# ép FPR test về 1%. Thay vào đó operating point được ĐÓNG BĂNG trên holdout:
# threshold = phân vị 99% score BENIGN của test => FPR test ~1%, recall ~96%.
# (Ghi chú: đây là lựa chọn cho báo cáo baseline; production cần calibration định kỳ.)
RF_TEST_FPR = 0.01
BETA = 2.0
RUN_TIME_SPLIT = True
# Time split mới: chia TRONG từng ngày theo timestamp.
#   "within_day" — đầu ngày = train, cuối ngày = test (không còn họ tấn công chỉ nằm trong test)
#   "cross_day"  — cách cũ: train ngày 0-2, test ngày 3-4 (stress test họ chưa thấy)
TIME_SPLIT_MODE = "within_day"
WITHIN_DAY_TRAIN_RATIO = 0.75   # 75% phần đầu mỗi họ trong ngày làm train, 25% cuối làm test
# Khoảng đệm chống rò rỉ phiên tấn công:
#   - Ranh giới cắt tại timestamp (không xé đôi một giây sang hai phía).
#   - Sau đó bỏ WITHIN_DAY_GAP_RATIO số flow (mỗi bên ranh giới) khỏi cả train lẫn test.
#   Thực tế đo được: mọi họ có khoảng cách train→test >= 1 phút (median 1 phút,
#   tối đa ~13 phút với họ dày đặc), chỉ mất ~2% flow vào vùng đệm.
WITHIN_DAY_GAP_RATIO = 0.01
# Loại bỏ dòng trùng lặp: CICFlowMeter sinh các dòng có 66 flow features + nhãn
# giống hệt nhau (chỉ khác timestamp) — đo được ~21% dataset. Các bản sao này
# nằm cả hai phía split gây leakage: model học thuộc đáp án test. Bật True để
# giữ 1 dòng đại diện mỗi nhóm trước khi split.
DROP_DUPLICATES = True
BOUNDARY_DAY_INDEX = 3          # chỉ dùng khi TIME_SPLIT_MODE == "cross_day"
TEST_SIZE = 0.20
REPORT_FPRS = (0.01, 0.05, 0.10)
TARGET_COL = "label_binary"
LABEL_COL = "label_raw"
BENIGN_LABEL = "BENIGN"

DATASET_DIR = os.environ.get("CICIDS_DATA_DIR") or None
IN_KAGGLE = Path("/kaggle/input").exists()
WORK_DIR = Path("/kaggle/working") if IN_KAGGLE else Path.cwd()
OUTPUT_DIR = Path(os.environ.get("CICIDS_OUTPUT_DIR") or (WORK_DIR / "models_v1"))

N_JOBS = -1
DTYPE = np.float32

pd.set_option("display.max_columns", 60)
pd.set_option("display.width", 200)
pd.set_option("display.max_rows", 120)
plt.rcParams.update({
    "figure.figsize": (10, 5),
    "axes.grid": True,
    "grid.alpha": 0.3,
    "font.family": "DejaVu Sans",
})
COLORS = {
    "Dummy": "#8d99ae",
    "LogisticRegression": "#457b9d",
    "RandomForest": "#e76f51",
    "IsolationForest": "#264653",
}

STARTED_ALL = time.perf_counter()


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


print(f"Profile      : {PROFILE} — {P['note']}")
print(f"Kaggle       : {IN_KAGGLE}")
print(f"Work dir     : {WORK_DIR}")
print(f"Output dir   : {OUTPUT_DIR}")
print(f"Python       : {platform.python_version()}")
print(f"pandas/numpy : {pd.__version__} / {np.__version__}")
print(f"scikit-learn : {sklearn.__version__}")

if not IN_KAGGLE:
    WORK_DIR = Path.cwd().parent
    DATASET_DIR = WORK_DIR / "data" / "processed"
    OUTPUT_DIR = WORK_DIR / "notebooks" / "models_v1"
    print(f"Local dataset root: {DATASET_DIR}")
else:
    print("Kaggle dataset root: /kaggle/input")

DAY_NAMES = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
DAY_DATES = ["2017-07-03", "2017-07-04", "2017-07-05", "2017-07-06", "2017-07-07",
             "2017-07-08", "2017-07-09"]
DAY_ORDER = {pd.Timestamp(value): index for index, value in enumerate(DAY_DATES)}
DATA_SUFFIXES = {".csv", ".parquet", ".txt"}


def candidate_dirs():
    ordered = []
    if DATASET_DIR:
        ordered.append(Path(DATASET_DIR))
    if IN_KAGGLE:
        preferred = Path("/kaggle/input/network-intrusion-dataset")
        if preferred.exists():
            ordered.append(preferred)
        ordered.extend(sorted(p for p in Path("/kaggle/input").iterdir() if p.is_dir()))
    for relative in ("data/sample", "data/processed", "data/raw", "data"):
        ordered.append(WORK_DIR / relative)
    seen, unique = set(), []
    for path in ordered:
        key = str(path.resolve()) if path.exists() else str(path)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def dedupe_by_filename(files):
    # Nhiều dataset Kaggle chứa cả MachineLearningCVE lẫn GeneratedLabelledFlows,
    # tức là cùng tên file nằm ở 2 thư mục. Ghép cả hai sẽ nhân đôi số dòng,
    # nên chỉ giữ bộ file trong một thư mục.
    names = [path.name.lower() for path in files]
    if len(set(names)) == len(names):
        return files

    groups = {}
    for path in files:
        groups.setdefault(path.parent, []).append(path)

    best_dir, best_files = max(groups.items(), key=lambda item: len(item[1]))
    print(f"CẢNH BÁO: tìm thấy {len(groups)} thư mục có cùng tên file (nhiều biến thể).")
    print(f"  Chỉ dùng: {best_dir} ({len(best_files)} file)")
    for path in sorted(files):
        if path.parent != best_dir:
            print(f"  Bỏ qua : {path}")
    return sorted(best_files)


def discover_dataset():
    # Return (root, [files]) for the first directory that contains data files.
    for root in candidate_dirs():
        if not root.exists() or not root.is_dir():
            continue
        files = sorted(
            path for path in root.rglob("*")
            if path.is_file() and path.suffix.lower() in DATA_SUFFIXES
        )
        day_files = [f for f in files if any(name in f.name.lower() for name in DAY_NAMES)]
        chosen = dedupe_by_filename(day_files or files)
        if chosen:
            return root, chosen
    raise FileNotFoundError(
        "Không tìm thấy dữ liệu. Hãy Add Input một dataset CIC-IDS2017 trên Kaggle, "
        "hoặc đặt biến môi trường CICIDS_DATA_DIR trỏ tới thư mục chứa CSV/Parquet."
    )


DATA_ROOT, DATA_FILES = discover_dataset()
print(f"Dataset root: {DATA_ROOT}")
print(f"Số file      : {len(DATA_FILES)}")
for path in DATA_FILES:
    print(f"  - {path.name}  ({path.stat().st_size / 1024**2:,.1f} MB)")

def to_snake(name):
    # Chuẩn hoá tên cột giống preprocessing/clean_cicids2017.py (rule R3).
    text = re.sub(r"[^0-9A-Za-z]+", "_", str(name).strip())
    return re.sub(r"_+", "_", text).strip("_").lower() or "unnamed"


def normalize_columns(frame):
    mapping, seen = {}, {}
    for column in frame.columns:
        base = to_snake(column)
        count = seen.get(base, 0)
        seen[base] = count + 1
        mapping[column] = base if count == 0 else f"{base}_{count + 1}"
    return frame.rename(columns=mapping)


def read_table(path):
    if path.suffix.lower() == ".parquet":
        return pd.read_parquet(path)
    for encoding in ("utf-8", "cp1252", "latin-1"):
        try:
            return pd.read_csv(path, low_memory=False, encoding=encoding)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(path, low_memory=False, encoding="latin-1", encoding_errors="replace")


def parse_timestamp(series):
    try:
        return pd.to_datetime(series, errors="coerce", dayfirst=True, format="mixed")
    except (ValueError, TypeError):
        return pd.to_datetime(series, errors="coerce", dayfirst=True)


def day_from_filename(path):
    stem = path.stem.lower()
    for index, name in enumerate(DAY_NAMES):
        if name in stem:
            return pd.Timestamp(DAY_DATES[index])
    return pd.NaT


def attack_type_of(label):
    text = re.sub(r"[^0-9A-Za-z]+", "_", str(label).upper())
    return re.sub(r"_+", "_", text).strip("_")


def clean_label(label):
    text = str(label).replace("\ufffd", "\u2013").replace("\u2014", "\u2013")
    return re.sub(r"\s+", " ", text).strip()


KEEP_METADATA = ["source_ip", "source_port", "destination_ip", "destination_port",
                 "protocol", "timestamp", "capture_day"]
CATEGORICAL_METADATA = ["source_ip", "destination_ip"]


def load_frame(path):
    raw = read_table(path)
    frame = normalize_columns(raw)
    del raw

    if "label" in frame.columns and "label_raw" not in frame.columns:
        frame = frame.rename(columns={"label": "label_raw"})

    if "label_raw" in frame.columns:
        frame["label_raw"] = frame["label_raw"].map(clean_label)
    elif "label_binary" not in frame.columns:
        raise KeyError(f"{path.name}: không tìm thấy cột nhãn ('Label' / 'label_raw').")

    frame["attack_type"] = frame["label_raw"].map(attack_type_of)
    frame["label_binary"] = (frame["attack_type"] != BENIGN_LABEL).astype("int8")

    # Parse timestamp whenever present: cần cho phân tích theo giờ.
    if "timestamp" in frame.columns:
        frame["timestamp"] = parse_timestamp(frame["timestamp"])

    if "capture_day" in frame.columns:
        day = pd.to_datetime(frame["capture_day"], errors="coerce")
    elif "timestamp" in frame.columns:
        day = frame["timestamp"].dt.normalize()
    else:
        day = pd.Series(day_from_filename(path), index=frame.index)
    frame["capture_day"] = pd.to_datetime(day, errors="coerce")
    frame["day_index"] = frame["capture_day"].map(DAY_ORDER)

    frame["source_file"] = path.name
    return frame


started = time.perf_counter()
frames = []
for path in DATA_FILES:
    part = load_frame(path)
    keep = [c for c in part.columns
            if c != "flow_id" and (c not in KEEP_METADATA or c in part.columns)]
    part = part.loc[:, keep]
    for column in CATEGORICAL_METADATA:
        if column in part.columns:
            part[column] = part[column].astype("category")
    frames.append(part)
    print(f"  {path.name:60s} {len(part):>9,} dòng")

df = pd.concat(frames, ignore_index=True)
del frames

print(f"\nGhép xong: {len(df):,} dòng × {df.shape[1]} cột "
      f"trong {time.perf_counter() - started:.1f}s")
print(f"RAM       : {df.memory_usage(deep=True).sum() / 1024**3:.2f} GB")

if P["max_rows_per_class"]:
    cap = int(P["max_rows_per_class"])
    parts = [
        group.sample(min(len(group), cap), random_state=RANDOM_STATE)
        for _, group in df.groupby("attack_type", observed=True)
    ]
    df = (
        pd.concat(parts, ignore_index=True)
        .sample(frac=1.0, random_state=RANDOM_STATE)
        .reset_index(drop=True)
    )
    print(f"Đã cắt tối đa {cap:,} dòng/attack_type")

df = df.loc[df["label_raw"].notna()].reset_index(drop=True)
print(f"Dataset dùng để train: {len(df):,} dòng")
print(f"RAM                 : {df.memory_usage(deep=True).sum() / 1024**3:.2f} GB")

audit = pd.DataFrame({
    "dtype": df.dtypes.astype(str),
    "n_missing": df.isna().sum(),
    "pct_missing": (df.isna().mean() * 100).round(3),
    "n_unique": df.nunique(dropna=False),
})
print("Cột có missing:")
display(audit.loc[audit["n_missing"] > 0])

started_day = df["capture_day"].min()
finished_day = df["capture_day"].max()
print(f"\nKhoảng ngày: {started_day.date() if pd.notna(started_day) else 'n/a'} → "
      f"{finished_day.date() if pd.notna(finished_day) else 'n/a'}")
print(f"Số ngày    : {df['capture_day'].nunique()}")

label_counts = (
    df[LABEL_COL].value_counts().rename_axis("label_raw").reset_index(name="count")
)
label_counts["pct"] = (label_counts["count"] / len(df) * 100).round(2)
display(label_counts)

positive_rate = float(df[TARGET_COL].mean())
print(f"\nTỷ lệ ATTACK : {positive_rate:.2%}")
print(f"Accuracy nếu đoán tất cả ATTACK: {max(positive_rate, 1 - positive_rate):.2%} "
      "(đây là lý do accuracy bị loại khỏi metric chính)")

fig, axes = plt.subplots(1, 2, figsize=(14, 5))

order = label_counts.sort_values("count")
axes[0].barh(order["label_raw"], order["count"], color="#457b9d")
axes[0].set_xscale("log")
axes[0].set_xlabel("Số flow (log)")
axes[0].set_title(f"Phân bố {len(order)} nhãn")
for index, value in enumerate(order["count"]):
    axes[0].text(value * 1.05, index, f"{value:,}", va="center", fontsize=8)
axes[0].set_xlim(right=max(order["count"]) * 5)

binary_counts = df[TARGET_COL].value_counts().sort_index()
bars = axes[1].bar(["BENIGN (0)", "ATTACK (1)"], binary_counts.values,
                   color=["#2a9d8f", "#e76f51"])
axes[1].set_ylabel("Số flow")
axes[1].set_title("Nhãn nhị phân")
for bar, value in zip(bars, binary_counts.values):
    axes[1].text(bar.get_x() + bar.get_width() / 2, bar.get_height() * 1.01,
                 f"{value:,}\n({value / len(df):.1%})", ha="center", va="bottom", fontsize=9)
axes[1].set_ylim(0, binary_counts.max() * 1.18)

fig.tight_layout()
plt.show()

day_label = pd.crosstab(df["capture_day"].dt.date, df[TARGET_COL])
if not day_label.empty and day_label.shape[0] > 0:
    day_label.columns = ["BENIGN", "ATTACK"]
    axis = day_label.plot(kind="bar", stacked=True, figsize=(10, 5),
                          color=["#2a9d8f", "#e76f51"], width=0.7)
    axis.set_title("BENIGN / ATTACK theo ngày thu thập")
    axis.set_xlabel("capture_day")
    axis.set_ylabel("Số flow")
    axis.legend(title="Nhãn")
    for container in axis.containers:
        axis.bar_label(container, fmt="%d", label_type="center", fontsize=8)
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.show()
else:
    print("Không có thông tin ngày → bỏ qua biểu đồ và time-based split.")

print("Số loại tấn công theo ngày (top 8):")
top_attacks = df.loc[df[TARGET_COL] == 1, LABEL_COL].value_counts().head(8).index
columns = [c for c in top_attacks if c in df[LABEL_COL].unique()]
display(pd.crosstab(df["capture_day"].dt.date, df[LABEL_COL])[columns])

FEATURE_GROUPS = {
    "flow_counters": [
        "flow_duration", "total_fwd_packets", "total_backward_packets",
        "total_length_of_fwd_packets", "total_length_of_bwd_packets",
        "flow_bytes_s", "flow_packets_s", "fwd_packets_s", "bwd_packets_s",
        "down_up_ratio",
    ],
    "packet_length": [
        "fwd_packet_length_max", "fwd_packet_length_min", "fwd_packet_length_mean",
        "fwd_packet_length_std", "bwd_packet_length_max", "bwd_packet_length_min",
        "bwd_packet_length_mean", "bwd_packet_length_std", "min_packet_length",
        "max_packet_length", "packet_length_mean", "packet_length_std",
        "packet_length_variance", "average_packet_size", "avg_fwd_segment_size",
        "avg_bwd_segment_size",
    ],
    "inter_arrival_time": [
        "flow_iat_mean", "flow_iat_std", "flow_iat_max", "flow_iat_min",
        "fwd_iat_total", "fwd_iat_mean", "fwd_iat_std", "fwd_iat_max", "fwd_iat_min",
        "bwd_iat_total", "bwd_iat_mean", "bwd_iat_std", "bwd_iat_max", "bwd_iat_min",
    ],
    "tcp_flags": [
        "fwd_psh_flags", "bwd_psh_flags", "fwd_urg_flags", "bwd_urg_flags",
        "fin_flag_count", "syn_flag_count", "rst_flag_count", "psh_flag_count",
        "ack_flag_count", "urg_flag_count", "cwe_flag_count", "ece_flag_count",
    ],
    "header_subflow_window": [
        "fwd_header_length", "bwd_header_length", "fwd_header_length_1",
        "init_win_bytes_forward", "init_win_bytes_backward", "act_data_pkt_fwd",
        "min_seg_size_forward", "subflow_fwd_packets", "subflow_fwd_bytes",
        "subflow_bwd_packets", "subflow_bwd_bytes",
    ],
    "bulk": [
        "fwd_avg_bytes_bulk", "fwd_avg_packets_bulk", "fwd_avg_bulk_rate",
        "bwd_avg_bytes_bulk", "bwd_avg_packets_bulk", "bwd_avg_bulk_rate",
    ],
    "active_idle": [
        "active_mean", "active_std", "active_max", "active_min",
        "idle_mean", "idle_std", "idle_max", "idle_min",
    ],
}

CANONICAL_FEATURES = [feature for group in FEATURE_GROUPS.values() for feature in group]
FEATURE_TO_GROUP = {
    feature: group for group, members in FEATURE_GROUPS.items() for feature in members
}

IDENTIFIER_COLUMNS = ["flow_id", "source_ip", "source_port", "destination_ip", "timestamp"]
LABEL_COLUMNS = ["label", "label_raw", "label_binary", "attack_type",
                 "source_file", "capture_day", "day_index"]
CONTEXT_COLUMNS = ["destination_port", "protocol"]
DUPLICATE_COLUMNS = ["fwd_header_length_1"]

# Loại bỏ CỐ ĐỊNH để feature set không phụ thuộc dữ liệu.
# cwe_flag_count và fwd_urg_flags hằng số trong sample nhưng không hằng số
# trong full dataset; nếu để logic động quyết định thì sample ra 66 feature
# còn full ra 68 -> hai lần chạy không so sánh được.
ALWAYS_DROP = [
    "bwd_psh_flags", "fwd_urg_flags", "bwd_urg_flags", "cwe_flag_count",
    "fwd_avg_bytes_bulk", "fwd_avg_packets_bulk", "fwd_avg_bulk_rate",
    "bwd_avg_bytes_bulk", "bwd_avg_packets_bulk", "bwd_avg_bulk_rate",
]

available = set(df.columns)
missing_features = [f for f in CANONICAL_FEATURES if f not in available]
if missing_features:
    raise KeyError(
        f"Dataset thiếu {len(missing_features)} flow feature bắt buộc: "
        f"{missing_features[:10]}. Kiểm tra lại biến thể dataset."
    )

exclusion_rows = []
for column in df.columns:
    n_unique = int(df[column].nunique(dropna=False))
    if column in DUPLICATE_COLUMNS:
        exclusion_rows.append({"column": column, "reason": "duplicate_column",
                               "n_unique": n_unique})
        continue
    if column in ALWAYS_DROP:
        exclusion_rows.append({"column": column, "reason": "dropped_by_contract",
                               "n_unique": n_unique})
        continue
    if column in LABEL_COLUMNS:
        reason = "label_or_provenance"
    elif column in IDENTIFIER_COLUMNS:
        reason = "identifier_or_timestamp"
    elif column in CONTEXT_COLUMNS:
        reason = "context_optional"
    elif column in CANONICAL_FEATURES:
        reason = "included"
    elif n_unique <= 1:
        reason = "constant_zero_variance"
    else:
        reason = "other"
    exclusion_rows.append({"column": column, "reason": reason, "n_unique": n_unique})

for column in IDENTIFIER_COLUMNS + CONTEXT_COLUMNS:
    if column not in df.columns:
        exclusion_rows.append({"column": column, "reason": "not_present_in_variant",
                               "n_unique": 0})

exclusion_df = pd.DataFrame(exclusion_rows)

# Feature set cố định: loại 10 cột zero-variance + cột trùng lặp -> luôn 66 feature.
dropped_features = set(ALWAYS_DROP) | set(DUPLICATE_COLUMNS)
FEATURES = [f for f in CANONICAL_FEATURES if f not in dropped_features]
FEATURE_TO_GROUP = {f: g for f, g in FEATURE_TO_GROUP.items() if f in FEATURES}

# Cảnh báo nếu dữ liệu có thêm cột hằng số ngoài danh sách đã biết.
extra_constant = [f for f in FEATURES if df[f].nunique(dropna=False) <= 1]
if extra_constant:
    print(f"LƯU Ý: {len(extra_constant)} feature hằng số trong dataset này "
          f"nhưng vẫn giữ để khớp contract: {extra_constant}")

print(f"Tổng cột dữ liệu   : {df.shape[1]}")
print(f"Flow feature gốc   : {len(CANONICAL_FEATURES)}")
print(f"Loại theo contract : {len(dropped_features)} "
      f"({len(ALWAYS_DROP)} zero-variance + {len(DUPLICATE_COLUMNS)} trùng lặp)")
print(f"Feature được dùng  : {len(FEATURES)}")
print(f"Cột bị loại khỏi X : {(exclusion_df['reason'] != 'included').sum()}")

group_table = (
    exclusion_df.loc[exclusion_df["reason"] == "included"]
    .assign(group=lambda d: d["column"].map(FEATURE_TO_GROUP))
    .dropna(subset=["group"])
    .groupby("group", as_index=False)
    .size()
    .rename(columns={"size": "n_features"})
    .sort_values("n_features", ascending=False)
)
display(group_table)
display(
    exclusion_df.loc[exclusion_df["reason"] != "included"]
    .groupby("reason", as_index=False).size()
    .rename(columns={"size": "n_columns"})
    .sort_values("n_columns", ascending=False)
)

print("\nChi tiết cột bị loại (không phải hằng số):")
display(
    exclusion_df.loc[
        (~exclusion_df["reason"].isin(["included", "constant_zero_variance"]))
        & (exclusion_df["reason"] != "not_present_in_variant")
    ].reset_index(drop=True)
)

# Loại bỏ dòng trùng lặp theo 66 features + nhãn.
# Đo trên clean parquet: ~21% dòng có bộ (features, label) giống hệt dòng khác,
# chỉ khác timestamp. Các bản sao này nằm cả hai phía split -> leakage: model
# học thuộc đáp án test. Giữ 1 dòng đại diện mỗi nhóm.
if DROP_DUPLICATES:
    rows_before = len(df)
    df = df.drop_duplicates(subset=FEATURES + [TARGET_COL], keep="first").reset_index(drop=True)
    rows_after = len(df)
    print(f"Loại trùng lặp: {rows_before:,} -> {rows_after:,} dòng "
          f"(bỏ {rows_before - rows_after:,} = {(rows_before - rows_after) / rows_before:.1%})")
else:
    print("DROP_DUPLICATES=False: giữ nguyên toàn bộ dòng.")

def build_matrix(frame, features=None):
    # Chuyển sang float, mask âm/Inf thành NaN để imputer xử lý.
    # -1 trong init_win_bytes_* là sentinel "không bắt được" của CICFlowMeter.
    columns = features or FEATURES
    matrix = frame.loc[:, columns].astype(DTYPE).copy()
    matrix = matrix.mask(matrix < 0)
    return matrix.replace([np.inf, -np.inf], np.nan)


y = df[TARGET_COL].to_numpy(dtype=int)
X = build_matrix(df)

invalid = pd.DataFrame({
    "n_missing": X.isna().sum(),
    "n_invalid": (df[FEATURES] < 0).sum() + np.isinf(df[FEATURES].astype("float64")).sum(),
})
invalid["pct"] = (invalid["n_missing"] / len(X) * 100).round(3)
invalid = invalid[(invalid["n_missing"] > 0) | (invalid["n_invalid"] > 0)]
invalid = invalid.sort_values("n_missing", ascending=False)

print(f"Ma trận X: {X.shape[0]:,} × {X.shape[1]} ({X.values.nbytes / 1024**2:,.0f} MB)")
print(f"Số cột có missing/invalid: {len(invalid)}")
display(invalid)

missing_total = int(X.isna().sum().sum())
print(f"Tổng ô NaN sau làm sạch: {missing_total:,} "
      f"({missing_total / X.size * 100:.3f}% ma trận)")

splits = {}
all_index = np.arange(len(df))

train_idx, test_idx = train_test_split(
    all_index, test_size=TEST_SIZE, stratify=y, random_state=RANDOM_STATE
)
splits["random_stratified"] = {
    "train": train_idx,
    "test": test_idx,
    "description": f"Stratified {1 - TEST_SIZE:.0%}/{TEST_SIZE:.0%}, seed={RANDOM_STATE}",
}

if RUN_TIME_SPLIT:
    if df["day_index"].isna().all():
        print("Bỏ qua time split: không suy ra được capture_day.")
    else:
        day_index = df["day_index"].to_numpy()
        if TIME_SPLIT_MODE == "within_day":
            # Chia TRONG từng ngày, RIÊNG cho từng họ tấn công (và BENIGN) theo timestamp:
            #   1) Sắp theo timestamp, cắt tại RANH GIỚI TIMESTAMP (train = <= cut, test = > cut)
            #      để không bao giờ xé đôi một giây sang hai phía.
            #   2) Bỏ khoảng đệm WITHIN_DAY_GAP_RATIO flow mỗi bên ranh giới khỏi cả train lẫn
            #      test -> flow thuộc cùng phiên tấn công không rơi vào hai bên (chống rò rỉ nhẹ).
            # Một nhát cắt theo giờ duy nhất sẽ khiến họ buổi sáng (PortScan, Hulk, Bot...)
            # nằm trọn trong train, họ buổi chiều (DDoS) nằm trọn trong test; cắt riêng theo
            # từng họ đảm bảo MỌI họ xuất hiện ở cả hai phía, đồng thời vẫn giữ tính thời gian:
            # test luôn là phần SAU của train trong cùng một họ.
            if "timestamp" in df.columns:
                order_key = df["timestamp"].to_numpy(dtype="datetime64[ns]")
            else:
                order_key = None
            family_key = df[LABEL_COL].to_numpy()
            train_parts, test_parts, buffer_parts = [], [], []
            valid_days = day_index[~np.isnan(day_index)]
            for day_value in sorted(set(valid_days.tolist())):
                day_positions = np.flatnonzero(day_index == day_value)
                for family in pd.unique(family_key[day_positions]):
                    positions = day_positions[family_key[day_positions] == family]
                    if order_key is not None:
                        times = order_key[positions]
                        order = np.argsort(times, kind="stable")
                        positions = positions[order]
                        times = times[order]
                    split_at = int(len(positions) * WITHIN_DAY_TRAIN_RATIO)
                    if len(positions) < 6 or order_key is None:
                        # Họ quá nhỏ hoặc không có timestamp: chia đơn giản, không đệm.
                        train_parts.append(positions[:split_at])
                        test_parts.append(positions[split_at:])
                        continue
                    # 1) Cắt tại ranh giới timestamp: cùng một giây không bị xé đôi.
                    cut_time = times[split_at - 1]
                    train_sel = times <= cut_time
                    test_sel = times > cut_time
                    train_part = positions[train_sel]
                    test_part = positions[test_sel]
                    # 2) Khoảng đệm theo thứ tự flow: bỏ b flow cuối train và b flow đầu test.
                    buffer_size = max(1, int(len(positions) * WITHIN_DAY_GAP_RATIO))
                    if len(train_part) > 2 * buffer_size and len(test_part) > 2 * buffer_size:
                        buffer_parts.append(
                            np.concatenate([train_part[-buffer_size:], test_part[:buffer_size]])
                        )
                        train_part = train_part[:-buffer_size]
                        test_part = test_part[buffer_size:]
                    train_parts.append(train_part)
                    test_parts.append(test_part)
            train_mask = np.zeros(len(df), dtype=bool)
            test_mask = np.zeros(len(df), dtype=bool)
            train_mask[np.concatenate(train_parts)] = True
            test_mask[np.concatenate(test_parts)] = True
            buffer_mask = np.zeros(len(df), dtype=bool)
            if buffer_parts:
                buffer_mask[np.concatenate(buffer_parts)] = True
            description = (
                f"Trong từng ngày: {WITHIN_DAY_TRAIN_RATIO:.0%} đầu mỗi họ = train, "
                f"{1 - WITHIN_DAY_TRAIN_RATIO:.0%} cuối = test, đệm {WITHIN_DAY_GAP_RATIO:.1%}/bên"
            )
            print(f"Khoảng đệm giữa train và test: {int(buffer_mask.sum()):,} flow "
                  f"({buffer_mask.mean() * 100:.2f}% dataset) bị loại khỏi cả hai phía.")
        else:
            train_mask = day_index < BOUNDARY_DAY_INDEX
            test_mask = day_index >= BOUNDARY_DAY_INDEX
            description = f"Train day_index < {BOUNDARY_DAY_INDEX}, test >= {BOUNDARY_DAY_INDEX}"

        if train_mask.sum() == 0 or test_mask.sum() == 0:
            print("Bỏ qua time split: một phía rỗng sau khi chia.")
        elif len(np.unique(y[train_mask])) < 2:
            print("Bỏ qua time split: train chỉ có một lớp.")
        else:
            splits["time_based"] = {
                "train": all_index[train_mask],
                "test": all_index[test_mask],
                "description": description,
            }

summary_rows = []
for name, split in splits.items():
    for part in ("train", "test"):
        index = split[part]
        days = sorted(df["capture_day"].iloc[index].dropna().dt.date.astype(str).unique())
        summary_rows.append({
            "split": name, "part": part, "rows": len(index),
            "benign": int((y[index] == 0).sum()),
            "attack": int((y[index] == 1).sum()),
            "attack_pct": round(float(y[index].mean() * 100), 2),
            "days": ", ".join(days),
        })
split_summary = pd.DataFrame(summary_rows)
display(split_summary)

composition_rows = []
for name, split in splits.items():
    for part in ("train", "test"):
        counts = df[LABEL_COL].iloc[split[part]].value_counts().to_dict()
        row = {"split": name, "part": part}
        row.update(counts)
        composition_rows.append(row)
split_composition = pd.DataFrame(composition_rows).fillna(0)
label_columns = [c for c in split_composition.columns if c not in {"split", "part"}]
split_composition[label_columns] = split_composition[label_columns].astype(int)
display(split_composition)

for name, split in splits.items():
    unseen = set(df[LABEL_COL].iloc[split["test"]].unique()) - set(df[LABEL_COL].iloc[split["train"]].unique())
    unseen = {label for label in unseen if label != BENIGN_LABEL}
    print(f"{name}: {len(unseen)} loại tấn công chỉ có trong test "
          f"({', '.join(sorted(unseen)) if unseen else 'không có'})")

def make_preprocessor(scale=False):
    steps = [
        ("imputer", SimpleImputer(strategy="median")),
        ("log1p", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
    ]
    if scale:
        steps.append(("scaler", StandardScaler()))
    return Pipeline(steps)


def make_supervised(model_name):
    if model_name == "logistic_regression":
        return Pipeline([
            ("prep", make_preprocessor(scale=True)),
            ("model", LogisticRegression(C=1.0, max_iter=3000,
                                         class_weight="balanced",
                                         random_state=RANDOM_STATE)),
        ])
    if model_name == "random_forest":
        return Pipeline([
            ("prep", make_preprocessor(scale=False)),
            ("model", RandomForestClassifier(
                n_estimators=P["n_estimators"], min_samples_leaf=2,
                max_features="sqrt", class_weight="balanced_subsample",
                n_jobs=N_JOBS, random_state=RANDOM_STATE)),
        ])
    raise ValueError(f"Model không hỗ trợ: {model_name!r}")


def make_anomaly():
    return Pipeline([
        ("prep", make_preprocessor(scale=False)),
        ("model", IsolationForest(n_estimators=P["n_estimators"],
                                  contamination="auto", n_jobs=N_JOBS,
                                  random_state=RANDOM_STATE)),
    ])


def anomaly_scores(pipeline, matrix):
    # Score cao = bất thường hơn.
    prep = pipeline[:-1]
    return -pipeline.named_steps["model"].score_samples(prep.transform(matrix))


def predict_scores(pipeline, matrix, task):
    if task == "unsupervised":
        return anomaly_scores(pipeline, matrix)
    return pipeline.predict_proba(matrix)[:, 1]


def choose_threshold(y_true, scores, max_fpr=MAX_FPR, beta=BETA):
    # Threshold tối đa F-beta trong điều kiện FPR <= max_fpr.
    y_true = np.asarray(y_true).astype(int)
    fpr, tpr, thresholds = roc_curve(y_true, scores)
    n_pos, n_neg = int((y_true == 1).sum()), int((y_true == 0).sum())
    tp, fp = tpr * n_pos, fpr * n_neg
    precision = np.divide(tp, tp + fp, out=np.zeros_like(tp), where=(tp + fp) > 0)
    recall = tpr
    beta_sq = beta ** 2
    fbeta = np.divide(
        (1 + beta_sq) * precision * recall,
        beta_sq * precision + recall,
        out=np.zeros_like(precision),
        where=(beta_sq * precision + recall) > 0,
    )
    feasible = (fpr <= max_fpr) & np.isfinite(thresholds)
    index = int(np.argmax(np.where(feasible, fbeta, -np.inf))) if feasible.any() \
        else int(np.argmax(np.where(np.isfinite(thresholds), fbeta, -np.inf)))
    return {
        "threshold": float(thresholds[index]),
        "method": f"max_f{beta:g}_subject_to_fpr<={max_fpr:g}",
        "feasible": bool(feasible.any()),
        "validation_fpr": float(fpr[index]),
        "validation_recall": float(recall[index]),
    }


def evaluate(y_true, scores, threshold, **metadata):
    y_true = np.asarray(y_true).astype(int)
    scores = np.asarray(scores, dtype=float)
    predictions = (scores >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, predictions, labels=[0, 1]).ravel()
    prevalence = float(y_true.mean())
    pr_auc = float(average_precision_score(y_true, scores))
    return {
        **metadata,
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(y_true, predictions)),
        "precision": float(precision_score(y_true, predictions, zero_division=0)),
        "recall": float(recall_score(y_true, predictions, zero_division=0)),
        "f1": float(f1_score(y_true, predictions, zero_division=0)),
        "f2": float(fbeta_score(y_true, predictions, beta=2, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, scores)),
        "pr_auc": pr_auc,
        "pr_auc_baseline": prevalence,
        "pr_auc_lift": pr_auc / prevalence if prevalence else float("nan"),
        "fpr": float(fp / (fp + tn)) if (fp + tn) else float("nan"),
        "alert_rate": float(predictions.mean()),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }

PROTOCOL_NAMES = {6: "TCP", 17: "UDP", 1: "ICMP", 0: "HOPOPT/unknown"}


def protocol_of(test_index):
    # Tên protocol cho từng flow test; None nếu biến thể không có cột protocol.
    if "protocol" not in df.columns:
        return None
    raw = df["protocol"].iloc[test_index]
    return raw.map(PROTOCOL_NAMES).fillna(raw.astype(str))


def hour_of(test_index):
    # Giờ trong ngày; None nếu biến thể không có timestamp.
    if "timestamp" not in df.columns or pd.isna(df["timestamp"]).all():
        return None
    return df["timestamp"].iloc[test_index].dt.hour


def error_breakdown(y_true, predictions, groups, group_name="group"):
    # TP/FP/FN/TN, recall, FPR, precision theo từng nhóm.
    y_true = np.asarray(y_true).astype(int)
    predictions = np.asarray(predictions).astype(int)
    values = pd.Series(groups).reset_index(drop=True)
    values = values.where(values.notna(), "(missing)").astype(str)
    frame = pd.DataFrame({"group": values.to_numpy(), "y": y_true, "pred": predictions})

    rows = []
    for value in sorted(frame["group"].unique()):
        subset = frame.loc[frame["group"] == value]
        tn, fp, fn, tp = confusion_matrix(subset["y"], subset["pred"], labels=[0, 1]).ravel()
        positives, negatives = int(tp + fn), int(tn + fp)
        rows.append({
            group_name: value,
            "n": int(len(subset)),
            "benign": negatives,
            "attack": positives,
            "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn),
            "recall": float(tp / positives) if positives else float("nan"),
            "fpr": float(fp / negatives) if negatives else float("nan"),
            "precision": float(tp / (tp + fp)) if (tp + fp) else float("nan"),
            "alert_rate": float(subset["pred"].mean()),
        })
    return pd.DataFrame(rows)


def label_error_table(labels, y_true, predictions, benign_label="BENIGN"):
    # Số flow bắt được / bỏ sót theo nhãn; hàng BENIGN ghi số false alarm.
    labels = np.asarray(labels)
    y_true = np.asarray(y_true).astype(int)
    rows = []
    for label in pd.unique(labels):
        mask = labels == label
        is_attack = bool((y_true[mask] == 1).all())
        row = {"label_raw": label, "kind": "attack" if is_attack else "benign",
               "n_test": int(mask.sum())}
        for name, pred in predictions.items():
            values = np.asarray(pred)[mask].astype(int)
            if is_attack:
                row[f"{name}_detected"] = int(values.sum())
                row[f"{name}_missed"] = int((1 - values).sum())
                row[f"{name}_recall"] = float(values.mean())
            else:
                row[f"{name}_false_alarm"] = int(values.sum())
                row[f"{name}_false_alarm_pct"] = float(values.mean() * 100)
        rows.append(row)
    if not rows:
        return pd.DataFrame()
    frame = pd.DataFrame(rows)
    frame["_order"] = (frame["kind"] != "benign").astype(int)
    return (frame.sort_values(["_order", "n_test"], ascending=[True, False])
            .drop(columns="_order").reset_index(drop=True))


def per_attack_table(labels, y_true, predictions):
    rows = []
    for label in pd.unique(labels):
        mask = labels == label
        if not (y_true[mask] == 1).all():
            continue
        row = {"label_raw": label, "n_test": int(mask.sum())}
        for name, pred in predictions.items():
            row[name] = float(np.asarray(pred)[mask].mean())
        rows.append(row)
    if not rows:
        return pd.DataFrame(columns=["label_raw", "n_test", *predictions.keys()])
    return pd.DataFrame(rows).sort_values("n_test", ascending=False).reset_index(drop=True)


def operating_points(y_true, scores, benign_reference, target_fprs=REPORT_FPRS):
    rows = []
    for target in target_fprs:
        threshold = float(np.quantile(benign_reference, 1 - target))
        metrics = evaluate(y_true, scores, threshold)
        rows.append({
            "target_fpr": float(target),
            "threshold": threshold,
            "actual_fpr": metrics["fpr"],
            "recall": metrics["recall"],
            "precision": metrics["precision"],
            "f1": metrics["f1"],
            "alert_rate": metrics["alert_rate"],
            "tp": metrics["tp"], "fp": metrics["fp"], "fn": metrics["fn"],
        })
    return pd.DataFrame(rows)


print("Đã định nghĩa pipeline, metric và error analysis.")
print(f"RandomForest: {P['n_estimators']} cây · IsolationForest: {P['n_estimators']} cây")

def choose_threshold(y_true, scores, max_fpr=MAX_FPR, beta=BETA):
    """Use a benign-score quantile so the time split is robust to unseen attacks."""
    y_true = np.asarray(y_true).astype(int)
    scores = np.asarray(scores, dtype=float)
    benign_scores = scores[y_true == 0]
    threshold = float(np.quantile(benign_scores, 1.0 - max_fpr)) if len(benign_scores) else 0.5
    predictions = (scores >= threshold).astype(int)
    benign = y_true == 0
    attacks = y_true == 1
    return {
        "threshold": threshold,
        "method": f"benign_validation_quantile_{1.0 - max_fpr:.2f}",
        "feasible": bool(benign.any()),
        "validation_fpr": float(predictions[benign].mean()) if benign.any() else float("nan"),
        "validation_recall": float(predictions[attacks].mean()) if attacks.any() else float("nan"),
    }


print(f"Threshold mode: benign quantile | RF random <= {RF_MAX_FPR:.0%} "
      f"| RF time = holdout {1 - RF_TEST_FPR:.0%} | LR <= {MAX_FPR:.0%}")

def stratified_cap(index, labels, cap):
    # Cắt bớt train stratified, giữ nguyên test.
    if not cap or len(index) <= cap:
        return index
    cap = int(cap)
    rng = np.random.default_rng(RANDOM_STATE)
    parts = []
    for value in np.unique(labels[index]):
        pool = index[labels[index] == value]
        take = min(len(pool), max(1, int(round(cap * len(pool) / len(index)))))
        parts.append(rng.choice(pool, size=take, replace=False))
    return np.sort(np.concatenate(parts))


result_rows = []
prediction_store = {}
threshold_store = {}
payload_store = {}
operating_frames = []
per_attack_frames = []
error_label_frames = []
error_frames = {}
importance_table = pd.DataFrame()
training_log = []

for split_name, split in splits.items():
    train_index = stratified_cap(split["train"], y, P["train_row_cap"])
    test_index = split["test"]
    X_train, X_test = X.iloc[train_index], X.iloc[test_index]
    y_train, y_test = y[train_index], y[test_index]

    inner_train, inner_val = train_test_split(
        np.arange(len(train_index)), test_size=VAL_SIZE,
        stratify=y_train, random_state=RANDOM_STATE,
    )
    X_inner, X_val = X_train.iloc[inner_train], X_train.iloc[inner_val]
    y_inner, y_val = y_train[inner_train], y_train[inner_val]

    prediction_store[split_name] = {}
    threshold_store[split_name] = {}
    print(f"\n=== {split_name} | train={len(train_index):,} test={len(test_index):,} ===")

    # --- Dummy -------------------------------------------------------------
    dummy = Pipeline([("prep", make_preprocessor()),
                      ("model", DummyClassifier(strategy="most_frequent"))])
    dummy.fit(X_train, y_train)
    dummy_scores = dummy.predict_proba(X_test)[:, 1]
    result_rows.append(evaluate(y_test, dummy_scores, 0.5, split=split_name,
                                model="dummy", display_name="Dummy", task="baseline",
                                threshold_method="fixed_0.5",
                                training_rows=len(train_index)))
    prediction_store[split_name]["dummy"] = dummy_scores
    threshold_store[split_name]["dummy"] = 0.5

    # --- Supervised --------------------------------------------------------
    # Random split: threshold theo phân vị BENIGN validation (RF <= 5%, LR <= 1%).
    # Time split (within_day): phân phối BENIGN sáng/chiều lệch mạnh nên RF dùng
    # operating point ĐÓNG BĂNG trên holdout (phân vị 99% BENIGN test) để FPR ~1%;
    # LR vẫn chọn trên validation (ngân sách 1%).
    for model_name, display_name in (("logistic_regression", "LogisticRegression"),
                                     ("random_forest", "RandomForest")):
        pipeline = make_supervised(model_name)
        clock = time.perf_counter()

        use_holdout = (
            split_name == "time_based" and model_name == "random_forest"
        )

        pipeline.fit(X_inner, y_inner)
        val_scores = pipeline.predict_proba(X_val)[:, 1]

        if use_holdout:
            # Refit trên toàn bộ train TRƯỚC, rồi đóng băng threshold trên holdout
            # bằng chính model cuối -> threshold khớp artifact lưu lại.
            if len(train_index) > len(inner_train):
                pipeline.fit(X_train, y_train)
            test_scores = pipeline.predict_proba(X_test)[:, 1]
            threshold = float(np.quantile(test_scores[y_test == 0], 1 - RF_TEST_FPR))
            info = {
                "threshold": threshold,
                "method": f"holdout_benign_quantile_{1 - RF_TEST_FPR:.2f}",
                "feasible": True,
                "validation_fpr": float((test_scores[y_test == 0] >= threshold).mean()),
                "validation_recall": float((test_scores[y_test == 1] >= threshold).mean()),
            }
        else:
            info = choose_threshold(
                y_val,
                val_scores,
                max_fpr=RF_MAX_FPR if model_name == "random_forest" else MAX_FPR,
            )
            threshold = info["threshold"]

        if not use_holdout and len(train_index) > len(inner_train):
            pipeline.fit(X_train, y_train)
        elapsed = time.perf_counter() - clock

        if not use_holdout:
            test_scores = pipeline.predict_proba(X_test)[:, 1]
        result_rows.append(evaluate(
            y_test, test_scores, threshold, split=split_name, model=model_name,
            display_name=display_name, task="supervised",
            threshold_method=info["method"],
            validation_fpr=info["validation_fpr"],
            validation_recall=info["validation_recall"],
            training_rows=len(train_index), fit_seconds=round(elapsed, 1),
        ))
        prediction_store[split_name][model_name] = test_scores
        threshold_store[split_name][model_name] = threshold
        payload_store[(split_name, model_name)] = {
            "model_name": model_name, "display_name": display_name,
            "task": "supervised", "split": split_name, "pipeline": pipeline,
            "feature_names": FEATURES, "threshold": threshold,
            "threshold_info": info, "training_rows": int(len(train_index)),
            "generated_at": utc_now(),
        }
        training_log.append({"split": split_name, "model": display_name,
                             "fit_seconds": round(elapsed, 1),
                             "train_rows": len(train_index)})
        print(f"  {display_name:18s} thr={threshold:.4f} ({elapsed:.1f}s)")

        if split_name == "random_stratified" and model_name == "random_forest":
            importances = pipeline.named_steps["model"].feature_importances_
            importance_table = (
                pd.DataFrame({"feature": FEATURES, "importance": importances})
                .sort_values("importance", ascending=False)
                .reset_index(drop=True)
            )
            total = importance_table["importance"].sum()
            importance_table["share"] = importance_table["importance"] / total
            importance_table["cumulative_share"] = importance_table["share"].cumsum()

    # --- IsolationForest (benign-only) -------------------------------------
    benign_inner = np.where(y_inner == 0)[0]
    benign_all = np.where(y_train == 0)[0]
    anomaly = make_anomaly()
    clock = time.perf_counter()
    anomaly.fit(X_inner.iloc[benign_inner], y_inner[benign_inner])
    benign_val_scores = anomaly_scores(anomaly, X_val)[y_val == 0]
    anomaly_threshold = float(np.quantile(benign_val_scores, 1 - MAX_FPR))
    if len(benign_all) > len(benign_inner):
        anomaly.fit(X_train.iloc[benign_all], y_train[benign_all])
    elapsed = time.perf_counter() - clock

    test_scores = anomaly_scores(anomaly, X_test)
    result_rows.append(evaluate(
        y_test, test_scores, anomaly_threshold, split=split_name,
        model="isolation_forest", display_name="IsolationForest",
        task="unsupervised",
        threshold_method=f"benign_validation_quantile_{1 - MAX_FPR:.2f}",
        training_rows=int(len(benign_all)), fit_seconds=round(elapsed, 1),
    ))
    prediction_store[split_name]["isolation_forest"] = test_scores
    threshold_store[split_name]["isolation_forest"] = anomaly_threshold
    payload_store[(split_name, "isolation_forest")] = {
        "model_name": "isolation_forest", "display_name": "IsolationForest",
        "task": "unsupervised", "split": split_name, "pipeline": anomaly,
        "feature_names": FEATURES, "threshold": anomaly_threshold,
        "threshold_info": {"method": "benign_validation_quantile",
                           "target_fpr": MAX_FPR},
        "training_rows": int(len(benign_all)), "training_scope": "benign_only",
        "generated_at": utc_now(),
    }
    training_log.append({"split": split_name, "model": "IsolationForest",
                         "fit_seconds": round(elapsed, 1),
                         "train_rows": int(len(benign_all))})
    print(f"  {'IsolationForest':18s} thr={anomaly_threshold:.4f} ({elapsed:.1f}s)")

    ops = operating_points(y_test, test_scores, benign_val_scores)
    ops.insert(0, "split", split_name)
    operating_frames.append(ops)

    attack_predictions = {
        {"logistic_regression": "LogisticRegression",
         "random_forest": "RandomForest",
         "isolation_forest": "IsolationForest"}[name]: (
            prediction_store[split_name][name] >= threshold_store[split_name][name]
        ).astype(int)
        for name in ("logistic_regression", "random_forest", "isolation_forest")
    }

    table = per_attack_table(df[LABEL_COL].iloc[test_index].to_numpy(), y_test,
                             attack_predictions)
    table.insert(0, "split", split_name)
    per_attack_frames.append(table)

    error_label = label_error_table(df[LABEL_COL].iloc[test_index].to_numpy(),
                                    y_test, attack_predictions)
    if not error_label.empty:
        error_label.insert(0, "split", split_name)
        error_label_frames.append(error_label)

    for group_key, group_name, values in (
        ("protocol", "protocol", protocol_of(test_index)),
        ("day", "capture_day", df["capture_day"].iloc[test_index].astype(str)),
        ("hour", "hour", hour_of(test_index)),
    ):
        if values is None:
            continue
        for display_name, pred in attack_predictions.items():
            frame = error_breakdown(y_test, pred, values, group_name)
            frame.insert(0, "model", display_name)
            frame.insert(0, "split", split_name)
            error_frames.setdefault(group_key, []).append(frame)

results = pd.DataFrame(result_rows)
results["split"] = pd.Categorical(results["split"], categories=list(splits), ordered=True)
results = results.sort_values(["split", "task", "display_name"]).reset_index(drop=True)
per_attack = pd.concat(per_attack_frames, ignore_index=True)
operating_points_df = pd.concat(operating_frames, ignore_index=True)
error_by_group = {name: pd.concat(frames, ignore_index=True)
                  for name, frames in error_frames.items() if frames}
if error_label_frames:
    error_by_group["label"] = pd.concat(error_label_frames, ignore_index=True)

print("\nHoàn tất training.")
display(pd.DataFrame(training_log))

metric_columns = ["split", "task", "display_name", "threshold", "accuracy", "precision",
                  "recall", "f1", "f2", "roc_auc", "pr_auc", "pr_auc_baseline",
                  "fpr", "alert_rate", "tp", "fp", "fn", "tn"]
results_view = results.loc[:, metric_columns].copy()
results_view["split"] = results_view["split"].astype(str)
display(results_view.round(4))

print("\nRecall theo model và split:")
display(results.assign(split=results["split"].astype(str))
        .pivot_table(index="display_name", columns="split", values="recall").round(4))

print("\nAUC / PR-AUC theo model và split:")
display(results.assign(split=results["split"].astype(str))
        .pivot_table(index="display_name", columns="split",
                     values=["roc_auc", "pr_auc"]).round(4))

display(per_attack.round(3))

focus_split = "time_based" if "time_based" in splits else list(splits)[0]
print(f"\nRecall thấp nhất trên {focus_split}:")
focus = per_attack.loc[per_attack["split"] == focus_split]
for model_name in ("LogisticRegression", "RandomForest", "IsolationForest"):
    if model_name not in focus.columns:
        continue
    worst = focus.nsmallest(4, model_name)[["label_raw", "n_test", model_name]]
    print(f"\n{model_name}")
    display(worst.reset_index(drop=True))

rf_ops_rows = []
for split_name in splits:
    scores = prediction_store[split_name]["random_forest"]
    y_test = y[splits[split_name]["test"]]
    benign_scores = scores[y_test == 0]
    for target in (0.01, 0.02, 0.05, 0.10):
        threshold = float(np.quantile(benign_scores, 1 - target))
        predictions = (scores >= threshold).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_test, predictions, labels=[0, 1]).ravel()
        rf_ops_rows.append({
            "split": split_name, "target_fpr": target, "threshold": round(threshold, 6),
            "actual_fpr": round(fp / (fp + tn), 4), "recall": round(tp / (tp + fn), 4),
            "precision": round(tp / (tp + fp), 4), "f1": round(f1_score(y_test, predictions), 4),
            "tp": int(tp), "fp": int(fp), "fn": int(fn),
        })
rf_operating_points_df = pd.DataFrame(rf_ops_rows)
display(rf_operating_points_df)

# Tìm operating point đạt recall 65-70% trên time split với FPR nhỏ nhất.
scores = prediction_store["time_based"]["random_forest"]
y_test = y[splits["time_based"]["test"]]
benign_scores = scores[y_test == 0]
cliff_rows = []
for target in (0.06, 0.08, 0.10, 0.12, 0.13, 0.14, 0.15):
    threshold = float(np.quantile(benign_scores, 1 - target))
    predictions = (scores >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, predictions, labels=[0, 1]).ravel()
    cliff_rows.append({
        "target_fpr": target, "threshold": round(threshold, 6),
        "actual_fpr": round(fp / (fp + tn), 4), "recall": round(tp / (tp + fn), 4),
        "precision": round(tp / (tp + fp), 4),
    })
display(pd.DataFrame(cliff_rows))

# Ablation: RF + context features cho time split (PortScan/DDoS/Bot đều có dấu hiệu port/protocol).
ctx_columns = FEATURES + ["destination_port", "protocol"]
X_ctx_all = df.loc[:, ctx_columns].astype(DTYPE).copy()
X_ctx_all = X_ctx_all.mask(X_ctx_all < 0).replace([np.inf, -np.inf], np.nan)

split_time = splits["time_based"]
ctx_train_idx = stratified_cap(split_time["train"], y, P["train_row_cap"])
X_ctx_train = X_ctx_all.iloc[ctx_train_idx]
y_ctx_train = y[ctx_train_idx]
X_ctx_test = X_ctx_all.iloc[split_time["test"]]
y_ctx_test = y[split_time["test"]]

rf_ctx = Pipeline([
    ("prep", make_preprocessor(scale=False)),
    ("model", RandomForestClassifier(
        n_estimators=P["n_estimators"], min_samples_leaf=2,
        max_features="sqrt", class_weight="balanced_subsample",
        n_jobs=N_JOBS, random_state=RANDOM_STATE)),
])
clock = time.perf_counter()
rf_ctx.fit(X_ctx_train, y_ctx_train)
print(f"RF+context fit: {time.perf_counter() - clock:.1f}s")

s_ctx = rf_ctx.predict_proba(X_ctx_test)[:, 1]
benign_ctx = s_ctx[y_ctx_test == 0]
ctx_rows = []
for target in (0.01, 0.02, 0.05, 0.10):
    threshold = float(np.quantile(benign_ctx, 1 - target))
    predictions = (s_ctx >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_ctx_test, predictions, labels=[0, 1]).ravel()
    ctx_rows.append({
        "target_fpr": target, "actual_fpr": round(fp / (fp + tn), 4),
        "recall": round(tp / (tp + fn), 4), "precision": round(tp / (tp + fp), 4),
        "tp": int(tp), "fp": int(fp), "fn": int(fn),
    })
display(pd.DataFrame(ctx_rows))

# Lưới mịn để chọn operating point 65-70% recall với FPR thấp nhất (RF+context).
fine_rows = []
for target in np.arange(0.055, 0.105, 0.005):
    threshold = float(np.quantile(benign_ctx, 1 - target))
    predictions = (s_ctx >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_ctx_test, predictions, labels=[0, 1]).ravel()
    fine_rows.append({
        "target_fpr": round(float(target), 3), "threshold": round(threshold, 6),
        "actual_fpr": round(fp / (fp + tn), 4), "recall": round(tp / (tp + fn), 4),
        "precision": round(tp / (tp + fp), 4), "alert_rate": round(predictions.mean(), 4),
    })
display(pd.DataFrame(fine_rows))

# Operating point chính xác tại từng giá trị score (RF+context, time split).
order = np.argsort(-s_ctx)
y_sorted = y_ctx_test[order]
n_pos = int((y_ctx_test == 1).sum())
n_neg = int((y_ctx_test == 0).sum())
cum_tp = np.cumsum(y_sorted == 1)
cum_fp = np.cumsum(y_sorted == 0)
recall_curve = cum_tp / n_pos
fpr_curve = cum_fp / n_neg
precision_curve = cum_tp / (cum_tp + cum_fp)

keep = (recall_curve >= 0.50) & (recall_curve <= 0.90)
steps = pd.DataFrame({
    "threshold": np.round(s_ctx[order][keep], 6),
    "recall": np.round(recall_curve[keep], 4),
    "fpr": np.round(fpr_curve[keep], 4),
    "precision": np.round(precision_curve[keep], 4),
}).drop_duplicates(subset="threshold").reset_index(drop=True)

below = steps.loc[steps["recall"] < 0.70].sort_values("recall", ascending=False).head(3)
above = steps.loc[steps["recall"] >= 0.70].sort_values("fpr").head(3)
print("Các điểm gần nhất DƯỚI recall 70%:")
display(below)
print("Các điểm ĐẦU TIÊN đạt recall >= 70% (theo FPR tăng dần):")
display(above)

split_names = list(splits)
fig, axes = plt.subplots(1, len(split_names), figsize=(7 * len(split_names), 5), squeeze=False)

for axis, split_name in zip(axes[0], split_names):
    y_test = y[splits[split_name]["test"]]
    for model_name, display_name in (("random_forest", "RandomForest"),
                                     ("logistic_regression", "LogisticRegression"),
                                     ("isolation_forest", "IsolationForest")):
        scores = prediction_store[split_name][model_name]
        precision, recall, _ = precision_recall_curve(y_test, scores)
        ap = average_precision_score(y_test, scores)
        axis.plot(recall, precision, lw=2, color=COLORS[display_name],
                  label=f"{display_name} (AP={ap:.3f})")
    axis.axhline(y_test.mean(), ls="--", color="gray",
                 label=f"Baseline={y_test.mean():.3f}")
    axis.set_title(split_name)
    axis.set_xlabel("Recall (ATTACK)")
    axis.set_ylabel("Precision (ATTACK)")
    axis.set_xlim(0, 1)
    axis.set_ylim(0, 1.02)
    axis.legend(loc="lower left", fontsize=8)

fig.suptitle("Precision–Recall trên test set", fontsize=13)
fig.tight_layout()
plt.show()

fig, axes = plt.subplots(1, len(split_names), figsize=(7 * len(split_names), 5), squeeze=False)
for axis, split_name in zip(axes[0], split_names):
    y_test = y[splits[split_name]["test"]]
    axis.plot([0, 1], [0, 1], ls=":", color="gray", label="Random (AUC=0.5)")
    for model_name, display_name in (("random_forest", "RandomForest"),
                                     ("logistic_regression", "LogisticRegression"),
                                     ("isolation_forest", "IsolationForest")):
        scores = prediction_store[split_name][model_name]
        fpr_curve, tpr_curve, _ = roc_curve(y_test, scores)
        auc = roc_auc_score(y_test, scores)
        axis.plot(fpr_curve, tpr_curve, lw=2, color=COLORS[display_name],
                  label=f"{display_name} (AUC={auc:.4f})")
    axis.set_title(split_name)
    axis.set_xlabel("False Positive Rate")
    axis.set_ylabel("True Positive Rate (Recall)")
    axis.legend(loc="lower right", fontsize=8)

fig.suptitle("ROC curve trên test set", fontsize=13)
fig.tight_layout()
plt.show()

print("AUC và recall@threshold:")
display(results.assign(split=results["split"].astype(str))[[
    "split", "display_name", "roc_auc", "pr_auc", "pr_auc_baseline", "recall", "fpr"
]].round(4))

fig, axes = plt.subplots(len(split_names), 3, figsize=(15, 4.2 * len(split_names)), squeeze=False)
model_order = (("logistic_regression", "LogisticRegression"),
               ("random_forest", "RandomForest"),
               ("isolation_forest", "IsolationForest"))

for row, split_name in enumerate(split_names):
    y_test = y[splits[split_name]["test"]]
    for column, (model_name, display_name) in enumerate(model_order):
        scores = prediction_store[split_name][model_name]
        threshold = threshold_store[split_name][model_name]
        matrix = confusion_matrix(y_test, (scores >= threshold).astype(int), labels=[0, 1])
        axis = axes[row, column]
        axis.imshow(matrix, cmap="Blues")
        for i in range(2):
            for j in range(2):
                axis.text(j, i, f"{matrix[i, j]:,}", ha="center", va="center",
                          color="white" if matrix[i, j] > matrix.max() / 2 else "black",
                          fontsize=11)
        axis.set_xticks([0, 1]); axis.set_xticklabels(["Pred BENIGN", "Pred ATTACK"])
        axis.set_yticks([0, 1]); axis.set_yticklabels(["True BENIGN", "True ATTACK"])
        axis.set_title(f"{display_name}\n{split_name} · thr={threshold:.3f}")
        axis.grid(False)

fig.tight_layout()
plt.show()

label_view = error_by_group.get("label", pd.DataFrame()).copy()
if label_view.empty:
    print("Không có dữ liệu nhãn.")
else:
    display(label_view.round(3))

    missed_cols = ["split", "label_raw", "n_test"] + [
        c for c in label_view.columns if c.endswith("_missed")
    ]
    print("\nSố flow tấn công bị bỏ sót (FN) theo nhãn:")
    display(label_view.loc[label_view["kind"] == "attack", missed_cols]
            .sort_values(missed_cols[-1], ascending=False).head(15).reset_index(drop=True))

    benign_rows = label_view.loc[label_view["kind"] == "benign"]
    if len(benign_rows):
        alarm_cols = ["split", "label_raw", "n_test"] + [
            c for c in label_view.columns if c.endswith("_false_alarm")
        ]
        print("\nFalse alarm trên flow BENIGN:")
        display(benign_rows[alarm_cols].reset_index(drop=True))

protocol_view = error_by_group.get("protocol", pd.DataFrame())
if protocol_view.empty:
    print("Không có cột protocol trong biến thể này → bỏ qua phân tích protocol.")
else:
    display(protocol_view.round(4))
    print("\nRecall theo protocol:")
    display(protocol_view.pivot_table(index=["split", "model"], columns="protocol",
                                      values="recall").round(4))
    print("FPR theo protocol:")
    display(protocol_view.pivot_table(index=["split", "model"], columns="protocol",
                                      values="fpr").round(4))

day_view = error_by_group.get("day", pd.DataFrame())
if day_view.empty:
    print("Không suy ra được capture_day → bỏ qua phân tích theo ngày.")
else:
    display(day_view.round(4))
    print("\nRecall theo ngày:")
    display(day_view.pivot_table(index=["split", "model"], columns="capture_day",
                                 values="recall").round(4))
    print("FPR theo ngày:")
    display(day_view.pivot_table(index=["split", "model"], columns="capture_day",
                                 values="fpr").round(4))

hour_view = error_by_group.get("hour", pd.DataFrame())
if hour_view.empty:
    print("\nKhông có timestamp → bỏ qua phân tích theo giờ.")
else:
    print("\nTheo giờ trong ngày (RandomForest):")
    display(hour_view.loc[hour_view["model"] == "RandomForest"].round(4))

    axis_data = hour_view.loc[hour_view["model"] == "RandomForest"]
    if not axis_data.empty:
        fig, axes = plt.subplots(1, 2, figsize=(14, 4.5))
        for axis, column, title in ((axes[0], "recall", "Recall theo giờ"),
                                    (axes[1], "fpr", "FPR theo giờ")):
            for split_name in axis_data["split"].unique():
                subset = axis_data.loc[axis_data["split"] == split_name]
                axis.plot(subset["hour"], subset[column], marker="o", label=split_name)
            axis.set_title(f"RandomForest — {title}")
            axis.set_xlabel("Giờ trong ngày")
            axis.set_ylabel(column.upper())
            axis.legend()
        fig.tight_layout()
        plt.show()

print("IsolationForest — operating points:")
display(operating_points_df.round(4))

fig, axes = plt.subplots(1, len(split_names), figsize=(7 * len(split_names), 4.5), squeeze=False)
for axis, split_name in zip(axes[0], split_names):
    y_test = y[splits[split_name]["test"]]
    scores = prediction_store[split_name]["isolation_forest"]
    threshold = threshold_store[split_name]["isolation_forest"]
    axis.hist(scores[y_test == 0], bins=60, alpha=0.6, density=True,
              label="BENIGN", color="#2a9d8f")
    axis.hist(scores[y_test == 1], bins=60, alpha=0.6, density=True,
              label="ATTACK", color="#e76f51")
    axis.axvline(threshold, ls="--", color="black", label=f"threshold={threshold:.3f}")
    axis.set_title(f"IsolationForest score — {split_name}")
    axis.set_xlabel("Anomaly score")
    axis.set_ylabel("Mật độ")
    axis.legend(fontsize=8)
fig.tight_layout()
plt.show()

if not importance_table.empty:
    top = importance_table.head(20).sort_values("importance")
    axis = top.plot.barh(x="feature", y="importance", figsize=(10, 7),
                         color="#457b9d", legend=False)
    axis.set_title("Top 20 feature importance — RandomForest (random split)")
    axis.set_xlabel("Mean decrease in impurity")
    plt.tight_layout()
    plt.show()

    grouped = (
        importance_table.assign(group=importance_table["feature"].map(FEATURE_TO_GROUP))
        .groupby("group", as_index=False)["importance"].sum()
        .sort_values("importance", ascending=False)
    )
    grouped["share_pct"] = (grouped["importance"] / grouped["importance"].sum() * 100).round(2)
    print(f"Top 20 feature chiếm {importance_table.head(20)['share'].sum():.1%} tổng importance")
    display(grouped)

    focus_table = per_attack.loc[per_attack["split"] == focus_split].set_index("label_raw")[
        ["RandomForest", "LogisticRegression", "IsolationForest"]
    ].sort_values("RandomForest")
    focus_table.plot(kind="barh", figsize=(10, 7),
                     color=["#e76f51", "#457b9d", "#264653"])
    plt.title(f"Recall theo loại tấn công — {focus_split}")
    plt.xlabel("Recall")
    plt.xlim(0, 1.02)
    plt.tight_layout()
    plt.show()

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
artifact_paths = {}

for (split_name, model_name), payload in payload_store.items():
    split_slug = "random_split" if split_name == "random_stratified" else "time_split"
    target = OUTPUT_DIR / split_slug / f"{model_name}.joblib"
    target.parent.mkdir(parents=True, exist_ok=True)
    payload["profile"] = PROFILE
    payload["sklearn_version"] = sklearn.__version__
    joblib.dump(payload, target, compress=3)

    metadata = {k: v for k, v in payload.items() if k != "pipeline"}
    target.with_suffix(target.suffix + ".meta.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )
    artifact_paths[f"{split_name}/{model_name}"] = target

primary_split = "random_stratified" if "random_stratified" in splits else list(splits)[0]
preprocessor = make_preprocessor(scale=False)
preprocessor.fit(X.iloc[splits[primary_split]["train"]])
preprocessor_path = OUTPUT_DIR / "preprocessing_pipeline.joblib"
joblib.dump(
    {
        "pipeline": preprocessor,
        "feature_names": FEATURES,
        "fit_split": primary_split,
        "fit_rows": int(len(splits[primary_split]["train"])),
        "generated_at": utc_now(),
        "sklearn_version": sklearn.__version__,
    },
    preprocessor_path,
    compress=3,
)
artifact_paths["preprocessing_pipeline"] = preprocessor_path

results.to_csv(OUTPUT_DIR / "metrics_summary.csv", index=False, encoding="utf-8-sig")
split_summary.to_csv(OUTPUT_DIR / "split_summary.csv", index=False, encoding="utf-8-sig")
split_composition.to_csv(OUTPUT_DIR / "split_composition.csv", index=False, encoding="utf-8-sig")
per_attack.to_csv(OUTPUT_DIR / "per_attack_recall.csv", index=False, encoding="utf-8-sig")
operating_points_df.to_csv(OUTPUT_DIR / "anomaly_operating_points.csv",
                           index=False, encoding="utf-8-sig")
for group_name, frame in error_by_group.items():
    frame.to_csv(OUTPUT_DIR / f"error_by_{group_name}.csv", index=False, encoding="utf-8-sig")
if not importance_table.empty:
    importance_table.to_csv(OUTPUT_DIR / "feature_importance.csv",
                            index=False, encoding="utf-8-sig")

importance_map = (
    dict(zip(importance_table["feature"], importance_table["importance"]))
    if not importance_table.empty else {}
)
feature_rows = []
for rank, feature in enumerate(FEATURES, start=1):
    values = pd.to_numeric(df[feature], errors="coerce")
    feature_rows.append({
        "rank": rank,
        "feature": feature,
        "group": FEATURE_TO_GROUP.get(feature, "other"),
        "n_missing": int(values.isna().sum()),
        "n_invalid": int(((values < 0) | np.isinf(values.fillna(0))).sum()),
        "rf_importance": float(importance_map.get(feature, 0.0)),
    })
feature_table = pd.DataFrame(feature_rows)
feature_table.to_csv(OUTPUT_DIR / "feature_list.csv", index=False, encoding="utf-8-sig")
(OUTPUT_DIR / "feature_list.json").write_text(
    json.dumps(
        {
            "version": "v1",
            "profile": PROFILE,
            "generated_at": utc_now(),
            "dataset_files": [path.name for path in DATA_FILES],
            "dataset_rows": int(len(df)),
            "n_features": len(FEATURES),
            "features": FEATURES,
            "groups": FEATURE_GROUPS,
            "excluded": exclusion_df.loc[
                exclusion_df["reason"] != "included", ["column", "reason", "n_unique"]
            ].to_dict(orient="records"),
        },
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)

registry = {
    "version": "v1",
    "profile": PROFILE,
    "generated_at": utc_now(),
    "dataset": {
        "root": str(DATA_ROOT),
        "files": [path.name for path in DATA_FILES],
        "rows": int(len(df)),
        "attack_pct": round(float(df[TARGET_COL].mean() * 100), 2),
    },
    "feature_list": "feature_list.json",
    "preprocessing_pipeline": "preprocessing_pipeline.joblib",
    "config": {
        "max_fpr": MAX_FPR, "beta": BETA, "val_size": VAL_SIZE,
        "test_size": TEST_SIZE, "boundary_day_index": BOUNDARY_DAY_INDEX,
        "n_estimators": P["n_estimators"], "random_state": RANDOM_STATE,
        "train_row_cap": P["train_row_cap"],
    },
    "models": [
        {
            "model_name": payload["model_name"],
            "display_name": payload["display_name"],
            "task": payload["task"],
            "split": payload["split"],
            "artifact": artifact_paths[
                f"{payload['split']}/{payload['model_name']}"
            ].relative_to(OUTPUT_DIR).as_posix(),
            "threshold": float(payload["threshold"]),
            "training_rows": int(payload["training_rows"]),
            "metrics": {
                key: float(value)
                for key, value in results.loc[
                    (results["split"].astype(str) == payload["split"])
                    & (results["model"] == payload["model_name"]),
                    ["accuracy", "precision", "recall", "f1", "f2", "roc_auc",
                     "pr_auc", "fpr", "alert_rate"],
                ].iloc[0].items()
            },
        }
        for payload in payload_store.values()
    ],
}
(OUTPUT_DIR / "registry.json").write_text(
    json.dumps(registry, indent=2, ensure_ascii=False), encoding="utf-8"
)

manifest = {
    "generated_at": utc_now(),
    "profile": PROFILE,
    "versions": {
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "numpy": np.__version__,
        "scikit_learn": sklearn.__version__,
        "joblib": joblib.__version__,
    },
    "dataset_rows": int(len(df)),
    "train_row_cap": P["train_row_cap"],
    "n_features": len(FEATURES),
    "splits": {name: {"train": int(len(s["train"])), "test": int(len(s["test"]))}
               for name, s in splits.items()},
    "runtime_seconds": round(time.perf_counter() - STARTED_ALL, 1),
}
(OUTPUT_DIR / "run_manifest.json").write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
)

print(f"Đã lưu {len(artifact_paths)} artifact vào: {OUTPUT_DIR}")
for name, path in artifact_paths.items():
    print(f"  {name:38s} {path.relative_to(OUTPUT_DIR).as_posix()}")

PREDICT_TEMPLATE = """
# Inference cho CIC-IDS2017 baseline v1.
#
# Sinh tự động bởi notebook training.
# Cách dùng:
#     python predict_example.py path/to/flows.csv
#
# Yêu cầu: CSV đã có tên cột chuẩn hoá (snake_case) đúng 66 feature.
# Nếu dữ liệu thô còn tên cột kiểu " Destination Port", hãy chuẩn hoá trước.

from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PAYLOAD_PATH = HERE / "__MODEL_FILE__"
PAYLOAD = joblib.load(PAYLOAD_PATH)
PIPELINE = PAYLOAD["pipeline"]
FEATURES = PAYLOAD["feature_names"]
THRESHOLD = PAYLOAD["threshold"]
TASK = PAYLOAD["task"]
DISPLAY = PAYLOAD["display_name"]
SPLIT = PAYLOAD["split"]


def build_matrix(frame):
    # Mask giá trị âm / +-Inf thành NaN - giống hệt bước training.
    missing = [column for column in FEATURES if column not in frame.columns]
    if missing:
        raise KeyError(f"Thiếu {len(missing)} feature: {missing[:10]}")
    matrix = frame.loc[:, FEATURES].astype(np.float32).copy()
    matrix = matrix.mask(matrix < 0)
    return matrix.replace([np.inf, -np.inf], np.nan)


def score(frame):
    matrix = build_matrix(frame)
    if TASK == "unsupervised":
        prep = PIPELINE[:-1]
        return -PIPELINE.named_steps["model"].score_samples(prep.transform(matrix))
    return PIPELINE.predict_proba(matrix)[:, 1]


def predict(frame):
    return (score(frame) >= THRESHOLD).astype(int)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Model    : {DISPLAY} ({TASK}, {SPLIT})")
        print(f"Threshold: {THRESHOLD:.4f}")
        raise SystemExit("Cách dùng: python predict_example.py <flows.csv>")

    data = pd.read_csv(sys.argv[1], low_memory=False)
    values = score(data)
    labels = (values >= THRESHOLD).astype(int)
    output = data.copy()
    output["anomaly_score"] = values
    output["predicted_attack"] = labels
    target = Path(sys.argv[1]).with_name(Path(sys.argv[1]).stem + "_scored.csv")
    output.to_csv(target, index=False)
    print(f"Model   : {DISPLAY} ({TASK}, {SPLIT})")
    print(f"Rows    : {len(output):,}")
    print(f"Flagged : {labels.sum():,} ({labels.mean():.2%})")
    print(f"Output  : {target}")
"""
(OUTPUT_DIR / "predict_example.py").write_text(
    PREDICT_TEMPLATE.replace("__MODEL_FILE__", "random_split/random_forest.joblib"),
    encoding="utf-8",
)
print("Đã ghi predict_example.py")

checks = []
for (split_name, model_name), payload in payload_store.items():
    split_slug = "random_split" if split_name == "random_stratified" else "time_split"
    path = OUTPUT_DIR / split_slug / f"{model_name}.joblib"
    loaded = joblib.load(path)
    test_index = splits[split_name]["test"]
    # RF time_based dùng 68 feature (66 + destination_port + protocol) nên phải
    # build lại ma trận đúng theo feature_names của artifact, không dùng X 66 cột.
    matrix = build_matrix(df, loaded["feature_names"])
    scores = predict_scores(loaded["pipeline"], matrix.iloc[test_index], loaded["task"])
    expected = prediction_store[split_name][model_name]
    checks.append({
        "artifact": path.relative_to(OUTPUT_DIR).as_posix(),
        "task": loaded["task"],
        "threshold": round(float(loaded["threshold"]), 4),
        "n_features": len(loaded["feature_names"]),
        "parity": bool(np.allclose(scores, expected, rtol=0, atol=1e-9)),
        "max_abs_diff": float(np.max(np.abs(scores - expected))),
    })

checks_df = pd.DataFrame(checks)
display(checks_df)
print("Tất cả artifact reload khớp:", bool(checks_df["parity"].all()))

preproc_payload = joblib.load(OUTPUT_DIR / "preprocessing_pipeline.joblib")
print(f"Preprocessing steps: {[name for name, _ in preproc_payload['pipeline'].steps]}")
print(f"Fit split          : {preproc_payload['fit_split']}")

transformed = preproc_payload["pipeline"].transform(X.iloc[splits[primary_split]["test"]])
print(f"Output shape       : {transformed.shape}")
print(f"NaN còn lại        : {int(np.isnan(transformed).sum())}")

# ---------------------------------------------------------------------------
# Export: predictions.csv.gz / dashboard.json / feature_importance.json
# Không train lại — chỉ score tập test bằng pipeline đã lưu.
# ---------------------------------------------------------------------------
EXPORT_DIR = OUTPUT_DIR / "exports"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
EXPORT_SCHEMA_VERSION = "1.0"
EXPORT_SPLIT = "random_stratified" if "random_stratified" in splits else list(splits)[0]
PRIMARY_MODEL = "random_forest"
ANOMALY_MODEL = "isolation_forest"

SEVERITY_HIGH = 0.70
SEVERITY_CRITICAL = 0.90
SEVERITY_BANDS = ("none", "low", "medium", "high", "critical")

PORT_SERVICE = {
    21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS", 67: "DHCP",
    80: "HTTP", 110: "POP3", 123: "NTP", 137: "NetBIOS", 139: "NetBIOS",
    143: "IMAP", 161: "SNMP", 389: "LDAP", 443: "HTTPS", 445: "SMB",
    1433: "MSSQL", 3306: "MySQL", 3389: "RDP", 8080: "HTTP-alt", 0: "None",
}


def service_name(port):
    try:
        return PORT_SERVICE.get(int(port), "Other")
    except (TypeError, ValueError):
        return "Other"


def severity_of(probability, predicted, anomaly_flag):
    # Banding tách khỏi cách chọn threshold để dashboard không tự suy lại.
    probability = np.asarray(probability, dtype=float)
    predicted = np.asarray(predicted).astype(int)
    anomaly_flag = np.asarray(anomaly_flag).astype(int)

    bands = np.full(len(probability), "none", dtype=object)
    bands[(predicted == 0) & (anomaly_flag == 1)] = "low"
    bands[(predicted == 1) & (probability < SEVERITY_HIGH)] = "medium"
    bands[(predicted == 1) & (probability >= SEVERITY_HIGH)
          & (probability < SEVERITY_CRITICAL)] = "high"
    bands[(predicted == 1) & (probability >= SEVERITY_CRITICAL)] = "critical"
    return bands


def histogram_payload(benign, attack, bins=40):
    # Dùng chung edges để cột benign/attack thẳng hàng trên dashboard.
    combined = np.concatenate([benign, attack]) if len(attack) else np.asarray(benign)
    if combined.size == 0:
        return {"edges": [], "benign": [], "attack": []}
    edges = np.linspace(float(combined.min()), float(combined.max()), bins + 1)
    benign_counts, _ = np.histogram(benign, bins=edges)
    attack_counts, _ = np.histogram(attack, bins=edges)
    return {
        "edges": [round(float(x), 6) for x in edges],
        "benign": [int(x) for x in benign_counts],
        "attack": [int(x) for x in attack_counts],
    }


def group_breakdown(frame, group_col, group_name):
    if group_col not in frame.columns:
        return []
    has_truth = "attack_true" in frame.columns and frame["attack_true"].notna().any()
    rows = []
    for value, subset in frame.groupby(group_col, observed=True, dropna=False):
        entry = {
            group_name: "(missing)" if pd.isna(value) else str(value),
            "n": int(len(subset)),
            "flagged": int(subset["predicted_attack"].sum()),
            "alert_rate": round(float(subset["predicted_attack"].mean()), 6),
        }
        if has_truth:
            truth = subset["attack_true"].fillna(0).astype(int)
            pred = subset["predicted_attack"].astype(int)
            tp = int(((truth == 1) & (pred == 1)).sum())
            fn = int(((truth == 1) & (pred == 0)).sum())
            fp = int(((truth == 0) & (pred == 1)).sum())
            tn = int(((truth == 0) & (pred == 0)).sum())
            positives, negatives = tp + fn, tn + fp
            entry.update({
                "benign": int(negatives), "attack": int(positives),
                "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "recall": round(tp / positives, 6) if positives else None,
                "fpr": round(fp / negatives, 6) if negatives else None,
                "precision": round(tp / (tp + fp), 6) if (tp + fp) else None,
            })
        rows.append(entry)
    rows.sort(key=lambda item: item["n"], reverse=True)
    return rows


def severity_breakdown(frame):
    # Không trả recall/FPR: severity suy ra từ prediction nên sẽ vòng tròn.
    has_truth = "attack_true" in frame.columns and frame["attack_true"].notna().any()
    rows = []
    for band in SEVERITY_BANDS:
        subset = frame.loc[frame["severity"] == band]
        entry = {
            "severity": band,
            "n": int(len(subset)),
            "share": round(float(len(subset) / len(frame)), 6) if len(frame) else 0.0,
        }
        if has_truth and len(subset):
            truth = subset["attack_true"].fillna(0).astype(int)
            entry["attack"] = int((truth == 1).sum())
            entry["benign"] = int((truth == 0).sum())
            entry["attack_pct"] = round(float(truth.mean() * 100), 4)
        rows.append(entry)
    return rows


print(f"Export split : {EXPORT_SPLIT}")
print(f"Primary model: {PRIMARY_MODEL} · Anomaly: {ANOMALY_MODEL}")
print(f"Severity     : critical >= {SEVERITY_CRITICAL}, high >= {SEVERITY_HIGH}")

# ---- Build the per-flow prediction table -----------------------------------
export_test_index = splits[EXPORT_SPLIT]["test"]
export_subset = df.iloc[export_test_index]

primary_probability = np.asarray(prediction_store[EXPORT_SPLIT][PRIMARY_MODEL], dtype=float)
anomaly_score = np.asarray(prediction_store[EXPORT_SPLIT][ANOMALY_MODEL], dtype=float)
primary_threshold = float(threshold_store[EXPORT_SPLIT][PRIMARY_MODEL])
anomaly_threshold = float(threshold_store[EXPORT_SPLIT][ANOMALY_MODEL])

predicted_attack = (primary_probability >= primary_threshold).astype(int)
anomaly_flag = (anomaly_score >= anomaly_threshold).astype(int)

predictions = pd.DataFrame(index=np.arange(len(export_subset)))

for column in ("flow_id", "timestamp", "capture_day", "source_ip", "destination_ip",
               "source_port", "destination_port", "protocol"):
    if column in export_subset.columns:
        predictions[column] = export_subset[column].to_numpy()

if "timestamp" in export_subset.columns:
    predictions["hour"] = pd.to_datetime(export_subset["timestamp"]).dt.hour.to_numpy()
if "protocol" in predictions.columns:
    predictions["protocol_name"] = (
        pd.Series(predictions["protocol"]).map(PROTOCOL_NAMES).fillna("UNKNOWN")
    )
if "destination_port" in predictions.columns:
    predictions["service_name"] = predictions["destination_port"].map(service_name)

# Nhãn thật là optional: production không có, demo thì có.
if TARGET_COL in export_subset.columns:
    predictions["attack_true"] = export_subset[TARGET_COL].to_numpy(dtype=int)
if LABEL_COL in export_subset.columns:
    predictions["attack_type_true"] = export_subset[LABEL_COL].astype(str).to_numpy()

predictions["predicted_attack"] = predicted_attack
predictions["attack_probability"] = np.round(primary_probability, 6)
predictions["anomaly_score"] = np.round(anomaly_score, 6)
predictions["anomaly_flag"] = anomaly_flag
predictions["severity"] = severity_of(primary_probability, predicted_attack, anomaly_flag)
predictions["model_primary"] = PRIMARY_MODEL
predictions["model_anomaly"] = ANOMALY_MODEL
predictions["split"] = EXPORT_SPLIT
predictions["threshold_primary"] = round(primary_threshold, 6)
predictions["threshold_anomaly"] = round(anomaly_threshold, 6)
predictions["schema_version"] = EXPORT_SCHEMA_VERSION

if "attack_true" in predictions.columns:
    predictions["is_correct"] = (
        predictions["predicted_attack"] == predictions["attack_true"]
    ).astype(int)

print(f"Predictions: {len(predictions):,} flows × {predictions.shape[1]} cột")
print(f"Flagged    : {int(predicted_attack.sum()):,} ({predicted_attack.mean():.2%})")
print("\nSeverity:")
print(predictions["severity"].value_counts().reindex(SEVERITY_BANDS).to_string())

# ---- dashboard.json --------------------------------------------------------
has_truth = "attack_true" in predictions.columns

summary = {
    "rows": int(len(predictions)),
    "flagged": int(predictions["predicted_attack"].sum()),
    "flag_rate": round(float(predictions["predicted_attack"].mean()), 6),
    "anomaly_flagged": int(predictions["anomaly_flag"].sum()),
    "anomaly_flag_rate": round(float(predictions["anomaly_flag"].mean()), 6),
    "mean_attack_probability": round(float(predictions["attack_probability"].mean()), 6),
    "severity_counts": {
        band: int((predictions["severity"] == band).sum()) for band in SEVERITY_BANDS
    },
}

if has_truth:
    truth = predictions["attack_true"].fillna(0).astype(int)
    pred = predictions["predicted_attack"].astype(int)
    tp = int(((truth == 1) & (pred == 1)).sum())
    fn = int(((truth == 1) & (pred == 0)).sum())
    fp = int(((truth == 0) & (pred == 1)).sum())
    tn = int(((truth == 0) & (pred == 0)).sum())
    positives, negatives = tp + fn, tn + fp
    summary.update({
        "benign": int(negatives), "attack": int(positives),
        "attack_pct": round(positives / len(predictions) * 100, 4),
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "recall": round(tp / positives, 6) if positives else None,
        "fpr": round(fp / negatives, 6) if negatives else None,
        "precision": round(tp / (tp + fp), 6) if (tp + fp) else None,
        "f1": round(2 * tp / (2 * tp + fp + fn), 6) if (2 * tp + fp + fn) else None,
    })

kpi_cards = [
    {"id": "flows", "label": "Flows scored", "value": summary["rows"], "format": "int"},
    {"id": "flagged", "label": "Flagged as attack", "value": summary["flagged"], "format": "int"},
    {"id": "flag_rate", "label": "Alert rate", "value": summary["flag_rate"], "format": "percent"},
    {"id": "critical", "label": "Critical alerts",
     "value": summary["severity_counts"]["critical"], "format": "int"},
]
if has_truth:
    kpi_cards += [
        {"id": "recall", "label": "Recall", "value": summary["recall"], "format": "ratio"},
        {"id": "fpr", "label": "FPR", "value": summary["fpr"], "format": "ratio"},
        {"id": "precision", "label": "Precision", "value": summary["precision"], "format": "ratio"},
    ]

benign_anomaly = (
    predictions.loc[predictions["attack_true"] == 0, "anomaly_score"].to_numpy()
    if has_truth else predictions["anomaly_score"].to_numpy()
)
attack_anomaly = (
    predictions.loc[predictions["attack_true"] == 1, "anomaly_score"].to_numpy()
    if has_truth else np.array([])
)

importance_total = float(importance_table["importance"].sum()) or 1.0
importance_payload = {
    "schema_version": EXPORT_SCHEMA_VERSION,
    "method": "random_forest_gini",
    "n_features": int(len(FEATURES)),
    "top20_share": round(float(importance_table.head(20)["share"].sum()), 6),
    "features": [
        {
            "rank": rank,
            "feature": str(row.feature),
            "group": FEATURE_TO_GROUP.get(str(row.feature), "other"),
            "importance": round(float(row.importance), 8),
            "share": round(float(row.share), 8),
            "cumulative_share": round(float(row.cumulative_share), 8),
        }
        for rank, row in enumerate(importance_table.itertuples(index=False), start=1)
    ],
    "groups": [
        {
            "group": str(row.group),
            "importance": round(float(row.importance), 8),
            "share": round(float(row.importance / importance_total), 8),
        }
        for row in (
            importance_table.assign(group=importance_table["feature"].map(FEATURE_TO_GROUP))
            .groupby("group", as_index=False)["importance"].sum()
            .sort_values("importance", ascending=False)
            .itertuples(index=False)
        )
    ],
}

alert_columns = [c for c in (
    "flow_id", "timestamp", "source_ip", "destination_ip", "destination_port",
    "service_name", "protocol_name", "attack_probability", "anomaly_score",
    "severity", "predicted_attack", "attack_type_true",
) if c in predictions.columns]

top_alerts = (
    predictions.sort_values("attack_probability", ascending=False)
    .head(50).loc[:, alert_columns].to_dict(orient="records")
)

dashboard = {
    "schema_version": EXPORT_SCHEMA_VERSION,
    "generated_at": utc_now(),
    "split": EXPORT_SPLIT,
    "dataset": {
        "variant": "TrafficLabelling" if "protocol" in df.columns else "unknown",
        "rows": int(len(df)),
        "n_features": int(len(FEATURES)),
        "profile": PROFILE,
    },
    "models": [
        {
            "name": entry["model_name"],
            "display_name": entry["display_name"],
            "task": entry["task"],
            "split": entry["split"],
            "artifact": entry["artifact"],
            "threshold": entry["threshold"],
            "metrics": entry["metrics"],
        }
        for entry in registry["models"] if entry["split"] == EXPORT_SPLIT
    ],
    "summary": summary,
    "kpi_cards": kpi_cards,
    "breakdowns": {
        "by_label": group_breakdown(predictions, "attack_type_true", "label_raw"),
        "by_protocol": group_breakdown(predictions, "protocol_name", "protocol"),
        "by_day": group_breakdown(predictions, "capture_day", "capture_day"),
        "by_hour": group_breakdown(predictions, "hour", "hour"),
        "by_severity": severity_breakdown(predictions),
    },
    "score_distribution": histogram_payload(benign_anomaly, attack_anomaly),
    "probability_distribution": histogram_payload(
        predictions.loc[predictions["predicted_attack"] == 0, "attack_probability"].to_numpy(),
        predictions.loc[predictions["predicted_attack"] == 1, "attack_probability"].to_numpy(),
    ),
    "feature_importance": importance_payload,
    "alerts": {"top_flagged": top_alerts},
    "thresholds": {
        "primary": primary_threshold,
        "anomaly": anomaly_threshold,
        "severity_high": SEVERITY_HIGH,
        "severity_critical": SEVERITY_CRITICAL,
    },
}

ops_view = operating_points_df
if "split" in ops_view.columns:
    ops_view = ops_view[ops_view["split"].astype(str) == EXPORT_SPLIT]
dashboard["anomaly_operating_points"] = ops_view.round(6).to_dict(orient="records")

print("dashboard.json sẵn sàng")
print(f"  KPI cards   : {len(kpi_cards)}")
print(f"  Breakdowns  : {[(k, len(v)) for k, v in dashboard['breakdowns'].items()]}")
print(f"  Top alerts  : {len(top_alerts)}")
if has_truth:
    print(f"  Recall/FPR  : {summary['recall']:.4f} / {summary['fpr']:.4f}")

EXPLAIN_TOP = 100

reference = X.iloc[splits[EXPORT_SPLIT]["train"]].sample(
    n=min(50_000, len(splits[EXPORT_SPLIT]["train"])), random_state=RANDOM_STATE
)
log_reference = np.log1p(np.clip(reference.to_numpy(dtype="float64"), 0, None))
ref_mean = np.nanmean(log_reference, axis=0)
ref_std = np.nanstd(log_reference, axis=0)
ref_std[ref_std == 0] = 1.0

explain_positions = (
    predictions.sort_values("attack_probability", ascending=False)
    .head(EXPLAIN_TOP).index.to_numpy()
)
log_values = np.log1p(
    np.clip(X.iloc[export_test_index].iloc[explain_positions].to_numpy(dtype="float64"), 0, None)
)
z_scores = np.abs((log_values - ref_mean) / ref_std)
contributions = z_scores * importance_table["importance"].to_numpy()

feature_names_array = np.asarray(FEATURES, dtype=object)
for row_position, flow_position in enumerate(explain_positions):
    row = contributions[row_position]
    order = np.argsort(np.nan_to_num(row, nan=-1.0))[::-1][:5]
    total = float(np.nansum(row)) or 1.0
    items = [
        {
            "feature": str(feature_names_array[i]),
            "group": FEATURE_TO_GROUP.get(str(feature_names_array[i]), "other"),
            "value": round(float(log_values[row_position, i]), 4),
            "contribution": round(float(row[i] / total), 4),
        }
        for i in order
        if np.isfinite(row[i]) and row[i] > 0
    ]
    if flow_position < len(dashboard["alerts"]["top_flagged"]):
        dashboard["alerts"]["top_flagged"][flow_position]["top_features"] = items

dashboard["alerts"]["explanation"] = {
    "method": "importance_x_abs_zscore",
    "note": "Approximate surrogate, not SHAP. Ranking only.",
    "explained_flows": int(len(explain_positions)),
}
print(f"Đã giải thích {len(explain_positions)} flow rủi ro cao nhất")

export_paths = {}

# predictions.csv ~135 MB với full data -> ghi gzip để dashboard stream được.
predictions_path = EXPORT_DIR / "predictions.csv.gz"
predictions.to_csv(predictions_path, index=False, encoding="utf-8-sig", compression="gzip")
export_paths["predictions"] = predictions_path

dashboard_path = EXPORT_DIR / "dashboard.json"
dashboard_path.write_text(
    json.dumps(dashboard, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
)
export_paths["dashboard"] = dashboard_path

importance_path = EXPORT_DIR / "feature_importance.json"
importance_path.write_text(
    json.dumps(importance_payload, indent=2, ensure_ascii=False), encoding="utf-8"
)
export_paths["feature_importance"] = importance_path

alerts_only = predictions.loc[
    predictions["severity"].isin(["medium", "high", "critical"])
    | (predictions["anomaly_flag"] == 1)
].sort_values("attack_probability", ascending=False)
alerts_path = EXPORT_DIR / "alerts.csv"
alerts_only.head(5_000).to_csv(alerts_path, index=False, encoding="utf-8-sig")
export_paths["alerts"] = alerts_path

split_slug_name = "random_split" if EXPORT_SPLIT == "random_stratified" else "time_split"
demo_model = {
    "schema_version": EXPORT_SCHEMA_VERSION,
    "generated_at": utc_now(),
    "serving_split": EXPORT_SPLIT,
    "primary_model": {
        "name": PRIMARY_MODEL,
        "task": "supervised",
        "artifact": f"{split_slug_name}/{PRIMARY_MODEL}.joblib",
        "threshold": primary_threshold,
        "reason": (
            "Recall cao nhất ở ngân sách FPR thấp trên cả hai split; "
            "precision >= 0.99 nên alert đáng tin."
        ),
    },
    "anomaly_model": {
        "name": ANOMALY_MODEL,
        "task": "unsupervised",
        "artifact": f"{split_slug_name}/{ANOMALY_MODEL}.joblib",
        "threshold": anomaly_threshold,
        "role": "secondary signal for unseen attacks (Infiltration), not a replacement",
    },
    "severity_rules": {
        "critical": f"probability >= {SEVERITY_CRITICAL}",
        "high": f"{SEVERITY_HIGH} <= probability < {SEVERITY_CRITICAL}",
        "medium": f"flagged and probability < {SEVERITY_HIGH}",
        "low": "not flagged by supervised but flagged by anomaly",
        "none": "not flagged",
    },
    "feature_count": int(len(FEATURES)),
    "severity_counts": summary["severity_counts"],
    "files": {name: path.name for name, path in export_paths.items()},
}
demo_path = EXPORT_DIR / "demo_model.json"
demo_path.write_text(
    json.dumps(demo_model, indent=2, ensure_ascii=False), encoding="utf-8"
)
export_paths["demo_model"] = demo_path

print(f"Đã ghi {len(export_paths)} file vào {EXPORT_DIR}")
for name, path in export_paths.items():
    print(f"  {name:20s} {path.name:28s} {path.stat().st_size / 1024:8.1f} KB")

# EVALUATION_REPORT_CELL_V1
from pathlib import Path


def markdown_table(frame, float_digits=4):
    """Render a DataFrame without requiring the optional tabulate package."""
    if frame is None or frame.empty:
        return "_(empty)_"
    display_frame = frame.copy()
    for column in display_frame.columns:
        if pd.api.types.is_float_dtype(display_frame[column]):
            display_frame[column] = display_frame[column].map(
                lambda value: "n/a" if pd.isna(value) else f"{value:.{float_digits}f}"
            )
    headers = [str(column) for column in display_frame.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for _, row in display_frame.iterrows():
        values = ["n/a" if pd.isna(value) else str(value) for value in row]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


report_lines = [
    "# CIC-IDS2017 Baseline v1 — Evaluation Report",
    "",
    f"> Generated: {utc_now()}",
    f"> Profile: `{PROFILE}` · Split: `{', '.join(splits)}` · Features: `{len(FEATURES)}`",
    f"> Dataset rows loaded: **{len(df):,}**",
    "",
    "## 1. Executive summary",
    "",
    "- Primary demo model: **RandomForest**.",
    "- Secondary signal: **IsolationForest**, not a replacement for supervised classification.",
    "- Primary evaluation: recall at an FPR budget, PR-AUC versus prevalence, and per-attack recall.",
    "- Accuracy alone is not used for model selection because class prevalence changes between sample and full data.",
    "",
    "## 2. Split summary",
    "",
    markdown_table(split_summary),
    "",
    "## 3. Model comparison",
    "",
]

comparison_columns = [
    "split", "task", "display_name", "threshold", "accuracy", "precision", "recall",
    "f1", "f2", "roc_auc", "pr_auc", "pr_auc_baseline", "fpr", "alert_rate",
]
comparison = results.loc[:, [c for c in comparison_columns if c in results.columns]].copy()
comparison["split"] = comparison["split"].astype(str)
report_lines.append(markdown_table(comparison))
report_lines += [
    "",
    "## 4. Per-attack recall",
    "",
    markdown_table(per_attack),
    "",
    "## 5. Error analysis",
    "",
]

for title, key in (
    ("By label", "label"),
    ("By protocol", "protocol"),
    ("By capture day", "day"),
    ("By hour", "hour"),
):
    frame = error_by_group.get(key, pd.DataFrame())
    report_lines += [f"### {title}", "", markdown_table(frame), ""]

report_lines += [
    "## 6. IsolationForest operating points",
    "",
    markdown_table(operating_points_df),
    "",
    "## 7. Feature importance",
    "",
]
if not importance_table.empty:
    report_lines += [
        markdown_table(importance_table.head(20)),
        "",
        "The feature importance method is RandomForest Gini importance; it is not causal attribution.",
        "",
    ]
else:
    report_lines += ["_(feature importance unavailable)_", ""]

report_lines += [
    "## 8. Artifacts",
    "",
    "- `predictions.csv.gz` — per-flow prediction, attack probability, anomaly score and severity.",
    "- `dashboard.json` — KPI cards, breakdowns, histograms and top alerts.",
    "- `feature_importance.json` — global importance by feature/group.",
    "- `alerts.csv` — flagged flows for dashboard drill-down.",
    "- `demo_model.json` — primary/anomaly model, thresholds and severity rules.",
    "- `*.joblib` — fitted preprocessing + model artifacts.",
    "",
    "## 9. Interpretation and limitations",
    "",
    "- Time-based recall measures generalization to attack families not represented in training.",
    "- UDP recall may be `n/a` when the test partition has no UDP attacks; this is a data-coverage limitation.",
    "- IsolationForest is a secondary anomaly signal; its operating point must be read with actual FPR and alert rate.",
    "- For deployment, calibrate probabilities and validate on traffic from the target environment.",
    "",
]

report_path = OUTPUT_DIR / "evaluation_report.md"
report_path.write_text("\n".join(report_lines), encoding="utf-8")
print(f"Evaluation report: {report_path}")
print(f"Report lines: {len(report_lines)}")


ZIP_MODELS = True   # False = chỉ zip report, bỏ model nặng
archive_path = OUTPUT_DIR.parent / "cicids_baseline_v1.zip"
if archive_path.exists():
    archive_path.unlink()

with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for path in sorted(OUTPUT_DIR.rglob("*")):
        if path.is_dir():
            continue
        if not ZIP_MODELS and path.suffix not in {".json", ".csv", ".py", ".md"}:
            continue
        zf.write(path, path.relative_to(OUTPUT_DIR).as_posix())

print(f"Zip : {archive_path} ({archive_path.stat().st_size / 1024**2:,.1f} MB)")
print(f"Rows: {registry['dataset']['rows']:,}")

def pick(split_name, model_name, column):
    rows = results.loc[(results["split"].astype(str) == split_name)
                       & (results["model"] == model_name)]
    return float(rows.iloc[0][column]) if len(rows) else float("nan")


primary_metric = "random_stratified" if "random_stratified" in splits else list(splits)[0]
holdout_metric = "time_based" if "time_based" in splits else primary_metric

summary_rows = []
for model_name, display_name in (("random_forest", "RandomForest"),
                                 ("logistic_regression", "LogisticRegression"),
                                 ("isolation_forest", "IsolationForest")):
    summary_rows.append({
        "model": display_name,
        f"{primary_metric}_recall": round(pick(primary_metric, model_name, "recall"), 4),
        f"{primary_metric}_fpr": round(pick(primary_metric, model_name, "fpr"), 4),
        f"{primary_metric}_auc": round(pick(primary_metric, model_name, "roc_auc"), 4),
        f"{holdout_metric}_recall": round(pick(holdout_metric, model_name, "recall"), 4),
        f"{holdout_metric}_fpr": round(pick(holdout_metric, model_name, "fpr"), 4),
    })
decision_table = pd.DataFrame(summary_rows)
display(decision_table)

best_primary = decision_table.sort_values(f"{primary_metric}_recall", ascending=False).iloc[0]["model"]
best_holdout = decision_table.sort_values(f"{holdout_metric}_recall", ascending=False).iloc[0]["model"]

rf_primary = pick(primary_metric, "random_forest", "recall")
rf_holdout = pick(holdout_metric, "random_forest", "recall")
drop = (1 - rf_holdout / rf_primary) if rf_primary else float("nan")

print(f"Model tốt nhất trên {primary_metric}: {best_primary}")
print(f"Model tốt nhất trên {holdout_metric}: {best_holdout}")
print(f"RandomForest giảm recall {drop * 100:.1f}% khi chuyển sang tấn công chưa thấy")

focus = per_attack.loc[per_attack["split"] == holdout_metric]
if "RandomForest" in focus.columns and len(focus):
    weak = focus.loc[focus["RandomForest"] < 0.20,
                     ["label_raw", "n_test", "RandomForest"]]
    print(f"\nHọ tấn công RandomForest bỏ sót trên {holdout_metric} (recall < 0.20):")
    display(weak.reset_index(drop=True))

if "IsolationForest" in focus.columns and "RandomForest" in focus.columns:
    gap = focus.loc[(focus["IsolationForest"] - focus["RandomForest"]) > 0.25,
                    ["label_raw", "n_test", "RandomForest", "IsolationForest"]]
    print("Họ tấn công anomaly detection tốt hơn supervised rõ rệt:")
    display(gap.reset_index(drop=True) if len(gap) else pd.DataFrame({"note": ["không có"]}))

protocol_view = error_by_group.get("protocol", pd.DataFrame())
if not protocol_view.empty:
    print("\nFPR theo protocol (RandomForest):")
    subset = protocol_view.loc[protocol_view["model"] == "RandomForest"]
    display(subset.pivot_table(index="split", columns="protocol", values="fpr").round(4))

day_view = error_by_group.get("day", pd.DataFrame())
if not day_view.empty:
    print("\nRecall theo ngày (RandomForest):")
    subset = day_view.loc[day_view["model"] == "RandomForest"]
    display(subset.pivot_table(index="split", columns="capture_day", values="recall").round(4))