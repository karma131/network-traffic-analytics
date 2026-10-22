"""Unit test cho module tổng hợp theo chiều phân tích (database/analytics_views.py & database/sql/analytics_views.sql — Task 11)."""

from datetime import date
from pathlib import Path
import re
import unittest

from database.analytics_views import (
    ANALYTICS_OUTPUT_SCHEMAS,
    ANALYTICS_PRIMARY_KEYS,
    ANALYTICS_VIEWS,
    DEFAULT_SQL_PATH,
    build_analytics_query,
)
from tests.test_time_series import extract_mv_select_aliases


class AnalyticsViewsTests(unittest.TestCase):
    def setUp(self):
        self.ddl = Path(DEFAULT_SQL_PATH).read_text(encoding="utf-8")

    def test_sql_views_match_analytics_output_schemas(self):
        for dimension, view_name in ANALYTICS_VIEWS.items():
            with self.subTest(dimension=dimension):
                aliases = extract_mv_select_aliases(self.ddl, view_name)
                self.assertEqual(aliases, ANALYTICS_OUTPUT_SCHEMAS[dimension])

    def test_sql_views_have_unique_index_on_primary_keys(self):
        for dimension, view_name in ANALYTICS_VIEWS.items():
            pk_cols = r",\s*".join(re.escape(col) for col in ANALYTICS_PRIMARY_KEYS[dimension])
            with self.subTest(dimension=dimension):
                pattern = (
                    r"CREATE\s+UNIQUE\s+INDEX\s+IF\s+NOT\s+EXISTS\s+\w+\s+"
                    rf"ON\s+{re.escape(view_name)}\s*\(\s*{pk_cols}\s*\)"
                )
                self.assertRegex(self.ddl, pattern)

    def test_build_analytics_query_for_cube_with_filters(self):
        sql, params = build_analytics_query(
            dimension="hour_protocol_attack",
            capture_day="2017-07-07",
            protocol=6,
            attack_type="ddos",
            label_binary=1,
            limit=25,
        )
        self.assertIn("FROM public.mv_agg_hour_protocol_attack", sql)
        self.assertIn("label_binary = :label_binary", sql)
        self.assertIn("protocol = :protocol", sql)
        self.assertIn("attack_type = :attack_type", sql)
        self.assertIn("capture_day = :capture_day", sql)
        self.assertIn("LIMIT :limit", sql)
        self.assertEqual(params["capture_day"], date(2017, 7, 7))
        self.assertEqual(params["protocol"], 6)
        self.assertEqual(params["attack_type"], "DDOS")
        self.assertEqual(params["label_binary"], 1)
        self.assertEqual(params["limit"], 25)

    def test_build_analytics_query_for_ip_with_attack_sort(self):
        sql, params = build_analytics_query(
            dimension="source_ip",
            min_attack_flows=100,
            order_by_attack=True,
            limit=10,
        )
        self.assertIn("FROM public.mv_dim_source_ip", sql)
        self.assertIn("attack_flow_count >= :min_attack_flows", sql)
        self.assertIn("ORDER BY attack_flow_count DESC, flow_count DESC, source_ip ASC", sql)
        self.assertEqual(params["min_attack_flows"], 100)
        self.assertEqual(params["limit"], 10)

    def test_build_analytics_query_rejects_invalid_filters(self):
        with self.assertRaises(ValueError):
            build_analytics_query(dimension="unknown_dim")
        with self.assertRaises(ValueError):
            build_analytics_query(dimension="protocol", attack_type="DDOS")
        with self.assertRaises(ValueError):
            build_analytics_query(dimension="attack_type", label_binary=2)
        with self.assertRaises(ValueError):
            build_analytics_query(dimension="hour_protocol_attack", attack_type="NOT_AN_ATTACK")


if __name__ == "__main__":
    unittest.main()

