"""Unit test cho module đối chiếu bảng tổng hợp và Data Contract (Task 12)."""

from pathlib import Path
import unittest

from database.analytics_views import ANALYTICS_VIEWS
from database.time_series import TIME_SERIES_VIEWS
from database.validate_aggregates import (
    ALL_AGGREGATE_VIEWS,
    EXPECTED_ATTACK_ROWS,
    EXPECTED_ATTACK_TYPE_COUNT,
    EXPECTED_BENIGN_ROWS,
    EXPECTED_CLEAN_ROWS,
    build_view_reconciliation_sql,
    check_clean_contract_invariants,
    compare_totals,
)


class ValidateAggregatesTests(unittest.TestCase):
    def setUp(self):
        self.base_totals = {
            "flow_count": EXPECTED_CLEAN_ROWS,
            "benign_flow_count": EXPECTED_BENIGN_ROWS,
            "attack_flow_count": EXPECTED_ATTACK_ROWS,
            "fwd_packets": 25_000_000,
            "bwd_packets": 30_000_000,
            "total_packets": 55_000_000,
            "fwd_bytes": 15_000_000_000,
            "bwd_bytes": 45_000_000_000,
            "total_bytes": 60_000_000_000,
            "distinct_attack_types": EXPECTED_ATTACK_TYPE_COUNT,
        }

    def test_all_nine_views_are_registered(self):
        expected_views = set(TIME_SERIES_VIEWS.values()) | set(ANALYTICS_VIEWS.values())
        registered_views = {spec.view_name for spec in ALL_AGGREGATE_VIEWS}
        self.assertEqual(len(ALL_AGGREGATE_VIEWS), 9)
        self.assertEqual(registered_views, expected_views)

    def test_clean_contract_invariants_match_expected_constants(self):
        self.assertEqual(EXPECTED_BENIGN_ROWS + EXPECTED_ATTACK_ROWS, EXPECTED_CLEAN_ROWS)
        self.assertEqual(check_clean_contract_invariants(self.base_totals), [])

        bad_base = dict(self.base_totals, flow_count=100)
        issues = check_clean_contract_invariants(bad_base)
        self.assertEqual(len(issues), 1)
        self.assertIn("flow_count", issues[0])

    def test_compare_totals_passes_when_identical(self):
        view_totals = dict(self.base_totals, group_rows=15)
        self.assertEqual(compare_totals(self.base_totals, view_totals), [])

    def test_compare_totals_detects_empty_view_and_metric_mismatch(self):
        bad_view = dict(self.base_totals, group_rows=0, total_bytes=59_999_999_000)
        mismatches = compare_totals(self.base_totals, bad_view)
        self.assertEqual(len(mismatches), 2)
        self.assertIn("group_rows == 0", mismatches[0])
        self.assertIn("total_bytes", mismatches[1])

    def test_build_view_reconciliation_sql_handles_both_view_types(self):
        for spec in ALL_AGGREGATE_VIEWS:
            sql = build_view_reconciliation_sql(spec)
            self.assertIn(f"FROM {spec.view_name}", sql)
            if spec.has_explicit_benign_attack_cols:
                self.assertIn("SUM(benign_flow_count)", sql)
            else:
                self.assertIn("FILTER (WHERE label_binary = 0)", sql)

    def test_data_contract_markdown_documents_all_nine_views(self):
        contract_path = Path(__file__).resolve().parents[1] / "database" / "data_contract.md"
        self.assertTrue(contract_path.is_file())
        content = contract_path.read_text(encoding="utf-8")
        for spec in ALL_AGGREGATE_VIEWS:
            with self.subTest(view=spec.view_name):
                self.assertIn(spec.view_name, content)


if __name__ == "__main__":
    unittest.main()

