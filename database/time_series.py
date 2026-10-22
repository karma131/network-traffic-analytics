#!/usr/bin/env python3
"""Quản lý và truy vấn các bảng/view tổng hợp chuỗi thời gian (Task 10).

Cung cấp:
- Khởi tạo (`--apply`) và làm mới (`--refresh`) 3 Materialized Views:
  `public.mv_ts_minute`, `public.mv_ts_hour`, `public.mv_ts_day`.
- Các hàm truy vấn chuỗi thời gian theo phút, giờ, ngày hỗ trợ lọc theo khoảng
  thời gian (`start_time`, `end_time`) và ngày thu thập (`capture_day`) cho
  EDA (Vũ) và Interactive Dashboard (Ánh).

Cách dùng từ CLI:
    python database/time_series.py --apply
    python database/time_series.py --grain day
    python database/time_series.py --grain hour --capture-day 2017-07-07
    python database/time_series.py --grain minute --start "2017-07-07 15:30:00" --end "2017-07-07 16:30:00"
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from database.query_library import get_engine, validate_limit

LOG = logging.getLogger("database.time_series")
DEFAULT_SQL_PATH = Path(__file__).resolve().parent / "sql" / "time_series_aggregates.sql"

TIMEZONE_POLICY = "TIMESTAMP WITHOUT TIME ZONE (UNB testbed capture clock, R6 24h normalized)"
DATE_BIN_ORIGIN = "2000-01-01 00:00:00"

TIME_SERIES_VIEWS: dict[str, str] = {
    "minute": "public.mv_ts_minute",
    "hour": "public.mv_ts_hour",
    "day": "public.mv_ts_day",
}

BUCKET_COLUMNS: dict[str, str] = {
    "minute": "bucket_minute",
    "hour": "bucket_hour",
    "day": "bucket_day",
}

TS_OUTPUT_SCHEMAS: dict[str, tuple[str, ...]] = {
    "minute": (
        "bucket_minute",
        "capture_day",
        "flow_count",
        "benign_flow_count",
        "attack_flow_count",
        "attack_ratio_pct",
        "fwd_packets",
        "bwd_packets",
        "total_packets",
        "fwd_bytes",
        "bwd_bytes",
        "total_bytes",
        "avg_flow_duration_us",
        "avg_flow_bytes_s",
        "avg_flow_packets_s",
        "unique_source_ips",
        "unique_destination_ips",
    ),
    "hour": (
        "bucket_hour",
        "capture_day",
        "hour_of_day",
        "flow_count",
        "benign_flow_count",
        "attack_flow_count",
        "attack_ratio_pct",
        "fwd_packets",
        "bwd_packets",
        "total_packets",
        "fwd_bytes",
        "bwd_bytes",
        "total_bytes",
        "avg_flow_duration_us",
        "median_flow_duration_us",
        "p95_flow_duration_us",
        "avg_flow_bytes_s",
        "avg_flow_packets_s",
        "unique_source_ips",
        "unique_destination_ips",
        "active_minutes",
    ),
    "day": (
        "bucket_day",
        "day_name",
        "flow_count",
        "benign_flow_count",
        "attack_flow_count",
        "attack_ratio_pct",
        "fwd_packets",
        "bwd_packets",
        "total_packets",
        "fwd_bytes",
        "bwd_bytes",
        "total_bytes",
        "avg_flow_duration_us",
        "median_flow_duration_us",
        "p95_flow_duration_us",
        "avg_flow_bytes_s",
        "avg_flow_packets_s",
        "unique_source_ips",
        "unique_destination_ips",
        "distinct_attack_types",
        "active_minutes",
        "first_flow_at",
        "last_flow_at",
    ),
}


def normalize_timestamp_arg(value: str | datetime | pd.Timestamp | None, name: str) -> datetime | None:
    """Chuẩn hóa tham số timestamp đầu vào về datetime naive (không gắn timezone)."""
    if value is None:
        return None
    if isinstance(value, pd.Timestamp):
        ts = value
    elif isinstance(value, datetime):
        ts = pd.Timestamp(value)
    elif isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            raise ValueError(f"{name} cannot be an empty string")
        ts = pd.Timestamp(stripped)
    else:
        raise TypeError(f"{name} must be a str or datetime; got {type(value).__name__}")

    if ts.tzinfo is not None:
        raise ValueError(
            f"{name} must be timezone-naive to match {TIMEZONE_POLICY}; got timezone {ts.tzinfo}"
        )
    return ts.to_pydatetime()


def normalize_date_arg(value: str | date | datetime | None, name: str) -> date | None:
    """Chuẩn hóa tham số ngày thu thập (capture_day) về kiểu datetime.date."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            raise ValueError(f"{name} cannot be an empty string")
        return date.fromisoformat(stripped[:10])
    raise TypeError(f"{name} must be a str or date; got {type(value).__name__}")


