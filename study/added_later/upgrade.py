#!/usr/bin/env python3
"""Counts E1 to E8 of plans/LATER_COUNTS.md, made after the test from the stored rows. No model, no text.
usage: python added_later/upgrade.py [FOLDER]   -> upgrade.json, e3_leads_own.csv, e3_leads_common.csv in FOLDER (results/ if none is named)
Rows read: test_questions, test_right, test_refused, development_questions, development_right, seconds. About two to four minutes; needs numpy and scipy.
E4 (late answers) in upgrade.json is wrong at margins above 0: the time was counted for too many notes. upgrade_e4.py holds the correction and writes the values that count."""
import csv, hashlib, itertools, json, os, sys, time
import numpy as np

STUDY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROWS, SEAL, PKG = os.path.join(STUDY, "results", "rows"), os.path.join(STUDY, "results", "seal.json"), os.path.join(STUDY, "programs")
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(STUDY, "results")
sys.path.insert(0, PKG)
sys.dont_write_bytecode = True
import plans as P  # noqa: E402  (the sealed program)
from stats import interval  # noqa: E402

ONE, SEVERAL = "one-day", "several-day"
KINDS = (SEVERAL, ONE)
NAMES = [f"{m} {k}" for m, k in P.PLANS]
seal = json.load(open(SEAL))
V, shares, units = seal["speeds"], seal["shares"], seal["writers"]
lo, hi = seal["ends"]


def rows(name):
    return list(csv.DictReader(open(os.path.join(ROWS, name + ".csv"), encoding="utf-8", newline="")))


def table(name):
    R = rows(name)
    return {p: np.array([float(r[n]) for r in R]) for p, n in zip(P.PLANS, NAMES)}


TQ = rows("test_questions")
right, refused = table("test_right"), table("test_refused")
assert [r["question"] for r in rows("test_right")] == [r["question"] for r in TQ] == [r["question"] for r in rows("test_refused")]
kind = np.array([r["kind"] for r in TQ])
dia = np.array([int(r["dialogue"]) for r in TQ])
need = np.array([int(r["rank_by_days"]) for r in TQ])
tokens = {k: np.array([float(r[f"tokens_{k}"]) for r in TQ]) for k in P.NOTES}
Nq = len(TQ)
weight = np.where(kind == SEVERAL, shares[SEVERAL] / (kind == SEVERAL).sum(), shares[ONE] / (kind == ONE).sum())
T = P.times(lo, hi)
WAYS = ("rule", "Size-First", "Notes-Only", "Fixed-Middle")
RIVALS = WAYS[1:]


def four(t):
    return {"rule": t.largest_with(4), "Size-First": t.largest_with(1), "Notes-Only": t.fixed("0.6B"), "Fixed-Middle": t.fixed("1.7B")}


def groups(v):
    """per-question values -> the parts of the sealed interval function, for the three sets of questions"""
    s, o = kind == SEVERAL, kind == ONE
    return {SEVERAL: [(1, v[s], dia[s])], ONE: [(1, v[o], dia[o])], "all": [(shares[ONE], v[o], dia[o]), (shares[SEVERAL], v[s], dia[s])]}


def iv(v, g, draws=10000):
    return [round(100 * x, 4) for x in interval(groups(v)[g], draws=draws, units=units)]


def point(v, g):
    return round(100 * sum(c * float(np.mean(x)) for c, x, _ in groups(v)[g]), 4)


out = {}
t0 = time.time()
base = P.Table(right, tokens, V, T)
W = four(base)
G = (SEVERAL, ONE, "all")
out["check"] = {g: {r: iv(W["rule"][0].mean(1) - W[r][0].mean(1), g) for r in RIVALS} for g in G}


def read_of(who, t):
    """number of notes of the plan taken, questions x waits; 0 where no plan fits"""
    k = np.zeros_like(who)
    for j, m in enumerate(P.MODELS):
        k = np.where(who == j, t.notes[m], k)
    return k


