#!/usr/bin/env python3
"""The counts of added_later/upgrade.py, upgrade_e4.py and late_cost.py a second time. It imports nothing of the study: it reads the stored rows,
finds the waits at which any plan changes and integrates over the logarithm of the wait exactly, and draws its own random numbers.
usage: python second_program/upgrade_second.py   (compares with results/upgrade.json, upgrade_e4.json and late_cost.json, one line for each number, ok or DIFFERENT; kept in results/upgrade_second.txt)"""
import csv, json, math, os, sys
import numpy as np

STUDY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROWS, SEAL = os.path.join(STUDY, "results", "rows"), os.path.join(STUDY, "results", "seal.json")
FIRST, LATE = os.path.join(STUDY, "results", "upgrade.json"), os.path.join(STUDY, "results", "late_cost.json")
seal = json.load(open(SEAL))
first, late = json.load(open(FIRST)), json.load(open(LATE))
GRID = {"0.6B": [2, 4, 8, 16], "1.7B": [1, 2, 4, 8, 16], "4B": [1, 2, 4, 8]}
ORDER = ["0.6B", "1.7B", "4B"]
V, lo, hi = seal["speeds"], seal["ends"][0], seal["ends"][1]
share = seal["shares"]
UNITS = seal["writers"]


def read(name):
    with open(os.path.join(ROWS, name + ".csv"), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


Q = read("test_questions")
RIGHT = {r["question"]: r for r in read("test_right")}
REF = {r["question"]: r for r in read("test_refused")}
for q in Q:
    q["s"] = {}
    for m, ks in GRID.items():
        for k in ks:
            v = V[m]
            q["s"][m, k] = v["start"] + float(q[f"tokens_{k}"]) / v["read"] + v["written"] * v["write"]
    q["right"] = {p: int(float(RIGHT[q["question"]][f"{p[0]} {p[1]}"])) for p in q["s"]}
    q["refused"] = {p: int(float(REF[q["question"]][f"{p[0]} {p[1]}"])) for p in q["s"]}
RATIO = {}
for r in read("seconds"):
    if r["what"] == "question":
        v = V[r["model"]]
        RATIO.setdefault(r["model"], []).append(float(r["s"]) / (v["start"] + float(r["tokens"]) / v["read"] + v["written"] * v["write"]))
RATIO = {m: np.sort(x) for m, x in RATIO.items()}
KIND = ["several-day", "one-day"]
IDX = {k: [i for i, q in enumerate(Q) if q["kind"] == k] for k in KIND}


def choose(seconds, way, wait):
    """the plan (model, notes) of a way at this wait, or None"""
    K = {}
    for m, ks in GRID.items():
        fit = [k for k in ks if seconds[m, k] <= wait]
        K[m] = max(fit) if fit else 0
    if way in ("Notes-Only", "Fixed-Middle"):
        m = "0.6B" if way == "Notes-Only" else "1.7B"
        return (m, K[m]) if K[m] else None
    need = 4 if way == "rule" else int(way.split()[1]) if way.startswith("min ") else 1
    large = [m for m in ORDER if K[m] >= need]
    if large:
        return (large[-1], K[large[-1]])
    top = max(K.values())
    if not top:
        return None
    m = [m for m in ORDER if K[m] == top][-1]
    return (m, top)


def pieces(seconds, a, b, shift=1.0):
    """(from, to) between two changes of any plan, in [a, b]; shift: a plan is taken when s <= wait / shift"""
    cut = sorted({a, b} | {s * shift for s in seconds.values() if a < s * shift < b})
    return list(zip(cut[:-1], cut[1:]))


def accuracy(q, way, value, a=lo, b=hi, seconds=None, uniform=False, late_margin=None):
    """integral over the waits of value[plan]; logarithmic weights, or uniform seconds"""
    S = seconds or q["s"]
    total = 0.0
    shift = 1.0 if late_margin is None else 1.0 + late_margin
    for x, y in pieces(S, a, b, shift):
        plan = choose(S, way, math.sqrt(x * y) / shift)
        if plan is None or not value[plan]:
            continue
        if late_margin is None:
            w = (y - x) / (b - a) if uniform else math.log(y / x) / math.log(b / a)
        else:  # answered in time: the clocked seconds ratio * s must not exceed the wait
            start = np.maximum(x, RATIO[plan[0]] * S[plan])
            w = float(np.mean(np.where(start < y, np.log(y / np.minimum(start, y)), 0.0))) / math.log(b / a)
        total += value[plan] * w
    return total


def per_question(way, **kw):
    return np.array([accuracy(q, way, q["right"], **kw) for q in Q])


def pooled(v, g):
    if g == "all":
        return 100 * sum(share[k] * v[IDX[k]].mean() for k in KIND)
    return 100 * v[IDX[g]].mean()


rng = np.random.default_rng(990001)
DIA = sorted({int(q["dialogue"]) for q in Q})
DRAWS = rng.multinomial(len(DIA), np.ones(len(DIA)) / len(DIA), size=10000).astype(float)
from scipy.stats import t as student  # noqa: E402
STRETCH = student.ppf(.975, UNITS - 1) / 1.959963984540054 * math.sqrt(UNITS / (UNITS - 1))
SUMS = {}
for k in KIND:
    m = np.zeros((len(IDX[k]), len(DIA)))
    for a, i in enumerate(IDX[k]):
        m[a, DIA.index(int(Q[i]["dialogue"]))] = 1
    SUMS[k] = m


def boot(v, g):
    parts = [(1.0, g)] if g != "all" else [(share[k], k) for k in KIND]
    D = sum(c * (DRAWS @ (SUMS[k].T @ v[IDX[k]])) / np.maximum(DRAWS @ SUMS[k].sum(0), 1e-12) for c, k in parts)
    p = pooled(v, g) / 100
    a, b = np.quantile(D, (.025, .975))
    return [100 * p, 100 * (p + STRETCH * (a - p)), 100 * (p + STRETCH * (b - p))]


report, worst = [], {}
if first:                              # E4 as corrected (upgrade_e4.py)
    first["E4"] = json.load(open(os.path.join(STUDY, "results", "upgrade_e4.json")))


def compare(group, name, here, there, limit):
    d = abs(here - there)
    worst[group] = max(worst.get(group, 0.0), d)
    report.append(f"{'ok' if d <= limit else 'DIFFERENT'} {group} | {name} | here {here:.4f} first {there:.4f}")


WAYS = ["rule", "Size-First", "Notes-Only", "Fixed-Middle"]
G = ["several-day", "one-day", "all"]
base = {w: per_question(w) for w in WAYS}
for g in G:
    for r in WAYS[1:]:
        for i, (a, b) in enumerate(zip(boot(base["rule"] - base[r], g), first["check"][g][r])):
            compare("check" if not i else "interval", f"{g} {r} {i}", a, b, .15 if not i else .45)

# E1: where the answers go, and the split of the leads
for w in WAYS:
    for k in KIND:
        acc = dict.fromkeys(first["E1"][f"{w}|{k}"], 0.0)
        for i in IDX[k]:
            q = Q[i]
            for x, y in pieces(q["s"], lo, hi):
                plan = choose(q["s"], w, math.sqrt(x * y))
                wt = math.log(y / x) / math.log(hi / lo) / len(IDX[k])
                if plan is None:
                    acc["no plan fits"] += wt
                    continue
                miss = int(q["rank_by_days"]) > plan[1]
                if q["right"][plan]:
                    n = "correct although a day is missing" if miss else "correct, every day read"
                else:
                    n = ("refused, " if q["refused"][plan] else "wrong, ") + ("a day missing" if miss else "every day read")
                acc[n] += wt
        for n, v in acc.items():
            compare("E1", f"{w} {k} {n}", 100 * v, first["E1"][f"{w}|{k}"][n], .3)
for r in WAYS[1:]:
    for k in KIND:
        had = miss = 0.0
        for i in IDX[k]:
            q = Q[i]
            for x, y in pieces(q["s"], lo, hi):
                mid = math.sqrt(x * y)
                a, b = choose(q["s"], "rule", mid), choose(q["s"], r, mid)
                d = (q["right"][a] if a else 0) - (q["right"][b] if b else 0)
                wt = math.log(y / x) / math.log(hi / lo) / len(IDX[k])
                if int(q["rank_by_days"]) > (b[1] if b else 0):
                    miss += d * wt
                else:
                    had += d * wt
        f = first["E1"][f"lead split|{r}|{k}"]
        compare("E1", f"split {r} {k} missed", 100 * miss, f["where the rival missed a day"], .3)
        compare("E1", f"split {r} {k} had", 100 * had, f["where the rival had every day"], .3)

# E2: ranges and weightings of the wait
for name, cell in first["E2"].items():
    if name.startswith("seconds"):
        kw = dict(a=lo, b=hi, uniform=True)
    else:
        a, b = (float(x) for x in name.split()[1].split("-"))
        kw = dict(a=lo if a == 1.3 else a, b=hi if b == 16.7 else b)
    acc = {w: per_question(w, **kw) for w in WAYS}
    for r in WAYS[1:]:
        for g in G:
            v = boot(acc["rule"] - acc[r], g)
            compare("E2", f"{name} {r} {g}", v[0], cell["lead"][r][g][0], .3)
            compare("interval", f"E2 {name} {r} {g} low", v[1], cell["lead"][r][g][1], .45)

# E3: machines drawn again with other random numbers (shares agree only by chance of the draw)
r3 = np.random.default_rng(42)
for fam in ("own", "common and own"):
    n = 400
    if fam == "own":
        F = np.exp(r3.uniform(math.log(1 / 3), math.log(3), (n, 3)))
    else:
        F = np.exp(r3.uniform(math.log(1 / 3), math.log(3), (n, 1))) * np.exp(r3.uniform(math.log(1 / 1.5), math.log(1.5), (n, 3)))
    lead = {r: [] for r in WAYS[1:]}
    for f in F:
        acc = {w: [] for w in WAYS}
        for i in IDX["several-day"]:
            q = Q[i]
            S = {}
            for (m, k) in q["s"]:
                j = ORDER.index(m)
                v = V[m]
                S[m, k] = v["start"] * f[j] + float(q[f"tokens_{k}"]) * f[j] / v["read"] + v["written"] * v["write"] * f[j]
            for w in WAYS:
                acc[w].append(accuracy(q, w, q["right"], seconds=S))
        for r in WAYS[1:]:
            lead[r].append(100 * (np.mean(acc["rule"]) - np.mean(acc[r])))
    for r in WAYS[1:]:
        cell = first["E3"][fam][f"{r}|several-day"]
        compare("E3 share", f"{fam} {r} above zero", 100 * float(np.mean(np.array(lead[r]) > 0)), cell["share above zero"], 5.0)
        compare("E3 median", f"{fam} {r} median", float(np.median(lead[r])), cell["median"], .4)

# E4: late answers
for m, x in RATIO.items():
    compare("E4", f"ratio {m} median", float(np.median(x)), first["E4"]["ratios"][m]["median"], .002)
    compare("E4", f"ratio {m} share above 1", 100 * float((x > 1).mean()), first["E4"]["ratios"][m]["share above 1"], .01)
for gm in (0.0, 0.1, 0.25):
    acc = {w: per_question(w, late_margin=gm) for w in WAYS}
    cell = first["E4"][f"margin {gm:g}"]
    for w in WAYS:
        for g in G:
            compare("E4", f"margin {gm:g} level {w} {g}", pooled(acc[w], g), cell["level"][w][g], .3)
    for r in WAYS[1:]:
        for g in G:
            v = boot(acc["rule"] - acc[r], g)
            compare("E4", f"margin {gm:g} lead {r} {g}", v[0], cell["lead"][r][g][0], .3)
            compare("interval", f"E4 {gm:g} {r} {g} low", v[1], cell["lead"][r][g][1], .45)

# E4b: cost of a wrong answer with late answers counted as missed
wrong_value = [{p: (1 - q["right"][p]) * (1 - q["refused"][p]) for p in q["s"]} for q in Q]
acc0 = {w: per_question(w, late_margin=0.0) for w in WAYS}
bad0 = {w: np.array([accuracy(q, w, v, late_margin=0.0) for q, v in zip(Q, wrong_value)]) for w in WAYS}
for key, cell in late.items():
    r, g = key.split("|")
    for cost, there in cell["at"].items():
        d = (acc0["rule"] - float(cost) * bad0["rule"]) - (acc0[r] - float(cost) * bad0[r])
        v = boot(d, g)
        compare("E4b", f"{r} {g} at {cost}", v[0], there[0], .3)
        compare("interval", f"E4b {r} {g} {cost} low", v[1], there[1], .6)

# E5: selectors that get the development answers (look-up table and number chosen on development)
D = read("development_questions")
DR = {r["question"]: r for r in read("development_right")}
dk = [q["kind"] for q in D]
dw = np.array([share[k] / dk.count(k) for k in dk])
lookup = {(m, k): float(np.sum(dw * np.array([int(float(DR[q["question"]][f"{m} {k}"])) for q in D]))) for m, ks in GRID.items() for k in ks}
for (m, k), v in lookup.items():
    compare("E5", f"look-up {m} {k}", 100 * v, first["E5"]["look-up values"][f"{m} {k}"], .01)


def by_value(q, value):
    total = 0.0
    for x, y in pieces(q["s"], lo, hi):
        mid = math.sqrt(x * y)
        best = None
        for m in ORDER:
            fit = [k for k in GRID[m] if q["s"][m, k] <= mid]
            if fit and (best is None or value[m, max(fit)] >= value[best]):
                best = (m, max(fit))
        if best:
            total += q["right"][best] * math.log(y / x) / math.log(hi / lo)
    return total


b1 = np.array([by_value(q, lookup) for q in Q])
for g in G:
    compare("E5", f"rule ahead of look-up {g}", boot(base["rule"] - b1, g)[0], first["E5"]["B1 look-up"]["rule ahead"][g][0], .3)
fit = first["E5"]["fitted coefficients"]
SIZE = {"0.6B": .6, "1.7B": 1.7, "4B": 4.0}
law = {(m, k): 1 / (1 + math.exp(-(fit[0] + fit[1] * math.log2(SIZE[m] / .6) + fit[2] * math.log2(min(k, 4)) + fit[3] * math.log2(max(k, 4) / 4)))) for m, ks in GRID.items() for k in ks}
# the fitted law again: the gradient of the weighted likelihood must vanish at the stored coefficients
X = np.array([[1, math.log2(SIZE[m] / .6), math.log2(min(k, 4)), math.log2(max(k, 4) / 4)] for (m, k) in law for q in D])
y = np.array([float(DR[q["question"]][f"{m} {k}"]) for (m, k) in law for q in D])
w = np.array([x for _ in law for x in dw])
grad = X.T @ (w / w.mean() * (y - 1 / (1 + np.exp(-X @ np.array(fit)))))
compare("E5", "gradient of the fitted law at the stored coefficients", float(np.abs(grad).max()), 0.0, .01)
b2 = np.array([by_value(q, law) for q in Q])
for g in G:
    compare("E5", f"rule ahead of fitted law {g}", boot(base["rule"] - b2, g)[0], first["E5"]["B2 fitted law"]["rule ahead"][g][0], .3)

# E6: how many pairs of plans have the earlier plan clearly higher
for n in (1, 2, 4, 8):
    order = sorted([(m, k) for m, ks in GRID.items() for k in ks], key=lambda p: (0, p[1], ORDER.index(p[0])) if p[1] < n else (1, ORDER.index(p[0]), p[1]))
    for k in KIND:
        above = 0
        for i, a in enumerate(order):
            for b in order[i + 1:]:
                above += int(sum(Q[j]["right"][a] - Q[j]["right"][b] for j in IDX[k]) > 0)
        compare("E6", f"n {n} {k} earlier plan higher", above, first["E6"][f"n {n}|{k}"]["earlier plan higher"], 0)
        clear = 0
        for i, a in enumerate(order):
            for b in order[i + 1:]:
                d = np.array([q["right"][a] - q["right"][b] for q in Q], float)
                clear += int(boot(d, k)[1] > 0)
        compare("E6 clear", f"n {n} {k} clearly higher", clear, first["E6"][f"n {n}|{k}"]["earlier plan clearly higher"], 2)

# E7: one dialogue left out
for r in WAYS[1:]:
    d = base["rule"] - base[r]
    for g in G:
        vals = []
        for x in DIA:
            keep = {k: [i for i in IDX[k] if int(Q[i]["dialogue"]) != x] for k in KIND}
            vals.append(100 * (d[keep[g]].mean() if g != "all" else sum(share[k] * d[keep[k]].mean() for k in KIND)))
        for i, v in enumerate((min(vals), max(vals))):
            compare("E7", f"leave one out {r} {g} {'least' if not i else 'most'}", v, first["E7"][f"leave one dialogue out|{r}|{g}"][i], .3)

print("\n".join(report))
print("largest difference by group:", {k: round(v, 4) for k, v in worst.items()})
print("lines:", len(report), "| DIFFERENT:", sum(x.startswith("DIFFERENT") for x in report))
