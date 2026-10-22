#!/usr/bin/env python3
"""Quản lý và truy vấn các bảng/view tổng hợp theo chiều phân tích (Task 11).

Cung cấp:
- Khởi tạo (`--apply`) và làm mới (`--refresh`) 6 Materialized Views đa chiều:
  1. `public.mv_dim_protocol`
  2. `public.mv_dim_attack_type`
  3. `public.mv_dim_source_ip`
  4. `public.mv_dim_destination_ip`
  5. `public.mv_dim_destination_port`
  6. `public.mv_agg_hour_protocol_attack`
- Các hàm Python truy vấn nhanh phục vụ EDA (Vũ) và Interactive Dashboard (Ánh).

Cách dùng từ CLI:
    python database/analytics_views.py --apply
    python database/analytics_views.py --dimension protocol
    python database/analytics_views.py --dimension attack_type
    python database/analytics_views.py --dimension source_ip --limit 20
    python database/analytics_views.py --dimension hour_protocol_attack --capture-day 2017-07-07
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from database.query_library import VALID_ATTACK_TYPES, get_engine, validate_limit
from database.time_series import normalize_date_arg

LOG = logging.getLogger("database.analytics_views")
DEFAULT_SQL_PATH = Path(__file__).resolve().parent / "sql" / "analytics_views.sql"

ANALYTICS_VIEWS: dict[str, str] = {
    "protocol": "public.mv_dim_protocol",
    "attack_type": "public.mv_dim_attack_type",
    "source_ip": "public.mv_dim_source_ip",
    "destination_ip": "public.mv_dim_destination_ip",
    "destination_port": "public.mv_dim_destination_port",
    "hour_protocol_attack": "public.mv_agg_hour_protocol_attack",
}

ANALYTICS_PRIMARY_KEYS: dict[str, tuple[str, ...]] = {
    "protocol": ("protocol",),
    "attack_type": ("attack_type",),
    "source_ip": ("source_ip",),
    "destination_ip": ("destination_ip",),
    "destination_port": ("destination_port",),
    "hour_protocol_attack": ("bucket_hour", "protocol", "attack_type"),
}

ANALYTICS_OUTPUT_SCHEMAS: dict[str, tuple[str, ...]] = {
    "protocol": (
        "protocol",
        "protocol_name",
        "flow_count",
        "flow_share_pct",
        "benign_flow_count",
        "attack_flow_count",
        "attack_ratio_pct",
        "fwd_packets",
        "bwd_packets",
        "total_packets",
        "avg_packets_per_flow",
        "fwd_bytes",
        "bwd_bytes",
        "total_bytes",
        "avg_bytes_per_flow",
        "avg_flow_duration_us",
        "median_flow_duration_us",
        "p95_flow_duration_us",
        "avg_flow_bytes_s",
        "avg_flow_packets_s",
        "avg_packet_length_mean",
        "unique_source_ips",
        "unique_destination_ips",
    ),
    "attack_type": (
        "attack_type",
        "label_binary",
        "traffic_class",
        "flow_count",
        "flow_share_pct",
        "fwd_packets",
        "bwd_packets",
        "total_packets",
        "avg_packets_per_flow",
        "fwd_bytes",
        "bwd_bytes",
        "total_bytes",
        "avg_bytes_per_flow",
        "avg_flow_duration_us",
        "median_flow_duration_us",
        "p95_flow_duration_us",
        "avg_flow_bytes_s",
        "avg_flow_packets_s",
        "avg_flow_iat_mean_us",
        "total_syn_flags",
        "total_ack_flags",
        "total_psh_flags",
        "total_rst_flags",
        "total_fin_flags",
        "unique_source_ips",
        "unique_destination_ips",
        "unique_destination_ports",
        "first_seen_at",
        "last_seen_at",
    ),
    "source_ip": (
        "source_ip",
        "flow_count",
        "flow_share_pct",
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
        "unique_destination_ips",
        "unique_destination_ports",
        "distinct_attack_types",
        "first_seen_at",
        "last_seen_at",
    ),
    "destination_ip": (
        "destination_ip",
        "flow_count",
        "flow_share_pct",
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
        "unique_destination_ports",
        "distinct_attack_types",
        "first_seen_at",
        "last_seen_at",
    ),
    "destination_port": (
        "destination_port",
        "service_name",
        "flow_count",
        "flow_share_pct",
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
        "distinct_attack_types",
    ),
    "hour_protocol_attack": (
        "bucket_hour",
        "capture_day",
        "protocol",
        "protocol_name",
        "attack_type",
        "label_binary",
        "traffic_class",
        "flow_count",
        "fwd_packets",
        "bwd_packets",
        "total_packets",
        "fwd_bytes",
        "bwd_bytes",
        "total_bytes",
        "avg_flow_duration_us",
        "avg_flow_bytes_s",
        "avg_flow_packets_s",
        "avg_flow_iat_mean_us",
        "total_syn_flags",
        "total_ack_flags",
        "total_psh_flags",
        "total_rst_flags",
        "total_fin_flags",
        "unique_source_ips",
        "unique_destination_ips",
    ),
}


def apply_analytics_views(engine: Engine, sql_path: Path = DEFAULT_SQL_PATH) -> None:
    """Thực thi tệp DDL tạo 6 Materialized Views và chỉ mục phân tích đa chiều."""
    if not sql_path.is_file():
        raise FileNotFoundError(f"Analytics views SQL file not found: {sql_path}")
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
    LOG.info("Applied analytics materialized views from %s", sql_path)


def refresh_analytics_views(engine: Engine, concurrently: bool = True) -> None:
    """Làm mới dữ liệu trong cả 6 Materialized Views phân tích."""
    concurrent_kw = "CONCURRENTLY " if concurrently else ""
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        for dimension, view_name in ANALYTICS_VIEWS.items():
            conn.execute(text(f"REFRESH MATERIALIZED VIEW {concurrent_kw}{view_name}"))
            LOG.info("Refreshed %s (%s)", view_name, dimension)


def build_analytics_query(
    dimension: str,
    limit: int | None = None,
    label_binary: int | None = None,
    protocol: int | None = None,
    attack_type: str | None = None,
    capture_day: str | date | None = None,
    min_attack_flows: int | None = None,
    order_by_attack: bool = False,
) -> tuple[str, dict[str, Any]]:
    """Sinh câu truy vấn SELECT và tham số an toàn cho từng bảng tổng hợp chiều phân tích."""
    if dimension not in ANALYTICS_VIEWS:
        available = ", ".join(sorted(ANALYTICS_VIEWS))
        raise ValueError(f"Unsupported dimension {dimension!r}. Choose from: {available}")

    view_name = ANALYTICS_VIEWS[dimension]
    cols = ", ".join(ANALYTICS_OUTPUT_SCHEMAS[dimension])
    conditions: list[str] = []
    params: dict[str, Any] = {}

    if label_binary is not None:
        if label_binary not in (0, 1) or isinstance(label_binary, bool):
            raise ValueError(f"label_binary must be 0 or 1; got {label_binary!r}")
        if "label_binary" not in ANALYTICS_OUTPUT_SCHEMAS[dimension]:
            raise ValueError(f"Dimension {dimension!r} does not have a label_binary column")
        conditions.append("label_binary = :label_binary")
        params["label_binary"] = label_binary

    if protocol is not None:
        if not isinstance(protocol, int) or isinstance(protocol, bool):
            raise ValueError(f"protocol must be an integer; got {protocol!r}")
        if "protocol" not in ANALYTICS_OUTPUT_SCHEMAS[dimension]:
            raise ValueError(f"Dimension {dimension!r} does not have a protocol column")
        conditions.append("protocol = :protocol")
        params["protocol"] = protocol

    if attack_type is not None:
        normalized_attack = attack_type.strip().upper()
        if normalized_attack not in VALID_ATTACK_TYPES:
            raise ValueError(
                f"Unknown attack_type {attack_type!r}. Valid values: {', '.join(VALID_ATTACK_TYPES)}"
            )
        if "attack_type" not in ANALYTICS_OUTPUT_SCHEMAS[dimension]:
            raise ValueError(f"Dimension {dimension!r} does not have an attack_type column")
        conditions.append("attack_type = :attack_type")
        params["attack_type"] = normalized_attack

    if capture_day is not None:
        if "capture_day" not in ANALYTICS_OUTPUT_SCHEMAS[dimension]:
            raise ValueError(f"Dimension {dimension!r} does not have a capture_day column")
        params["capture_day"] = normalize_date_arg(capture_day, "capture_day")
        conditions.append("capture_day = :capture_day")

    if min_attack_flows is not None:
        if not isinstance(min_attack_flows, int) or isinstance(min_attack_flows, bool) or min_attack_flows < 0:
            raise ValueError(f"min_attack_flows must be a non-negative integer; got {min_attack_flows!r}")
        if "attack_flow_count" not in ANALYTICS_OUTPUT_SCHEMAS[dimension]:
            raise ValueError(f"Dimension {dimension!r} does not have an attack_flow_count column")
        conditions.append("attack_flow_count >= :min_attack_flows")
        params["min_attack_flows"] = min_attack_flows

    where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""

    if dimension == "hour_protocol_attack":
        order_clause = " ORDER BY bucket_hour ASC, flow_count DESC, protocol ASC, attack_type ASC"
    elif order_by_attack and "attack_flow_count" in ANALYTICS_OUTPUT_SCHEMAS[dimension]:
        order_clause = f" ORDER BY attack_flow_count DESC, flow_count DESC, {ANALYTICS_PRIMARY_KEYS[dimension][0]} ASC"
    else:
        order_clause = f" ORDER BY flow_count DESC, {ANALYTICS_PRIMARY_KEYS[dimension][0]} ASC"

    limit_clause = ""
    if limit is not None:
        params["limit"] = validate_limit(limit)
        limit_clause = " LIMIT :limit"

    sql = f"SELECT {cols} FROM {view_name}{where_clause}{order_clause}{limit_clause}"
    return sql, params


def query_analytics_view(
    engine: Engine,
    dimension: str,
    limit: int | None = None,
    label_binary: int | None = None,
    protocol: int | None = None,
    attack_type: str | None = None,
    capture_day: str | date | None = None,
    min_attack_flows: int | None = None,
    order_by_attack: bool = False,
) -> pd.DataFrame:
    """Truy vấn bảng tổng hợp đa chiều và kiểm tra schema cột đầu ra."""
    sql, params = build_analytics_query(
        dimension=dimension,
        limit=limit,
        label_binary=label_binary,
        protocol=protocol,
        attack_type=attack_type,
        capture_day=capture_day,
        min_attack_flows=min_attack_flows,
        order_by_attack=order_by_attack,
    )
    with engine.connect() as conn:
        result = conn.execute(text(sql), params)
        frame = pd.DataFrame(result.fetchall(), columns=list(result.keys()))

    expected_cols = ANALYTICS_OUTPUT_SCHEMAS[dimension]
    if tuple(frame.columns) != expected_cols:
        raise RuntimeError(
            f"Output schema mismatch for dimension={dimension!r}: "
            f"expected {expected_cols}, got {tuple(frame.columns)}"
        )
    return frame


# -----------------------------------------------------------------------------
# Các hàm tiện ích cho EDA (Vũ) và Dashboard (Ánh)
# -----------------------------------------------------------------------------


def get_dim_protocol(engine: Engine) -> pd.DataFrame:
    return query_analytics_view(engine, dimension="protocol")


def get_dim_attack_type(engine: Engine, label_binary: int | None = None) -> pd.DataFrame:
    return query_analytics_view(engine, dimension="attack_type", label_binary=label_binary)


def get_dim_source_ip(
    engine: Engine,
    limit: int = 50,
    min_attack_flows: int | None = None,
    order_by_attack: bool = False,
) -> pd.DataFrame:
    return query_analytics_view(
        engine,
        dimension="source_ip",
        limit=limit,
        min_attack_flows=min_attack_flows,
        order_by_attack=order_by_attack,
    )


def get_dim_destination_ip(
    engine: Engine,
    limit: int = 50,
    min_attack_flows: int | None = None,
    order_by_attack: bool = False,
) -> pd.DataFrame:
    return query_analytics_view(
        engine,
        dimension="destination_ip",
        limit=limit,
        min_attack_flows=min_attack_flows,
        order_by_attack=order_by_attack,
    )


def get_dim_destination_port(
    engine: Engine,
    limit: int = 50,
    min_attack_flows: int | None = None,
    order_by_attack: bool = False,
) -> pd.DataFrame:
    return query_analytics_view(
        engine,
        dimension="destination_port",
        limit=limit,
        min_attack_flows=min_attack_flows,
        order_by_attack=order_by_attack,
    )


def get_hour_protocol_attack_cube(
    engine: Engine,
    capture_day: str | date | None = None,
    protocol: int | None = None,
    attack_type: str | None = None,
    label_binary: int | None = None,
    limit: int | None = None,
) -> pd.DataFrame:
    return query_analytics_view(
        engine,
        dimension="hour_protocol_attack",
        capture_day=capture_day,
        protocol=protocol,
        attack_type=attack_type,
        label_binary=label_binary,
        limit=limit,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="khởi tạo 6 Materialized Views từ database/sql/analytics_views.sql",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="làm mới (REFRESH MATERIALIZED VIEW CONCURRENTLY) cả 6 bảng tổng hợp",
    )
    parser.add_argument(
        "--dimension",
        choices=tuple(ANALYTICS_VIEWS.keys()),
        help="chiều phân tích cần truy vấn",
    )
    parser.add_argument("--capture-day", help="lọc theo ngày (YYYY-MM-DD) cho hour_protocol_attack")
    parser.add_argument("--protocol", type=int, help="lọc theo mã protocol (6, 17, 0)")
    parser.add_argument("--attack-type", help="lọc theo tên attack_type (ví dụ: DDOS, PORTSCAN)")
    parser.add_argument("--label-binary", type=int, choices=(0, 1), help="lọc theo nhãn nhị phân (0/1)")
    parser.add_argument("--min-attack-flows", type=int, help="lọc tối thiểu số flow tấn công")
    parser.add_argument(
        "--order-by-attack",
        action="store_true",
        help="sắp xếp giảm dần theo attack_flow_count thay vì flow_count",
    )
    parser.add_argument("--limit", type=int, default=None, help="giới hạn số dòng kết quả")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if not (args.apply or args.refresh or args.dimension):
        parser.print_help()
        return 2

    engine = get_engine()
    try:
        if args.apply:
            apply_analytics_views(engine)
        if args.refresh:
            refresh_analytics_views(engine)
        if args.dimension:
            default_limit = args.limit
            if default_limit is None and args.dimension in ("source_ip", "destination_ip", "destination_port"):
                default_limit = 20
            frame = query_analytics_view(
                engine,
                dimension=args.dimension,
                limit=default_limit,
                label_binary=args.label_binary,
                protocol=args.protocol,
                attack_type=args.attack_type,
                capture_day=args.capture_day,
                min_attack_flows=args.min_attack_flows,
                order_by_attack=args.order_by_attack,
            )
            pd.set_option("display.max_columns", None)
            pd.set_option("display.width", 180)
            print(frame.to_string(index=False))
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())

