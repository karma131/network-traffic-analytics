#!/usr/bin/env python3
"""Download helper for CIC-IDS2017 raw data.

Two sources:

  unb    (ACTIVE)  GeneratedLabelledFlows.zip from the official UNB server.
                   The download page requires a short form (name/email/organization),
                   so this script does NOT automate the form. It prints the manual
                   steps, then can extract the downloaded zip and verify it.

  kaggle (REFERENCE) MachineLearningCVE copy via the Kaggle CLI. Used for the
                   quick-start reference copy only - NOT the deliverable source.

Usage:
  # Show manual steps for the official UNB download
  python preprocessing/download_data.py --source unb

  # After downloading GeneratedLabelledFlows.zip manually:
  python preprocessing/download_data.py --source unb --zip ~/Downloads/GeneratedLabelledFlows.zip

  # Reference copy via Kaggle CLI (needs kaggle package + ~/.kaggle/kaggle.json)
  python preprocessing/download_data.py --source kaggle

Both paths end with a verification run (verify_raw_files.py) unless --no-verify.
"""

import argparse
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG = REPO / "configs" / "dataset_config.yaml"

UNB_PAGE = "https://www.unb.ca/cic/datasets/ids-2017.html"
UNB_DL = "http://cicresearch.ca/CICDataset/CIC-IDS-2017/"
UNB_ZIP = "GeneratedLabelledFlows.zip"
KAGGLE_REF = "chethuhn/network-intrusion-dataset"

DEFAULT_OUT = {
    "unb": "data/raw/cicids2017_trafficlabelling_v1",
    "kaggle": "data/raw/cicids2017_kaggle_v1",
}


def print_unb_steps():
    print("Manual download steps (ACTIVE source - TrafficLabelling variant):")
    print(f"  1. Open the dataset page:  {UNB_PAGE}")
    print(f"  2. Click 'Download this dataset' -> {UNB_DL}")
    print("  3. Fill the short form (name / email / organization / job title / country).")
    print(f"  4. Download:  {UNB_ZIP}  (~1.2 GB)")
    print("  5. Run this script again with --zip <path-to-downloaded-zip>")
    print()


def extract_zip(zip_path: Path, out_dir: Path) -> None:
    if not zip_path.exists():
        sys.exit(f"ERROR: zip not found: {zip_path}")
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"Extracting {zip_path.name} -> {out_dir} ...")
    with zipfile.ZipFile(zip_path) as z:
        members = z.namelist()
        csvs = [m for m in members if m.lower().endswith(".csv")]
        if not csvs:
            sys.exit("ERROR: no CSV files found inside the zip.")
        for m in members:
            if m.endswith("/"):
                continue
            target_name = Path(m).name
            if not target_name.lower().endswith(".csv"):
                continue  # skip readme/logs inside zip
            with z.open(m) as src, open(out_dir / target_name, "wb") as dst:
                shutil.copyfileobj(src, dst)
            print(f"  extracted: {target_name}")


def download_kaggle(out_dir: Path) -> None:
    if shutil.which("kaggle") is None:
        print("kaggle CLI not found. Install + configure once:")
        print("  .venv/bin/pip install kaggle")
        print("  # kaggle.com -> Account -> Create New API Token -> save as ~/.kaggle/kaggle.json")
        print("  # then re-run:  python preprocessing/download_data.py --source kaggle")
        sys.exit(1)
    tmp = out_dir.parent / "_kaggle_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    print(f"Downloading Kaggle reference dataset {KAGGLE_REF} ...")
    subprocess.run(
        ["kaggle", "datasets", "download", "-d", KAGGLE_REF, "-p", str(tmp)],
        check=True,
    )
    zips = list(tmp.glob("*.zip"))
    if not zips:
        sys.exit(f"ERROR: no zip found in {tmp} after download.")
    extract_zip(zips[0], out_dir)
    shutil.rmtree(tmp, ignore_errors=True)


def run_verify(out_dir: Path, variant: str) -> None:
    script = Path(__file__).resolve().parent / "verify_raw_files.py"
    print("\nRunning verification ...")
    ret = subprocess.run(
        [sys.executable, str(script), "--variant", variant, "--input", str(out_dir)]
    )
    sys.exit(ret.returncode)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=["unb", "kaggle"], default="unb")
    ap.add_argument("--zip", default=None,
                    help="(unb) path to the downloaded GeneratedLabelledFlows.zip")
    ap.add_argument("--out", default=None, help="target raw directory")
    ap.add_argument("--no-verify", action="store_true")
    args = ap.parse_args()

    out_dir = Path(args.out or DEFAULT_OUT[args.source]).resolve()

    if args.source == "unb":
        if args.zip is None:
            print_unb_steps()
            print(f"Target directory when done: {out_dir}")
            return
        extract_zip(Path(args.zip).expanduser().resolve(), out_dir)
        variant = "trafficlabelling"
    else:
        download_kaggle(out_dir)
        variant = "machinelearning"

    if not args.no_verify:
        run_verify(out_dir, variant)


if __name__ == "__main__":
    main()
