"""Unit test cho phần logic EDA (eda/data.py & eda/trend_flow_anomaly.py) — không cần PostgreSQL."""

from decimal import Decimal
import unittest

import pandas as pd

from eda.data import ATTACK_FAMILY, FAMILY_ORDER, coerce_decimals, rollup_cube
from eda.plots import FAMILY_COLORS, FAMILY_COLORS_DARK, fmt_count
from eda.trend_flow_anomaly import (
    UNB_SCHEDULE,
    reverse_flow_evidence,
    schedule_table,
    threshold_sensitivity,
    window_compliance,
)


class TestDataHelpers(unittest.TestCase):
    def test_coerce_decimals_only_touches_decimal_columns(self):
        df = pd.DataFrame({"ratio": [Decimal("1.50"), None], "label": ["a", "b"], "n": [1, 2]})
        out = coerce_decimals(df)
        self.assertEqual(out["ratio"].dtype, "float64")
        self.assertEqual(out["ratio"].iloc[0], 1.5)
        self.assertEqual(out["label"].dtype, object)

    def test_every_attack_type_maps_to_a_colored_family(self):
        self.assertEqual(len(ATTACK_FAMILY), 15)
        self.assertEqual(set(ATTACK_FAMILY.values()), set(FAMILY_ORDER))
        self.assertEqual(set(FAMILY_ORDER), set(FAMILY_COLORS))
        self.assertEqual(set(FAMILY_ORDER), set(FAMILY_COLORS_DARK))

    def test_fmt_count(self):
        self.assertEqual(fmt_count(2830540), "2.83M")
        self.assertEqual(fmt_count(10293), "10.3K")
        self.assertEqual(fmt_count(36), "36")


class TestRollupCube(unittest.TestCase):
    def test_recomputes_ratio_and_drops_non_additive_columns(self):
        additive = {"fwd_packets": 1, "bwd_packets": 1, "total_packets": 2, "fwd_bytes": 1, "bwd_bytes": 1,
                    "total_bytes": 2, "total_syn_flags": 0, "total_ack_flags": 0, "total_psh_flags": 0,
                    "total_rst_flags": 0, "total_fin_flags": 0}
        cube = pd.DataFrame([
            {"capture_day": "2017-07-07", "label_binary": 0, "flow_count": 30, "unique_source_ips": 5, **additive},
            {"capture_day": "2017-07-07", "label_binary": 1, "flow_count": 10, "unique_source_ips": 5, **additive},
        ])
        row = rollup_cube(cube, ["capture_day"]).iloc[0]
        self.assertEqual(row["flow_count"], 40)
        self.assertEqual(row["benign_flow_count"], 30)
        self.assertEqual(row["attack_flow_count"], 10)
        self.assertEqual(row["attack_ratio_pct"], 25.0)
        self.assertNotIn("unique_source_ips", row.index)


class TestSchedule(unittest.TestCase):
    def test_schedule_covers_all_14_attack_types(self):
        attacks = {name for name in ATTACK_FAMILY if name != "BENIGN"}
        self.assertEqual({row[0] for row in UNB_SCHEDULE}, attacks)

    def test_schedule_windows_are_ordered(self):
        table = schedule_table()
        self.assertTrue((table["start_ts"] < table["end_ts"]).all())

    def test_window_compliance_counts_flows_outside_tolerance(self):
        attacks = pd.DataFrame({
            "attack_type": ["DDOS"] * 4,
            "timestamp": pd.to_datetime([
                "2017-07-07 15:54:00",  # đúng biên dưới sau khi nới 2 phút
                "2017-07-07 16:00:00",
                "2017-07-07 16:18:00",  # đúng biên trên sau khi nới 2 phút
                "2017-07-07 16:19:00",  # ngoài lịch
            ]),
        })
        row = window_compliance(attacks, schedule_table()).iloc[0]
        self.assertEqual(row["outside_flows"], 1)
        self.assertEqual(row["in_window_pct"], 75.0)


class TestVolumeThreshold(unittest.TestCase):
    def test_sensitivity_separates_attack_and_quiet_minutes(self):
        monday = pd.Series([10, 20, 100])
        evaluated = pd.DataFrame({
            "bucket_minute": pd.to_datetime(["2017-07-05 10:00", "2017-07-06 15:00", "2017-07-06 16:00"]),
            "capture_day": ["2017-07-05", "2017-07-06", "2017-07-06"],
            "flow_count": [500, 500, 50],
            "attack_flow_count": [400, 0, 0],
        })
        row = threshold_sensitivity(monday, evaluated).set_index("nguong").loc["Max Thứ 2 (dùng chính)"]
        self.assertEqual(row["phut_vuot_nguong"], 2)
        self.assertEqual(row["phut_co_attack"], 1)
        self.assertEqual(row["phut_khong_attack"], 1)
        self.assertEqual(row["trong_do_thu5_15h"], 1)
        self.assertEqual(row["ty_le_phut_attack_bat_duoc_pct"], 100.0)


class TestReverseFlows(unittest.TestCase):
    def test_only_benign_flows_from_victims_to_firewall_are_counted(self):
        flows = pd.DataFrame({
            "timestamp": pd.to_datetime(["2017-07-07 16:00"] * 4 + ["2017-07-07 12:00"]),
            "capture_day": ["2017-07-07"] * 5,
            "source_ip": ["192.168.10.50", "172.16.0.1", "192.168.10.3", "192.168.10.50", "192.168.10.51"],
            "destination_ip": ["172.16.0.1", "192.168.10.50", "172.16.0.1", "172.16.0.1", "172.16.0.1"],
            "source_port": [80, 50000, 53, 80, 444],
            "attack_type": ["BENIGN", "DDOS", "BENIGN", "DDOS", "BENIGN"],
            "label_binary": [0, 1, 0, 1, 0],
        })
        series, by_day, facts = reverse_flow_evidence(flows, schedule_table())
        self.assertEqual(facts["flows"], 2)
        self.assertEqual(facts["inside_attack_schedule"], 1)
        self.assertEqual(facts["from_source_port_80"], 1)
        self.assertEqual(int(by_day["flows"].sum()), 2)
        self.assertEqual(len(series), 121)  # đủ mọi phút 15:00–17:00, phút trống giữ NaN


if __name__ == "__main__":
    unittest.main()
