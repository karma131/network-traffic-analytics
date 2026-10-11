#!/usr/bin/env python3
"""Verify raw CIC-IDS2017 files after download.

Checks (Task 1 checklist B & C):
  - expected files exist, non-empty, sizes
  - header readable, delimiter, column count per file
  - schema consistency across files
  - presence of key fields (Label, timestamp, IP, port, protocol)

Usage:
  python preprocessing/verify_raw_files.py --input data/raw/cicids2017_trafficlabelling_v1
  python preprocessing/verify_raw_files.py --input ... --rows   # also count rows
  python preprocessing/verify_raw_files.py --input ... --variant machinelearning
  python preprocessing/verify_raw_files.py --input ... --json reports/raw_file_verification.json
"""

import argparse
import csv
import json
import os
import sys
from datetime import date

ACTIVE_VARIANT = "trafficlabelling"

EXPECTED_VARIANTS = {
    # ACTIVE source: UNB GeneratedLabelledFlows / TrafficLabelling
    # 85 cols incl. Flow ID, Src/Dst IP, Src Port, Protocol, Timestamp
    "trafficlabelling": [
        "Monday-WorkingHours.pcap_ISCX.csv",
        "Tuesday-WorkingHours.pcap_ISCX.csv",
        "Wednesday-workingHours.pcap_ISCX.csv",
        "Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv",
        "Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv",
        "Friday-WorkingHours-Morning.pcap_ISCX.csv",
        "Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv",
        "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv",
    ],
    # Reference copy: Kaggle MachineLearningCVE (79 cols, no timestamp/IP/protocol)
    "machinelearning": [
        "Monday-WorkingHours.pcap_ISCX.csv",
        "Tuesday-WorkingHours.pcap_ISCX.csv",
        "Wednesday-workingHours.pcap_ISCX.csv",
        "Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv",
        "Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv",
        "Friday-WorkingHours-Morning.pcap_ISCX.csv",
        "Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv",
        "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv",
    ],
}

KEY_FIELDS = {
    "label": ["label"],
    "flow_id": ["flow id", "flow_id"],
    "timestamp": ["timestamp", "time", "date", "flow_start"],
    "src_ip": ["source ip", "src ip", "src_ip", "source_ip"],
    "dst_ip": ["destination ip", "dst ip", "dst_ip", "destination_ip"],
    "src_port": ["source port", "src port", "src_port", "source_port"],
    "dst_port": ["destination port", "dst port", "dst_port", "destination_port"],
    "protocol": ["protocol"],
    "flow_duration": ["flow duration", "flow_duration"],
    "flow_bytes_s": ["flow bytes/s", "flow_bytes_s"],
    "flow_packets_s": ["flow packets/s", "flow_packets_s"],
}


def load_expected_from_config(config_path, variant):
    """Read expected file list from configs/dataset_config.yaml for a variant."""
    try:
        import yaml
    except ImportError:
        return None
    if not os.path.exists(config_path):
        return None
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        if variant == ACTIVE_VARIANT:
            files = cfg["raw_version"]["expected_files"]
        else:
            files = cfg["reference_versions"][f"{variant}_cicids2017"].get(
                "expected_files"
            )
        return [str(x) for x in files] if files else None
    except (KeyError, TypeError, Exception):
        return None


def read_header(path):
    """Return (header_list, encoding, delimiter) or (None, err_encoding, None)."""
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            with open(path, "r", encoding=enc, newline="") as f:
                first = f.readline()
                if not first.strip():
                    return None, enc, None
                sample = first if first.endswith("\n") else first + "\n"
                try:
                    dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
                    delim = dialect.delimiter
                except csv.Error:
                    delim = ","
                header = [c.strip() for c in next(csv.reader([sample], delimiter=delim))]
                return header, enc, delim
        except UnicodeDecodeError:
            continue
    return None, "undecodable", None


def count_rows(path):
    """Fast line count (minus header)."""
    n = -1
    with open(path, "rb") as f:
        for _ in f:
            n += 1
    return n


def check_key_fields(header_lower):
    """Map logical field -> matched raw column(s)."""
    found = {}
    for logical, aliases in KEY_FIELDS.items():
        matches = [c for c in header_lower if c in aliases]
        found[logical] = matches[0] if matches else None
    return found


