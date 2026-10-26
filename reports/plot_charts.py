import os
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

output = ROOT / "reports" / "charts"
output.mkdir(parents=True, exist_ok=True)

engine = create_engine(os.environ["DATABASE_URL"])

try:
    with engine.connect() as conn:
        df = pd.read_sql_query(text("""
            SELECT label_binary, COUNT(*) AS flow_count
            FROM public.traffic_flows
            GROUP BY label_binary
            ORDER BY label_binary
        """), conn)
finally:
    engine.dispose()

if df.empty:
    raise SystemExit(
        "Khong co flow trong public.traffic_flows cua database ma DATABASE_URL "
        "dang ket noi. Hay import du lieu (khong dung --dry-run), cho den khi "
        "import hoan tat, roi kiem tra SELECT COUNT(*) FROM public.traffic_flows;"
    )

df["traffic_class"] = df["label_binary"].map({
    0: "Benign",
    1: "Attack"
})

fig, ax = plt.subplots(figsize=(8, 5))
bars = ax.bar(
    df["traffic_class"],
    df["flow_count"],
    color=["#26a69a", "#ef8354"]
)

total = df["flow_count"].sum()
ax.bar_label(
    bars,
    labels=[
        f"{count:,}\n({count / total:.1%})"
        for count in df["flow_count"]
    ],
    padding=5
)
ax.set_title("Benign vs Attack — CIC-IDS2017")
ax.set_ylabel("Number of flows")
ax.set_ylim(0, df["flow_count"].max() * 1.2)

fig.tight_layout()
fig.savefig(output / "benign_attack.png", dpi=200)
plt.close(fig)

print(f"Chart saved: {output / 'benign_attack.png'}")
