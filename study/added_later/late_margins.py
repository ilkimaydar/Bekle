#!/usr/bin/env python3
"""Counts A and B of the second part of plans/LATER_COUNTS.md, each by the code of upgrade.py (sealed table and interval) and by the code of second_program/upgrade_second.py:
A, the lead of the rule if every way plans with the margin for late answers that serves it best; B, on how many of 200 machines with unequal speeds the rule is clearly ahead.
usage: python added_later/late_margins.py [FOLDER]   -> late_margins.json in FOLDER (results/ if none is named); reads results/upgrade.json. Several minutes."""
import json, math, os, sys
import numpy as np

FIRSTDIR = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(FIRSTDIR)
TOOLS = os.path.join(STUDY, "second_program")
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(STUDY, "results")
M = (0.0, 0.1, 0.25)
GROUPS = ("several-day", "one-day", "all")

# ---- first count: the code of upgrade.py (setup and E4), which keeps the values of every question
src = open(os.path.join(FIRSTDIR, "upgrade.py"), encoding="utf-8").read()
setup = src[:src.index("out = {}\n")]
helper = src[src.index("def read_of(who, t):"):src.index("\n\n", src.index("def read_of(who, t):"))]
block = src[src.index("S = rows(\"seconds\")"):src.index("out[\"E4\"] = E4")]
for old, new in (("    X = four(P.Table(right, tokens, V, T / (1 + gm)))\n", "    t = P.Table(right, tokens, V, T / (1 + gm))\n    X = four(t)\n"),
                 ("        k = read_of(who, base)\n", "        k = read_of(who, t)\n"),
                 ("        acc[w] = (g * in_time).mean(1)\n", "        acc[w] = (g * in_time).mean(1)\n        KEEP[gm, w] = acc[w]\n")):
    assert block.count(old) == 1
    block = block.replace(old, new)
argv, sys.argv = sys.argv, ["x", OUT]
A = {"__name__": "first", "__file__": os.path.join(FIRSTDIR, "upgrade.py"), "KEEP": {}}
exec(compile(setup + "G = (SEVERAL, ONE, 'all')\nbase = P.Table(right, tokens, V, T)\n" + helper + "\n" + block, "first", "exec"), A)
sys.argv = argv

# ---- second count: the functions of upgrade_second.py
s2 = open(os.path.join(TOOLS, "upgrade_second.py"), encoding="utf-8").read()
s2 = s2[:s2.index("report, worst = [], {}")]
s2 = s2.replace("first, late = json.load(open(FIRST)), json.load(open(LATE))", "first, late = None, None")
sys.argv = ["x"]
B = {"__name__": "second", "__file__": os.path.join(TOOLS, "upgrade_second.py")}
exec(compile(s2, "second", "exec"), B)
sys.argv = argv

WAYS = ("rule", "Size-First", "Notes-Only", "Fixed-Middle")
second = {(g, w): B["per_question"](w, late_margin=g) for g in M for w in WAYS}
out = {"best margin": {}, "level": {}, "lead": {}, "second": {"level": {}, "lead": {}, "best margin": {}}}
for g in GROUPS:
    for w in WAYS:
        lv = {m: A["point"](A["KEEP"][m, w], g) for m in M}
        lv2 = {m: B["pooled"](second[m, w], g) for m in M}
        out["best margin"].setdefault(g, {})[w] = max(M, key=lv.get)
        out["second"]["best margin"].setdefault(g, {})[w] = max(M, key=lv2.get)
        out["level"].setdefault(g, {})[w] = {f"{m:g}": lv[m] for m in M}
        out["second"]["level"].setdefault(g, {})[w] = {f"{m:g}": round(float(lv2[m]), 4) for m in M}
    b, b2 = out["best margin"][g], out["second"]["best margin"][g]
    for r in WAYS[1:]:
        out["lead"].setdefault(g, {})[r] = A["iv"](A["KEEP"][b["rule"], "rule"] - A["KEEP"][b[r], r], g)
        out["second"]["lead"].setdefault(g, {})[r] = [round(float(x), 4) for x in B["boot"](second[b2["rule"], "rule"] - second[b2[r], r], g)]
    print("A", g, b, out["lead"][g], "| second", b2, out["second"]["lead"][g], flush=True)

# ---- B: machines of unequal speeds, the same 200 machines of each family
V, Q, ORDER = B["V"], B["Q"], B["ORDER"]
rng = np.random.default_rng(20270101)
F = {"own": np.exp(rng.uniform(np.log(1 / 3), np.log(3), (2000, 3)))}
F["common and own"] = np.exp(rng.uniform(np.log(1 / 3), np.log(3), (2000, 1))) * np.exp(rng.uniform(np.log(1 / 1.5), np.log(1.5), (2000, 3)))
first = json.load(open(os.path.join(STUDY, "results", "upgrade.json")))["E3"]
B["DRAWS"] = B["DRAWS"][:2000]
out["machines"] = {}
for fam in F:
    n = {r: [0, 0] for r in WAYS[1:]}
    for f in F[fam][:200]:
        acc = {w: np.zeros(len(Q)) for w in WAYS}
        for i in B["IDX"]["several-day"]:
            q = Q[i]
            S = {}
            for (m, k) in q["s"]:
                j, v = ORDER.index(m), V[m]
                S[m, k] = v["start"] * f[j] + float(q[f"tokens_{k}"]) * f[j] / v["read"] + v["written"] * v["write"] * f[j]
            for w in WAYS:
                acc[w][i] = B["accuracy"](q, w, q["right"], seconds=S)
        for r in WAYS[1:]:
            v = B["boot"](acc["rule"] - acc[r], "several-day")
            n[r][0] += v[1] > 0
            n[r][1] += v[2] < 0
    for r in WAYS[1:]:
        c = first[fam][f"{r}|several-day"]
        out["machines"][f"{fam}|{r}"] = {"rule clearly ahead, first": c["rule clearly ahead, of 200"], "rule clearly ahead, second": int(n[r][0]),
                                         "rival clearly ahead, first": c["rival clearly ahead, of 200"], "rival clearly ahead, second": int(n[r][1])}
        print("B", fam, r, out["machines"][f"{fam}|{r}"], flush=True)
json.dump(out, open(os.path.join(OUT, "late_margins.json"), "w"), indent=1)
