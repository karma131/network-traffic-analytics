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

# Chế độ tối: các bước màu riêng đã kiểm tra trên nền #1a1a19 (PASS mọi check), không phải đảo màu tự động.
DARK_SURFACE = "#1a1a19"
DARK_INK_PRIMARY = "#f0efec"
DARK_INK_SECONDARY = "#c3c2b7"
DARK_GRID = "#2c2c2a"
DARK_AXIS = "#383835"
BENIGN_COLOR_DARK = "#3987e5"
ATTACK_COLOR_DARK = "#e66767"
FAMILY_COLORS_DARK = {
    "BENIGN": "#3987e5",
    "DOS": "#d95926",
    "DDOS": "#199e70",
    "PORTSCAN": "#c98500",
    "BRUTE_FORCE": "#d55181",
    "WEB_ATTACK": "#008300",
    "OTHER_ATTACK": "#9085e9",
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


# --- Trend ------------------------------------------------------------------------
SEQUENTIAL_RED = ["#fbdcdb", "#f6b3b2", "#ef8786", "#e34948", "#c53332", "#a32a29", "#761c1b"]
SEQUENTIAL_RED_CMAP = LinearSegmentedColormap.from_list("nta_seq_red", SEQUENTIAL_RED)


def _clock_axis(ax: plt.Axes, start_hour: int, end_hour: int, step: int = 1) -> None:
    """Trục x là giờ trong ngày (đơn vị: phút từ 00:00)."""
    ticks = list(range(start_hour * 60, end_hour * 60 + 1, step * 60))
    ax.set_xticks(ticks, [f"{t // 60:02d}:00" for t in ticks])
    ax.set_xlim(start_hour * 60, end_hour * 60)


def plot_minute_timeline(minutes: pd.DataFrame, threshold: float, annotations: dict[str, list]) -> plt.Figure:
    """Mỗi ngày một hàng: flow/phút Benign vs Attack (trục log), có ngưỡng phát hiện.

    `minutes` cần cột: day_label, minute_of_day, benign_flow_count, attack_flow_count.
    `annotations[day_label]` = list (minute_of_day, nhãn) ghi trực tiếp lên biểu đồ.
    """
    days = list(dict.fromkeys(minutes["day_label"]))
    fig, axes = plt.subplots(len(days), 1, figsize=(11, 2.15 * len(days)), sharex=True, sharey=True)
    for ax, day in zip(axes, days):
        d = minutes[minutes["day_label"] == day]
        ax.plot(d["minute_of_day"], d["benign_flow_count"].where(d["benign_flow_count"] > 0),
                color=BENIGN_COLOR, linewidth=1.1, label="Benign")
        ax.plot(d["minute_of_day"], d["attack_flow_count"].where(d["attack_flow_count"] > 0),
                color=ATTACK_COLOR, linewidth=1.1, label="Attack")
        ax.axhline(threshold, color=INK_MUTED, linewidth=0.9, label=f"Ngưỡng tổng flow/phút ({threshold:,.0f})")
        ax.set_yscale("log")
        ax.set_ylim(0.8, 2.5e5)
        ax.yaxis.set_major_formatter(COUNT_FORMATTER)
        ax.set_title(day, fontsize=10)
        for x, text in annotations.get(day, []):
            ax.text(x, 9e4, text, ha="center", va="center", fontsize=8, color=INK_SECONDARY)
    _clock_axis(axes[-1], 8, 18)
    axes[0].legend(loc="lower left", bbox_to_anchor=(0.25, 1.0), ncols=3)
    fig.supylabel("Số flow mỗi phút (log)", fontsize=9, color=INK_SECONDARY)
    fig.suptitle("Traffic theo phút: chỉ vài đòn lớn nổi lên trên nền Benign", x=0.01, ha="left",
                 fontsize=12, fontweight="semibold")
    fig.tight_layout()
    return fig


def plot_hour_heatmaps(panels: list[dict], day_labels: list[str], hours: list[int]) -> plt.Figure:
    """Các heatmap ngày × giờ xếp chồng. Mỗi panel: values, title, cmap, fmt (số → chuỗi, "" = bỏ qua)."""
    fig, axes = plt.subplots(len(panels), 1, figsize=(9.5, 2.55 * len(panels)), sharex=True)
    for ax, panel in zip(np.atleast_1d(axes), panels):
        values = np.asarray(panel["values"], dtype=float)
        vmax = np.nanmax(values)
        ax.imshow(values, aspect="auto", cmap=panel["cmap"], vmin=0, vmax=vmax)
        ax.set_yticks(range(len(day_labels)), day_labels)
        ax.set_xticks(range(len(hours)), [f"{h:02d}h" for h in hours])
        ax.grid(False)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for i, j in np.ndindex(values.shape):
            text = panel["fmt"](values[i, j])
            if text:
                ax.text(j, i, text, ha="center", va="center", fontsize=8,
                        color="#ffffff" if values[i, j] / vmax > 0.55 else INK_PRIMARY)
        ax.set_title(panel["title"], fontsize=10)
    fig.tight_layout()
    return fig


def plot_attack_windows(activity: pd.DataFrame, schedule: pd.DataFrame, order: list[str]) -> plt.Figure:
    """Phút có flow mang nhãn (vạch màu theo họ) so với lịch công bố của UNB (băng xám).

    `activity` cần: attack_type, attack_family, minute_of_day. `schedule`: attack_type, start_min, end_min.
    """
    fig, ax = plt.subplots(figsize=(11, 6.4))
    for y, attack in enumerate(order):
        for row in schedule[schedule["attack_type"] == attack].itertuples():
            ax.barh(y, row.end_min - row.start_min, left=row.start_min, height=0.8, color=GRID, zorder=1)
        d = activity[activity["attack_type"] == attack]
        ax.vlines(d["minute_of_day"], y - 0.3, y + 0.3, color=FAMILY_COLORS[d["attack_family"].iloc[0]],
                  linewidth=1.2, zorder=2)
    ax.set_yticks(range(len(order)), order)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    _clock_axis(ax, 9, 17)
    ax.set_xlabel("Giờ trong ngày")
    ax.set_title("Nhãn tấn công có khớp lịch UNB không? (băng xám = lịch, vạch = phút có flow mang nhãn)")
    return fig


# --- Flow / protocol --------------------------------------------------------------
def plot_class_fingerprints(medians: pd.DataFrame) -> plt.Figure:
    """Trung vị duration × kích thước gói của 15 lớp. Nhãn chữ mang danh tính nên chỉ dùng 2 màu.

    `medians` cần: attack_type, median_flow_duration_us, median_packet_length_mean, label_offset.
    """
    fig, ax = plt.subplots(figsize=(10, 6.6))
    for row in medians.itertuples():
        color = BENIGN_COLOR if row.attack_type == "BENIGN" else ATTACK_COLOR
        ax.scatter(row.median_flow_duration_us, row.median_packet_length_mean, s=70, color=color,
                   edgecolor=SURFACE, linewidth=1.5, zorder=3)
        ax.annotate(row.attack_type, (row.median_flow_duration_us, row.median_packet_length_mean),
                    xytext=row.label_offset, textcoords="offset points", fontsize=8, color=INK_SECONDARY)
    ax.set_xscale("log")
    ax.set_yscale("symlog", linthresh=1)
    ax.set_ylim(-0.3, 5000)
    ax.set_xlim(20, 4e8)
    ax.set_xlabel("Trung vị flow_duration (µs, log)")
    ax.set_ylabel("Trung vị packet_length_mean (bytes, symlog)")
    ax.set_title("'Dấu vân tay' của từng lớp: thời lượng × kích thước gói")
    handles = [mpl.lines.Line2D([], [], marker="o", linestyle="", color=c, label=t)
               for c, t in ((BENIGN_COLOR, "Benign"), (ATTACK_COLOR, "Attack"))]
    ax.legend(handles=handles, loc="upper left")
    return fig


def plot_duration_ranges(attack_dim: pd.DataFrame) -> plt.Figure:
    """Dải trung vị → P95 của flow_duration theo lớp, kèm mốc timeout 120 s của CICFlowMeter.

    `attack_dim` cần: attack_type, attack_family, median_flow_duration_us, p95_flow_duration_us.
    """
    data = attack_dim.sort_values("median_flow_duration_us", ascending=False).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9.5, 5.6))
    y = np.arange(len(data))
    colors = [FAMILY_COLORS[f] for f in data["attack_family"]]
    ax.hlines(y, data["median_flow_duration_us"], data["p95_flow_duration_us"], colors=colors, linewidth=2)
    ax.scatter(data["median_flow_duration_us"], y, s=52, color=colors, edgecolor=SURFACE, linewidth=1.5, zorder=3)
    ax.axvline(1.2e8, color=INK_MUTED, linewidth=0.9)
    ax.text(1.2e8, -0.95, "timeout 120 s", ha="right", va="center", fontsize=8, color=INK_SECONDARY)
    ax.set_xscale("log")
    ax.set_ylim(len(data) - 0.5, -1.3)
    ax.set_yticks(y, data["attack_type"])
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("flow_duration (µs, log) — chấm = trung vị, cuối đường = P95")
    ax.set_title("Thời lượng flow theo lớp")
    families = [f for f in FAMILY_COLORS if f in set(data["attack_family"])]
    handles = [mpl.patches.Patch(color=FAMILY_COLORS[f], label=FAMILY_LABELS[f]) for f in families]
    ax.legend(handles=handles, loc="upper left", title="Họ tấn công", title_fontsize=9)
    return fig


