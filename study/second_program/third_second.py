#!/usr/bin/env python3
"""The counts of added_later/third.py once more, with other code: own time rule, exact integrals over the logarithm of the wait instead of a grid, plain loops, own drawing of conversations (40,000 draws, other random numbers), own reading of the answers by the clock.
usage: python second_program/third_second.py   (compares with results/third.json, one line for each number, PASS or FAIL)"""
import json, math, os, random, sys
from from_rows import Q, STEPS, Y, hi, ids, lo, seal, stored
H = os.path.dirname(os.path.abspath(__file__))
first = json.load(open(H + "/../results/third.json")); BIG = [m for m, _ in STEPS][::-1]      # large model first
def clock(m, tokens): v = seal["speeds"][m]; return v["start"] + tokens / v["read"] + v["written"] * v["write"]


def menu(q, T):
    """what every model can do for this question within T seconds: (number of notes, share of right answers), with a third note whose value is the mean of two and four; and without it"""
    tok, plain, more = Q[q]["tokens"], {}, {}
    for m, ks in STEPS:
        fit = [k for k in ks if clock(m, tok[str(k)]) <= T]; k = max(fit) if fit else 0; plain[m] = more[m] = (k, float(Y[q][m, k]) if k else 0.0)
        if k < 4 and clock(m, (tok["2"] + tok["4"]) / 2) <= T: more[m] = (3, (Y[q][m, 2] + Y[q][m, 4]) / 2)
    return plain, more
def pick(can, need):
    for m in BIG:
        if can[m][0] >= need: return can[m][1]
    top = max(can[m][0] for m in BIG); return next(can[m][1] for m in BIG if can[m][0] == top)


NAMES = ["rule", "rule, third note", "size two, as tested", "size, as tested", "size", "size two", "size three", "notes", "middle"]; S = {a: {} for a in NAMES}
for q in ids:
    tok = Q[q]["tokens"]; ends = [clock(m, tok[str(k)]) for m, ks in STEPS for k in ks] + [clock(m, (tok["2"] + tok["4"]) / 2) for m in BIG]; ends = sorted([lo, hi] + [s for s in ends if lo < s < hi]); tot = dict.fromkeys(NAMES, 0.0)
    for a, b in zip(ends, ends[1:]):
        if b <= a: continue
        plain, more = menu(q, math.exp((math.log(a) + math.log(b)) / 2)); L = math.log(b) - math.log(a)
        for n, v in zip(NAMES, (pick(plain, 4), pick(more, 4), pick(plain, 2), pick(plain, 1), pick(more, 1), pick(more, 2), pick(more, 3), more["0.6B"][1], more["1.7B"][1])): tot[n] += v * L
    for n in NAMES: S[n][q] = tot[n] / math.log(hi / lo)
persons = sorted({Q[q]["person"] for q in ids}); own = {c: {p: [q for q in ids if Q[q]["person"] == p and Q[q]["kind"] == n] for p in persons} for c, n in (("several", "several-day"), ("one", "one-day"))}; parts = {"several": [("several", 1.0)], "one": [("one", 1.0)], "both": [("several", seal["shares"]["several-day"]), ("one", seal["shares"]["one-day"])]}
rnd = random.Random(2027); picks = []
for _ in range(40000):
    z = [0] * len(persons)
    for _ in persons: z[rnd.randrange(len(persons))] += 1
    picks.append(z)
wide = 2.0595 / 1.95996 * math.sqrt(26 / 25); diff = {"estimate": [], "end of an interval": []}; flips = []
import numpy as np      # only to add up the 40,000 draws
C = np.array(picks, float)
def interval(value, c):
    e, D = 0.0, np.zeros(len(C))
    for k, u in parts[c]: s = np.array([sum(value[q] for q in own[k][p]) for p in persons]); n = np.array([len(own[k][p]) for p in persons], float); e += u * s.sum() / n.sum(); D += u * (C @ s) / (C @ n)
    D = np.sort(D); a, b = D[int(.025 * len(D))], D[int(.975 * len(D)) - 1]; return [100 * e, 100 * (e + wide * (a - e)), 100 * (e + wide * (b - e))]
