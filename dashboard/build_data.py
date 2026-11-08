"""Build a small, offline dashboard snapshot from the project's source of truth."""
from pathlib import Path
import json

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent


def main():
    columns = ["timestamp", "protocol", "attack_type", "label_binary", "source_ip",
               "destination_ip", "destination_port", "flow_duration",
               "total_fwd_packets", "total_backward_packets",
               "total_length_of_fwd_packets", "total_length_of_bwd_packets"]
    df = pd.read_parquet(ROOT / "data/processed/clean_cicids2017.parquet", columns=columns)
    df["day"] = df.timestamp.dt.strftime("%Y-%m-%d")
    df["hour"] = df.timestamp.dt.hour
    df["packets"] = df.total_fwd_packets + df.total_backward_packets
    df["bytes"] = df.total_length_of_fwd_packets + df.total_length_of_bwd_packets
    groups = df.groupby(["day", "protocol", "hour", "attack_type"], observed=True).agg(
        flows=("label_binary", "size"), attacks=("label_binary", "sum"),
        packets=("packets", "sum"), bytes=("bytes", "sum")).reset_index()
    # Ranking is calculated within each filter scope, rather than merging truncated top lists.
    sources = []
    networks = []
    for day in ["all", *sorted(df.day.unique())]:
        for protocol in ["all", *sorted(map(str, df.protocol.unique()))]:
            scope = df if day == "all" else df[df.day == day]
            if protocol != "all":
                scope = scope[scope.protocol.astype(str) == protocol]
            top = scope.groupby("source_ip").agg(flows=("label_binary", "size"), attacks=("label_binary", "sum"))
            top = top.sort_values("flows", ascending=False).head(8).reset_index()
            sources.append({"day": day, "protocol": protocol, "rows": json.loads(top.to_json(orient="records"))})
            pairs = scope.groupby(["source_ip", "destination_ip"]).agg(flows=("label_binary", "size"), attacks=("label_binary", "sum"))
            pairs = pairs.sort_values("flows", ascending=False).head(20).reset_index()
            networks.append({"day": day, "protocol": protocol, "edges": json.loads(pairs.to_json(orient="records"))})
    sample = df.sort_values("timestamp").groupby(["day", "protocol", "attack_type"], observed=True).head(2)
    sample = sample[["timestamp", "day", "protocol", "source_ip", "destination_ip", "destination_port", "attack_type", "bytes"]].copy()
    sample["timestamp"] = sample.timestamp.dt.strftime("%Y-%m-%d %H:%M:%S")
    registry = json.loads((ROOT / "model_cicd_2017/registry.json").read_text(encoding="utf-8"))
    payload = {
        "source": "clean_cicids2017.parquet", "rows": len(df), "columns": 89,
        "days": sorted(df.day.unique()), "groups": json.loads(groups.to_json(orient="records")),
        "sources": sources, "networks": networks, "samples": json.loads(sample.to_json(orient="records")),
        "models": registry["models"], "model_generated_at": registry["generated_at"],
    }
    (OUT / "data.js").write_text("window.TRAFFIC_DATA=" + json.dumps(payload, ensure_ascii=False, allow_nan=False) + ";\n", encoding="utf-8")
    print(f"Dashboard snapshot: {len(df):,} flows; {len(groups):,} aggregate groups")


if __name__ == "__main__":
    main()