def plot_flag_heatmap(rates: pd.DataFrame) -> plt.Figure:
    """Tỷ lệ flow có cờ theo lớp. `rates`: index = attack_type, cột = tên cờ, giá trị 0..1."""
    fig, ax = plt.subplots(figsize=(7.6, 6.2))
    values = rates.to_numpy(dtype=float) * 100
    ax.imshow(values, aspect="auto", cmap=SEQUENTIAL_CMAP, vmin=0, vmax=100)
    ax.set_xticks(range(rates.shape[1]), rates.columns)
    ax.set_yticks(range(rates.shape[0]), rates.index, fontsize=8.5)
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for i, j in np.ndindex(values.shape):
        v = values[i, j]
        ax.text(j, i, f"{v:.0f}%" if v >= 0.5 else "·", ha="center", va="center", fontsize=8,
                color="#ffffff" if v > 55 else INK_PRIMARY)
    ax.set_title("Tỷ lệ flow có từng cờ TCP theo lớp")
    return fig


def _stacked_benign_attack(ax: plt.Axes, labels: list[str], benign: np.ndarray, attack: np.ndarray) -> None:
    y = np.arange(len(labels))
    ax.barh(y, benign, height=0.66, color=BENIGN_COLOR, label="Benign", edgecolor=SURFACE, linewidth=1.5)
    ax.barh(y, attack, height=0.66, left=benign, color=ATTACK_COLOR, label="Attack", edgecolor=SURFACE, linewidth=1.5)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(COUNT_FORMATTER)


