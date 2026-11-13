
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
PAYLOAD_PATH = HERE / "random_split/random_forest.joblib"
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
