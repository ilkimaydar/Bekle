#!/usr/bin/env python3
"""The counts of added_later/cost.py once more, with other code: time rule and plans of from_rows.py, exact integrals over the logarithm of the wait instead of a grid, plain loops, own drawing of dialogues (4,000 draws, other random numbers).
usage: python second_program/cost_second.py   (compares with results/cost.json, one line for each number, PASS or FAIL; kept in results/cost_second.txt)"""
import json, math, os, random, sys
from from_rows import NO, Q, STEPS, Y, hi, ids, lo, seal
H = os.path.dirname(os.path.abspath(__file__))
first = json.load(open(H + "/../results/cost.json")); KIND = {"several": "several-day", "one": "one-day"}; SIZES = [m for m, _ in STEPS][::-1]      # large model first

def seconds(q, m, tokens): v = seal["speeds"][m]; return v["start"] + tokens / v["read"] + v["written"] * v["write"]
def value(q, p, what):      # one stored answer: correct, wrong
    if p is None: return 0.0
    right = Y[q][p]; return float(right) if what == "correct" else float(not right and not NO[q][p])
def choose(q, T, way):
    """list of (share, plan): what the way reads for this question within T seconds"""
    tok = Q[q]["tokens"]; can = {m: [k for k in ks if seconds(q, m, tok[str(k)]) <= T] for m, ks in STEPS}; most = lambda m: max(can[m], default=0)
    if way in ("0.6B", "1.7B"): return [(1.0, (way, most(way)))] if can[way] else []
    if isinstance(way, tuple):      # at least three notes; the second number: how much of the value of three notes is that of two
        half = (tok["2"] + tok["4"]) / 2
        for m in SIZES:
            if most(m) >= 4: return [(1.0, (m, most(m)))]
            if seconds(q, m, half) <= T: return [(way[1], (m, 2)), (1 - way[1], (m, 4))]
        way = 4
    for m in SIZES:
        if most(m) >= way: return [(1.0, (m, most(m)))]
    top = max(most(m) for m in SIZES); return [(1.0, (next(m for m in SIZES if most(m) == top), top))] if top else []


def mean_over_waits(q, way):
    tok = Q[q]["tokens"]; cuts = {seconds(q, m, tok[str(k)]) for m, ks in STEPS for k in ks} | {seconds(q, m, (tok["2"] + tok["4"]) / 2) for m in SIZES}; cuts = sorted({lo, hi, *(s for s in cuts if lo < s < hi)}); c = w = 0.0
    for a, b in zip(cuts, cuts[1:]):
        for share, p in choose(q, math.sqrt(a * b), way): c += share * value(q, p, "correct") * math.log(b / a); w += share * value(q, p, "wrong") * math.log(b / a)
    return c / math.log(hi / lo), w / math.log(hi / lo)


WAYS = {"rule": 4, "size": 1, "size two": 2, "size three": ("three", .5), "notes": "0.6B", "middle": "1.7B", "size three, as two": ("three", 1.0), "size three, as four": ("three", 0.0)}; S = {a: {q: mean_over_waits(q, n) for q in ids} for a, n in WAYS.items()}
people = sorted({Q[q]["person"] for q in ids}); mine = {c: {p: [q for q in ids if Q[q]["person"] == p and Q[q]["kind"] == n] for p in people} for c, n in KIND.items()}; weight = {"several": {"several": 1.0}, "one": {"one": 1.0}, "both": {"several": seal["shares"]["several-day"], "one": seal["shares"]["one-day"]}}
rnd = random.Random(11); picks = [rnd.choices(range(len(people)), k=len(people)) for _ in range(4000)]; wide = 2.0595 / 1.95996 * math.sqrt(26 / 25); diffs = {"estimate": [], "end of an interval": [], "cost": []}


NEAR = {"estimate": .02, "end of an interval": .35, "cost": .03}      # points, points, cost: grid against integral, and other random draws
def pair(what, name, here, there, unit="points"):
    both = here is not None and there is not None; good = abs(here - there) <= NEAR[what] if both else here is there; diffs[what].append((abs(here - there) if both else 0.0 if good else 9.0, name, good))
    print("PASS" if good else "FAIL", f"{name}: here", *(("no such cost" if v is None else f"{v:.3f}") + z for v, z in ((here, ", first program"), (there, ""))))


for c, parts in weight.items():
    n = {k: [len(mine[k][p]) for p in people] for k in parts}
    for a in WAYS:
        for j, what in enumerate(("correct", "wrong")): pair("estimate", f"{c}, {a}: {what}", 100 * sum(u * sum(S[a][q][j] for q in ids if Q[q]["kind"] == KIND[k]) / sum(n[k]) for k, u in parts.items()), first[f"share|{c}|{a}|{what}"][0])
    for a in list(WAYS)[1:]:
        d = {k: [[sum(S["rule"][q][j] - S[a][q][j] for q in mine[k][p]) for p in people] for j in (0, 1)] for k in parts}; P = [sum(u * sum(d[k][j]) / sum(n[k]) for k, u in parts.items()) for j in (0, 1)]
        D = [tuple(sum(u * sum(d[k][j][i] for i in z) / max(1, sum(n[k][i] for i in z)) for k, u in parts.items()) for j in (0, 1)) for z in picks]
        def lead(x):
            e = P[0] - x * P[1]; Z = sorted(r - x * s for r, s in D); return [100 * e, 100 * (e + wide * (Z[100] - e)), 100 * (e + wide * (Z[-101] - e))]
        for x, k in ((0, "lead at 0"), (.5, "lead at 0.5"), (1, "lead at 1")):
            for i, v in enumerate(lead(x)): pair("end of an interval" if i else "estimate", f"{c}, rule against {a}, cost {x}{['', ', low end', ', high end'][i]}", v, first[f"{c}|{a}"][k][i])
        gone = P[0] / P[1] if P[1] and 0 <= P[0] / P[1] <= 1 else None; pair("cost", f"{c}, rule against {a}: the lead is gone at", gone, first[f"{c}|{a}"]["lead is gone at"])
        low = [lead(x / 200)[1] for x in range(201)]; turn = next((x / 200 for x in range(1, 201) if (low[x - 1] > 0) != (low[x] > 0)), None); pair("cost", f"{c}, rule against {a}: the low end crosses zero at", turn, first[f"{c}|{a}"]["low end crosses zero at"])
for c, n in KIND.items():      # the cost at which a way has as little as an assistant that never answers; two leads without the widening for 26 people
    for a in ("rule", "size", "notes", "middle"): e = [sum(S[a][q][j] for q in ids if Q[q]["kind"] == n) for j in (0, 1)]; pair("cost", f"{c}, {a}: as little as never answering, at", e[0] / e[1], first[f"below zero|{c}|{a}"])
    for a in ("notes", "middle"):
        m, d = [len(mine[c][p]) for p in people], [sum(S["rule"][q][0] - S[a][q][0] for q in mine[c][p]) for p in people]; Z = sorted(sum(d[i] for i in z) / max(1, sum(m[i] for i in z)) for z in picks)
        for i, v in enumerate((sum(d) / sum(m), Z[100], Z[-101])): pair("end of an interval" if i else "estimate", f"{c}, rule against {a}, not widened{['', ', low end', ', high end'][i]}", 100 * v, first[f"without the stretch|{c}|{a}"][i])
for k, v in diffs.items(): print(f"{k}: {len(v)} pairs, largest difference {max(v)[0]:.3f} ({max(v)[1]})")
z = [x[2] for v in diffs.values() for x in v]; print(f"{sum(z)} of {len(z)} numbers agree"); sys.exit(0 if all(z) else 1)
