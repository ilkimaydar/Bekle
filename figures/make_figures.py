"""The two pictures of the front page. map: wait and reading speed, and the right answers of four ways to spend the wait. cost: how far the rule is ahead if a wrong answer costs something. Started by plot_bekle_figures.py, which names the folder in FIGURE_FOLDER."""
import csv
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                              # noqa: E402
import numpy as np                                                           # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from bekle import Machine                                                    # noqa: E402

INK, SOFT, LINE, RULE = "#1c2327", "#56616a", "#cfd6da", "#257de0"
BAND = {"0.6B": "#dce9fa", "1.7B": "#9dc3f3", "4B": "#2f6fc4"}                # one hue, darker with the size of the file
plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": LINE, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})


def steps(m):
    """the waits at which the rule changes its plan on the machine of the study: [(from second, model, notes), ...]"""
    out, last = [], None
    for w in np.exp(np.linspace(np.log(0.9), np.log(60), 6000)):
        p = m.plan(float(w))
        now = (p.model, p.notes) if p else None
        if now != last:
            out.append((float(w), *now) if now else (float(w), None, 0))
            last = now
    return out


def cost(folder):
    """six charts: rows are the two kinds of questions, columns the three other ways; drawn from what added_later/cost.py counted"""
    there = os.path.join(HERE, "..", "study", "results")
    with open(os.path.join(there, "cost.csv"), encoding="utf-8", newline="") as f:
        R = list(csv.DictReader(f))
    with open(os.path.join(there, "cost.json"), encoding="utf-8") as f:
        K = json.load(f)
    fig, ax = plt.subplots(2, 3, figsize=(9.6, 4.9), sharex=True, sharey="row", gridspec_kw={"hspace": .16, "wspace": .1})
    for i, (kind, name, low, high) in enumerate((("several", "several days needed", -5, 15.5), ("one", "one day is enough", -5, 21))):
        for j, (way, title) in enumerate((("size", "ahead of the largest file"), ("middle", "ahead of 1.7B alone"), ("notes", "ahead of 0.6B alone"))):
            a, q, k = ax[i][j], [r for r in R if r["kind"] == kind and r["way"] == way], K[f"{kind}|{way}"]
            x, y, lo, hi = (np.array([float(r[c]) for r in q]) for c in ("cost", "lead", "low", "high"))
            at, turn, gone, clear = (lambda v: float(np.interp(v, x, y))), k["low end crosses zero at"], k["lead is gone at"], bool(lo[0] > 0)      # noqa: B023
            a.fill_between(x, lo, hi, color=RULE, alpha=.15, lw=0)
            a.axhline(0, color=INK, lw=.9)
            for start, end, sure in ([(0, 1, clear)] if turn is None else [(0, turn, clear), (turn, 1, not clear)]):
                a.plot([start, end], [at(start), at(end)], color=RULE, lw=2.4 if sure else 1.6, ls="-" if sure else (0, (2.4, 1.8)))
            for v in (turn, gone):
                if v is not None:
                    a.plot(v, at(v), "o", ms=6, color=RULE, markeredgecolor="white", markeredgewidth=1)
                    a.annotate(f"{v:.2f}", (v, at(v)), xytext=(4, 9), textcoords="offset points", fontsize=9, color=INK)
            up = 1 if y[-1] > 0 else -1
            a.text(.995, y[-1] + up * (high - low) * .035, f"{y[-1]:.1f}".replace("-", "\u2212"), ha="right", va="bottom" if up > 0 else "top", fontsize=9, color=SOFT)
            a.set(xlim=(0, 1), ylim=(low, high))
            a.set_xticks((0, .5, 1), ("0", "0.5", "1"))
            a.tick_params(length=0)
            a.grid(axis="y", color=LINE, lw=.6)
            a.set_axisbelow(True)
            if i == 0:
                a.set_title(title, loc="left", fontsize=10, fontweight="bold")
        ax[i][0].set_ylabel(name + "\npoints ahead")
    ax[1][1].set_xlabel("what a wrong answer costs (a right one brings 1, a refusal 0)")
    fig.text(.125, .955, "Solid: the lead is clear, its whole 95 percent interval lies above zero. Dashed: it is not.", fontsize=9, color=SOFT)
    save(fig, folder, "cost")


def save(fig, folder, name):
    for e in ("pdf", "png"):
        fig.savefig(os.path.join(folder, f"{name}.{e}"), dpi=200, bbox_inches="tight", pad_inches=.06, metadata={"CreationDate": None, "ModDate": None} if e == "pdf" else {"Software": None})
    plt.close(fig)


