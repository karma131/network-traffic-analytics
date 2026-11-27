"""Dashboard data invariants on a tiny fixture; no full dataset or database needed."""
import json
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from dashboard import soc
from dashboard.server import COLUMNS, Filters, Store


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        rows = []
        for ts, source, dest, protocol, label, attack, fwd, bwd in [
            ("2017-07-03 09:10", "192.168.10.1", "192.168.10.2", 6, "BENIGN", 0, 100, 200),
            ("2017-07-03 11:20", "192.168.10.1", "192.168.10.3", 17, "BENIGN", 0, 20, 30),
            ("2017-07-07 13:05", "172.16.0.1", "192.168.10.50", 6, "PORTSCAN", 1, 10, 5),
            ("2017-07-07 13:55", "172.16.0.1", "192.168.10.50", 6, "PORTSCAN", 1, 15, 10),
            ("2017-07-07 14:01", "192.168.10.50", "172.16.0.1", 0, "BENIGN", 0, 5, 5),
        ]:
            row = {col: 0 for col in COLUMNS}
            row.update(timestamp=pd.Timestamp(ts), source_ip=source, destination_ip=dest,
                       source_port=40000, destination_port=80, protocol=protocol,
                       attack_type=label, label_raw=label, label_binary=attack,
                       flow_duration=100, total_fwd_packets=2, total_backward_packets=1,
                       total_length_of_fwd_packets=fwd, total_length_of_bwd_packets=bwd)
            rows.append(row)
        path = Path(cls.temp.name) / "fixture.parquet"
        pd.DataFrame(rows).to_parquet(path, index=False)
        cls.store = Store(path)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_all_grains_conserve_counts_and_bytes(self):
        for grain in ("minute", "hour", "day"):
            with self.subTest(grain=grain):
                data = self.store.analytics(Filters(), grain)
                self.assertEqual(data["totals"]["flows"], 5)
                self.assertEqual(data["totals"]["attacks"], 2)
                self.assertEqual(sum(r["flows"] for r in data["timeline"]), 5)
                self.assertEqual(sum(r["bytes"] for r in data["timeline"]), 400)
                self.assertEqual(data["totals"]["source_ips"], 3)
                self.assertEqual(sum(r["flows"] for r in data["pairs"]), 5)

    def test_date_protocol_and_label_filters_intersect(self):
        data = self.store.analytics(Filters(start="2017-07-07", end="2017-07-07", protocol="6", label="attack"), "hour")
        self.assertEqual(data["totals"]["flows"], 2)
        self.assertEqual(data["totals"]["bytes"], 40)
        self.assertEqual(data["pairs"][0]["source_ip"], "172.16.0.1")

    def test_brush_is_half_open_and_uses_dataset_clock(self):
        filters = Filters(after="2017-07-07T13:05:00", before="2017-07-07T13:55:00")
        data = self.store.analytics(filters, "hour")
        self.assertEqual(data["totals"]["flows"], 1)
        self.assertEqual(data["timeline"][0]["timestamp"], "2017-07-07T13:00:00")

    def test_ip_search_matches_both_directions_and_pair_is_directed(self):
        self.assertEqual(len(self.store.scope(Filters(ip="172.16.0.1"))), 3)
        self.assertEqual(len(self.store.scope(Filters(source="172.16.0.1", destination="192.168.10.50"))), 2)
        self.assertEqual(len(self.store.scope(Filters(source="192.168.10.50", destination="172.16.0.1"))), 1)

    def test_empty_results_are_json_safe(self):
        data = self.store.analytics(Filters(ip="does-not-exist"), "hour")
        self.assertEqual(data["totals"]["flows"], 0)
        self.assertIsNone(data["totals"]["median_duration_us"])
        self.assertEqual(data["timeline"], [])
        json.dumps(data, allow_nan=False)

    def test_flow_pagination_preserves_stable_record_ids(self):
        first = self.store.flows(Filters(label="attack"), page=1, size=1)
        second = self.store.flows(Filters(label="attack"), page=2, size=1)
        self.assertEqual(first["total"], 2)
        self.assertNotEqual(first["items"][0]["record_id"], second["items"][0]["record_id"])
        self.assertLess(first["items"][0]["timestamp"], second["items"][0]["timestamp"])

    def test_invalid_filter_inputs_are_rejected(self):
        for query in ({"protocol": ["sql"]}, {"label": ["not-a-label"]},
                      {"start": ["2017-07-07"], "end": ["2017-07-03"]},
                      {"after": ["2017-07-07T13:00:00Z"]}):
            with self.subTest(query=query), self.assertRaises(ValueError):
                Filters.parse(query, self.store.labels)

    def test_model_exports_match_counts_and_recall_for_all_models(self):
        payload = self.store.model_payload()
        json.dumps(payload, allow_nan=False)
        self.assertEqual({m["model_name"] for m in payload["models"]},
                         {"catboost", "lightgbm", "xgboost", "random_forest",
                          "logistic_regression", "isolation_forest"})
        for model in payload["models"]:
            with self.subTest(model=model["model_name"], split=model["split"]):
                counts = next(r for r in payload["confusion"]
                              if r["model"] == model["display_name"] and r["split"] == model["split"])
                self.assertEqual(sum(counts[k] for k in ("tp", "fp", "fn", "tn")),
                                 payload["test_rows"][model["split"]])
                self.assertAlmostEqual(counts["tp"] / (counts["tp"] + counts["fn"]),
                                       model["metrics"]["recall"])
                self.assertTrue(any(r["split"] == model["split"] and model["display_name"] in r
                                    for r in payload["per_attack"]))

    def test_incidents_split_on_idle_gap_and_score_severity(self):
        data = self.store.incident_list(Filters())
        self.assertEqual(data["total"], 2)
        first, second = data["items"]
        self.assertEqual((first["id"], second["id"]), ("INC-0001", "INC-0002"))
        self.assertEqual((first["flows"], second["flows"]), (1, 1))
        self.assertEqual(first["technique"], "T1046")
        self.assertEqual(first["target_ip"], "192.168.10.50")
        self.assertEqual(first["target_role"], "Web server (Ubuntu 16.04)")
        # Base PortScan severity is medium; a single flow is noise, so it drops to low.
        self.assertEqual(first["severity"], "low")
        self.assertEqual(sum(data["severity"].values()), 2)
        json.dumps(data, allow_nan=False)

    def test_severity_rules_escalate_volume_and_keep_rare_critical(self):
        self.assertEqual(soc.severity_for("HEARTBLEED", 11), "critical")
        self.assertEqual(soc.severity_for("DOS_HULK", 231_072), "critical")
        self.assertEqual(soc.severity_for("PORTSCAN", 158_930), "high")
        self.assertEqual(soc.severity_for("DDOS", 3), "medium")
        self.assertEqual(soc.severity_for("PORTSCAN", 365), "medium")
        self.assertEqual(set(soc.RULES), {k for k in soc.PLAYBOOKS})

    def test_incident_filters_follow_dates_window_label_and_ip(self):
        self.assertEqual(self.store.incident_list(Filters(start="2017-07-03", end="2017-07-06"))["total"], 0)
        self.assertEqual(self.store.incident_list(Filters(label="benign"))["total"], 0)
        self.assertEqual(self.store.incident_list(Filters(label="PORTSCAN"))["total"], 2)
        self.assertEqual(self.store.incident_list(Filters(ip="192.168.10.50"))["total"], 2)
        self.assertEqual(self.store.incident_list(Filters(ip="10.9.9.9"))["total"], 0)
        window = Filters(after="2017-07-07T13:50:00", before="2017-07-07T14:30:00")
        self.assertEqual([i["id"] for i in self.store.incident_list(window)["items"]], ["INC-0002"])

    def test_incident_detail_counts_match_flow_scope(self):
        detail = self.store.incident_detail("INC-0001")
        self.assertEqual(detail["flow_count"], 1)
        self.assertEqual(sum(r["flows"] for r in detail["timeline"]), 1)
        self.assertEqual(detail["protocols"], [{"protocol": 6, "flows": 1}])
        with self.assertRaises(KeyError):
            self.store.incident_detail("INC-9999")


if __name__ == "__main__":
    unittest.main()
