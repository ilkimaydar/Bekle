#!/usr/bin/env python3
"""The splits of E7 (dialogues with few and many notes, short and long best notes) a second time with the functions of upgrade_second.py
(its own integration over the wait and its own random numbers), compared with results/upgrade.json.
usage: python second_program/upgrade_second_splits.py   (kept in results/upgrade_second_splits.txt)"""
import os, sys
import numpy as np

source = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "upgrade_second.py"), encoding="utf-8").read()
exec(source.split("\n# E1: where the answers go")[0])           # setup, functions and the check of the sealed leads

report.clear()
worst.clear()
SPLITS = {"notes of the dialogue": np.array([float(q["notes"]) for q in Q]),
          "length of the sixteen best notes": np.array([float(q["tokens_16"]) for q in Q])}
for label, v in SPLITS.items():
    med = float(np.median(v))
    for side in ("at most the median", "above the median"):
        sel = [i for i in IDX["several-day"] if (v[i] <= med) == (side == "at most the median")]
        m = np.zeros((len(sel), len(DIA)))
        for a, i in enumerate(sel):
            m[a, DIA.index(int(Q[i]["dialogue"]))] = 1
        for r in WAYS[1:]:
            d = base["rule"][sel] - base[r][sel]
            drawn = (DRAWS @ (m.T @ d)) / np.maximum(DRAWS @ m.sum(0), 1e-12)
            p = float(d.mean())
            a, b = np.quantile(drawn, (.025, .975))
            here = [100 * p, 100 * (p + STRETCH * (a - p)), 100 * (p + STRETCH * (b - p))]
            there = first["E7"][f"{label}|{side}|{r}|several-day"]
            assert len(sel) == there[3], (label, side, len(sel), there[3])
            for j, (x, y) in enumerate(zip(here, there[:3])):
                compare("lead" if not j else "interval end", f"{label} | {side} | {r} | {j}", x, y, .3 if not j else .45)
            print(f"{label} | {side} | {r} | questions {len(sel)} | lead {here[0]:.4f} [{here[1]:.4f}, {here[2]:.4f}] | first {there[0]:.4f} [{there[1]:.4f}, {there[2]:.4f}] | clear {here[1] > 0} / {there[1] > 0}")

print("\n".join(report))
print("largest difference by group:", {k: round(float(v), 4) for k, v in worst.items()})
print("lines:", len(report), "| DIFFERENT:", sum(x.startswith("DIFFERENT") for x in report))
