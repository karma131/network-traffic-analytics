#!/usr/bin/env python3
"""Thư viện truy vấn cơ bản (Query Library v1 — Task 9).

Cung cấp các hàm truy vấn chuẩn hóa trên bảng ``public.traffic_flows`` trả về
``pandas.DataFrame`` với quy ước đặt tên cột thống nhất (Output Schema Contract)
để các module EDA (Vũ), Dashboard (Ánh) và Modelling (Mai Anh) tái sử dụng.

Cách dùng từ CLI:
    python database/query_library.py --list
    python database/query_library.py --query overview_kpis
    python database/query_library.py --query top_source_ips --limit 10
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

TABLE = "public.traffic_flows"

VALID_ATTACK_TYPES: tuple[str, ...] = (
    "BENIGN",
    "FTP_PATATOR",
    "SSH_PATATOR",
    "DOS_HULK",
    "DOS_GOLDENEYE",
    "DOS_SLOWLORIS",
    "DOS_SLOWHTTPTEST",
    "HEARTBLEED",
    "WEB_ATTACK_BRUTE_FORCE",
    "WEB_ATTACK_XSS",
    "WEB_ATTACK_SQL_INJECTION",
    "INFILTRATION",
    "BOT",
    "PORTSCAN",
    "DDOS",
)

# -----------------------------------------------------------------------------
# Danh mục truy vấn chuẩn hóa (SQL Query Registry)
# -----------------------------------------------------------------------------

QUERIES: dict[str, str] = {
    "overview_kpis": f"""
        SELECT
            COUNT(*) AS flow_count,
            COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
            COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
            ROUND(
                100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
                2
            ) AS attack_ratio_pct,
            SUM(total_fwd_packets) AS fwd_packets,
            SUM(total_backward_packets) AS bwd_packets,
            SUM(total_fwd_packets + total_backward_packets) AS total_packets,
            SUM(total_length_of_fwd_packets) AS fwd_bytes,
            SUM(total_length_of_bwd_packets) AS bwd_bytes,
            SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
            ROUND(
                AVG(flow_duration) FILTER (WHERE flow_duration >= 0)::numeric,
                2
            ) AS avg_flow_duration_us,
            ROUND(AVG(flow_bytes_s)::numeric, 2) AS avg_flow_bytes_s,
            ROUND(AVG(flow_packets_s)::numeric, 2) AS avg_flow_packets_s,
            COUNT(DISTINCT source_ip) AS unique_source_ips,
            COUNT(DISTINCT destination_ip) AS unique_destination_ips,
            MIN(timestamp) AS min_timestamp,
            MAX(timestamp) AS max_timestamp
        FROM {TABLE}
    """,
    "capture_day_summary": f"""
        SELECT
            capture_day,
            source_file,
            COUNT(*) AS flow_count,
            COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
            COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
            ROUND(
                100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
                2
            ) AS attack_ratio_pct,
            SUM(total_fwd_packets + total_backward_packets) AS total_packets,
            SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
            MIN(timestamp) AS min_timestamp,
            MAX(timestamp) AS max_timestamp
        FROM {TABLE}
        GROUP BY capture_day, source_file
        ORDER BY capture_day, min_timestamp
    """,
    "protocol_summary": f"""
        SELECT
            protocol,
            CASE protocol
                WHEN 6 THEN 'TCP'
                WHEN 17 THEN 'UDP'
                WHEN 0 THEN 'HOPOPT_OR_UNKNOWN'
                ELSE 'OTHER_' || COALESCE(protocol::text, 'NULL')
            END AS protocol_name,
            COUNT(*) AS flow_count,
            ROUND(
                100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
                2
            ) AS flow_share_pct,
            COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
            COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
            ROUND(
                100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
                2
            ) AS attack_ratio_pct,
            SUM(total_fwd_packets + total_backward_packets) AS total_packets,
            SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
            ROUND(
                AVG(flow_duration) FILTER (WHERE flow_duration >= 0)::numeric,
                2
            ) AS avg_flow_duration_us,
            ROUND(AVG(flow_bytes_s)::numeric, 2) AS avg_flow_bytes_s,
            ROUND(AVG(flow_packets_s)::numeric, 2) AS avg_flow_packets_s
        FROM {TABLE}
        GROUP BY protocol
        ORDER BY flow_count DESC, protocol
    """,
    "binary_label_summary": f"""
        SELECT
            label_binary,
            CASE label_binary
                WHEN 0 THEN 'BENIGN'
                WHEN 1 THEN 'ATTACK'
            END AS traffic_class,
            COUNT(*) AS flow_count,
            ROUND(
                100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
                2
            ) AS flow_share_pct,
            SUM(total_fwd_packets + total_backward_packets) AS total_packets,
            SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
            ROUND(
                AVG(flow_duration) FILTER (WHERE flow_duration >= 0)::numeric,
                2
            ) AS avg_flow_duration_us,
            ROUND(AVG(flow_bytes_s)::numeric, 2) AS avg_flow_bytes_s,
            ROUND(AVG(flow_packets_s)::numeric, 2) AS avg_flow_packets_s
        FROM {TABLE}
        GROUP BY label_binary
        ORDER BY label_binary
    """,
    "attack_type_summary": f"""
        SELECT
            attack_type,
            label_binary,
            CASE label_binary
                WHEN 0 THEN 'BENIGN'
                WHEN 1 THEN 'ATTACK'
            END AS traffic_class,
            COUNT(*) AS flow_count,
            ROUND(
                100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
                4
            ) AS flow_share_pct,
            SUM(total_fwd_packets + total_backward_packets) AS total_packets,
            SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
            ROUND(
                AVG(flow_duration) FILTER (WHERE flow_duration >= 0)::numeric,
                2
            ) AS avg_flow_duration_us,
            ROUND(AVG(flow_bytes_s)::numeric, 2) AS avg_flow_bytes_s,
            ROUND(AVG(flow_packets_s)::numeric, 2) AS avg_flow_packets_s,
            COUNT(DISTINCT source_ip) AS unique_source_ips,
            COUNT(DISTINCT destination_ip) AS unique_destination_ips,
            MIN(timestamp) AS first_seen_at,
            MAX(timestamp) AS last_seen_at
        FROM {TABLE}
        GROUP BY attack_type, label_binary
        ORDER BY flow_count DESC, attack_type
    """,
    "top_source_ips": f"""
        SELECT
            source_ip,
            COUNT(*) AS flow_count,
            COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
            COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
            ROUND(
                100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
                2
            ) AS attack_ratio_pct,
            SUM(total_fwd_packets + total_backward_packets) AS total_packets,
            SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
            COUNT(DISTINCT destination_ip) AS unique_destination_ips,
            COUNT(DISTINCT destination_port) AS unique_destination_ports
        FROM {TABLE}
        GROUP BY source_ip
        ORDER BY flow_count DESC, source_ip
        LIMIT :limit
    """,
    "top_destination_ips": f"""
        SELECT
            destination_ip,
            COUNT(*) AS flow_count,
            COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
            COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
            ROUND(
                100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
                2
            ) AS attack_ratio_pct,
            SUM(total_fwd_packets + total_backward_packets) AS total_packets,
            SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
            COUNT(DISTINCT source_ip) AS unique_source_ips,
            COUNT(DISTINCT destination_port) AS unique_destination_ports
        FROM {TABLE}
        GROUP BY destination_ip
        ORDER BY flow_count DESC, destination_ip
        LIMIT :limit
    """,
    "top_ip_pairs": f"""
        SELECT
            source_ip,
            destination_ip,
            protocol,
            CASE protocol
                WHEN 6 THEN 'TCP'
                WHEN 17 THEN 'UDP'
                WHEN 0 THEN 'HOPOPT_OR_UNKNOWN'
                ELSE 'OTHER_' || COALESCE(protocol::text, 'NULL')
            END AS protocol_name,
            COUNT(*) AS flow_count,
            COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
            COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
            ROUND(
                100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
                2
            ) AS attack_ratio_pct,
            SUM(total_fwd_packets + total_backward_packets) AS total_packets,
            SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes
        FROM {TABLE}
        GROUP BY source_ip, destination_ip, protocol
        ORDER BY flow_count DESC, source_ip, destination_ip
        LIMIT :limit
    """,
    "top_destination_ports": f"""
        SELECT
            destination_port,
            CASE destination_port
                WHEN 20 THEN 'FTP-DATA'
                WHEN 21 THEN 'FTP'
                WHEN 22 THEN 'SSH'
                WHEN 23 THEN 'TELNET'
                WHEN 25 THEN 'SMTP'
                WHEN 53 THEN 'DNS'
                WHEN 80 THEN 'HTTP'
                WHEN 110 THEN 'POP3'
                WHEN 123 THEN 'NTP'
                WHEN 135 THEN 'RPC'
                WHEN 139 THEN 'NETBIOS-SSN'
                WHEN 143 THEN 'IMAP'
                WHEN 389 THEN 'LDAP'
                WHEN 443 THEN 'HTTPS'
                WHEN 445 THEN 'SMB'
                WHEN 3306 THEN 'MYSQL'
                WHEN 3389 THEN 'RDP'
                WHEN 5432 THEN 'POSTGRESQL'
                WHEN 8080 THEN 'HTTP-ALT'
                WHEN 8443 THEN 'HTTPS-ALT'
                ELSE 'OTHER'
            END AS service_name,
            COUNT(*) AS flow_count,
            ROUND(
                100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
                2
            ) AS flow_share_pct,
            COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
            COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
            ROUND(
                100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
                2
            ) AS attack_ratio_pct,
            SUM(total_fwd_packets + total_backward_packets) AS total_packets,
            SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes
        FROM {TABLE}
        GROUP BY destination_port
        ORDER BY flow_count DESC, destination_port
        LIMIT :limit
    """,
    "flow_feature_stats": f"""
        SELECT
            label_binary,
            CASE label_binary
                WHEN 0 THEN 'BENIGN'
                WHEN 1 THEN 'ATTACK'
            END AS traffic_class,
            COUNT(*) AS flow_count,
            ROUND(
                AVG(flow_duration) FILTER (WHERE flow_duration >= 0)::numeric,
                2
            ) AS avg_flow_duration_us,
            percentile_cont(0.5) WITHIN GROUP (ORDER BY flow_duration)
                FILTER (WHERE flow_duration >= 0) AS median_flow_duration_us,
            percentile_cont(0.95) WITHIN GROUP (ORDER BY flow_duration)
                FILTER (WHERE flow_duration >= 0) AS p95_flow_duration_us,
            ROUND(
                AVG(total_fwd_packets + total_backward_packets)::numeric,
                2
            ) AS avg_packets_per_flow,
            percentile_cont(0.5) WITHIN GROUP (
                ORDER BY total_fwd_packets + total_backward_packets
            ) AS median_packets_per_flow,
            ROUND(
                AVG(total_length_of_fwd_packets + total_length_of_bwd_packets)::numeric,
                2
            ) AS avg_bytes_per_flow,
            percentile_cont(0.5) WITHIN GROUP (
                ORDER BY total_length_of_fwd_packets + total_length_of_bwd_packets
            ) AS median_bytes_per_flow,
            ROUND(AVG(flow_bytes_s)::numeric, 2) AS avg_flow_bytes_s,
            ROUND(AVG(flow_packets_s)::numeric, 2) AS avg_flow_packets_s
        FROM {TABLE}
        GROUP BY label_binary
        ORDER BY label_binary
    """,
    "tcp_flag_summary": f"""
        SELECT
            attack_type,
            label_binary,
            COUNT(*) AS flow_count,
            SUM(syn_flag_count) AS total_syn_flags,
            SUM(ack_flag_count) AS total_ack_flags,
            SUM(psh_flag_count) AS total_psh_flags,
            SUM(rst_flag_count) AS total_rst_flags,
            SUM(fin_flag_count) AS total_fin_flags,
            SUM(urg_flag_count) AS total_urg_flags,
            ROUND(AVG(syn_flag_count)::numeric, 3) AS avg_syn_per_flow,
            ROUND(AVG(ack_flag_count)::numeric, 3) AS avg_ack_per_flow,
            ROUND(AVG(psh_flag_count)::numeric, 3) AS avg_psh_per_flow,
            ROUND(AVG(rst_flag_count)::numeric, 3) AS avg_rst_per_flow
        FROM {TABLE}
        GROUP BY attack_type, label_binary
        ORDER BY flow_count DESC, attack_type
    """,
    "data_quality_summary": f"""
        SELECT
            COUNT(*) AS total_rows,
            COUNT(*) FILTER (WHERE source_ip IS NULL) AS null_source_ip,
            COUNT(*) FILTER (WHERE destination_ip IS NULL) AS null_destination_ip,
            COUNT(*) FILTER (WHERE timestamp IS NULL) AS null_timestamp,
            COUNT(*) FILTER (WHERE label_raw IS NULL) AS null_label_raw,
            COUNT(*) FILTER (WHERE label_binary NOT IN (0, 1)) AS invalid_binary_label,
            COUNT(*) FILTER (WHERE attack_type IS NULL) AS null_attack_type,
            COUNT(*) FILTER (WHERE flow_bytes_s IS NULL) AS null_flow_bytes_s,
            COUNT(*) FILTER (WHERE flow_packets_s IS NULL) AS null_flow_packets_s,
            COUNT(*) FILTER (
                WHERE flow_bytes_s IN ('Infinity'::double precision, '-Infinity'::double precision)
                   OR flow_packets_s IN ('Infinity'::double precision, '-Infinity'::double precision)
            ) AS infinite_rate_rows,
            COUNT(*) FILTER (WHERE flow_duration < 0) AS negative_flow_duration_rows,
            COUNT(*) FILTER (WHERE protocol = 0) AS protocol_zero_rows,
            COUNT(*) FILTER (WHERE init_win_bytes_forward = -1) AS sentinel_init_win_fwd_rows,
            COUNT(*) FILTER (WHERE init_win_bytes_backward = -1) AS sentinel_init_win_bwd_rows
        FROM {TABLE}
    """,
}

# -----------------------------------------------------------------------------
# Hợp đồng Schema Đầu ra (Expected Output Columns per Query)
# -----------------------------------------------------------------------------

OUTPUT_SCHEMAS: dict[str, tuple[str, ...]] = {
    "overview_kpis": (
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
        "min_timestamp",
        "max_timestamp",
    ),
    "capture_day_summary": (
        "capture_day",
        "source_file",
        "flow_count",
        "benign_flow_count",
        "attack_flow_count",
        "attack_ratio_pct",
        "total_packets",
        "total_bytes",
        "min_timestamp",
        "max_timestamp",
    ),
    "protocol_summary": (
        "protocol",
        "protocol_name",
        "flow_count",
        "flow_share_pct",
        "benign_flow_count",
        "attack_flow_count",
        "attack_ratio_pct",
        "total_packets",
        "total_bytes",
        "avg_flow_duration_us",
        "avg_flow_bytes_s",
        "avg_flow_packets_s",
    ),
    "binary_label_summary": (
        "label_binary",
        "traffic_class",
        "flow_count",
        "flow_share_pct",
        "total_packets",
        "total_bytes",
        "avg_flow_duration_us",
        "avg_flow_bytes_s",
        "avg_flow_packets_s",
    ),
    "attack_type_summary": (
        "attack_type",
        "label_binary",
        "traffic_class",
        "flow_count",
        "flow_share_pct",
        "total_packets",
        "total_bytes",
        "avg_flow_duration_us",
        "avg_flow_bytes_s",
        "avg_flow_packets_s",
        "unique_source_ips",
        "unique_destination_ips",
        "first_seen_at",
        "last_seen_at",
    ),
    "top_source_ips": (
        "source_ip",
        "flow_count",
        "benign_flow_count",
        "attack_flow_count",
        "attack_ratio_pct",
        "total_packets",
        "total_bytes",
        "unique_destination_ips",
        "unique_destination_ports",
    ),
    "top_destination_ips": (
        "destination_ip",
        "flow_count",
        "benign_flow_count",
        "attack_flow_count",
        "attack_ratio_pct",
        "total_packets",
        "total_bytes",
        "unique_source_ips",
        "unique_destination_ports",
    ),
    "top_ip_pairs": (
        "source_ip",
        "destination_ip",
        "protocol",
        "protocol_name",
        "flow_count",
        "benign_flow_count",
        "attack_flow_count",
        "attack_ratio_pct",
        "total_packets",
        "total_bytes",
    ),
    "top_destination_ports": (
        "destination_port",
        "service_name",
        "flow_count",
        "flow_share_pct",
        "benign_flow_count",
        "attack_flow_count",
        "attack_ratio_pct",
        "total_packets",
        "total_bytes",
    ),
    "flow_feature_stats": (
        "label_binary",
        "traffic_class",
        "flow_count",
        "avg_flow_duration_us",
        "median_flow_duration_us",
        "p95_flow_duration_us",
        "avg_packets_per_flow",
        "median_packets_per_flow",
        "avg_bytes_per_flow",
        "median_bytes_per_flow",
        "avg_flow_bytes_s",
        "avg_flow_packets_s",
    ),
    "tcp_flag_summary": (
        "attack_type",
        "label_binary",
        "flow_count",
        "total_syn_flags",
        "total_ack_flags",
        "total_psh_flags",
        "total_rst_flags",
        "total_fin_flags",
        "total_urg_flags",
        "avg_syn_per_flow",
        "avg_ack_per_flow",
        "avg_psh_per_flow",
        "avg_rst_per_flow",
    ),
    "data_quality_summary": (
        "total_rows",
        "null_source_ip",
        "null_destination_ip",
        "null_timestamp",
        "null_label_raw",
        "invalid_binary_label",
        "null_attack_type",
        "null_flow_bytes_s",
        "null_flow_packets_s",
        "infinite_rate_rows",
        "negative_flow_duration_rows",
        "protocol_zero_rows",
        "sentinel_init_win_fwd_rows",
        "sentinel_init_win_bwd_rows",
    ),
}

PARAMETERIZED_LIMIT_QUERIES: frozenset[str] = frozenset(
    {
        "top_source_ips",
        "top_destination_ips",
        "top_ip_pairs",
        "top_destination_ports",
    }
)


def validate_limit(limit: int) -> int:
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1 or limit > 10_000:
        raise ValueError(f"limit must be an integer between 1 and 10000; got {limit!r}")
    return limit


def get_engine(database_url: str | None = None) -> Engine:
    """Khởi tạo SQLAlchemy Engine từ tham số hoặc biến môi trường DATABASE_URL."""
    if not database_url:
        env_path = Path(__file__).resolve().parent.parent / ".env"
        load_dotenv(env_path)
        database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is not set. Configure it in .env or pass database_url explicitly."
        )
    return create_engine(database_url, pool_pre_ping=True)


def execute_named_query(
    engine: Engine,
    query_name: str,
    params: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Thực thi một truy vấn chuẩn theo tên và kiểm tra schema cột đầu ra."""
    if query_name not in QUERIES:
        available = ", ".join(sorted(QUERIES))
        raise KeyError(f"Unknown query {query_name!r}. Available queries: {available}")

    effective_params: dict[str, Any] = dict(params or {})
    if query_name in PARAMETERIZED_LIMIT_QUERIES:
        limit = validate_limit(effective_params.get("limit", 20))
        effective_params["limit"] = limit

    statement = text(QUERIES[query_name])
    with engine.connect() as conn:
        result = conn.execute(statement, effective_params)
        frame = pd.DataFrame(result.fetchall(), columns=list(result.keys()))

    expected_cols = OUTPUT_SCHEMAS.get(query_name)
    if expected_cols and tuple(frame.columns) != expected_cols:
        raise RuntimeError(
            f"Output schema mismatch for {query_name!r}: "
            f"expected {expected_cols}, got {tuple(frame.columns)}"
        )
    return frame


