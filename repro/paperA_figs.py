"""Paper A reproducibility script, part 2 of 2: figures (note 51, item 4). Written 4 Dec 2026.

Draws Figures 3-5 from the CSVs written by paperA_repro.py (out_v2). Reads nothing else. Run with the system python3,
which has matplotlib (the em1 venv does not). Writes PNG (300 dpi) and PDF next to the CSVs; refuses to overwrite.
Usage: python3 paperA_figs.py out_v2 [suffix]   (suffix versions a redraw, e.g. _r2; nothing is overwritten)
"""
import csv, os, sys
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), sys.argv[1] if len(sys.argv) > 1 else "out_v2")
SUF = sys.argv[2] if len(sys.argv) > 2 else ""
# categorical order fixed (validated: lightness, chroma, CVD, normal-vision all pass; contrast WARN -> value labels
# and the figure_tables.md table view accompany every figure)
CAT = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
SEQ3 = ["#84b9f3", "#2370cd", "#0e3d7e"]  # one-hue ramp for the three ordered time spans
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "legend.frameon": False, "font.family": "sans-serif"})


def rows(name):
    return list(csv.DictReader(open(os.path.join(D, name))))


def save(fig, stem):
    for ext in ("png", "pdf"):
        p = os.path.join(D, f"{stem}{SUF}.{ext}")
        if os.path.exists(p):
            raise SystemExit(f"refusing: {p} exists")
        fig.savefig(p, dpi=300, bbox_inches="tight")
    plt.close(fig)


def pctfmt(ax):
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%" if v else "0"))


def fig3():
    r = rows("fig3_reduction_by_period.csv")
    groups = list(dict.fromkeys(q["group"] for q in r)); periods = list(dict.fromkeys(q["period"] for q in r))
    val = {(q["group"], q["period"]): (100 * float(q["reduction_H_vs_B"]) if q["reduction_H_vs_B"] else None) for q in r}
    fig, ax = plt.subplots(figsize=(7.2, 3.4)); n = len(groups); bw = 0.8 / n
    for i, g in enumerate(groups):
        for j, p in enumerate(periods):
            v = val[(g, p)]; x = j - 0.4 + bw * (i + 0.5)
            if v is None:
                ax.text(x, 0.8, "n/a", ha="center", va="bottom", fontsize=5.5, color=INK2, rotation=90)
                continue
            ax.bar(x, v, bw * 0.9, color=CAT[i], label=g if j == 0 else None, linewidth=0)
            ax.text(x, v + (0.8 if v >= 0 else -0.8), f"{v:+.0f}", ha="center", va="bottom" if v >= 0 else "top",
                    fontsize=5.5, color=INK)
    ax.axhline(0, color=INK, linewidth=0.8)
    ax.set_xticks(range(len(periods))); ax.set_xticklabels(["2010-19", "2020-23", "2024-25Q1", "2025-04..2026-06"])
    ax.set_ylabel("Loss reduction, hybrid vs guarded SARIMA"); pctfmt(ax); ax.grid(axis="x", visible=False)
    ax.set_title("Figure 3. Hybrid vs guarded SARIMA by target period (pooled over h = 1, 3, 6, 12)", loc="left", fontsize=9, color=INK)
    ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.12), fontsize=7)
    fig.text(0.0, -0.13, "Positive = lower scaled loss than SARIMA. n/a: the frozen run has no targets in that period. "
             "2025-04..2026-06 is the registered window of HB-1 and AE-2.", fontsize=6, color=INK2)
    save(fig, "figure3_reduction_by_period")


