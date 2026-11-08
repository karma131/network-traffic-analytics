"""Read-only local dashboard: python dashboard/server.py --port 8050."""
from __future__ import annotations
import argparse
from dataclasses import dataclass
from functools import lru_cache
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
from pathlib import Path
import threading
from urllib.parse import parse_qs, urlparse
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
WEB = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data/processed/clean_cicids2017.parquet"
COLUMNS = ["timestamp", "source_ip", "destination_ip", "source_port", "destination_port", "protocol", "attack_type", "label_raw", "label_binary", "flow_duration", "total_fwd_packets", "total_backward_packets", "total_length_of_fwd_packets", "total_length_of_bwd_packets", "flow_bytes_s", "flow_packets_s"]
GRAINS = {"minute": "min", "hour": "h", "day": "D"}
LOG = logging.getLogger("flowlens")

def records(frame):
    return json.loads(frame.to_json(orient="records", date_format="iso", date_unit="s"))

def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def report_tables():
    tables, header, rows = {}, None, []
    for line in (ROOT / "model_cicd_2017/exports/evaluation_report.md").read_text(encoding="utf-8").splitlines() + [""]:
        if line.startswith("| "):
            parts = [p.strip() for p in line.strip().strip("|").split("|")]
            if header is None:
                header = parts
            elif not all(set(p) <= set("-: ") for p in parts):
                rows.append(dict(zip(header, parts)))
        elif header is not None:
            tables[tuple(header)] = rows
            header, rows = None, []
    return tables

@dataclass(frozen=True)
class Filters:
    start: str = "2017-07-03"
    end: str = "2017-07-07"
    protocol: str = "all"
    label: str = "all"
    ip: str = ""
    source: str = ""
    destination: str = ""
    after: str = ""
    before: str = ""

    @classmethod
    def parse(cls, query, labels):
        v = {k: query.get(k, [f.default])[0] for k, f in cls.__dataclass_fields__.items()}
        if v["protocol"] not in {"all", "0", "6", "17"}:
            raise ValueError("Protocol không hợp lệ")
        if v["label"] not in {"all", "benign", "attack", *labels}:
            raise ValueError("Nhãn không hợp lệ")
        for k in ("start", "end"):
            ts = pd.Timestamp(v[k])
            if ts.tzinfo is not None or not "2017-07-03" <= ts.strftime("%Y-%m-%d") <= "2017-07-07":
                raise ValueError("Ngày phải nằm trong 03–07/07/2017")
            v[k] = ts.strftime("%Y-%m-%d")
        if v["start"] > v["end"]:
            raise ValueError("Ngày bắt đầu phải trước hoặc bằng ngày kết thúc")
        for k in ("after", "before"):
            if v[k]:
                ts = pd.Timestamp(v[k])
                if ts.tzinfo is not None:
                    raise ValueError("Giữ giờ dataset, không gắn múi giờ")
                v[k] = ts.isoformat()
        if v["after"] and v["before"] and v["after"] >= v["before"]:
            raise ValueError("Khoảng thời gian không hợp lệ")
        if any(len(v[k]) > 64 for k in ("ip", "source", "destination")):
            raise ValueError("IP tìm kiếm quá dài")
        return cls(**v)

