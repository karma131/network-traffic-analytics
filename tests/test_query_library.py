"""Unit test cho thư viện truy vấn cơ bản (database/query_library.py — Task 9)."""

import re
import unittest
from unittest.mock import MagicMock

from database.query_library import (
    OUTPUT_SCHEMAS,
    PARAMETERIZED_LIMIT_QUERIES,
    QUERIES,
    VALID_ATTACK_TYPES,
    execute_named_query,
    validate_limit,
)


def extract_select_aliases(sql: str) -> tuple[str, ...]:
    """Trích xuất danh sách tên cột/alias ở mệnh đề SELECT cấp cao nhất."""
    body = sql.strip()
    select_match = re.search(r"^\s*SELECT\s+(.*?)\s+FROM\s+public\.traffic_flows", body, re.DOTALL | re.IGNORECASE)
    if not select_match:
        raise ValueError(f"Could not parse SELECT clause from SQL: {sql[:80]!r}")
    select_clause = select_match.group(1)

    # Tách các biểu thức theo dấu phẩy ở độ sâu ngoặc bằng 0
    items: list[str] = []
    current: list[str] = []
    depth = 0
    for ch in select_clause:
        if ch == "(":
            depth += 1
            current.append(ch)
        elif ch == ")":
            depth -= 1
            current.append(ch)
        elif ch == "," and depth == 0:
            items.append("".join(current).strip())
            current = []
        else:
            current.append(ch)
    if current:
        items.append("".join(current).strip())

    aliases: list[str] = []
    for item in items:
        as_match = re.search(r"\bAS\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*$", item, re.IGNORECASE)
        if as_match:
            aliases.append(as_match.group(1))
        else:
            aliases.append(item.strip())
    return tuple(aliases)


class QueryLibraryTests(unittest.TestCase):
    def test_queries_and_output_schemas_have_identical_keys(self):
        self.assertEqual(set(QUERIES.keys()), set(OUTPUT_SCHEMAS.keys()))

    def test_select_aliases_match_output_schema_contract(self):
        for name, sql in QUERIES.items():
            with self.subTest(query=name):
                aliases = extract_select_aliases(sql)
                self.assertEqual(aliases, OUTPUT_SCHEMAS[name])

    def test_valid_attack_types_has_15_classes(self):
        self.assertEqual(len(VALID_ATTACK_TYPES), 15)
        self.assertIn("BENIGN", VALID_ATTACK_TYPES)
        self.assertIn("DDOS", VALID_ATTACK_TYPES)

    def test_validate_limit_accepts_valid_integers(self):
        self.assertEqual(validate_limit(1), 1)
        self.assertEqual(validate_limit(20), 20)
        self.assertEqual(validate_limit(10000), 10000)

    def test_validate_limit_rejects_invalid_values(self):
        for bad in (0, -1, 10001, True, False, "20", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_limit(bad)  # type: ignore[arg-type]

    def test_execute_named_query_unknown_name_raises_key_error(self):
        engine = MagicMock()
        with self.assertRaises(KeyError):
            execute_named_query(engine, "non_existent_query")

    def test_execute_named_query_checks_output_schema(self):
        for query_name in PARAMETERIZED_LIMIT_QUERIES:
            self.assertIn(":limit", QUERIES[query_name])

        expected_cols = OUTPUT_SCHEMAS["binary_label_summary"]
        mock_result = MagicMock()
        mock_result.keys.return_value = list(expected_cols)
        mock_result.fetchall.return_value = [
            (0, "BENIGN", 2272895, 80.30, 1000, 50000, 120.5, 1000.0, 10.0),
            (1, "ATTACK", 557645, 19.70, 500, 25000, 240.0, 2000.0, 20.0),
        ]

        mock_conn = MagicMock()
        mock_conn.execute.return_value = mock_result
        mock_engine = MagicMock()
        mock_engine.connect.return_value.__enter__.return_value = mock_conn

        df = execute_named_query(mock_engine, "binary_label_summary")
        self.assertEqual(tuple(df.columns), expected_cols)
        self.assertEqual(len(df), 2)


if __name__ == "__main__":
    unittest.main()

