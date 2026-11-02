"""Shared visual style + plotting helpers (TV5 — EDA & Visualization).

Mọi biểu đồ EDA và Dashboard dùng chung một bảng màu và quy ước để người đọc học
màu một lần: BENIGN luôn xanh dương, ATTACK luôn đỏ, mỗi họ tấn công giữ đúng một màu
dù bộ lọc thay đổi (màu theo thực thể, không theo thứ hạng).

Palette đã kiểm tra bằng validator CVD (light mode, surface #fcfcfb):
- Binary  BENIGN/ATTACK: PASS mọi check (CVD ΔE 21.6, normal ΔE 32.3).
- 7 họ tấn công (FAMILY_COLORS): PASS (CVD adjacent ΔE ≥ 9.1, normal ΔE ≥ 19.6).
  Aqua/yellow/magenta < 3:1 contrast → luôn kèm nhãn chữ hoặc bảng số liệu.

Hàm vẽ nhận DataFrame với tên cột chuẩn của docs/data_contract.md (flow_count,
benign_flow_count, attack_flow_count, attack_type, ...) để Dashboard tái sử dụng.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.ticker import FuncFormatter

# --- Chrome & ink ---------------------------------------------------------------
SURFACE = "#fcfcfb"
INK_PRIMARY = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"

# --- Semantic colors ------------------------------------------------------------
BENIGN_COLOR = "#2a78d6"
ATTACK_COLOR = "#e34948"
BINARY_COLORS = {0: BENIGN_COLOR, 1: ATTACK_COLOR, "BENIGN": BENIGN_COLOR, "ATTACK": ATTACK_COLOR}

FAMILY_COLORS = {
    "BENIGN": "#2a78d6",
    "DOS": "#eb6834",
    "DDOS": "#1baf7a",
    "PORTSCAN": "#eda100",
    "BRUTE_FORCE": "#e87ba4",
    "WEB_ATTACK": "#008300",
    "OTHER_ATTACK": "#6250d6",
}
FAMILY_LABELS = {
    "BENIGN": "Benign",
    "DOS": "DoS",
    "DDOS": "DDoS",
    "PORTSCAN": "PortScan",
    "BRUTE_FORCE": "Brute-force (FTP/SSH)",
    "WEB_ATTACK": "Web attack",
    "OTHER_ATTACK": "Bot / Infiltration / Heartbleed",
}

# Sequential (magnitude) — một hue xanh dương, nhạt → đậm.
SEQUENTIAL_BLUE = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
SEQUENTIAL_CMAP = LinearSegmentedColormap.from_list("nta_seq_blue", SEQUENTIAL_BLUE)
# Diverging (tương quan −1..+1) — xanh ↔ đỏ, điểm giữa xám trung tính.
DIVERGING_CMAP = LinearSegmentedColormap.from_list(
    "nta_div_blue_red", ["#184f95", "#3987e5", "#9ec5f4", "#f0efec", "#f2a3a2", "#e34948", "#a32a29"]
)


def apply_style() -> None:
    """Thiết lập rcParams dùng chung: nền sáng, lưới hairline, chữ sans, đường 2px."""
    mpl.rcParams.update(
        {
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            "font.family": "sans-serif",
            "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
            "font.size": 10,
            "text.color": INK_PRIMARY,
            "axes.labelcolor": INK_SECONDARY,
            "axes.titlecolor": INK_PRIMARY,
            "axes.titlesize": 12,
            "axes.titleweight": "semibold",
            "axes.titlelocation": "left",
            "axes.titlepad": 10,
            "axes.edgecolor": AXIS,
            "axes.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "grid.color": GRID,
            "grid.linewidth": 0.6,
            "grid.linestyle": "-",
            "xtick.color": INK_MUTED,
            "ytick.color": INK_MUTED,
            "xtick.labelcolor": INK_SECONDARY,
            "ytick.labelcolor": INK_SECONDARY,
            "lines.linewidth": 2,
            "legend.frameon": False,
            "legend.fontsize": 9,
            "figure.dpi": 110,
            "savefig.dpi": 150,
            "savefig.bbox": "tight",
        }
    )


def fmt_count(value: float, _pos: int | None = None) -> str:
    """2830540 → '2.83M', 10293 → '10.3K', 36 → '36'."""
    value = float(value)
    for threshold, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(value) >= threshold:
            return f"{value / threshold:.3g}{suffix}"
    return f"{value:.3g}" if value % 1 else f"{int(value)}"


COUNT_FORMATTER = FuncFormatter(fmt_count)


def save_figure(fig: plt.Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path


def _caption(fig: plt.Figure, text: str) -> None:
    fig.text(0.01, -0.02, text, ha="left", va="top", fontsize=8, color=INK_MUTED, wrap=True)


# --- Class / label distribution ---------------------------------------------------
def plot_class_distribution(counts: pd.DataFrame, total: int | None = None) -> plt.Figure:
    """Bar ngang 15 lớp attack_type, trục log; màu theo họ tấn công.

    `counts` cần cột: attack_type, attack_family, flow_count.
    """
    data = counts.sort_values("flow_count", ascending=True)
    total = total or int(data["flow_count"].sum())
    fig, ax = plt.subplots(figsize=(9, 6.2))
    colors = [FAMILY_COLORS[f] for f in data["attack_family"]]
    ax.barh(data["attack_type"], data["flow_count"], color=colors, height=0.72, edgecolor=SURFACE, linewidth=1.5)
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(COUNT_FORMATTER)
    ax.grid(axis="y", visible=False)
    ax.set_xlim(5, data["flow_count"].max() * 6)
    for y, (count, family) in enumerate(zip(data["flow_count"], data["attack_family"])):
        share = 100 * count / total
        share_txt = f"{share:.2f}%" if share >= 0.01 else f"{share:.4f}%"
        ax.text(count * 1.12, y, f"{count:,}  ({share_txt})", va="center", fontsize=8.5, color=INK_SECONDARY)
    ax.set_xlabel("Số flow (thang log)")
    ax.set_title("Phân bố 15 lớp attack_type — lệch lớp cực mạnh")
    handles = [mpl.patches.Patch(color=FAMILY_COLORS[f], label=FAMILY_LABELS[f]) for f in FAMILY_COLORS]
    ax.legend(handles=handles, loc="lower right", title="Họ tấn công", title_fontsize=9)
    _caption(fig, f"Nguồn: clean_cicids2017.parquet · N = {total:,} flow")
    return fig


def plot_binary_by_day(by_day: pd.DataFrame) -> plt.Figure:
    """Cột chồng Benign/Attack theo ngày, ghi % attack trên đỉnh cột.

    `by_day` cần cột: day_label, benign_flow_count, attack_flow_count.
    """
    fig, ax = plt.subplots(figsize=(9, 4.8))
    x = np.arange(len(by_day))
    benign = by_day["benign_flow_count"].to_numpy()
    attack = by_day["attack_flow_count"].to_numpy()
    ax.bar(x, benign, width=0.6, color=BENIGN_COLOR, label="Benign", edgecolor=SURFACE, linewidth=2)
    ax.bar(x, attack, width=0.6, bottom=benign, color=ATTACK_COLOR, label="Attack", edgecolor=SURFACE, linewidth=2)
    total = benign + attack
    for xi, t, a in zip(x, total, attack):
        ax.text(xi, t * 1.015, f"{fmt_count(t)} flow\n{100 * a / t:.1f}% attack", ha="center", va="bottom",
                fontsize=8.5, color=INK_SECONDARY)
    ax.set_xticks(x, by_day["day_label"])
    ax.yaxis.set_major_formatter(COUNT_FORMATTER)
    ax.set_ylim(0, total.max() * 1.18)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Số flow")
    ax.set_title("Số flow Benign / Attack theo ngày thu thập")
    ax.legend(loc="upper left", ncols=2)
    return fig


def plot_family_day_heatmap(pivot: pd.DataFrame) -> plt.Figure:
    """Heatmap ngày × họ tấn công (số flow, màu thang log) — mỗi ô ghi số."""
    fig, ax = plt.subplots(figsize=(10, 3.9))
    values = pivot.to_numpy(dtype=float)
    masked = np.ma.masked_where(values == 0, values)
    cmap = SEQUENTIAL_CMAP.copy()
    cmap.set_bad(SURFACE)
    im = ax.imshow(masked, aspect="auto", cmap=cmap, norm=LogNorm(vmin=1, vmax=values.max()))
    ax.set_xticks(range(pivot.shape[1]), [FAMILY_LABELS.get(c, c).replace(" (", "\n(").replace(" / ", "/\n", 1)
                                          for c in pivot.columns], fontsize=8.5)
    ax.set_yticks(range(pivot.shape[0]), pivot.index)
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    norm = im.norm
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            v = values[i, j]
            if v == 0:
                ax.text(j, i, "–", ha="center", va="center", color=INK_MUTED, fontsize=9)
                continue
            dark = norm(v) > 0.55
            ax.text(j, i, f"{int(v):,}", ha="center", va="center", fontsize=8.5,
                    color="#ffffff" if dark else INK_PRIMARY)
    cbar = fig.colorbar(im, ax=ax, pad=0.015, fraction=0.03)
    cbar.outline.set_visible(False)
    cbar.ax.yaxis.set_major_formatter(COUNT_FORMATTER)
    cbar.set_label("Số flow (log)", color=INK_SECONDARY)
    ax.set_title("Mỗi ngày một kịch bản tấn công — số flow theo ngày × họ tấn công")
    return fig


# --- Feature distributions --------------------------------------------------------
def symlog_bins(min_value: float, max_value: float, n_bins: int = 60) -> np.ndarray:
    """Bin đều trên thang symlog (linthresh = 1), hỗ trợ cả giá trị 0 và âm."""

    def fwd(v):
        return np.sign(v) * np.log10(1 + np.abs(v))

    def inv(t):
        return np.sign(t) * (10 ** np.abs(t) - 1)

    lo, hi = fwd(min_value), fwd(max_value)
    if hi <= lo:
        hi = lo + 1
    return inv(np.linspace(lo, hi, n_bins + 1))


def plot_feature_histograms(hists: dict[str, dict], ncols: int = 3) -> plt.Figure:
    """Small multiples: phân bố (tỷ lệ flow mỗi bin) Benign vs Attack, trục x symlog.

    `hists[feature] = {"edges": array, "benign": array, "attack": array, "unit": str}`
    với benign/attack là tỷ lệ (tổng = 1) trong từng lớp.
    """
    n = len(hists)
    nrows = int(np.ceil(n / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.1 * ncols, 2.9 * nrows))
    axes = np.atleast_1d(axes).ravel()
    for ax, (feature, h) in zip(axes, hists.items()):
        edges = h["edges"]
        ax.stairs(h["benign"], edges, color=BENIGN_COLOR, linewidth=1.6, label="Benign")
        ax.stairs(h["attack"], edges, color=ATTACK_COLOR, linewidth=1.6, label="Attack")
        ax.set_xscale("symlog", linthresh=1)
        ax.set_title(feature, fontsize=10)
        ax.set_xlabel(h.get("unit", ""), fontsize=8)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{100 * v:.0f}%"))
        ax.tick_params(labelsize=8)
    for ax in axes[n:]:
        ax.set_visible(False)
    axes[0].legend(loc="upper right")
    fig.suptitle("Phân bố feature chính: Benign vs Attack (tỷ lệ flow trong từng lớp, trục x symlog)",
                 x=0.01, ha="left", fontsize=12, fontweight="semibold")
    fig.tight_layout()
    _caption(fig, "Bỏ NaN và giá trị < −1 (lỗi đo, xem biểu đồ chất lượng); giữ −1 = sentinel 'không có'.")
    return fig


def plot_box_by_family(box_stats: dict[str, list[dict]], ncols: int = 2) -> plt.Figure:
    """Boxplot theo họ tấn công từ thống kê dựng sẵn (ax.bxp) — whisker = P5/P95.

    `box_stats[feature]` = list dict của matplotlib.bxp (label, q1, med, q3, whislo, whishi),
    theo thứ tự FAMILY_ORDER.
    """
    n = len(box_stats)
    nrows = int(np.ceil(n / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(6.2 * ncols, 3.6 * nrows))
    axes = np.atleast_1d(axes).ravel()
    for ax, (feature, stats) in zip(axes, box_stats.items()):
        artists = ax.bxp(stats, vert=False, showfliers=False, patch_artist=True, widths=0.6,
                         medianprops={"color": INK_PRIMARY, "linewidth": 1.6},
                         whiskerprops={"color": INK_MUTED}, capprops={"color": INK_MUTED})
        for patch, s in zip(artists["boxes"], stats):
            patch.set_facecolor(FAMILY_COLORS[s["family"]])
            patch.set_edgecolor(SURFACE)
        ax.set_xscale("symlog", linthresh=1)
        ax.invert_yaxis()
        ax.set_title(feature, fontsize=10)
        ax.grid(axis="y", visible=False)
        ax.tick_params(labelsize=8)
    for ax in axes[n:]:
        ax.set_visible(False)
    fig.suptitle("Phân bố feature theo họ tấn công (hộp = P25–P75, vạch = trung vị, râu = P5–P95; trục symlog)",
                 x=0.01, ha="left", fontsize=12, fontweight="semibold")
    fig.tight_layout()
    return fig


# --- Data quality -----------------------------------------------------------------
def plot_quality_issues(issues: pd.DataFrame, total_rows: int) -> plt.Figure:
    """Bar ngang: số dòng bị ảnh hưởng theo từng vấn đề chất lượng (thang log).

    `issues` cần cột: issue, rows, handling.
    """
    data = issues.sort_values("rows", ascending=True)
    fig, ax = plt.subplots(figsize=(10, 0.48 * len(data) + 1.4))
    ax.barh(data["issue"], data["rows"], color=BENIGN_COLOR, height=0.62)
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(COUNT_FORMATTER)
    ax.set_xlim(1, data["rows"].max() * 40)
    ax.grid(axis="y", visible=False)
    for y, (rows, handling) in enumerate(zip(data["rows"], data["handling"])):
        ax.text(rows * 1.15, y, f"{rows:,} ({100 * rows / total_rows:.3f}%) · {handling}", va="center",
                fontsize=8.3, color=INK_SECONDARY)
    ax.set_xlabel("Số dòng bị ảnh hưởng (thang log)")
    ax.set_title("Vấn đề chất lượng còn lại trong clean dataset")
    _caption(fig, f"N = {total_rows:,} flow. Cleaning giữ nguyên các giá trị bất thường (rule R9) — downstream tự xử lý.")
    return fig


def plot_correlation_heatmap(corr: pd.DataFrame, title: str) -> plt.Figure:
    """Heatmap tương quan (−1..+1), thang diverging xanh ↔ đỏ, giữa xám."""
    n = len(corr)
    size = max(8, 0.17 * n + 3)
    fig, ax = plt.subplots(figsize=(size + 1.2, size))
    im = ax.imshow(corr.to_numpy(), cmap=DIVERGING_CMAP, vmin=-1, vmax=1, interpolation="nearest")
    ax.set_xticks(range(n), corr.columns, rotation=90, fontsize=6.3)
    ax.set_yticks(range(n), corr.index, fontsize=6.3)
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    cbar = fig.colorbar(im, ax=ax, pad=0.01, fraction=0.03)
    cbar.outline.set_visible(False)
    cbar.set_label("Hệ số tương quan Spearman ρ", color=INK_SECONDARY)
    ax.set_title(title)
    return fig
