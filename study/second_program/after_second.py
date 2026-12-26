#!/usr/bin/env python3
"""The counts of added_later/after.py once more, with other code: time rule and plans of from_rows.py, exact integrals over the logarithm of the wait instead of a grid, plain loops, own drawing of dialogues.
usage: python second_program/after_second.py   (compares with results/after.json, one line for each number, PASS or FAIL)"""
import json, math, os, random, sys
import from_rows
H = os.path.dirname(os.path.abspath(__file__)); G = vars(from_rows); Q, ids, Y, seal, STEPS, plan = (G[k] for k in ("Q", "ids", "Y", "seal", "STEPS", "plan")); lo, hi = seal["ends"]
first = json.load(open(H + "/../results/after.json")); NEED = {"rule": 4, "small": "0.6B", "largest": 1, "middle": "1.7B"}; KIND = {"several": "several-day", "one": "one-day"}; worst, bad = [], []
base = json.loads(json.dumps(seal["speeds"]))
def speed(q):
    for m, v in base.items(): seal["speeds"][m].update(start=v["start"] / q, read=v["read"] * q, write=v["write"] / q)
def part(q, need, a, b):
    """integral of the right answers over ln T between a and b, divided by ln(b/a)"""
    cuts = sorted({a, b, *(s for m, ks in STEPS for k in ks if a < (s := G["sec"](q, m, k)) < b)}); tot = 0.0
    for x, y in zip(cuts, cuts[1:]): p = plan(q, math.sqrt(x * y), need); tot += (Y[q][p] if p else 0) * math.log(y / x)
    return tot / math.log(b / a)
def mean(v): return sum(v) / len(v)
def check(name, here, there, tol): good = abs(here - there) <= tol; worst.append((abs(here - there), name)); bad.extend([] if good else [name]); print("PASS" if good else "FAIL", f"{name}: here {here:.2f}, first program {there:.2f}")
c1, c2 = first["limits"]; I = {c: [q for q in ids if Q[q]["kind"] == n] for c, n in KIND.items()}
for c in KIND:
    for r, a, b in (("below", lo, c1), ("between", c1, c2), ("above", c2, hi)):
        L = {w: 100 * mean([part(q, n, a, b) for q in I[c]]) for w, n in NEED.items()}
        for w in NEED: check(f"{c}, {r}, {w}: level", L[w], first[f"region|{c}|{r}|{w}"]["level"][0], .15)
        for w in ("small", "largest", "middle"): check(f"{c}, {r}: rule ahead of {w}", L["rule"] - L[w], first[f"region|{c}|{r}|{w}"]["rule ahead"][0], .15)
    for w in NEED:      # single waits
        z = first[f"worst wait|{c}|{w}"]; T = z["seconds"]; lev = {v: 100 * mean([(Y[q][p] if (p := plan(q, T, n)) else 0) for q in I[c]]) for v, n in NEED.items()}
        check(f"{c}: {w} at its worst wait, behind the best", max(lev.values()) - lev[w], z["behind the best"], .01)
    z = first[f"dip|{c}"]; T = z["seconds"]; check(f"{c}: size first at {T:.2f} s", 100 * mean([(Y[q][p] if (p := plan(q, T, 1)) else 0) for q in I[c]]), z["largest"][0], .01)
import csv
M = {(r["machine"], r["kind"], r["way"]): r for r in csv.DictReader(open(H + "/../results/machines.csv"))}
for n, f_ in (("third", 1 / 3), ("this", 1.0), ("three", 3.0)):
    speed(f_)
    for c in KIND:
        for w, need in NEED.items(): check(f"machine {n}, {c}, {w}", 100 * mean([part(q, need, lo, hi) for q in I[c]]), float(M[n, c, w]["right"]), .15)
speed(1.0)
def fits(q, T): return [(m, k) for m, ks in STEPS for k in ks if G["sec"](q, m, k) <= T]
def over(q, f): 
    cuts = sorted({lo, hi, *(s for m, ks in STEPS for k in ks if lo < (s := G["sec"](q, m, k)) < hi)}); return sum(f(q, math.sqrt(x * y)) * math.log(y / x) for x, y in zip(cuts, cuts[1:])) / math.log(hi / lo)
for c in KIND:
    check(f"{c}: some fitting plan is correct", 100 * mean([over(q, lambda q, T: max([Y[q][p] for p in fits(q, T)], default=0)) for q in I[c]]), first[f"any fitting plan|{c}"][0], .15)
    for w, n in NEED.items():
        h = lambda q, T: (1.0 if (p := plan(q, T, n)) and not Y[q][p] and G["NO"][q][p] else 0.0); check(f"{c}: {w}, refused", 100 * mean([over(q, h) for q in I[c]]), first[f"answers|{c}|{w}"]["refused"][0], .15)
r = random.Random(3); people = sorted({Q[q]["person"] for q in ids}); by = {p: [q for q in ids if Q[q]["person"] == p] for p in people}
def interval(d, B=2000):      # whole dialogues, widened for 26 writers as in the study
    e = mean(list(d.values())); Z = []
    for _ in range(B): z = [d[q] for p in r.choices(people, k=len(people)) for q in by[p] if q in d]; Z.append(mean(z))
    Z.sort(); g = 2.0595 / 1.95996 * math.sqrt(26 / 25); return e + g * (Z[int(.025 * B)] - e), e + g * (Z[int(.975 * B) - 1] - e)
for c, reg, a, b, w in (("several", "between", c1, c2, "largest"), ("one", "between", c1, c2, "largest"), ("several", "above", c2, hi, "small"), ("several", "above", c2, hi, "middle"), ("several", "below", lo, c1, "middle"), ("one", "between", c1, c2, "middle")):
    x = interval({q: 100 * (part(q, 4, a, b) - part(q, NEED[w], a, b)) for q in I[c]}); y = first[f"region|{c}|{reg}|{w}"]["rule ahead"]
    for k, n in ((0, "low"), (1, "high")): check(f"{c}, {reg}: rule ahead of {w}, {n} end", x[k], y[k + 1], .5)
print(f"largest difference {max(worst)[0]:.3f} ({max(worst)[1]})"); print(f"{len(worst) - len(bad)} of {len(worst)} numbers agree"); sys.exit(1 if bad else 0)