class Store:
    def __init__(self, path=DATA_PATH):
        LOG.info("Loading %s", path)
        df = pd.read_parquet(path, columns=COLUMNS)
        df["timestamp"] = pd.to_datetime(df.timestamp)
        df = df.sort_values("timestamp", kind="stable").reset_index(drop=True)
        for col in ("source_ip", "destination_ip", "attack_type", "label_raw"):
            df[col] = df[col].astype("category")
        df["day"] = df.timestamp.dt.strftime("%Y-%m-%d").astype("category")
        df["hour"] = df.timestamp.dt.hour.astype("int8")
        df["packets"] = df.total_fwd_packets + df.total_backward_packets
        df["bytes"] = df.total_length_of_fwd_packets + df.total_length_of_bwd_packets
        self.df = df
        self.labels = sorted(df.attack_type.dropna().unique().tolist())
        self.names = dict(zip(df.attack_type, df.label_raw))
        self.lock = threading.Lock()
        self.models = read_json("model_cicd_2017/registry.json")
        self.cleaning = read_json("reports/cleaning_log.json")
        self.quality = read_json("reports/eda/task1/summary.json") if (ROOT / "reports/eda/task1/summary.json").exists() else {}
        self.tables = report_tables()
        self.bounds = df.groupby("day", observed=True).timestamp.agg(["min", "max"])
        LOG.info("Ready: %s flows", f"{len(df):,}")

    def scope(self, f):
        df = self.df
        mask = df.timestamp.ge(pd.Timestamp(f.start)) & df.timestamp.lt(pd.Timestamp(f.end) + pd.Timedelta(days=1))
        if f.protocol != "all":
            mask &= df.protocol.eq(int(f.protocol))
        if f.label in {"benign", "attack"}:
            mask &= df.label_binary.eq(int(f.label == "attack"))
        elif f.label != "all":
            mask &= df.attack_type.eq(f.label)
        if f.ip:
            src = [v for v in df.source_ip.cat.categories if f.ip in str(v)]
            dst = [v for v in df.destination_ip.cat.categories if f.ip in str(v)]
            mask &= df.source_ip.isin(src) | df.destination_ip.isin(dst)
        if f.source:
            mask &= df.source_ip.eq(f.source)
        if f.destination:
            mask &= df.destination_ip.eq(f.destination)
        if f.after:
            mask &= df.timestamp.ge(pd.Timestamp(f.after))
        if f.before:
            mask &= df.timestamp.lt(pd.Timestamp(f.before))
        return df.loc[mask]

    @lru_cache(maxsize=12)
    def analytics(self, f, grain):
        df = self.scope(f)
        n, attack = len(df), int(df.label_binary.sum())
        totals = dict(flows=n, attacks=attack, benign=n-attack, bytes=int(df.bytes.sum()), packets=int(df.packets.sum()), source_ips=int(df.source_ip.nunique()), destination_ips=int(df.destination_ip.nunique()), labels=int(df.attack_type.nunique()), fwd_bytes=int(df.total_length_of_fwd_packets.sum()), bwd_bytes=int(df.total_length_of_bwd_packets.sum()))
        valid = df.flow_duration[df.flow_duration >= 0]
        totals["median_duration_us"] = None if valid.empty else float(valid.median())
        aggs = dict(flows=("label_binary", "size"), attacks=("label_binary", "sum"), bytes=("bytes", "sum"), packets=("packets", "sum"))
        def grouped(keys, limit=None):
            out = df.groupby(keys, observed=True).agg(**aggs).reset_index().sort_values("flows", ascending=False)
            return records(out.head(limit) if limit else out)
        timeline = []
        for day, part in df.groupby("day", observed=True):
            chart = part.groupby(part.timestamp.dt.floor(GRAINS[grain])).agg(**aggs)
            b = self.bounds.loc[day]
            first, last = b["min"].floor(GRAINS[grain]), b["max"].floor(GRAINS[grain])
            if f.after:
                first = max(first, pd.Timestamp(f.after).floor(GRAINS[grain]))
            if f.before:
                last = min(last, (pd.Timestamp(f.before)-pd.Timedelta(seconds=1)).floor(GRAINS[grain]))
            if first <= last:
                chart = chart.reindex(pd.date_range(first, last, freq=GRAINS[grain]), fill_value=0)
                chart.index.name = "timestamp"
                timeline.extend(records(chart.reset_index()))
        return dict(totals=totals, timeline=timeline, labels=grouped("attack_type"), protocols=grouped("protocol"), sources=grouped("source_ip", 10), destinations=grouped("destination_ip", 10), ports=grouped("destination_port", 10), pairs=grouped(["source_ip", "destination_ip"], 50), heat=grouped(["day", "hour"]), days=grouped("day"), coverage=records(self.bounds.reset_index()), grain=grain)

    def flows(self, f, page=1, size=12, sort="timestamp", order="asc"):
        df = self.scope(f)
        if sort not in {"timestamp", "bytes", "packets", "flow_duration", "destination_port"} or order not in {"asc", "desc"}:
            raise ValueError("Sắp xếp không hợp lệ")
        if sort != "timestamp" or order == "desc":
            df = df.sort_values(sort, ascending=order == "asc", kind="stable")
        pages = max(1, (len(df)+size-1)//size)
        page = min(page, pages)
        part = df.iloc[(page-1)*size:page*size][COLUMNS+["bytes", "packets"]].copy()
        part.insert(0, "record_id", part.index)
        return dict(total=len(df), page=page, pages=pages, size=size, items=records(part))

    def model_payload(self):
        recall, confusion = [], []
        for header, rows in self.tables.items():
            if header[:3] == ("split", "label_raw", "n_test"):
                recall = rows
            if header[:3] == ("split", "model", "protocol"):
                for split in ("random_stratified", "time_based"):
                    for model in ("RandomForest", "LogisticRegression", "IsolationForest"):
                        scope = [r for r in rows if r["split"] == split and r["model"] == model]
                        if scope:
                            confusion.append(dict(split=split, model=model, **{k: sum(int(r[k].replace(",", "")) for r in scope) for k in ("tp", "fp", "fn", "tn")}))
        return dict(models=self.models["models"], generated_at=self.models["generated_at"], per_attack=recall, confusion=confusion)

def create_handler(store):
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(WEB), **kwargs)
        def end_headers(self):
            # Local prototype changes must be visible after a browser reload.
            self.send_header("Cache-Control", "no-store")
            super().end_headers()
        def json(self, data, status=200):
            body = json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def do_GET(self):
            parsed = urlparse(self.path)
            query = parse_qs(parsed.query)
            try:
                if parsed.path.startswith("/api/"):
                    with store.lock:
                        if parsed.path == "/api/meta":
                            return self.json(dict(rows=len(store.df), columns=89, labels=store.labels, names=store.names, days=sorted(store.df.day.unique().tolist())))
                        if parsed.path == "/api/models":
                            return self.json(store.model_payload())
                        if parsed.path == "/api/quality":
                            return self.json(dict(cleaning=store.cleaning, profile=store.quality))
                        f = Filters.parse(query, store.labels)
                        if parsed.path == "/api/analytics":
                            grain = query.get("grain", ["hour"])[0]
                            if grain not in GRAINS:
                                raise ValueError("Chu kỳ không hợp lệ")
                            return self.json(store.analytics(f, grain))
                        if parsed.path == "/api/flows":
                            page, size = int(query.get("page", [1])[0]), int(query.get("size", [12])[0])
                            if page < 1 or not 1 <= size <= 100:
                                raise ValueError("Phân trang không hợp lệ")
                            return self.json(store.flows(f, page, size, query.get("sort", ["timestamp"])[0], query.get("order", ["asc"])[0]))
                        if parsed.path == "/api/flow":
                            idx = int(query.get("id", ["-1"])[0])
                            if not 0 <= idx < len(store.df):
                                return self.json({"error": "Không tìm thấy flow"}, 404)
                            return self.json(records(store.df.iloc[[idx]][COLUMNS+["bytes", "packets"]])[0])
                        if parsed.path == "/api/export":
                            kind = query.get("kind", ["labels"])[0]
                            if kind not in {"labels", "timeline", "pairs", "protocols", "sources", "destinations", "ports"}:
                                raise ValueError("Loại báo cáo không hợp lệ")
                            body = pd.DataFrame(store.analytics(f, "hour")[kind]).to_csv(index=False).encode("utf-8-sig")
                            self.send_response(200)
                            self.send_header("Content-Type", "text/csv; charset=utf-8")
                            self.send_header("Content-Disposition", f'attachment; filename="flowlens-{kind}.csv"')
                            self.send_header("Content-Length", str(len(body)))
                            self.end_headers()
                            return self.wfile.write(body)
                        return self.json({"error": "Endpoint không tồn tại"}, 404)
                if parsed.path not in {"/", "/index.html", "/app.js", "/styles.css", "/favicon.svg"} and not parsed.path.startswith("/fonts/"):
                    return self.send_error(404)
                return super().do_GET()
            except (ValueError, TypeError, KeyError) as exc:
                self.json({"error": str(exc)}, 400)
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception:
                LOG.exception("Request failed")
                self.json({"error": "Không thể đọc dữ liệu. Xem log máy chủ."}, 500)
        def log_message(self, fmt, *args):
            LOG.info(fmt, *args)
    return Handler

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8050)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    if not DATA_PATH.exists():
        parser.error("Thiếu Parquet; tải bằng preprocessing/download_data.py --source processed")
    store = Store()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), create_handler(store))
    LOG.info("FlowLens: http://127.0.0.1:%d", args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        LOG.info("Stopping FlowLens")
    finally:
        server.server_close()

if __name__ == "__main__":
    main()