# ---------------------------------------------------------------- E1 where the answers go
ref = P.Table(refused, tokens, V, T)
REF = {"rule": ref.largest_with(4), "Size-First": ref.largest_with(1), "Notes-Only": ref.fixed("0.6B"), "Fixed-Middle": ref.fixed("1.7B")}
E1 = {}
for w in WAYS:
    g, who = W[w]
    k = read_of(who, base)
    no_plan = who < 0
    missing = (~no_plan) & (need[:, None] > k)
    rf = REF[w][0].astype(bool) & ~no_plan
    ok = g.astype(bool)
    parts = {"correct, every day read": ok & ~missing, "correct although a day is missing": ok & missing,
             "refused, a day missing": ~ok & rf & missing, "refused, every day read": ~ok & rf & ~missing,
             "wrong, a day missing": ~ok & ~rf & ~no_plan & missing, "wrong, every day read": ~ok & ~rf & ~no_plan & ~missing,
             "no plan fits": no_plan}
    assert np.allclose(sum(x.astype(float) for x in parts.values()), 1), w
    for c in KINDS:
        E1[f"{w}|{c}"] = {n: round(100 * float(x[kind == c].mean()), 4) for n, x in parts.items()}
for r in RIVALS:
    d = W["rule"][0] - W[r][0]
    k = read_of(W[r][1], base)
    lack = need[:, None] > k  # the rival's plan missed a needed day (also when it read nothing)
    for c in KINDS:
        m = kind == c
        E1[f"lead split|{r}|{c}"] = {"total": round(100 * float(d[m].mean()), 4), "where the rival missed a day": round(100 * float((d * lack)[m].mean()), 4),
                                    "where the rival had every day": round(100 * float((d * ~lack)[m].mean()), 4),
                                    "share of pairs where the rival missed a day": round(100 * float(lack[m].mean()), 4),
                                    "share of pairs where the plans differ": round(100 * float(((read_of(W["rule"][1], base) != k) | (W["rule"][1] != W[r][1]))[m].mean()), 4)}
out["E1"] = E1

# ---------------------------------------------------------------- E2 range and weighting of the waits
E2 = {}
settings = [(f"log {a:g}-{b:g}", P.times(a if a != 1.3 else lo, b if b != 16.7 else hi)) for a in (1.3, 2, 3) for b in (8, 16.7, 30)]
settings.append(("seconds evenly 1.3-16.7", lo + (np.arange(400) + .5) / 400 * (hi - lo)))
for name, grid in settings:
    X = four(P.Table(right, tokens, V, grid))
    acc = {w: X[w][0].mean(1) for w in WAYS}
    E2[name] = {"level": {w: {g: point(acc[w], g) for g in G} for w in WAYS}, "lead": {r: {g: iv(acc["rule"] - acc[r], g) for g in G} for r in RIVALS}}
out["E2"] = E2


# ---------------------------------------------------------------- E3 machines whose models are not slowed alike
def slowed(f):
    return {m: dict(start=V[m]["start"] * f[j], read=V[m]["read"] / f[j], write=V[m]["write"] * f[j], written=V[m]["written"]) for j, m in enumerate(P.MODELS)}


E3 = {}
rng = np.random.default_rng(20270101)
ratio_mid = V["1.7B"]["read"]
for fam in ("own", "common and own"):
    if fam == "own":
        F = np.exp(rng.uniform(np.log(1 / 3), np.log(3), (2000, 3)))
    else:
        F = np.exp(rng.uniform(np.log(1 / 3), np.log(3), (2000, 1))) * np.exp(rng.uniform(np.log(1 / 1.5), np.log(1.5), (2000, 3)))
    lead = {(r, g): np.zeros(len(F)) for r in RIVALS for g in G}
    clear_rule, clear_rival = {(r, g): 0 for r in RIVALS for g in G}, {(r, g): 0 for r in RIVALS for g in G}
    for i, f in enumerate(F):
        X = four(P.Table(right, tokens, slowed(f), T))
        acc = {w: X[w][0].mean(1) for w in WAYS}
        for r in RIVALS:
            d = acc["rule"] - acc[r]
            for g in G:
                lead[r, g][i] = point(d, g)
                if i < 200:
                    v = iv(d, g, draws=2000)
                    clear_rule[r, g] += v[1] > 0
                    clear_rival[r, g] += v[2] < 0
    E3[fam] = {f"{r}|{g}": {"share above zero": round(100 * float((lead[r, g] > 0).mean()), 2), "share at or above zero": round(100 * float((lead[r, g] >= -1e-9).mean()), 2),
                           "median": round(float(np.median(lead[r, g])), 3), "p5": round(float(np.quantile(lead[r, g], .05)), 3), "p95": round(float(np.quantile(lead[r, g], .95)), 3),
                           "least": round(float(lead[r, g].min()), 3), "most": round(float(lead[r, g].max()), 3),
                           "rule clearly ahead, of 200": int(clear_rule[r, g]), "rival clearly ahead, of 200": int(clear_rival[r, g])} for r in RIVALS for g in G}
    E3[fam]["machines"] = len(F)
    np.savetxt(os.path.join(OUT, f"e3_leads_{fam.split()[0]}.csv"), np.column_stack([F] + [lead[r, g] for r in RIVALS for g in G]), delimiter=",",
               header=",".join([f"factor_{m}" for m in P.MODELS] + [f"{r}|{g}" for r in RIVALS for g in G]), comments="", fmt="%.4f")
