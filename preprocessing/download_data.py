#!/usr/bin/env python3
"""Download helper for CIC-IDS2017 data.

Cross-platform: chạy được trên Linux, macOS và Windows (đã test trên Linux).

Sources:

  unb       (ACTIVE)     GeneratedLabelledFlows.zip từ server chính thức UNB.
                         Trang tải yêu cầu điền form (name/email/organization),
                         nên script KHÔNG tự động hóa bước này. Script in ra
                         các bước thủ công, sau đó có thể giải nén zip đã tải
                         và verify.

  kaggle    (REFERENCE)  Bản MachineLearningCVE qua Kaggle CLI. Chỉ dùng cho
                         quick-start/đối chiếu - KHÔNG phải nguồn bàn giao.

  processed               Bản parquet đã clean, tải từ Google Drive. Đây là
                          cách nhanh nhất để có data sẵn sàng cho downstream
                          (DB / Analytics / ML / Dashboard).

Usage:

  # 1. Nhanh nhất — tải clean parquet đã xử lý sẵn (~348 MB)
  python preprocessing/download_data.py --source processed

  # 2. Nguồn chính — xem hướng dẫn tải raw từ UNB
  python preprocessing/download_data.py --source unb

  # 3. Sau khi tải GeneratedLabelledFlows.zip thủ công về máy:
  python preprocessing/download_data.py --source unb \
      --zip ~/Downloads/GeneratedLabelledFlows.zip

  # 4. Bản tham chiếu qua Kaggle CLI (cần kaggle package + ~/.kaggle/kaggle.json)
  python preprocessing/download_data.py --source kaggle

Raw-data paths (unb, kaggle) sẽ tự chạy verify_raw_files.py ở cuối, trừ khi
có --no-verify.

Lưu ý cross-platform:
  - Linux/macOS:   .venv/bin/python preprocessing/download_data.py ...
  - Windows:       .venv\\Scripts\\python.exe preprocessing\\download_data.py ...
  - Kaggle credentials:
      Linux/macOS: ~/.kaggle/kaggle.json
      Windows:     %USERPROFILE%\\.kaggle\\kaggle.json
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG = REPO / "configs" / "dataset_config.yaml"

UNB_PAGE = "https://www.unb.ca/cic/datasets/ids-2017.html"
UNB_DL = "http://cicresearch.ca/CICDataset/CIC-IDS-2017/"
UNB_ZIP = "GeneratedLabelledFlows.zip"
KAGGLE_REF = "chethuhn/network-intrusion-dataset"
PROCESSED_DRIVE_URL = "https://drive.google.com/file/d/1mo0ILiGL81iafqIkweoVsVdB4Ylc45t6/view?usp=sharing"
PROCESSED_OUT = "data/processed/clean_cicids2017.parquet"

DEFAULT_OUT = {
    "unb": "data/raw/cicids2017_trafficlabelling_v1",
    "kaggle": "data/raw/cicids2017_kaggle_v1",
    "processed": PROCESSED_OUT,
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


def _find_kaggle() -> str | None:
    """Locate the kaggle CLI.

    shutil.which() only checks PATH, which misses the binary when this script
    is run from inside a virtualenv (e.g. .venv/bin/python). Fall back to the
    directory of the current Python executable (without resolving symlinks,
    so a venv symlink to /usr/bin/python still points at .venv/bin/).

    On Windows the binary is kaggle.exe; on Linux/macOS it is kaggle.
    """
    found = shutil.which("kaggle")
    if found:
        return found
    py_bin = Path(os.path.dirname(sys.executable))
    for name in ("kaggle", "kaggle.exe"):
        candidate = py_bin / name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def download_kaggle(out_dir: Path) -> None:
    kaggle_bin = _find_kaggle()
    if kaggle_bin is None:
        print("kaggle CLI not found. Install + configure once:")
        print("  .venv/bin/pip install kaggle")
        print("  # kaggle.com -> Account -> Create New API Token -> save as ~/.kaggle/kaggle.json")
        print("  # then re-run:  python preprocessing/download_data.py --source kaggle")
        sys.exit(1)
    tmp = out_dir.parent / "_kaggle_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    print(f"Downloading Kaggle reference dataset {KAGGLE_REF} ...")
    subprocess.run(
        [kaggle_bin, "datasets", "download", "-d", KAGGLE_REF, "-p", str(tmp)],
        check=True,
    )
    zips = list(tmp.glob("*.zip"))
    if not zips:
        sys.exit(f"ERROR: no zip found in {tmp} after download.")
    extract_zip(zips[0], out_dir)
    shutil.rmtree(tmp, ignore_errors=True)


def google_drive_file_id(url_or_id: str) -> str:
    if re.fullmatch(r"[-\w]{20,}", url_or_id):
        return url_or_id

    parsed = urllib.parse.urlparse(url_or_id)
    match = re.search(r"/file/d/([^/]+)", parsed.path)
    if match:
        return match.group(1)

    query = urllib.parse.parse_qs(parsed.query)
    if query.get("id"):
        return query["id"][0]

    sys.exit(f"ERROR: could not parse Google Drive file id from: {url_or_id}")


def _drive_confirm_params(response, html: bytes) -> dict[str, str] | None:
    """Extract confirm + uuid from the Google Drive virus-scan warning page.

    Large files trigger an HTML interstitial with a form like:
        <input type="hidden" name="id" value="...">
        <input type="hidden" name="export" value="download">
        <input type="hidden" name="confirm" value="t">
        <input type="hidden" name="uuid" value="...">
    Returns a dict with at least {"confirm": "t", "uuid": "..."}, or None if
    the page doesn't look like a Drive download interstitial.
    """
    for name, value in response.headers.items():
        if name.lower() == "set-cookie":
            match = re.search(r"download_warning[^=]*=([^;]+)", value)
            if match:
                return {"confirm": match.group(1)}

    text = html.decode("utf-8", errors="ignore")

    # Newer Drive pages: hidden form inputs with quoted values.
    def _hidden(name: str) -> str | None:
        m = re.search(
            rf'name="{re.escape(name)}"\s+value="([^"]*)"', text
        )
        return m.group(1) if m else None

    confirm = _hidden("confirm")
    uuid = _hidden("uuid")
    if confirm and uuid:
        return {"confirm": confirm, "uuid": uuid}

    # Older Drive pages: bare confirm=TOKEN in a script/URL.
    match = re.search(r"confirm=([0-9A-Za-z_\-]+)", text)
    if match:
        return {"confirm": match.group(1)}

    return None


def _open_drive_download(file_id: str):
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
    url = f"https://drive.google.com/uc?export=download&id={file_id}"
    response = opener.open(url)

    content_type = response.headers.get("Content-Type", "")
    content_disposition = response.headers.get("Content-Disposition", "")
    if content_disposition or "text/html" not in content_type:
        return response

    html = response.read()
    params = _drive_confirm_params(response, html)
    if not params:
        sys.exit(
            "ERROR: Google Drive did not return a downloadable file. "
            "Make sure the file is shared with 'Anyone with the link'."
        )

    # Newer Drive pages serve the file from drive.usercontent.google.com and
    # require both confirm and uuid. Older pages accept just confirm on the
    # drive.google.com/uc endpoint.
    if "uuid" in params:
        confirm_url = (
            "https://drive.usercontent.google.com/download?"
            + urllib.parse.urlencode(
                {"id": file_id, "export": "download", **params}
            )
        )
    else:
        confirm_url = (
            "https://drive.google.com/uc?"
            + urllib.parse.urlencode(
                {"export": "download", "id": file_id, **params}
            )
        )
    return opener.open(confirm_url)


def verify_parquet(path: Path) -> None:
    if not path.exists():
        sys.exit(f"ERROR: processed file not found: {path}")
    if path.stat().st_size < 8:
        sys.exit(f"ERROR: processed file is too small to be a parquet file: {path}")

    with open(path, "rb") as f:
        head = f.read(4)
        f.seek(-4, 2)
        tail = f.read(4)
    if head != b"PAR1" or tail != b"PAR1":
        sys.exit(f"ERROR: downloaded file does not look like a parquet file: {path}")

    size_mb = path.stat().st_size / (1024 * 1024)
    print(f"Verified parquet file: {path} ({size_mb:.1f} MiB)")


def download_processed(out_file: Path, drive_url: str) -> None:
    file_id = google_drive_file_id(drive_url)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    tmp_file = out_file.with_suffix(out_file.suffix + ".part")

    print(f"Downloading processed parquet from Google Drive -> {out_file} ...")
    response = _open_drive_download(file_id)
    total = int(response.headers.get("Content-Length", "0") or 0)
    copied = 0
    next_report = 50 * 1024 * 1024

    with response, open(tmp_file, "wb") as dst:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            dst.write(chunk)
            copied += len(chunk)
            if copied >= next_report:
                if total:
                    pct = copied / total * 100
                    print(f"  downloaded: {copied / (1024 * 1024):.0f} MiB ({pct:.1f}%)")
                else:
                    print(f"  downloaded: {copied / (1024 * 1024):.0f} MiB")
                next_report += 50 * 1024 * 1024

    tmp_file.replace(out_file)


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
    ap.add_argument("--source", choices=["unb", "kaggle", "processed"], default="unb")
    ap.add_argument("--zip", default=None,
                    help="(unb) path to the downloaded GeneratedLabelledFlows.zip")
    ap.add_argument("--drive-url", default=PROCESSED_DRIVE_URL,
                    help="(processed) Google Drive share URL or file id")
    ap.add_argument("--out", default=None,
                    help="target raw directory, or target parquet path for --source processed")
    ap.add_argument("--no-verify", action="store_true")
    args = ap.parse_args()

    out_path = Path(args.out or DEFAULT_OUT[args.source]).expanduser().resolve()

    if args.source == "unb":
        if args.zip is None:
            print_unb_steps()
            print(f"Target directory when done: {out_path}")
            return
        extract_zip(Path(args.zip).expanduser().resolve(), out_path)
        variant = "trafficlabelling"
    elif args.source == "kaggle":
        download_kaggle(out_path)
        variant = "machinelearning"
    else:
        download_processed(out_path, args.drive_url)
        if not args.no_verify:
            verify_parquet(out_path)
        return

    if not args.no_verify:
        run_verify(out_path, variant)


if __name__ == "__main__":
    main()
