"""Unit test cho module chuỗi thời gian (database/time_series.py & database/sql/time_series_aggregates.sql — Task 10)."""

from datetime import date, datetime, timezone
from pathlib import Path
import re
import unittest

from database.time_series import (
    BUCKET_COLUMNS,
    DEFAULT_SQL_PATH,
    TIME_SERIES_VIEWS,
    TS_OUTPUT_SCHEMAS,
    build_time_series_query,
    normalize_date_arg,
    normalize_timestamp_arg,
)
from tests.test_query_library import extract_select_aliases


def extract_mv_select_aliases(ddl: str, view_name: str) -> tuple[str, ...]:
    """Trích xuất các cột/alias trong CREATE MATERIALIZED VIEW <view_name> AS SELECT ..."""
    pattern = (
        rf"CREATE\s+MATERIALIZED\s+VIEW\s+IF\s+NOT\s+EXISTS\s+{re.escape(view_name)}\s+AS\s+"
        r"(SELECT\s+.*?\s+FROM\s+public\.traffic_flows)"
    )
    match = re.search(pattern, ddl, re.DOTALL | re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find materialized view definition for {view_name}")
    return extract_select_aliases(match.group(1))


class TimeSeriesTests(unittest.TestCase):
    def setUp(self):
        self.ddl = Path(DEFAULT_SQL_PATH).read_text(encoding="utf-8")

    def test_sql_views_match_ts_output_schemas(self):
        for grain, view_name in TIME_SERIES_VIEWS.items():
            with self.subTest(grain=grain):
                aliases = extract_mv_select_aliases(self.ddl, view_name)
                self.assertEqual(aliases, TS_OUTPUT_SCHEMAS[grain])

    def test_sql_views_have_unique_index_on_bucket_column(self):
        for grain, view_name in TIME_SERIES_VIEWS.items():
            bucket_col = BUCKET_COLUMNS[grain]
            with self.subTest(grain=grain):
                pattern = (
                    r"CREATE\s+UNIQUE\s+INDEX\s+IF\s+NOT\s+EXISTS\s+\w+\s+"
                    rf"ON\s+{re.escape(view_name)}\s*\(\s*{re.escape(bucket_col)}\s*\)"
                )
                self.assertRegex(self.ddl, pattern)

    def test_normalize_timestamp_rejects_timezone_aware_input(self):
        aware_dt = datetime(2017, 7, 7, 15, 0, tzinfo=timezone.utc)
        with self.assertRaises(ValueError):
            normalize_timestamp_arg(aware_dt, "start_time")
        with self.assertRaises(ValueError):
            normalize_timestamp_arg("2017-07-07T15:00:00+00:00", "start_time")

    def test_normalize_date_arg_parses_iso_date(self):
        self.assertEqual(normalize_date_arg("2017-07-07", "capture_day"), date(2017, 7, 7))
        self.assertEqual(
            normalize_date_arg(datetime(2017, 7, 7, 14, 30), "capture_day"),
            date(2017, 7, 7),
        )

    def test_build_time_series_query_with_filters(self):
        sql, params = build_time_series_query(
            grain="minute",
            start_time="2017-07-07 15:30:00",
            end_time="2017-07-07 16:30:00",
            capture_day="2017-07-07",
            limit=60,
        )
        self.assertIn("FROM public.mv_ts_minute", sql)
        self.assertIn("capture_day = :capture_day", sql)
        self.assertIn("bucket_minute >= :start_time", sql)
        self.assertIn("bucket_minute < :end_time", sql)
        self.assertIn("ORDER BY bucket_minute ASC LIMIT :limit", sql)
        self.assertEqual(params["capture_day"], date(2017, 7, 7))
        self.assertEqual(params["start_time"], datetime(2017, 7, 7, 15, 30, 0))
        self.assertEqual(params["end_time"], datetime(2017, 7, 7, 16, 30, 0))
        self.assertEqual(params["limit"], 60)

    def test_build_time_series_query_rejects_inverted_range(self):
        with self.assertRaises(ValueError):
            build_time_series_query(
                grain="hour",
                start_time="2017-07-07 16:00:00",
                end_time="2017-07-07 14:00:00",
            )


if __name__ == "__main__":
    unittest.main()

