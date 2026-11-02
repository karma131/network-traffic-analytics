"""Data access helpers for EDA.

Đọc trực tiếp `data/processed/clean_cicids2017.parquet` (source of truth) theo cột,
để không phải nạp cả 89 cột × 2,8 triệu dòng vào RAM cùng lúc. Các phân tích tổng hợp
theo thời gian/chiều dùng PostgreSQL views qua `database/time_series.py` và
`database/analytics_views.py` (xem docs/data_contract.md).
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PARQUET = REPO_ROOT / "data" / "processed" / "clean_cicids2017.parquet"

META_COLUMNS = [
    "flow_id",
    "source_ip",
    "source_port",
    "destination_ip",
    "destination_port",
    "protocol",
    "timestamp",
]
LABEL_COLUMNS = ["label_raw", "attack_type", "label_binary"]
PROVENANCE_COLUMNS = ["source_file", "capture_day"]
NON_FEATURE_COLUMNS = set(META_COLUMNS + LABEL_COLUMNS + PROVENANCE_COLUMNS)

# 15 lớp attack_type → 7 họ tấn công. Giữ số nhóm màu <= 8 (quy tắc palette categorical);
# ba lớp cực hiếm (Bot 1.966, Infiltration 36, Heartbleed 11) gộp vào OTHER_ATTACK.
ATTACK_FAMILY = {
    "BENIGN": "BENIGN",
    "DOS_HULK": "DOS",
    "DOS_GOLDENEYE": "DOS",
    "DOS_SLOWLORIS": "DOS",
    "DOS_SLOWHTTPTEST": "DOS",
    "DDOS": "DDOS",
    "PORTSCAN": "PORTSCAN",
    "FTP_PATATOR": "BRUTE_FORCE",
    "SSH_PATATOR": "BRUTE_FORCE",
    "WEB_ATTACK_BRUTE_FORCE": "WEB_ATTACK",
    "WEB_ATTACK_XSS": "WEB_ATTACK",
    "WEB_ATTACK_SQL_INJECTION": "WEB_ATTACK",
    "BOT": "OTHER_ATTACK",
    "INFILTRATION": "OTHER_ATTACK",
    "HEARTBLEED": "OTHER_ATTACK",
}
FAMILY_ORDER = ["BENIGN", "DOS", "DDOS", "PORTSCAN", "BRUTE_FORCE", "WEB_ATTACK", "OTHER_ATTACK"]

DAY_LABELS = {
    "2017-07-03": "Thứ 2 (03/07)",
    "2017-07-04": "Thứ 3 (04/07)",
    "2017-07-05": "Thứ 4 (05/07)",
    "2017-07-06": "Thứ 5 (06/07)",
    "2017-07-07": "Thứ 6 (07/07)",
}


def feature_columns(path: Path = DEFAULT_PARQUET) -> list[str]:
    """77 flow features (mọi cột trừ metadata, nhãn và provenance), theo thứ tự trong file."""
    schema = pq.read_schema(path)
    return [name for name in schema.names if name not in NON_FEATURE_COLUMNS]


def load_columns(columns: list[str], path: Path = DEFAULT_PARQUET) -> pd.DataFrame:
    """Đọc một tập cột từ parquet; thêm cột `attack_family` nếu có `attack_type`."""
    df = pd.read_parquet(path, columns=columns)
    if "attack_type" in df.columns:
        df["attack_family"] = pd.Categorical(
            df["attack_type"].map(ATTACK_FAMILY), categories=FAMILY_ORDER, ordered=True
        )
    return df


def load_sample(n_rows: int, columns: list[str], seed: int = 42, path: Path = DEFAULT_PARQUET) -> pd.DataFrame:
    """Mẫu ngẫu nhiên đều (không phân tầng) — giữ đúng tỷ lệ tổng thể, dùng cho tương quan."""
    df = load_columns(columns, path)
    if n_rows >= len(df):
        return df
    return df.sample(n=n_rows, random_state=seed).reset_index(drop=True)


def coerce_decimals(df: pd.DataFrame) -> pd.DataFrame:
    """Views trả cột NUMERIC dạng Decimal (dtype object) — đổi sang float64 để tính toán và vẽ."""
    out = df.copy()
    for col in out.columns[out.dtypes == object]:
        sample = out[col].dropna()
        if len(sample) and isinstance(sample.iloc[0], Decimal):
            out[col] = out[col].astype("float64")
    return out
