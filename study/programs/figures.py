"""The figures, from the files of evaluate.py and seal.py.  usage: figures.py RESULTS DEVELOPMENT OUT      (RESULTS: over_time.csv, plans.csv, numbers.json; DEVELOPMENT: development.json, seal.json)
Each figure is written as PDF and PNG, light, for a printed page (3.5 or 7.2 inches wide)."""
from __future__ import annotations
import csv, json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import notes as N, plans as P

INK, SOFT, GRID_ = "#191919", "#666666", "#e6e6e6"
MODEL = {"0.6B": "#84b9f3", "1.7B": "#257de0", "4B": "#0e3d7e"}           # one hue, light to dark with the size of the model
RULE, HOME = "#f47230", "#8a8a8a"
KIND = {"several-day": "#6a4ce2", "one-day": "#00b894"}
TITLE = {"several-day": "Questions that need several days", "one-day": "Questions that one day can answer"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.edgecolor": SOFT, "axes.linewidth": .6, "axes.labelcolor": INK, "text.color": INK, "xtick.color": SOFT, "ytick.color": SOFT, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42, "figure.facecolor": "white", "savefig.facecolor": "white"})


def grid(ax) -> None: ax.grid(axis="y", color=GRID_, lw=.6); ax.set_axisbelow(True); ax.tick_params(length=2, width=.6)
def save(fig, OUT: str, name: str) -> None: fig.savefig(f"{OUT}/{name}.pdf"); fig.savefig(f"{OUT}/{name}.png", dpi=220); plt.close(fig); print("written", name)


def seconds_axis(ax, lo: float, hi: float) -> None:
    ax.set_xscale("log"); ax.set_xlim(lo, hi); t = [x for x in (1, 1.5, 2, 3, 5, 7, 10, 15, 20, 30) if lo <= x <= hi]; ax.set_xticks(t, [f"{x:g}" for x in t]); ax.minorticks_off(); ax.set_xlabel("Waiting time for this question, seconds")


def over_time(rows: list[dict], OUT: str) -> None:
    """the main figure"""
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True); W = [("0.6B only", "more notes (always 0.6B)", MODEL["0.6B"], 1.6, "-"), ("1.7B only", "always 1.7B", MODEL["1.7B"], 1.6, "-"), ("largest that can answer", "largest model that can answer", MODEL["4B"], 1.6, "-"), ("measured at home", "measured at home", HOME, 1.2, (0, (4, 2))), ("rule of four", "rule of four", RULE, 2.6, "-")]
    top = 100 * max(float(z[key]) for z in rows for _, key, *_ in W); top = 10 * np.ceil(1.04 * top / 10)
    for ax, c in zip(axes, ("several-day", "one-day")):
        r = [z for z in rows if z["kind"] == c]; x = np.array([float(z["seconds"]) for z in r])
        for label, key, col, lw, ls in W: y = 100 * np.array([float(z[key]) for z in r]); ax.plot(x, y, color=col, lw=lw, ls=ls, solid_capstyle="round", label=label)
        seconds_axis(ax, x[0], x[-1]); grid(ax); ax.set_title(TITLE[c], fontsize=8.5, loc="left"); ax.set_ylim(0, top)
    axes[0].set_ylabel("Right answers, percent")
    h, l = axes[0].get_legend_handles_labels(); o = [4, 0, 1, 2, 3]; fig.legend([h[i] for i in o], [l[i] for i in o], loc="upper center", ncol=5, frameon=False, fontsize=7.5, handlelength=2.2, columnspacing=1.4); fig.tight_layout(rect=(0, 0, 1, .93)); save(fig, OUT, "fig_over_time")


def curves(dev: dict, OUT: str) -> None:
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.6), gridspec_kw={"width_ratios": (1.15, 1)}); R = dev["first curve, by notes"]
    for c in ("one-day", "several-day"):
        k = [int(z) for z in R[c] if int(z) in (*P.NOTES, 32)]; k.sort(); y = [100 * R[c][str(z)] for z in k]; a.plot(k, y, color=KIND[c], lw=2, marker="o", ms=5, mec="white", mew=1); a.annotate(c, (k[1], y[1]), xytext=(9, -10) if c == "several-day" else (-6, 8), ha="left" if c == "several-day" else "right", textcoords="offset points", fontsize=8)
    a.set_xscale("log", base=2); a.set_xticks([1, 2, 4, 8, 16, 32], ["1", "2", "4", "8", "16", "32"]); a.minorticks_off(); a.set_ylim(0, 100); a.set_xlabel("Notes read, best first"); a.set_ylabel("Questions, percent"); a.set_title("Everything needed is among the notes", fontsize=8.5, loc="left"); grid(a)
    for c, s in (("one-day", -.1), ("several-day", .1)):
        v = dev[f"second curve|{c}"]; x = np.arange(3) + s; y = np.array([v[m][:3] for m in P.MODELS]) * 100; b.errorbar(x, y[:, 0], yerr=[y[:, 0] - y[:, 1], y[:, 2] - y[:, 0]], color=KIND[c], lw=0, elinewidth=1.2, marker="o", ms=6, mec="white", mew=1); b.plot(x, y[:, 0], color=KIND[c], lw=1.2, alpha=.6); b.annotate(c, (x[2], y[2, 0]), xytext=(9, -3), textcoords="offset points", fontsize=8)
    b.set_xticks(range(3), P.MODELS); b.set_xlim(-.4, 2.95); b.set_ylim(0, 100); b.set_xlabel("Size of the model, parameters"); b.set_title("Right answers when it is", fontsize=8.5, loc="left"); grid(b); fig.tight_layout(); save(fig, OUT, "fig_two_curves")


def taken(rows: list[dict], OUT: str) -> None:
    """which model the rule takes at each waiting time"""
    r = [z for z in rows if z["kind"] == "several-day"]; q = [z for z in rows if z["kind"] == "one-day"]; x = np.array([float(z["seconds"]) for z in r]); fig, ax = plt.subplots(figsize=(3.5, 2.2)); base = np.zeros(len(x))
    for m in P.MODELS: y = 50 * (np.array([float(z[f"rule uses {m}"]) for z in r]) + np.array([float(z[f"rule uses {m}"]) for z in q])); ax.fill_between(x, base, base + y, color=MODEL[m], lw=.8, ec="white"); i = int(np.argmax(y)); mid = np.where(y > .5 * y.max())[0]; i = int(mid[len(mid) // 2]); ax.text(x[i], base[i] + y[i] / 2, m, ha="center", va="center", fontsize=8.5, color="white" if m != "0.6B" else INK); base = base + y
    seconds_axis(ax, x[0], x[-1]); ax.set_ylim(0, 100); ax.set_ylabel("Questions, percent"); ax.set_title("Model that the rule of four takes", fontsize=8.5, loc="left"); fig.tight_layout(); save(fig, OUT, "fig_model_taken")


def main(RES: str, DEV: str, OUT: str) -> None:
    os.makedirs(OUT, exist_ok=True); rows = list(csv.DictReader(open(f"{RES}/over_time.csv"))); over_time(rows, OUT); taken(rows, OUT)
    if os.path.exists(f"{DEV}/development.json"): curves(json.load(open(f"{DEV}/development.json")), OUT)


if __name__ == "__main__": main(*sys.argv[1:])
