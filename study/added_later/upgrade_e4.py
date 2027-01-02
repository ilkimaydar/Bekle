#!/usr/bin/env python3
"""E4 of upgrade.py again (late answers), with the number of notes taken from the same table as the plan (see plans/LATER_COUNTS.md).
usage: python added_later/upgrade_e4.py [FOLDER]   -> upgrade_e4.json in FOLDER (results/ if none is named); reads the setup and the E4 block from upgrade.py beside it"""
import json, os, sys

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "upgrade.py"), encoding="utf-8").read()
setup = src[:src.index("out = {}\n")]
helper = src[src.index("def read_of(who, t):"):src.index("\n\n", src.index("def read_of(who, t):"))]
block = src[src.index("S = rows(\"seconds\")"):src.index("out[\"E4\"] = E4")]
old = ("    X = four(P.Table(right, tokens, V, T / (1 + gm)))\n", "        k = read_of(who, base)\n")
new = ("    t = P.Table(right, tokens, V, T / (1 + gm))\n    X = four(t)\n", "        k = read_of(who, t)\n")
for a, b in zip(old, new):
    assert block.count(a) == 1
    block = block.replace(a, b)
G = {"__name__": "e4", "__file__": __file__}
exec(compile(setup + "G = (SEVERAL, ONE, 'all')\n" + helper + "\n" + block, "e4", "exec"), G)
out = os.path.join(G["OUT"], "upgrade_e4.json")
json.dump(G["E4"], open(out, "w"), indent=1)
print("written", out)
for m, cell in G["E4"].items():
    if m != "ratios":
        print(m, cell["on time, percent of answers"]["rule"], {r: cell["lead"][r]["several-day"] for r in cell["lead"]})
