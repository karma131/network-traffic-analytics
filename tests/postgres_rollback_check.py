"""Kiểm tra an toàn cơ chế rollback của importer trên database thử nghiệm riêng.

DATABASE_URL trong .env phải trỏ tới database project ``network_traffic``; role
PostgreSQL cần có quyền CREATEDB. Script tạo ``network_traffic_test`` nếu chưa
có, khởi tạo schema và giữ lại database thử nghiệm rỗng để kiểm tra. Script từ
chối chạy nếu bảng thử nghiệm đã có dữ liệu.
"""

from __future__ import annotations

import logging
import os
import sys
import tempfile
import uuid
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from database.import_data import import_file


SOURCE_PARQUET = ROOT / "data" / "processed" / "clean_cicids2017.parquet"
SCHEMA_SQL = ROOT / "database" / "schema.sql"
TEST_DATABASE = "network_traffic_test"


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    load_dotenv(ROOT / ".env")
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("ERROR: DATABASE_URL is not configured in .env", file=sys.stderr)
        return 2
    if not SOURCE_PARQUET.is_file() or not SCHEMA_SQL.is_file():
        print("ERROR: processed Parquet or database/schema.sql is missing", file=sys.stderr)
        return 2

    project_url = make_url(database_url)
    if project_url.database != "network_traffic":
        print(
            "ERROR: DATABASE_URL must point to the project database 'network_traffic'; "
            "the script uses its credentials to create a separate test database.",
            file=sys.stderr,
        )
        return 2

    admin_url = project_url.set(database="postgres")
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT", pool_pre_ping=True)
    try:
        with admin_engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": TEST_DATABASE},
            ).scalar() is not None
            if not exists:
                conn.exec_driver_sql(f'CREATE DATABASE "{TEST_DATABASE}"')
                print(f"Created dedicated test database: {TEST_DATABASE}")
            else:
                print(f"Using existing dedicated test database: {TEST_DATABASE}")
    finally:
        admin_engine.dispose()

    test_engine = create_engine(
        project_url.set(database=TEST_DATABASE), pool_pre_ping=True
    )
    try:
        # Khởi tạo database thử nghiệm bằng cùng DDL của schema project.
        raw = test_engine.raw_connection()
        try:
            cursor = raw.cursor()
            try:
                cursor.execute(SCHEMA_SQL.read_text(encoding="utf-8"))
                raw.commit()
            finally:
                cursor.close()
        finally:
            raw.close()

        with test_engine.connect() as conn:
            existing_rows = conn.execute(
                text("SELECT COUNT(*) FROM public.traffic_flows")
            ).scalar_one()
        if existing_rows:
            print(
                f"ERROR: {TEST_DATABASE}.public.traffic_flows already contains "
                f"{existing_rows} row(s); refusing to modify it.",
                file=sys.stderr,
            )
            return 2

        parquet = pq.ParquetFile(SOURCE_PARQUET)
        first_batch = next(parquet.iter_batches(batch_size=1)).to_pandas()
        valid = first_batch.iloc[0].to_dict()
        unique_id = uuid.uuid4().hex
        valid["flow_id"] = f"rollback-check-{unique_id}"
        valid["source_file"] = f"rollback-check-{unique_id}.csv"
        invalid = dict(valid)
        invalid["source_ip"] = None
        input_frame = pd.DataFrame([valid, invalid], columns=first_batch.columns)

        with tempfile.TemporaryDirectory(prefix="traffic-rollback-") as temp_dir:
            input_path = Path(temp_dir) / "rollback_input.csv"
            input_frame.to_csv(input_path, index=False)
            try:
                # Batch size 1 bảo đảm dòng hợp lệ được ghi trước khi batch thứ hai
                # có dữ liệu không hợp lệ làm transaction phát sinh lỗi.
                import_file(test_engine, input_path, batch_size=1, dry_run=False)
            except ValueError as exc:
                if "missing required values" not in str(exc):
                    raise
                print("Observed expected importer failure on the invalid second batch.")
            else:
                print("ERROR: invalid second batch did not fail the import", file=sys.stderr)
                return 1

        with test_engine.connect() as conn:
            remaining_rows = conn.execute(
                text("SELECT COUNT(*) FROM public.traffic_flows")
            ).scalar_one()
        if remaining_rows != 0:
            print(
                f"ERROR: rollback failed; {remaining_rows} row(s) remain in test table.",
                file=sys.stderr,
            )
            return 1

        print(
            "PASS: transaction rollback verified; the first valid batch was "
            "removed after the second batch failed. Test table row count is 0."
        )
        print(f"The empty {TEST_DATABASE} database was left in place for inspection.")
        return 0
    finally:
        test_engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
