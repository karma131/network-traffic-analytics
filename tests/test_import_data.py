"""Unit test cho kiểm tra đầu vào và hàm idempotency của importer database."""

import unittest

import pandas as pd

from database.import_data import prepare_records


class PrepareRecordsTests(unittest.TestCase):
    def setUp(self):
        self.columns = [
            "flow_id",
            "source_ip",
            "source_port",
            "destination_ip",
            "destination_port",
            "protocol",
            "timestamp",
            "flow_duration",
            "label_raw",
            "source_file",
            "capture_day",
            "attack_type",
            "label_binary",
        ]
        self.row = {
            "flow_id": "src-dst-1234-80-6",
            "source_ip": "192.168.10.2",
            "source_port": 1234,
            "destination_ip": "192.168.10.5",
            "destination_port": 80,
            "protocol": 6,
            "timestamp": pd.Timestamp("2017-07-03 08:55:58"),
            "flow_duration": 123.5,
            "label_raw": "BENIGN",
            "source_file": "Monday-WorkingHours.pcap_ISCX.csv",
            "capture_day": "2017-07-03",
            "attack_type": "BENIGN",
            "label_binary": 0,
        }

    def test_prepares_record_and_hash(self):
        frame = pd.DataFrame([self.row], columns=self.columns)
        records, invalid = prepare_records(frame, self.columns)

        self.assertEqual(invalid, 0)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["source_ip"], "192.168.10.2")
        self.assertEqual(records[0]["flow_duration"], 123.5)
        self.assertRegex(records[0]["record_hash"], r"^[0-9a-f]{64}$")

    def test_same_row_has_same_hash(self):
        frame = pd.DataFrame([self.row, self.row], columns=self.columns)
        records, invalid = prepare_records(frame, self.columns)

        self.assertEqual(invalid, 0)
        self.assertEqual(records[0]["record_hash"], records[1]["record_hash"])

    def test_changed_row_has_different_hash(self):
        changed = dict(self.row, source_port=1235)
        frame = pd.DataFrame([self.row, changed], columns=self.columns)
        records, invalid = prepare_records(frame, self.columns)

        self.assertEqual(invalid, 0)
        self.assertNotEqual(records[0]["record_hash"], records[1]["record_hash"])

    def test_missing_required_value_is_counted_invalid(self):
        row = dict(self.row, source_ip=None)
        records, invalid = prepare_records(pd.DataFrame([row]), self.columns)

        self.assertEqual(records, [])
        self.assertEqual(invalid, 1)

    def test_missing_column_is_rejected(self):
        frame = pd.DataFrame([{k: v for k, v in self.row.items() if k != "protocol"}])

        with self.assertRaisesRegex(ValueError, "missing columns: protocol"):
            prepare_records(frame, self.columns)

    def test_unexpected_column_is_rejected(self):
        row = dict(self.row, unexpected_feature=1)

        with self.assertRaisesRegex(ValueError, "unexpected columns: unexpected_feature"):
            prepare_records(pd.DataFrame([row]), self.columns)


if __name__ == "__main__":
    unittest.main()