out["E3"] = E3

# ---------------------------------------------------------------- E4 late answers
S = rows("seconds")
ratios = {}
for m in P.MODELS:
    q = [(float(r["tokens"]), float(r["s"])) for r in S if r["model"] == m and r["what"] == "question"]
    ratios[m] = np.sort(np.array([s / float(P.seconds(n, V[m])) for n, s in q]))
E4 = {"ratios": {m: {"n": len(x), "median": round(float(np.median(x)), 4), "p90": round(float(np.quantile(x, .9)), 4), "most": round(float(x.max()), 4), "share above 1": round(100 * float((x > 1).mean()), 2)} for m, x in ratios.items()}}
for gm in (0.0, 0.1, 0.25):
    X = four(P.Table(right, tokens, V, T / (1 + gm)))
    acc, ontime = {}, {}
    for w in WAYS:
        g, who = X[w]
        k = read_of(who, base)
        in_time = np.zeros_like(g)
        for j, m in enumerate(P.MODELS):
            for kk in P.GRID[m]:
                mask = (who == j) & (k == kk)
                if not mask.any():
                    continue
                s = P.seconds(tokens[kk], V[m])[:, None]  # questions x 1
                cdf = np.searchsorted(ratios[m], (T[None, :] / s) + 1e-12, side="right") / len(ratios[m])
                in_time = np.where(mask, cdf, in_time)
        acc[w] = (g * in_time).mean(1)
        ontime[w] = {c: round(100 * float(in_time[kind == c][who[kind == c] >= 0].mean()), 4) for c in KINDS}
    E4[f"margin {gm:g}"] = {"level": {w: {g: point(acc[w], g) for g in G} for w in WAYS}, "on time, percent of answers": ontime, "lead": {r: {g: iv(acc["rule"] - acc[r], g) for g in G} for r in RIVALS}}
out["E4"] = E4

# ---------------------------------------------------------------- E5 selectors that get the development answers
DQ = rows("development_questions")
dright = table("development_right")
assert [r["question"] for r in rows("development_right")] == [r["question"] for r in DQ]
dkind = np.array([r["kind"] for r in DQ])
dweight = np.where(dkind == SEVERAL, shares[SEVERAL] / (dkind == SEVERAL).sum(), shares[ONE] / (dkind == ONE).sum())
lookup = {p: float(np.sum(dright[p] * dweight)) for p in P.PLANS}
SIZE = {"0.6B": 0.6, "1.7B": 1.7, "4B": 4.0}


def features(m, k):
    return [1.0, np.log2(SIZE[m] / 0.6), np.log2(min(k, 4)), np.log2(max(k, 4) / 4)]


Xd = np.array([features(m, k) for m, k in P.PLANS for _ in DQ])
yd = np.concatenate([dright[p] for p in P.PLANS])
wd = np.concatenate([dweight for _ in P.PLANS])
wd = wd / wd.mean()
beta = np.zeros(4)
for _ in range(100):  # Newton steps of the weighted logistic likelihood
    p = 1 / (1 + np.exp(-Xd @ beta))
    g = Xd.T @ (wd * (yd - p))
    H = (Xd * (wd * p * (1 - p))[:, None]).T @ Xd
    step = np.linalg.solve(H, g)
    beta = beta + step
    if np.abs(step).max() < 1e-10:
        break