# -----------------------------------------------------------------------------
# Các hàm tiện ích cho các module downstream 
# -----------------------------------------------------------------------------


def get_overview_kpis(engine: Engine) -> pd.DataFrame:
    return execute_named_query(engine, "overview_kpis")


def get_capture_day_summary(engine: Engine) -> pd.DataFrame:
    return execute_named_query(engine, "capture_day_summary")


def get_protocol_summary(engine: Engine) -> pd.DataFrame:
    return execute_named_query(engine, "protocol_summary")


def get_binary_label_summary(engine: Engine) -> pd.DataFrame:
    return execute_named_query(engine, "binary_label_summary")


def get_attack_type_summary(engine: Engine) -> pd.DataFrame:
    return execute_named_query(engine, "attack_type_summary")


def get_top_source_ips(engine: Engine, limit: int = 20) -> pd.DataFrame:
    return execute_named_query(engine, "top_source_ips", {"limit": limit})


def get_top_destination_ips(engine: Engine, limit: int = 20) -> pd.DataFrame:
    return execute_named_query(engine, "top_destination_ips", {"limit": limit})


def get_top_ip_pairs(engine: Engine, limit: int = 20) -> pd.DataFrame:
    return execute_named_query(engine, "top_ip_pairs", {"limit": limit})