def plot_protocol(proto: pd.DataFrame) -> plt.Figure:
    """Hai panel: số flow (chồng Benign/Attack) và số byte theo giao thức."""
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 2.7))
    labels = proto["protocol_name"].tolist()
    benign, attack = proto["benign_flow_count"].to_numpy(), proto["attack_flow_count"].to_numpy()
    _stacked_benign_attack(left, labels, benign, attack)
    left.set_xlim(0, (benign + attack).max() * 1.45)
    for y, (b, a, ratio) in enumerate(zip(benign, attack, proto["attack_ratio_pct"])):
        left.text(b + a + 2e4, y, f"{fmt_count(b + a)} · {ratio:.2f}% attack", va="center", fontsize=8.5,
                  color=INK_SECONDARY)
    left.set_title("Số flow", fontsize=10)
    left.legend(loc="lower right")
    gb = proto["total_bytes"].to_numpy(dtype=float) / 1e9
    right.barh(np.arange(len(labels)), gb, height=0.66, color=BENIGN_COLOR)
    right.set_yticks(np.arange(len(labels)), [""] * len(labels))
    right.invert_yaxis()
    right.grid(axis="y", visible=False)
    right.set_xlim(0, gb.max() * 1.2)
    for y, v in enumerate(gb):
        right.text(v + gb.max() * 0.015, y, f"{v:,.2f} GB", va="center", fontsize=8.5, color=INK_SECONDARY)
    right.set_title("Tổng số byte", fontsize=10)
    fig.suptitle("Toàn bộ tấn công đi qua TCP", x=0.01, ha="left", fontsize=12, fontweight="semibold")
    fig.tight_layout()
    return fig