fitted = {(m, k): float(1 / (1 + np.exp(-np.dot(features(m, k), beta)))) for m, k in P.PLANS}
# the choice by the two curves, as sealed: forecasts of the seal weighted by the shares
curves = {(m, k): sum(shares[c] * seal["forecast"][c][f"{m}|{k}"] for c in KINDS) for m, k in P.PLANS}


def by_largest_step(t, value):
    """at every wait each model has its largest number of notes; take the model whose value is highest (equal values: the larger model)"""
    g = np.zeros((t.n, len(t.T)))
    who = np.full((t.n, len(t.T)), -1)
    best = np.full((t.n, len(t.T)), -np.inf)
    for j, m in enumerate(P.MODELS):
        for i, k in enumerate(P.GRID[m]):
            ok = (t.step[m] == i) & (value[m, k] >= best)
            g = np.where(ok, np.asarray(t.right[m, k], float)[:, None], g)
            who = np.where(ok, j, who)
            best = np.where(ok, value[m, k], best)
    return g, who


# development accuracy of the rule with n notes, on the development questions and the same waits
dtok = {k: np.array([float(r[f"tokens_{k}"]) for r in DQ]) for k in P.NOTES}
dt = P.Table(dright, dtok, V, T)
dev_n = {n: float(np.sum(dt.largest_with(n)[0].mean(1) * dweight)) for n in (1, 2, 4, 8)}
best_n = max((1, 2, 4, 8), key=lambda n: (dev_n[n], n))
SEL = {"B1 look-up": by_largest_step(base, lookup), "B2 fitted law": by_largest_step(base, fitted),
       "B3 two curves": base.by_table(curves), "B4 number chosen on development": base.largest_with(best_n)}
rule_acc = W["rule"][0].mean(1)
E5 = {"look-up values": {f"{m} {k}": round(100 * v, 3) for (m, k), v in lookup.items()}, "fitted coefficients": [round(float(x), 5) for x in beta],
      "development accuracy of the rule with n": {str(n): round(100 * v, 3) for n, v in dev_n.items()}, "number chosen on development": best_n,
      "development questions": {c: int((dkind == c).sum()) for c in KINDS}}
for name, (g, who) in SEL.items():
    a = g.mean(1)
    E5[name] = {"level": {gg: iv(a, gg) for gg in G}, "rule ahead": {gg: iv(rule_acc - a, gg) for gg in G},
                "same plan as the rule, percent": {c: round(100 * float(((read_of(who, base) == read_of(W["rule"][1], base)) & (who == W["rule"][1]))[kind == c].mean()), 4) for c in KINDS}}
out["E5"] = E5

# ---------------------------------------------------------------- E6 the order under which the rule with n is the best choice
per = {p: right[p] for p in P.PLANS}
pair_cache = {}


def pair_iv(a, b, c):
    """accuracy of a minus accuracy of b on the questions of kind c, with the sealed interval"""
    if (a, b, c) not in pair_cache:
        pair_cache[a, b, c] = iv(per[a] - per[b], c)
    return pair_cache[a, b, c]


def order_key(n, plan):
    m, k = plan
    j = P.MODELS.index(m)
    return (0, k, j) if k < n else (1, j, k)


E6 = {}
for n in (1, 2, 4, 8):
    o = sorted(P.PLANS, key=lambda p: order_key(n, p))
    for c in KINDS:
        pairs = list(itertools.combinations(o, 2))  # (earlier, later)
        worse = [(a, b, pair_iv(a, b, c)) for a, b in pairs]
        E6[f"n {n}|{c}"] = {"pairs": len(pairs), "earlier plan higher": sum(v[0] > 0 for _, _, v in worse), "earlier plan clearly higher": sum(v[1] > 0 for _, _, v in worse),
                           "largest excess": round(max(v[0] for _, _, v in worse), 3),
                           "clear cases": [f"{a[0]} {a[1]} over {b[0]} {b[1]}: {v[0]:.1f} [{v[1]:.1f}, {v[2]:.1f}]" for a, b, v in worse if v[1] > 0]}
out["E6"] = E6

