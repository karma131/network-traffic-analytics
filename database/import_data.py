#!/usr/bin/env python3
"""Nạp theo lô bộ dữ liệu network flow đã làm sạch vào PostgreSQL.

Trước tiên phải tạo bảng đích bằng ``database/schema.sql``.
Khai báo DATABASE_URL trong biến môi trường hoặc tệp .env, ví dụ:
  postgresql+psycopg2://postgres:<password>@localhost:5432/network_traffic

Chương trình hỗ trợ CSV và Parquet. Parquet được đọc theo Arrow record batch;
CSV được đọc theo chunk bằng pandas. Mỗi lần chạy sử dụng một transaction.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

LOG = logging.getLogger("database.import")
TABLE = "public.traffic_flows"
GENERATED_COLUMNS = {"flow_record_id", "record_hash"}
REQUIRED_NON_NULL = {
    "source_ip", "destination_ip", "timestamp", "label_raw",
    "source_file", "attack_type", "label_binary",
}


def source_batches(path: Path, batch_size: int) -> Iterable[pd.DataFrame]:
    suffix = path.suffix.lower()
    if suffix == ".parquet":
        import pyarrow.parquet as pq

        parquet = pq.ParquetFile(path)
        for batch in parquet.iter_batches(batch_size=batch_size):
            yield batch.to_pandas()
    elif suffix == ".csv":
        yield from pd.read_csv(path, chunksize=batch_size, low_memory=False)
    else:
        raise ValueError(f"Unsupported input format {suffix!r}; use CSV or Parquet.")


def destination_columns(engine: Engine) -> list[str]:
    query = text(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = 'public' AND table_name = 'traffic_flows' "
        "AND column_name NOT IN ('flow_record_id', 'record_hash') "
        "ORDER BY ordinal_position"
    )
    with engine.connect() as conn:
        columns = [row[0] for row in conn.execute(query)]
    if not columns:
        raise RuntimeError(
            "public.traffic_flows was not found or has no columns. "
            "Apply database/schema.sql to the selected database first."
        )
    return columns


def is_missing(value: Any) -> bool:
    if value is None or value is pd.NA or value is pd.NaT:
        return True
    result = pd.isna(value)
    return bool(result) if isinstance(result, (bool, np.bool_)) else False


def normalize_value(column: str, value: Any) -> Any:
    if is_missing(value):
        return None
    if column == "timestamp":
        parsed = pd.Timestamp(value)
        return parsed.to_pydatetime()
    if column == "capture_day":
        if isinstance(value, (date, datetime, pd.Timestamp)):
            return value.date() if isinstance(value, datetime) else value
        return date.fromisoformat(str(value)[:10])
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (int,)):
        return value
    if isinstance(value, (np.floating, float)):
        return float(value)
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    return str(value) if not isinstance(value, str) else value


def hash_value(column: str, value: Any) -> Any:
    normalized = normalize_value(column, value)
    if isinstance(normalized, (datetime, date)):
        return normalized.isoformat(sep=" ") if isinstance(normalized, datetime) else normalized.isoformat()
    if isinstance(normalized, float):
        return normalized.hex()
    return normalized


def row_hash(columns: list[str], values: tuple[Any, ...]) -> str:
    canonical = [hash_value(column, value) for column, value in zip(columns, values)]
    payload = json.dumps(canonical, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def prepare_records(
    frame: pd.DataFrame, columns: list[str]
) -> tuple[list[dict[str, Any]], int]:
    missing = sorted(set(columns) - set(frame.columns))
    extra = sorted(set(frame.columns) - set(columns))
    if missing or extra:
        details = []
        if missing:
            details.append(f"missing columns: {', '.join(missing)}")
        if extra:
            details.append(f"unexpected columns: {', '.join(extra)}")
        raise ValueError("Input schema does not match traffic_flows (" + "; ".join(details) + ").")

    ordered = frame.loc[:, columns]
    records: list[dict[str, Any]] = []
    invalid = 0
    for values in ordered.itertuples(index=False, name=None):
        values = tuple(values)
        record = {
            column: normalize_value(column, value)
            for column, value in zip(columns, values)
        }
        if any(record[column] is None for column in REQUIRED_NON_NULL):
            invalid += 1
            continue
        record["record_hash"] = row_hash(columns, values)
        records.append(record)
    return records, invalid


def import_file(
    engine: Engine, path: Path, batch_size: int, dry_run: bool
) -> tuple[int, int, int]:
    columns = destination_columns(engine)
    insert_columns = columns + ["record_hash"]
    placeholders = ", ".join(f":{name}" for name in insert_columns)
    names = ", ".join(insert_columns)
    statement = text(
        f"INSERT INTO {TABLE} ({names}) VALUES ({placeholders}) "
        "ON CONFLICT (record_hash) DO NOTHING"
    )

    read_count = invalid_count = inserted_count = 0
    try:
        with engine.begin() as conn:
            for number, frame in enumerate(source_batches(path, batch_size), start=1):
                read_count += len(frame)
                records, invalid = prepare_records(frame, columns)
                invalid_count += invalid
                if invalid:
                    raise ValueError(
                        f"Batch {number} has {invalid} row(s) missing required values; "
                        "the transaction was rolled back."
                    )
                if not dry_run and records:
                    result = conn.execute(statement, records)
                    inserted_count += max(result.rowcount or 0, 0)
                LOG.info(
                    "batch=%d read=%d valid=%d inserted=%s",
                    number, len(frame), len(records), 0 if dry_run else "written",
                )
        return read_count, invalid_count, inserted_count
    except Exception:
        # Engine.begin() tự rollback toàn bộ transaction khi khối lệnh phát sinh lỗi.
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="đường dẫn tới tệp .parquet hoặc .csv đã xử lý")
    parser.add_argument("--batch-size", type=int, default=10_000, help="số dòng xử lý mỗi batch (mặc định: 10000)")
    parser.add_argument("--dry-run", action="store_true", help="kiểm tra toàn bộ dữ liệu nhưng không ghi vào database")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    path = Path(args.input).expanduser().resolve()
    if not path.is_file():
        LOG.error("Input file does not exist: %s", path)
        return 2
    if args.batch_size < 1:
        LOG.error("--batch-size must be a positive integer")
        return 2

    env_path = Path(__file__).resolve().parent.parent / ".env"
    load_dotenv(env_path)
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        LOG.error("DATABASE_URL is not set. Configure it in your environment before importing.")
        return 2

    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        rows, invalid, inserted = import_file(engine, path, args.batch_size, args.dry_run)
        LOG.info(
            "done: read=%d valid=%d invalid=%d inserted=%d dry_run=%s",
            rows, rows - invalid, invalid, inserted, args.dry_run,
        )
        return 0
    except Exception as exc:
        LOG.exception("Import failed: %s", exc)
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