NEAR = {"estimate": .02, "end of an interval": .35}; bad = []      # points: grid against integral, and other random draws
def pair(name, here, there):
    for i, (x, y) in enumerate(zip(here, there)):
        what = "end of an interval" if i else "estimate"; diff[what].append((abs(x - y), name)); bad.append(abs(x - y) > NEAR[what])
        print("FAIL" if bad[-1] else "PASS", f"{name}{('', ', low end', ', high end')[i]}: here {x:.3f}, first program {y:.3f}")


for c in parts:
    for a in NAMES: pair(f"level, {c}, {a}", interval(S[a], c), first[f"level|{c}|{a}"])
    for tag, r in (("rule as tested", "rule"), ("both with a third note", "rule, third note")):
        for a in ("size", "size two", "size three", "notes", "middle"):
            here = interval({q: S[r][q] - S[a][q] for q in ids}, c); there = first[f"{tag}|{c}|{a}"]["lead"]; pair(f"lead, {tag}, {c}, {a}", here, there)
            if (here[1] > 0) != (there[1] > 0): flips.append((tag, c, a, round(here[1], 3), round(there[1], 3)))
# 26 independent dialogues instead of 85 in every draw
fixed = {m: {} for m in ("0.6B", "1.7B")}
for q in ids:
    tok = Q[q]["tokens"]
    for m, ks in STEPS:
        if m not in fixed: continue
        c = sorted([lo, hi] + [z for z in (clock(m, tok[str(k)]) for k in ks) if lo < z < hi]); fixed[m][q] = sum(menu(q, math.sqrt(a * b))[0][m][1] * math.log(b / a) for a, b in zip(c, c[1:]) if b > a) / math.log(hi / lo)
C26 = np.zeros((40000, len(persons)))
for row in C26:
    for _ in range(26): row[rnd.randrange(len(persons))] += 1
KEEP, C = C, C26
for c in parts:
    for a, there, value in (("size", "size", S["size, as tested"]), ("size two", "size two", S["size two, as tested"]), ("size with a third note", "size with a third note", S["size"]), ("notes", "notes", fixed["0.6B"]), ("middle", "middle", fixed["1.7B"])):
        here = interval({q: S["rule"][q] - value[q] for q in ids}, c); t = first[f"as if 26 dialogues|{c}|{there}"]; pair(f"as if 26 dialogues, {c}, {a}", here, t)
        if (here[1] > 0) != (t[1] > 0): flips.append(("as if 26 dialogues", c, a, round(here[1], 3), round(t[1], 3)))
C = KEEP
for k, v in diff.items(): print(f"{k}: {len(v)} pairs, largest difference {max(v)[0]:.3f} ({max(v)[1]})")
print("clear in one count and open in the other:", flips or "none")
# the clocked answers
n = {}
for z in [{"m": r["model"], "tokens": int(r["tokens"]), "s": float(r["s"])} for r in stored("rows", "seconds.csv") if r["what"] == "question"]:
    r = n.setdefault(z["m"], [0, 0, 0]); r[0] += 1; r[1] += z["s"] > clock(z["m"], z["tokens"]); r[2] += z["s"] > 1.2 * clock(z["m"], z["tokens"])
for m, (a, b, c) in n.items():
    t = first["clocked"][m]; bad.append((a, b, c) != (t["questions"], t["slower than the formula"], t["slower by more than 20 percent of the formula"])); print("FAIL" if bad[-1] else "PASS", f"answers by the clock, {m}: {b} of {a} slower than the formula, {c} by more than 20 percent")
print(f"{len(bad) - sum(bad)} of {len(bad)} numbers agree"); sys.exit(1 if any(bad) else 0)