def get_top_destination_ports(engine: Engine, limit: int = 20) -> pd.DataFrame:
    return execute_named_query(engine, "top_destination_ports", {"limit": limit})


def get_flow_feature_stats(engine: Engine) -> pd.DataFrame:
    return execute_named_query(engine, "flow_feature_stats")


def get_tcp_flag_summary(engine: Engine) -> pd.DataFrame:
    return execute_named_query(engine, "tcp_flag_summary")


def get_data_quality_summary(engine: Engine) -> pd.DataFrame:
    return execute_named_query(engine, "data_quality_summary")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--list",
        action="store_true",
        help="liệt kê danh sách các truy vấn có sẵn và cột đầu ra",
    )
    parser.add_argument(
        "--query",
        choices=sorted(QUERIES.keys()),
        help="tên truy vấn chuẩn cần thực thi",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="số dòng tối đa cho các truy vấn top_* (mặc định: 20)",
    )
    args = parser.parse_args()

    if args.list:
        for name in sorted(QUERIES):
            cols = ", ".join(OUTPUT_SCHEMAS[name])
            print(f"- {name}: [{cols}]")
        return 0

    if not args.query:
        parser.print_help()
        return 2

    engine = get_engine()
    try:
        frame = execute_named_query(engine, args.query, {"limit": args.limit})
        pd.set_option("display.max_columns", None)
        pd.set_option("display.width", 160)
        print(frame.to_string(index=False))
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())