def fig4():
    r = rows("fig4_L_weight_by_origin.csv"); runs = list(dict.fromkeys(q["run"] for q in r))
    fig, axs = plt.subplots(2, 2, figsize=(7.2, 4.6), sharex=True, sharey=True)
    years = lambda o: int(o[:4]) + (int(o[5:7]) - 1) / 12
    for ax, h in zip(axs.flat, ("1", "3", "6", "12")):
        for i, run in enumerate(runs):
            s = [q for q in r if q["run"] == run and q["h"] == h]
            ax.plot([years(q["origin"]) for q in s], [float(q["w_L"]) for q in s], color=CAT[i], linewidth=1.2, label=run)
        ax.axhline(1 / 3, color=INK2, linewidth=0.7, linestyle=(0, (3, 2)))
        ax.axvspan(2021.0, 2023.99, color="#f2f2f2", zorder=0)
        ax.set_title(f"h = {h}", loc="left", fontsize=8, color=INK); ax.set_ylim(0, 0.65)
    axs[0, 0].text(2021.1, 0.6, "2021-23 surge", fontsize=6, color=INK2)
    for ax in axs.flat:
        ax.set_xticks(range(2008, 2028, 4)); ax.set_xticklabels([str(y) for y in range(2008, 2028, 4)])
    for ax in axs[:, 0]:
        ax.set_ylabel("Weight on member L")
    for ax in axs[1]:
        ax.set_xlabel("Forecast origin")

    fig.suptitle("Figure 4. Weight on the learned member L in the frozen hybrid (expanding window), by forecast origin",
                 x=0.0, ha="left", fontsize=9, color=INK)
    h_, l_ = axs[0, 0].get_legend_handles_labels()
    fig.legend(h_, l_, ncol=4, loc="lower center", bbox_to_anchor=(0.5, -0.06), fontsize=7)
    fig.text(0.0, -0.1, "Dashed line: equal weight 1/3. Pooled combination weights from the frozen runs' weight files. The windowed weights (W = 36, 60) "
             "of note 33 were not saved by EM-2; its window metrics are in fig4_window_metrics_em2.json.", fontsize=6, color=INK2)
    fig.tight_layout(); save(fig, "figure4_L_weight")


def fig5():
    r = rows("fig5_reduction_by_horizon_pre_post_2023.csv")
    spans = ["before 2023", "2023-01..2025-03", "2025-04..2026-06"]
    groups = list(dict.fromkeys(q["group"] for q in r))
    val = defaultdict(dict)
    for q in r:
        if q["span"] in spans:
            val[(q["group"], q["span"])][q["h"]] = 100 * float(q["reduction_H_vs_B"]) if q["reduction_H_vs_B"] else None
    fig, axs = plt.subplots(1, len(groups), figsize=(7.4, 2.9), sharey=True)
    for ax, g in zip(axs, groups):
        for k, sp in enumerate(spans):
            for j, h in enumerate(("1", "3", "6", "12")):
                v = val[(g, sp)].get(h); x = j + (k - 1) * 0.27
                if v is None:
                    continue
                ax.bar(x, max(v, -60), 0.25, color=SEQ3[k], linewidth=0, label=sp if j == 0 else None)
                if v < -60:
                    ax.text(x, -60, f"{v:.0f}", ha="center", va="top", fontsize=5.5, color=INK)
        ax.axhline(0, color=INK, linewidth=0.8); ax.set_ylim(-62, 40)
        ax.set_xticks(range(4)); ax.set_xticklabels(["h1", "h3", "h6", "h12"]); ax.grid(axis="x", visible=False)
        ax.set_title(g, fontsize=7, color=INK, loc="left")
    pctfmt(axs[0]); axs[0].set_ylabel("Loss reduction vs SARIMA")
    h, l = axs[2].get_legend_handles_labels()
    fig.legend(h, l, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.16), fontsize=7, title="Target dates", title_fontsize=7)
    fig.suptitle("Figure 5. Loss reduction by horizon: before 2023, 2023 to 2025Q1, and the 2025-26 window",
                 x=0.0, ha="left", fontsize=9, color=INK)
    fig.text(0.0, -0.23, "EM-1 and AE-1 frozen runs end before 2025-04, so they have no bars for that span. Bars below "
             "-60% are clipped and labelled. Values: figure_tables.md.", fontsize=6, color=INK2)
    fig.tight_layout(); save(fig, "figure5_loss_by_horizon")


if __name__ == "__main__":
    fig3(); fig4(); fig5(); print("figures written to", D)