def plot_top_ports(ports: pd.DataFrame) -> plt.Figure:
    """Hai panel cùng thứ tự: số flow (log) và tỷ lệ attack của top cổng đích."""
    data = ports.reset_index(drop=True)
    labels = [f"{p} · {s}" if s != "OTHER" else f"{p}" for p, s in zip(data["destination_port"], data["service_name"])]
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.5, 0.36 * len(data) + 1.4), sharey=True)
    y = np.arange(len(data))
    left.barh(y, data["flow_count"], height=0.66, color=BENIGN_COLOR)
    left.set_xscale("log")
    left.xaxis.set_major_formatter(COUNT_FORMATTER)
    left.set_yticks(y, labels)
    left.invert_yaxis()
    left.grid(axis="y", visible=False)
    left.set_title("Số flow (log)", fontsize=10)
    right.barh(y, data["attack_ratio_pct"], height=0.66, color=ATTACK_COLOR)
    right.set_xlim(0, 100)
    right.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:.0f}%"))
    right.grid(axis="y", visible=False)
    for yi, v in enumerate(data["attack_ratio_pct"]):
        right.text(v + 1.2, yi, f"{v:.2f}%", va="center", fontsize=8.5, color=INK_SECONDARY)
    right.set_title("Tỷ lệ attack trong cổng", fontsize=10)
    fig.suptitle("Top cổng đích: lượng flow và tỷ lệ tấn công", x=0.01, ha="left", fontsize=12, fontweight="semibold")
    fig.tight_layout()
    return fig


def plot_top_ips(sources: pd.DataFrame, destinations: pd.DataFrame) -> plt.Figure:
    """Top IP nguồn/đích, chồng Benign/Attack."""
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 0.38 * len(sources) + 1.5))
    panels = ((left, sources, "source_ip", "IP nguồn"), (right, destinations, "destination_ip", "IP đích"))
    for ax, df, col, title in panels:
        benign, attack = df["benign_flow_count"].to_numpy(), df["attack_flow_count"].to_numpy()
        _stacked_benign_attack(ax, df[col].tolist(), benign, attack)
        ax.set_xlim(0, (benign + attack).max() * 1.25)
        for y, (b, a, ratio) in enumerate(zip(benign, attack, df["attack_ratio_pct"])):
            ax.text(b + a + 8e3, y, f"{ratio:.1f}%", va="center", fontsize=8.5, color=INK_SECONDARY)
        ax.set_title(f"{title} (số % = tỷ lệ attack)", fontsize=10)
    left.legend(loc="lower right")
    fig.suptitle("Một cặp IP mang gần như toàn bộ nhãn tấn công", x=0.01, ha="left", fontsize=12, fontweight="semibold")
    fig.tight_layout()
    return fig