def build_time_series_query(
    grain: str,
    start_time: str | datetime | None = None,
    end_time: str | datetime | None = None,
    capture_day: str | date | None = None,
    limit: int | None = None,
) -> tuple[str, dict[str, Any]]:
    """Sinh câu truy vấn SELECT và dict tham số an toàn cho bảng tổng hợp chuỗi thời gian."""
    if grain not in TIME_SERIES_VIEWS:
        available = ", ".join(sorted(TIME_SERIES_VIEWS))
        raise ValueError(f"Unsupported grain {grain!r}. Choose from: {available}")

    view_name = TIME_SERIES_VIEWS[grain]
    bucket_col = BUCKET_COLUMNS[grain]
    cols = ", ".join(TS_OUTPUT_SCHEMAS[grain])

    conditions: list[str] = []
    params: dict[str, Any] = {}

    if grain == "day":
        start_d = normalize_date_arg(start_time, "start_time")
        end_d = normalize_date_arg(end_time, "end_time")
        day_d = normalize_date_arg(capture_day, "capture_day")
        if start_d and end_d and start_d > end_d:
            raise ValueError(f"start_time ({start_d}) must not be after end_time ({end_d})")
        if day_d is not None:
            conditions.append(f"{bucket_col} = :capture_day")
            params["capture_day"] = day_d
        if start_d is not None:
            conditions.append(f"{bucket_col} >= :start_time")
            params["start_time"] = start_d
        if end_d is not None:
            conditions.append(f"{bucket_col} <= :end_time")
            params["end_time"] = end_d
    else:
        start_ts = normalize_timestamp_arg(start_time, "start_time")
        end_ts = normalize_timestamp_arg(end_time, "end_time")
        day_d = normalize_date_arg(capture_day, "capture_day")
        if start_ts and end_ts and start_ts > end_ts:
            raise ValueError(f"start_time ({start_ts}) must not be after end_time ({end_ts})")
        if day_d is not None:
            conditions.append("capture_day = :capture_day")
            params["capture_day"] = day_d
        if start_ts is not None:
            conditions.append(f"{bucket_col} >= :start_time")
            params["start_time"] = start_ts
        if end_ts is not None:
            conditions.append(f"{bucket_col} < :end_time")
            params["end_time"] = end_ts

    where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    limit_clause = ""
    if limit is not None:
        params["limit"] = validate_limit(limit)
        limit_clause = " LIMIT :limit"

    sql = f"SELECT {cols} FROM {view_name}{where_clause} ORDER BY {bucket_col} ASC{limit_clause}"
    return sql, params


def apply_time_series_views(engine: Engine, sql_path: Path = DEFAULT_SQL_PATH) -> None:
    """Thực thi tệp DDL tạo các Materialized Views và chỉ mục chuỗi thời gian."""
    if not sql_path.is_file():
        raise FileNotFoundError(f"Time-series SQL file not found: {sql_path}")
    ddl = sql_path.read_text(encoding="utf-8")
    raw = engine.raw_connection()
    try:
        cursor = raw.cursor()
        try:
            cursor.execute(ddl)
            raw.commit()
        finally:
            cursor.close()
    finally:
        raw.close()
    LOG.info("Applied time-series materialized views from %s", sql_path)


