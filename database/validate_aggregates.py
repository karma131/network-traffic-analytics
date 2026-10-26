#!/usr/bin/env python3
"""Đối chiếu và kiểm định tính nhất quán của toàn bộ bảng tổng hợp (Task 12).

Kiểm tra:
1. Bảng nguồn `public.traffic_flows` khớp với số liệu chuẩn của bộ dữ liệu sạch
   (`reports/cleaning_log.json`: 2.830.540 dòng, 2.272.895 benign, 557.645 attack,
   15 lớp `attack_type`).
2. Cả 9 Materialized Views (3 bảng Time-Series từ Task 10 + 6 bảng Analytics từ
   Task 11) đều tồn tại và bảo toàn tuyệt đối:
   - `SUM(flow_count)`        == `base.flow_count`
   - `SUM(benign_flow_count)` == `base.benign_flow_count`
   - `SUM(attack_flow_count)` == `base.attack_flow_count`
   - `SUM(fwd_packets)`       == `base.fwd_packets`
   - `SUM(bwd_packets)`       == `base.bwd_packets`
   - `SUM(total_packets)`     == `base.total_packets`
   - `SUM(fwd_bytes)`         == `base.fwd_bytes`
   - `SUM(bwd_bytes)`         == `base.bwd_bytes`
   - `SUM(total_bytes)`       == `base.total_bytes`
3. Đo thời gian truy vấn (benchmark latency) trên các bảng tổng hợp.

Cách dùng từ CLI:
    python database/validate_aggregates.py --apply-all
    python database/validate_aggregates.py
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Engine

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from database.analytics_views import ANALYTICS_VIEWS, apply_analytics_views
from database.query_library import TABLE, VALID_ATTACK_TYPES, get_engine
from database.time_series import TIME_SERIES_VIEWS, apply_time_series_views

LOG = logging.getLogger("database.validate_aggregates")

EXPECTED_CLEAN_ROWS = 2_830_540
EXPECTED_BENIGN_ROWS = 2_272_895
EXPECTED_ATTACK_ROWS = 557_645
EXPECTED_ATTACK_TYPE_COUNT = len(VALID_ATTACK_TYPES)  # 15

RECONCILE_METRICS: tuple[str, ...] = (
    "flow_count",
    "benign_flow_count",
    "attack_flow_count",
    "fwd_packets",
    "bwd_packets",
    "total_packets",
    "fwd_bytes",
    "bwd_bytes",
    "total_bytes",
)


@dataclass(frozen=True)
class AggregateViewSpec:
    key: str
    view_name: str
    task_group: str
    grain_description: str
    has_explicit_benign_attack_cols: bool


ALL_AGGREGATE_VIEWS: tuple[AggregateViewSpec, ...] = (
    AggregateViewSpec(
        key="ts_minute",
        view_name=TIME_SERIES_VIEWS["minute"],
        task_group="Task 10 (Time-Series)",
        grain_description="1 minute (bucket_minute)",
        has_explicit_benign_attack_cols=True,
    ),
    AggregateViewSpec(
        key="ts_hour",
        view_name=TIME_SERIES_VIEWS["hour"],
        task_group="Task 10 (Time-Series)",
        grain_description="1 hour (bucket_hour)",
        has_explicit_benign_attack_cols=True,
    ),
    AggregateViewSpec(
        key="ts_day",
        view_name=TIME_SERIES_VIEWS["day"],
        task_group="Task 10 (Time-Series)",
        grain_description="1 day (bucket_day)",
        has_explicit_benign_attack_cols=True,
    ),
    AggregateViewSpec(
        key="dim_protocol",
        view_name=ANALYTICS_VIEWS["protocol"],
        task_group="Task 11 (Analytics)",
        grain_description="protocol",
        has_explicit_benign_attack_cols=True,
    ),
    AggregateViewSpec(
        key="dim_attack_type",
        view_name=ANALYTICS_VIEWS["attack_type"],
        task_group="Task 11 (Analytics)",
        grain_description="attack_type (15 classes)",
        has_explicit_benign_attack_cols=False,
    ),
    AggregateViewSpec(
        key="dim_source_ip",
        view_name=ANALYTICS_VIEWS["source_ip"],
        task_group="Task 11 (Analytics)",
        grain_description="source_ip",
        has_explicit_benign_attack_cols=True,
    ),
    AggregateViewSpec(
        key="dim_destination_ip",
        view_name=ANALYTICS_VIEWS["destination_ip"],
        task_group="Task 11 (Analytics)",
        grain_description="destination_ip",
        has_explicit_benign_attack_cols=True,
    ),
    AggregateViewSpec(
        key="dim_destination_port",
        view_name=ANALYTICS_VIEWS["destination_port"],
        task_group="Task 11 (Analytics)",
        grain_description="destination_port",
        has_explicit_benign_attack_cols=True,
    ),
    AggregateViewSpec(
        key="agg_hour_protocol_attack",
        view_name=ANALYTICS_VIEWS["hour_protocol_attack"],
        task_group="Task 11 (Analytics Cube)",
        grain_description="(bucket_hour, protocol, attack_type)",
        has_explicit_benign_attack_cols=False,
    ),
)


def build_base_totals_sql() -> str:
    """Câu truy vấn lấy tổng chuẩn từ bảng gốc public.traffic_flows."""
    return f"""
        SELECT
            COUNT(*)::bigint AS flow_count,
            COUNT(*) FILTER (WHERE label_binary = 0)::bigint AS benign_flow_count,
            COUNT(*) FILTER (WHERE label_binary = 1)::bigint AS attack_flow_count,
            COALESCE(SUM(total_fwd_packets), 0)::bigint AS fwd_packets,
            COALESCE(SUM(total_backward_packets), 0)::bigint AS bwd_packets,
            COALESCE(SUM(total_fwd_packets + total_backward_packets), 0)::bigint AS total_packets,
            COALESCE(SUM(total_length_of_fwd_packets), 0)::bigint AS fwd_bytes,
            COALESCE(SUM(total_length_of_bwd_packets), 0)::bigint AS bwd_bytes,
            COALESCE(SUM(total_length_of_fwd_packets + total_length_of_bwd_packets), 0)::bigint AS total_bytes,
            COUNT(DISTINCT attack_type)::bigint AS distinct_attack_types
        FROM {TABLE}
    """


def build_view_reconciliation_sql(spec: AggregateViewSpec) -> str:
    """Sinh câu truy vấn tính tổng các metric bảo toàn trên một Materialized View."""
    if spec.has_explicit_benign_attack_cols:
        benign_expr = "COALESCE(SUM(benign_flow_count), 0)::bigint"
        attack_expr = "COALESCE(SUM(attack_flow_count), 0)::bigint"
    else:
        benign_expr = "COALESCE(SUM(flow_count) FILTER (WHERE label_binary = 0), 0)::bigint"
        attack_expr = "COALESCE(SUM(flow_count) FILTER (WHERE label_binary = 1), 0)::bigint"

    return f"""
        SELECT
            COUNT(*)::bigint AS group_rows,
            COALESCE(SUM(flow_count), 0)::bigint AS flow_count,
            {benign_expr} AS benign_flow_count,
            {attack_expr} AS attack_flow_count,
            COALESCE(SUM(fwd_packets), 0)::bigint AS fwd_packets,
            COALESCE(SUM(bwd_packets), 0)::bigint AS bwd_packets,
            COALESCE(SUM(total_packets), 0)::bigint AS total_packets,
            COALESCE(SUM(fwd_bytes), 0)::bigint AS fwd_bytes,
            COALESCE(SUM(bwd_bytes), 0)::bigint AS bwd_bytes,
            COALESCE(SUM(total_bytes), 0)::bigint AS total_bytes
        FROM {spec.view_name}
    """


def compare_totals(
    base_totals: dict[str, int],
    view_totals: dict[str, int],
    metrics: tuple[str, ...] = RECONCILE_METRICS,
) -> list[str]:
    """Đối chiếu tổng các metric giữa bảng gốc và bảng tổng hợp; trả về danh sách sai lệch."""
    mismatches: list[str] = []
    if view_totals.get("group_rows", 0) <= 0:
        mismatches.append("view is empty (group_rows == 0)")
    for metric in metrics:
        expected = int(base_totals[metric])
        actual = int(view_totals[metric])
        if actual != expected:
            mismatches.append(f"{metric}: expected {expected:,}, got {actual:,} (diff={actual - expected:+,})")
    return mismatches


def check_clean_contract_invariants(base_totals: dict[str, int]) -> list[str]:
    """Kiểm tra bảng gốc khớp với các hằng số chuẩn của clean_cicids2017.parquet."""
    warnings_or_errors: list[str] = []
    if base_totals["flow_count"] != EXPECTED_CLEAN_ROWS:
        warnings_or_errors.append(
            f"flow_count ({base_totals['flow_count']:,}) != expected clean dataset ({EXPECTED_CLEAN_ROWS:,})"
        )
    if base_totals["benign_flow_count"] != EXPECTED_BENIGN_ROWS:
        warnings_or_errors.append(
            f"benign_flow_count ({base_totals['benign_flow_count']:,}) != expected ({EXPECTED_BENIGN_ROWS:,})"
        )
    if base_totals["attack_flow_count"] != EXPECTED_ATTACK_ROWS:
        warnings_or_errors.append(
            f"attack_flow_count ({base_totals['attack_flow_count']:,}) != expected ({EXPECTED_ATTACK_ROWS:,})"
        )
    if base_totals.get("distinct_attack_types", 0) != EXPECTED_ATTACK_TYPE_COUNT:
        warnings_or_errors.append(
            f"distinct_attack_types ({base_totals.get('distinct_attack_types')}) != expected ({EXPECTED_ATTACK_TYPE_COUNT})"
        )
    return warnings_or_errors


def validate_all_aggregates(
    engine: Engine,
    require_full_dataset: bool = True,
) -> dict[str, Any]:
    """Thực thi đối chiếu toàn bộ 9 Materialized Views với public.traffic_flows."""
    with engine.connect() as conn:
        t0 = time.perf_counter()
        base_row = conn.execute(text(build_base_totals_sql())).mappings().one()
        base_query_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        base_totals = {k: int(v) for k, v in base_row.items()}

        contract_issues = check_clean_contract_invariants(base_totals)
        view_reports: list[dict[str, Any]] = []
        all_views_passed = True

        for spec in ALL_AGGREGATE_VIEWS:
            start = time.perf_counter()
            row = conn.execute(text(build_view_reconciliation_sql(spec))).mappings().one()
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            view_totals = {k: int(v) for k, v in row.items()}
            mismatches = compare_totals(base_totals, view_totals)
            passed = len(mismatches) == 0
            if not passed:
                all_views_passed = False

            view_reports.append(
                {
                    "key": spec.key,
                    "view_name": spec.view_name,
                    "task_group": spec.task_group,
                    "grain": spec.grain_description,
                    "group_rows": view_totals["group_rows"],
                    "flow_count": view_totals["flow_count"],
                    "benign_flow_count": view_totals["benign_flow_count"],
                    "attack_flow_count": view_totals["attack_flow_count"],
                    "total_packets": view_totals["total_packets"],
                    "total_bytes": view_totals["total_bytes"],
                    "query_ms": elapsed_ms,
                    "passed": passed,
                    "mismatches": mismatches,
                }
            )

    overall_passed = all_views_passed and (not require_full_dataset or len(contract_issues) == 0)
    return {
        "overall_passed": overall_passed,
        "require_full_dataset": require_full_dataset,
        "base_table": TABLE,
        "base_query_ms": base_query_ms,
        "base_totals": base_totals,
        "clean_contract_issues": contract_issues,
        "views": view_reports,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply-all",
        action="store_true",
        help="khởi tạo toàn bộ 9 Materialized Views (Task 10 + Task 11) trước khi validate",
    )
    parser.add_argument(
        "--allow-partial-dataset",
        action="store_true",
        help="chỉ kiểm tra tính khớp giữa view và bảng gốc, bỏ qua điều kiện đủ 2.830.540 dòng",
    )
    parser.add_argument(
        "--json-out",
        help="đường dẫn tệp JSON lưu kết quả đối chiếu (tùy chọn)",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    engine = get_engine()
    try:
        if args.apply_all:
            apply_time_series_views(engine)
            apply_analytics_views(engine)

        report = validate_all_aggregates(
            engine,
            require_full_dataset=not args.allow_partial_dataset,
        )

        base = report["base_totals"]
        print("=" * 96)
        print(
            f"BASE TABLE: {report['base_table']} | "
            f"flows={base['flow_count']:,} (benign={base['benign_flow_count']:,}, "
            f"attack={base['attack_flow_count']:,}) | "
            f"packets={base['total_packets']:,} | bytes={base['total_bytes']:,} | "
            f"time={report['base_query_ms']} ms"
        )
        print("=" * 96)
        print(
            f"{'VIEW NAME':<38} {'GRAIN':<32} {'GROUPS':>8} {'FLOWS':>11} {'TIME(ms)':>9} {'STATUS':>8}"
        )
        print("-" * 96)
        for v in report["views"]:
            status = "PASS" if v["passed"] else "FAIL"
            print(
                f"{v['view_name']:<38} {v['grain']:<32} "
                f"{v['group_rows']:>8,} {v['flow_count']:>11,} "
                f"{v['query_ms']:>9.2f} {status:>8}"
            )
            for issue in v["mismatches"]:
                print(f"    [MISMATCH] {issue}")

        if report["clean_contract_issues"]:
            print("-" * 96)
            for issue in report["clean_contract_issues"]:
                print(f"[CLEAN CONTRACT NOTE] {issue}")

        print("=" * 96)
        print(f"OVERALL VALIDATION RESULT: {'PASS' if report['overall_passed'] else 'FAIL'}")

        if args.json_out:
            out_path = Path(args.json_out).expanduser().resolve()
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(
                json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            LOG.info("Saved validation report to %s", out_path)

        return 0 if report["overall_passed"] else 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())