def main(folder):
    m = Machine.study()
    speed = m.speeds["1.7B"]["read"]
    S = steps(m)
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.6, 3.9), gridspec_kw={"width_ratios": [1.45, 1], "wspace": .62})
    x, y = np.array([1, 60.0]), (12, 900)
    edge = lambda second: second * speed / x                                 # noqa: E731  on a machine q times as fast everything happens q times earlier
    top = np.full(2, y[1] * 4.0)
    for i, (start, model, notes) in enumerate(S):
        if model is None:
            continue
        end = edge(S[i + 1][0]) if i + 1 < len(S) else top
        a.fill_between(x, edge(start), end, color=BAND[model], linewidth=0)
        new = i == 0 or S[i - 1][1] != model
        a.plot(x, edge(start), color="white", lw=2.2 if new else .8, ls="-" if new else (0, (4, 3)))
    a.set(xscale="log", yscale="log", xlim=(1, 60), ylim=y, xlabel="seconds that you are willing to wait", ylabel="tokens per second that the 1.7B file reads")
    a.set_xticks([1, 2, 5, 10, 20, 60], ["1", "2", "5", "10", "20", "60"])
    a.set_yticks([20, 50, 100, 200, 500], ["20", "50", "100", "200", "500"])
    a.minorticks_off()
    a.axhline(speed, color=INK, lw=.9, ls=(0, (1, 2)))
    a.text(57, speed * 1.09, "our server", ha="right", fontsize=8.5, color="white")
    a.text(1.65, 17.5, "no time\nfor a note", ha="center", va="center", fontsize=8.5, color=SOFT)
    box = lambda c: {"facecolor": c, "edgecolor": "none", "pad": .2}        # noqa: E731  hides the dashed line behind a name
    mid = lambda k, height: float(np.sqrt(S[k][0] * (S[k + 1][0] if k + 1 < len(S) else S[k][0] * 1.75)) * speed / height)      # noqa: E731  middle of a strip, at this height of the map
    for model, k in (("0.6B", 1), ("1.7B", 3), ("4B", 5)):                     # the border between the two strips of each file
        a.text(S[k][0] * speed / 58, 58, model, ha="center", va="center", fontsize=11.5, fontweight="bold", color="white" if model == "4B" else INK, bbox=box(BAND[model]))
    for k in range(len(S)):
        a.text(mid(k, 30), 30, S[k][2], ha="center", va="center", fontsize=9, color="white" if S[k][1] == "4B" else INK)
    a.text(1.15, 30, "notes read:", ha="left", va="center", fontsize=8.5, color=SOFT)
    a.set_title("Which file, for which wait", loc="left", fontsize=10.5, fontweight="bold")
    with open(os.path.join(HERE, "..", "results_bekle", "tables", "ways.csv"), encoding="utf-8", newline="") as f:
        T = {r["way"]: r for r in csv.DictReader(f)}
    ways = (("the rule: four notes first, then size", "four notes first,\nthen size"), ("always the 1.7B file", "always 1.7B"), ("the largest file that has time for one note", "largest file with\ntime for one note"), ("always the 0.6B file", "always 0.6B"))
    for i, (k, name) in enumerate(ways):
        c = RULE if i == 0 else "#8a959c"
        for kind in ("several", "one"):
            v, lo, hi = (float(T[k][f"{kind}_{q}"]) for q in ("right", "low", "high"))
            b.plot([lo, hi], [-i, -i], color=c, lw=1.4, alpha=.45, solid_capstyle="round")
            b.plot(v, -i, "o", ms=7.5, color=c, markeredgecolor="white", markeredgewidth=1)
            b.text(v, -i + .2, f"{v:.0f}", ha="center", va="bottom", fontsize=9, fontweight="bold" if i == 0 else "normal", color=INK)
        b.text(-3, -i, name, ha="right", va="center", fontsize=9.2, fontweight="bold" if i == 0 else "normal")
    b.text(float(T[ways[0][0]]["several_right"]), .72, "several days\nneeded", ha="center", va="bottom", fontsize=8.5, color=SOFT)
    b.text(float(T[ways[0][0]]["one_right"]), .72, "one day is\nenough", ha="center", va="bottom", fontsize=8.5, color=SOFT)
    b.set(xlim=(0, 65), ylim=(-3.6, 1.55), yticks=[], xticks=(0, 20, 40, 60), xlabel="right answers, percent, mean over all waits")
    b.spines["left"].set_visible(False)
    b.set_title("What it gave in our test", loc="left", fontsize=10.5, fontweight="bold", x=-.62)
    save(fig, folder, "map")


if __name__ == "__main__":
    main(os.environ.get("FIGURE_FOLDER", "."))
    cost(os.environ.get("FIGURE_FOLDER", "."))