def refresh_time_series_views(engine: Engine, concurrently: bool = True) -> None:
    """Làm mới dữ liệu trong cả 3 Materialized Views (phút, giờ, ngày)."""
    concurrent_kw = "CONCURRENTLY " if concurrently else ""
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        for grain in ("minute", "hour", "day"):
            view_name = TIME_SERIES_VIEWS[grain]
            conn.execute(text(f"REFRESH MATERIALIZED VIEW {concurrent_kw}{view_name}"))
            LOG.info("Refreshed %s", view_name)


def query_time_series(
    engine: Engine,
    grain: str,
    start_time: str | datetime | None = None,
    end_time: str | datetime | None = None,
    capture_day: str | date | None = None,
    limit: int | None = None,
) -> pd.DataFrame:
    """Truy vấn bảng tổng hợp chuỗi thời gian theo độ mịn `grain` ('minute', 'hour', 'day')."""
    sql, params = build_time_series_query(
        grain=grain,
        start_time=start_time,
        end_time=end_time,
        capture_day=capture_day,
        limit=limit,
    )
    with engine.connect() as conn:
        result = conn.execute(text(sql), params)
        frame = pd.DataFrame(result.fetchall(), columns=list(result.keys()))

    expected_cols = TS_OUTPUT_SCHEMAS[grain]
    if tuple(frame.columns) != expected_cols:
        raise RuntimeError(
            f"Output schema mismatch for grain={grain!r}: "
            f"expected {expected_cols}, got {tuple(frame.columns)}"
        )
    return frame


def get_ts_minute(
    engine: Engine,
    start_time: str | datetime | None = None,
    end_time: str | datetime | None = None,
    capture_day: str | date | None = None,
    limit: int | None = None,
) -> pd.DataFrame:
    return query_time_series(
        engine,
        grain="minute",
        start_time=start_time,
        end_time=end_time,
        capture_day=capture_day,
        limit=limit,
    )


def get_ts_hour(
    engine: Engine,
    start_time: str | datetime | None = None,
    end_time: str | datetime | None = None,
    capture_day: str | date | None = None,
    limit: int | None = None,
) -> pd.DataFrame:
    return query_time_series(
        engine,
        grain="hour",
        start_time=start_time,
        end_time=end_time,
        capture_day=capture_day,
        limit=limit,
    )


def get_ts_day(
    engine: Engine,
    start_day: str | date | None = None,
    end_day: str | date | None = None,
) -> pd.DataFrame:
    return query_time_series(
        engine,
        grain="day",
        start_time=start_day,
        end_time=end_day,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="khởi tạo các Materialized Views và chỉ mục từ database/sql/time_series_aggregates.sql",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="làm mới (REFRESH MATERIALIZED VIEW CONCURRENTLY) cho minute, hour, day",
    )
    parser.add_argument(
        "--grain",
        choices=("minute", "hour", "day"),
        help="truy vấn và in bảng chuỗi thời gian theo độ mịn đã chọn",
    )
    parser.add_argument(
        "--capture-day",
        help="lọc theo ngày thu thập (YYYY-MM-DD), ví dụ: 2017-07-07",
    )
    parser.add_argument(
        "--start",
        help="thời điểm bắt đầu (bao gồm), ví dụ: '2017-07-07 13:00:00'",
    )
    parser.add_argument(
        "--end",
        help="thời điểm kết thúc (không bao gồm với minute/hour), ví dụ: '2017-07-07 17:05:00'",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="giới hạn số dòng hiển thị",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if not (args.apply or args.refresh or args.grain):
        parser.print_help()
        return 2

    engine = get_engine()
    try:
        if args.apply:
            apply_time_series_views(engine)
        if args.refresh:
            refresh_time_series_views(engine)
        if args.grain:
            frame = query_time_series(
                engine,
                grain=args.grain,
                start_time=args.start,
                end_time=args.end,
                capture_day=args.capture_day,
                limit=args.limit,
            )
            pd.set_option("display.max_columns", None)
            pd.set_option("display.width", 180)
            print(frame.to_string(index=False))
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())