def main():
    ap = argparse.ArgumentParser(description="Verify raw CIC-IDS2017 download")
    ap.add_argument("--input", required=True, help="raw data directory")
    ap.add_argument("--variant", default=ACTIVE_VARIANT,
                    choices=sorted(EXPECTED_VARIANTS),
                    help="dataset variant to verify against")
    ap.add_argument("--rows", action="store_true", help="count rows per file (slower)")
    ap.add_argument("--json", default=None, help="also write JSON report")
    args = ap.parse_args()

    raw_dir = args.input
    config_expected = load_expected_from_config(
        os.path.join(os.path.dirname(__file__), "..", "configs", "dataset_config.yaml"),
        args.variant,
    )
    expected = config_expected or EXPECTED_VARIANTS[args.variant]

    result = {
        "checked_on": str(date.today()),
        "input_dir": raw_dir,
        "variant": args.variant,
        "expected_files": len(expected),
        "files": [],
        "missing": [],
        "schema_consistent": None,
        "key_fields": {},
    }

    headers = {}
    print(f"Verifying raw files in: {raw_dir}\n")

    for name in expected:
        path = os.path.join(raw_dir, name)
        entry = {"file": name}
        if not os.path.exists(path):
            entry["status"] = "MISSING"
            result["missing"].append(name)
            result["files"].append(entry)
            print(f"  [MISSING] {name}")
            continue
        size = os.path.getsize(path)
        entry["size_bytes"] = size
        entry["size_mb"] = round(size / (1024 * 1024), 1)
        if size == 0:
            entry["status"] = "EMPTY"
            print(f"  [EMPTY]   {name} (0 bytes)")
            result["files"].append(entry)
            continue
        header, enc, delim = read_header(path)
        if header is None:
            entry["status"] = "UNREADABLE"
            print(f"  [ERROR]   {name}: cannot read header")
            result["files"].append(entry)
            continue
        entry["status"] = "OK"
        entry["encoding"] = enc
        entry["delimiter"] = repr(delim)
        entry["n_columns"] = len(header)
        entry["raw_header"] = header
        entry["untrimmed_column_names"] = sum(
            1 for c in read_first_line(path) if c != c.strip()
        )
        if args.rows:
            entry["n_rows"] = count_rows(path)
        headers[name] = [h.lower() for h in header]
        rows_info = f", rows={entry.get('n_rows', '?')}" if args.rows else ""
        print(
            f"  [OK]      {name}: {entry['size_mb']} MB, "
            f"{entry['n_columns']} cols, enc={enc}, delim={repr(delim)}{rows_info}"
        )
        result["files"].append(entry)

    # schema consistency
    ok_headers = {k: v for k, v in headers.items()}
    if len(ok_headers) >= 2:
        ref_name, ref = next(iter(ok_headers.items()))
        diffs = {
            k: v for k, v in ok_headers.items() if v != ref
        }
        result["schema_consistent"] = len(diffs) == 0
        result["schema_reference_file"] = ref_name
        result["schema_differing_files"] = list(diffs.keys())
        if diffs:
            print(f"\n  Schema differs between files: {list(diffs.keys())} (ref: {ref_name})")
        else:
            print(f"\n  All {len(ok_headers)} readable files share the same schema.")

    # key field presence
    if ok_headers:
        merged = set().union(*ok_headers.values())
        ref = next(iter(ok_headers.values()))
        result["key_fields"] = check_key_fields(ref)
        print("\n  Key field availability (from reference file):")
        for logical, col in result["key_fields"].items():
            mark = "YES" if col else "NO "
            print(f"    [{mark}] {logical:<15} -> {col}")

    n_ok = sum(1 for f in result["files"] if f.get("status") == "OK")
    total_mb = sum(f.get("size_mb", 0) for f in result["files"])
    result["files_ok"] = n_ok
    result["total_size_mb"] = round(total_mb, 1)

    print(f"\nSummary: {n_ok}/{len(expected)} files OK, total {total_mb:.1f} MB")
    if result["missing"]:
        print(f"Missing files: {result['missing']}")
    status = "PASS" if n_ok == len(expected) else "FAIL"
    result["overall"] = status
    print(f"Overall: {status}")

    # markdown report (per-variant filename to avoid overwriting)
    md_path = os.path.join(
        os.path.dirname(__file__), "..", "reports", f"raw_file_verification_{args.variant}.md"
    )
    os.makedirs(os.path.dirname(md_path), exist_ok=True)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(f"# Raw File Verification — {result['checked_on']}\n\n")
        f.write(f"- Input: `{raw_dir}`\n- Files OK: {n_ok}/{len(expected)}\n")
        f.write(f"- Total size: {total_mb:.1f} MB\n- Overall: **{status}**\n\n")
        f.write("| File | Status | Size (MB) | Cols | Encoding | Delimiter | Rows |\n|---|---|---:|---:|---|---|---:|\n")
        for e in result["files"]:
            f.write(
                f"| {e['file']} | {e.get('status')} | {e.get('size_mb', '-')} | "
                f"{e.get('n_columns', '-')} | {e.get('encoding', '-')} | "
                f"{e.get('delimiter', '-')} | {e.get('n_rows', '-')} |\n"
            )
        f.write("\n## Key fields\n\n")
        for logical, col in result["key_fields"].items():
            f.write(f"- `{logical}`: {'present as `' + col + '`' if col else '**NOT FOUND**'}\n")
        f.write(f"\n## Schema consistency\n\n- Consistent: {result['schema_consistent']}\n")
        if result.get("schema_differing_files"):
            f.write(f"- Differing files: {result['schema_differing_files']}\n")
    print(f"Markdown report: {os.path.relpath(md_path)}")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"JSON report:     {args.json}")

    sys.exit(0 if status == "PASS" else 1)


def read_first_line(path):
    with open(path, "r", encoding="utf-8", errors="replace", newline="") as f:
        return next(csv.reader([f.readline()], delimiter=","))


if __name__ == "__main__":
    main()