# --- Anomaly ----------------------------------------------------------------------
def plot_volume_detection(recall: pd.DataFrame) -> plt.Figure:
    """Tỷ lệ phút có tấn công vượt ngưỡng lưu lượng, theo lớp.

    `recall` cần: attack_type, attack_family, attack_minutes, flagged_minutes, recall_pct.
    """
    data = recall.sort_values(["recall_pct", "attack_minutes"], ascending=False).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9.5, 5.6))
    y = np.arange(len(data))
    ax.barh(y, data["recall_pct"], height=0.68, color=[FAMILY_COLORS[f] for f in data["attack_family"]])
    ax.set_yticks(y, data["attack_type"])
    ax.invert_yaxis()
    ax.set_xlim(0, 118)
    ax.set_xticks(range(0, 101, 25), [f"{v}%" for v in range(0, 101, 25)])
    ax.grid(axis="y", visible=False)
    for yi, row in enumerate(data.itertuples()):
        ax.text(row.recall_pct + 1, yi, f"{row.flagged_minutes}/{row.attack_minutes} phút", va="center", fontsize=8.5,
                color=INK_SECONDARY)
    ax.set_xlabel("Tỷ lệ phút có lớp này mà tổng flow vượt ngưỡng")
    ax.set_title("Theo dõi lưu lượng chỉ thấy các đòn ồ ạt")
    families = [f for f in FAMILY_COLORS if f != "BENIGN"]
    handles = [mpl.patches.Patch(color=FAMILY_COLORS[f], label=FAMILY_LABELS[f]) for f in families]
    ax.legend(handles=handles, loc="lower right", title="Họ tấn công", title_fontsize=9)
    return fig


def plot_label_suspects(scanner: pd.DataFrame, spans: list[tuple[int, int]], reverse: pd.DataFrame) -> plt.Figure:
    """Hai bằng chứng nghi lỗi nhãn: máy quét Thứ 5 (trái) và flow đảo chiều Thứ 6 (phải).

    `scanner`: minute_of_day, flow_count. `spans`: các khung Infiltration (phút trong ngày).
    `reverse`: minute_of_day, attack_flows, reverse_flows (đủ mọi phút, NaN = không có flow).
    """
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.5, 3.8))
    for i, span in enumerate(spans):
        left.axvspan(*span, color=GRID, zorder=0, label="Infiltration theo lịch UNB" if i == 0 else None)
    left.plot(scanner["minute_of_day"], scanner["flow_count"], color=BENIGN_COLOR, linewidth=1.5,
              label="Flow từ 192.168.10.8 (gần như toàn BENIGN)")
    _clock_axis(left, 13, 17)
    left.set_ylabel("Flow mỗi phút")
    left.yaxis.set_major_formatter(COUNT_FORMATTER)
    left.set_ylim(0, scanner["flow_count"].max() * 1.32)
    left.legend(loc="upper left")
    left.set_title("Thứ 5: máy Vista quét mạng nội bộ", fontsize=10)

    right.plot(reverse["minute_of_day"], reverse["attack_flows"].where(reverse["attack_flows"] > 0), color=ATTACK_COLOR,
               linewidth=1.5, label="Firewall → web server (nhãn DDOS)")
    right.plot(reverse["minute_of_day"], reverse["reverse_flows"].where(reverse["reverse_flows"] > 0),
               color=BENIGN_COLOR, linewidth=1.5, label="Web server → firewall (nhãn BENIGN)")
    right.set_yscale("log")
    right.set_ylim(0.8, 3e5)
    right.yaxis.set_major_formatter(COUNT_FORMATTER)
    right.set_xticks(range(15 * 60, 17 * 60 + 1, 30), ["15:00", "15:30", "16:00", "16:30", "17:00"])
    right.set_xlim(15 * 60, 17 * 60)
    right.set_ylabel("Flow mỗi phút (log)")
    right.legend(loc="upper left")
    right.set_title("Thứ 6: chiều ngược của DDoS mang nhãn BENIGN", fontsize=10)
    fig.tight_layout()
    return fig