# check of the proposition itself on random speeds: the rule with n returns the greatest fitting plan of its order
rng2 = np.random.default_rng(7)
trials = bad = 0
for _ in range(300):
    f = np.exp(rng2.uniform(np.log(1 / 5), np.log(5), 3))
    t = P.Table(right, tokens, slowed(f), P.times(lo / 2, hi * 2, 60))
    for n in (1, 2, 4, 8):
        g, who = t.largest_with(n)
        k = read_of(who, t)
        best_key = np.full((t.n, len(t.T)), -1.0)
        for m, ks in P.GRID.items():
            for i, kk in enumerate(ks):
                key = order_key(n, (m, kk))
                num = key[0] * 10000 + key[1] * 100 + key[2]
                best_key = np.where(t.step[m] >= i, np.maximum(best_key, num), best_key)
        got = np.full((t.n, len(t.T)), -1.0)
        for j, m in enumerate(P.MODELS):
            for kk in P.GRID[m]:
                key = order_key(n, (m, kk))
                got = np.where((who == j) & (k == kk), key[0] * 10000 + key[1] * 100 + key[2], got)
        trials += got.size
        bad += int((got != best_key).sum())
out["E6 proposition check"] = {"speed draws": 300, "values of n": [1, 2, 4, 8], "choices compared": trials, "differences": bad}

# ---------------------------------------------------------------- E7 single dialogues and subgroups
E7 = {}
D = np.array(sorted(set(dia.tolist())))
for r in RIVALS:
    d = W["rule"][0].mean(1) - W[r][0].mean(1)
    for g in G:
        vals = []
        for x in D:
            keep = dia != x
            s, o = (kind == SEVERAL) & keep, (kind == ONE) & keep
            vals.append(100 * (float(d[s].mean()) if g == SEVERAL else float(d[o].mean()) if g == ONE else shares[ONE] * float(d[o].mean()) + shares[SEVERAL] * float(d[s].mean())))
        E7[f"leave one dialogue out|{r}|{g}"] = [round(min(vals), 4), round(max(vals), 4)]
notes_n = np.array([float(r["notes"]) for r in TQ])
best16 = tokens[16]
for label, v in (("notes of the dialogue", notes_n), ("length of the sixteen best notes", best16)):
    med = float(np.median(v))
    for side, mask in (("at most the median", v <= med), ("above the median", v > med)):
        for r in RIVALS:
            d = W["rule"][0].mean(1) - W[r][0].mean(1)
            s = (kind == SEVERAL) & mask
            E7[f"{label}|{side}|{r}|several-day"] = [round(100 * x, 4) for x in interval([(1, d[s], dia[s])], units=units)] + [int(s.sum()), med]
E7["dialogues"] = int(len(D))
out["E7"] = E7

# ---------------------------------------------------------------- E8 cost of the choice itself
tok_list = [{k: float(tokens[k][i]) for k in P.NOTES} for i in range(Nq)]


def choose(tk, wait, n=4):
    K = {}
    for m, ks in P.GRID.items():
        v = V[m]
        top = 0
        for k in ks:
            if v["start"] + tk[k] / v["read"] + v["written"] * v["write"] <= wait:
                top = k
        K[m] = top
    for m in reversed(P.MODELS):
        if K[m] >= n:
            return m, K[m]
    top = max(K.values())
    return next((m, K[m]) for m in reversed(P.MODELS) if K[m] == top) if top else None


waits = [float(x) for x in T[::20]]
times = []
for _ in range(5):
    t1 = time.perf_counter()
    for tk in tok_list:
        for w in waits:
            choose(tk, w)
    times.append((time.perf_counter() - t1) / (Nq * len(waits)))
out["E8"] = {"microseconds per choice, median of 5": round(1e6 * float(np.median(times)), 3), "choices per repeat": Nq * len(waits)}
# the scalar choice agrees with the vector program
tw = P.Table(right, tokens, V, np.array(waits))
g_v, who_v = tw.largest_with(4)
for i, tk in enumerate(tok_list):
    for j, w in enumerate(waits):
        c = choose(tk, w)
        assert (c is None and who_v[i, j] < 0) or (P.MODELS[who_v[i, j]] == c[0] and tw.notes[c[0]][i, j] == c[1]), (i, w, c)

out["seconds of this run"] = round(time.time() - t0, 1)
json.dump(out, open(os.path.join(OUT, "upgrade.json"), "w"), indent=1)
print("done", out["seconds of this run"])
