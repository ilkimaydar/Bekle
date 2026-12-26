#!/usr/bin/env python3
"""Two more counts made after the test, from the stored rows of the test collection (descriptions, no claims). Uses the sealed programs of the study.
(a) A wrong answer costs c (0 to 1), a refusal and a wait without an answer cost nothing: lead of the rule over each rival as a function of c, whole dialogues drawn again as in the main test.
(b) The largest model that has time for two notes or more, and the largest that has time for three or more. Two notes: the sealed "rule with two notes". Three notes were no step of the study: seconds and answers are the mean of those with two and four notes.
usage: python added_later/cost.py   -> results/cost.json, results/cost.csv
Counted a second time by second_program/cost_second.py, which shares no code with this file or with the sealed programs."""
import csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); STUDY = os.path.join(HERE, ".."); sys.path.insert(0, STUDY + "/programs"); sys.dont_write_bytecode = True
import numpy as np
from scipy.stats import t as student
import evaluate as E, plans as P
from stats import interval
ROWS = lambda f: list(csv.DictReader(open(f"{STUDY}/results/rows/{f}.csv", encoding="utf-8", newline="")))      # noqa: E731
FLAGS = lambda f: {(m, k): np.array([float(r[f"{m} {k}"]) for r in ROWS(f)]) for m, k in P.PLANS}      # noqa: E731
seal = json.load(open(STUDY + "/results/seal.json")); Q = [{"id": r["question"], "kind": r["kind"], "writer": int(r["dialogue"]), "tokens": {str(k): int(r[f"tokens_{k}"]) for k in P.NOTES}} for r in ROWS("test_questions")]
right = FLAGS("test_right"); kind = np.array([x["kind"] for x in Q]); w = np.array([x["writer"] for x in Q]); units = seal["writers"]; share = seal["shares"]
tokens = {k: np.array([x["tokens"][str(k)] for x in Q], float) for k in P.NOTES}; T = P.times(*seal["ends"]); V = seal["speeds"]
refused, unsure = FLAGS("test_refused"), FLAGS("test_unsure")
late = {p: np.maximum(refused[p], unsure[p] * (1 - right[p])) for p in P.PLANS}      # an answer that says it only later counts as refused as well
KINDS = {"several": [(1.0, kind == E.SEVERAL)], "one": [(1.0, kind == E.ONE)], "both": [(share[E.SEVERAL], kind == E.SEVERAL), (share[E.ONE], kind == E.ONE)]}


def three(t: P.Table, two: float = .5) -> tuple[np.ndarray, np.ndarray]:
    """size first with at least three notes: value of the table (right, or refused, or an answer at all) for every question and wait. A model that has time for three notes, but not for four, is given the mean of its values with two and four
    (two = 1: only what it did with two notes, two = 0: already what it did with four)."""
    mid = (tokens[2] + tokens[4]) / 2; g, who = np.zeros((t.n, len(t.T))), np.full((t.n, len(t.T)), -1); base, bw = t.largest_with(P.FOUR)
    for j, m in enumerate(P.MODELS):
        ok = P.seconds(mid, V[m])[:, None] <= t.T[None, :]; four = t.notes[m] >= 4; between = ok & ~four; v = (two * np.asarray(t.right[m, 2], float) + (1 - two) * np.asarray(t.right[m, 4], float))[:, None]
        g = np.where(ok, np.where(four, t.got[m], v), g); who = np.where(ok, j, who)
    return np.where(who >= 0, g, base), np.where(who >= 0, who, bw)


def ways(value: dict) -> dict:
    """way -> mean of the value over all waits, for every question. The plan is chosen by the seconds alone, so it is the same for every value."""
    t = P.Table(value, tokens, V, T); f = {"rule": t.largest_with(P.FOUR), "size": t.largest_with(1), "size two": t.largest_with(2), "size three": three(t), "size three, as two": three(t, 1.0), "size three, as four": three(t, 0.0), "notes": t.fixed("0.6B"), "middle": t.fixed("1.7B"), "size eight": t.largest_with(8)}
    return {a: g.mean(1) for a, (g, _) in f.items()}


one = {p: np.ones(len(Q)) for p in P.PLANS}; R, any_, F, L = ways(right), ways(one), ways(refused), ways(late); WRONG = {a: any_[a] - R[a] - F[a] for a in R}; WLATE = {a: any_[a] - R[a] - L[a] for a in R}
COUNT = {}
def drawn(c: str):
    """the dialogues with a question of this kind, and how often each of the 10,000 draws takes them (names, seed and order as in the sealed function interval, so that cost 0 gives the printed table)"""
    if c not in COUNT: z = np.any([z for _, z in KINDS[c]], 0); names = sorted(set(w[z].tolist())); COUNT[c] = {p: i for i, p in enumerate(names)}, np.random.default_rng(1).multinomial(len(names), np.ones(len(names)) / len(names), size=10000).astype(float)
    return COUNT[c]
stretch = student.ppf(.975, units - 1) / student.ppf(.975, 10 ** 9) * (units / (units - 1)) ** .5


def draws(v: np.ndarray, c: str) -> tuple[float, np.ndarray]:
    """mean and the 10,000 means after drawing whole dialogues again (the same draws for every value)"""
    ix, C = drawn(c); p, D = 0.0, np.zeros(len(C))
    for a, z in KINDS[c]: i = np.array([ix[x] for x in w[z].tolist()]); s, n = np.bincount(i, v[z], len(ix)), np.bincount(i, minlength=len(ix)).astype(float); p += a * v[z].mean(); D += a * (C @ s) / np.maximum(C @ n, 1e-12)
    return p, D


def ends(p: float, D: np.ndarray, f: float = stretch) -> list[float]: lo, hi = np.quantile(D, (.025, .975)); return [round(float(x), 6) for x in (100 * p, 100 * (p + f * (lo - p)), 100 * (p + f * (hi - p)))]
def root(h, a: float = 0.0, b: float = 1.0, n: int = 2000) -> float | None:
    """the first cost between a and b at which h changes its sign; None if it does not"""
    x = np.linspace(a, b, n + 1); y = [h(v) for v in x[:1]]
    for u, v in zip(x, x[1:]):
        y.append(h(v))
        if (y[-2] > 0) != (y[-1] > 0): return float(v)
    return None


out = {"questions": len(Q), "stretch of the intervals": float(stretch)}; rows = []; grid = np.linspace(0, 1, 21)
for c in KINDS:
    for a in R:
        for n, v in (("correct", R), ("refused", F), ("wrong", WRONG), ("no time", {a: 1 - any_[a]})): out[f"share|{c}|{a}|{n}"] = ends(*draws(v[a], c))
        out[f"below zero|{c}|{a}"] = float(draws(R[a], c)[0] / draws(WRONG[a], c)[0])      # the cost at which the way scores as little as an assistant that never answers
    for a in ("size", "size two", "size three", "size three, as two", "size three, as four", "notes", "middle"):
        for tag, W in (("", WRONG), ("late refusals counted as refused|", WLATE)):
            (p, D), (q, G) = draws(R["rule"] - R[a], c), draws(W["rule"] - W[a], c); lead = lambda x: ends(p - x * q, D - x * G)      # noqa: B023,E731
            z = {"lead at 0": lead(0), "lead at 0.25": lead(.25), "lead at 0.5": lead(.5), "lead at 1": lead(1), "more wrong than the rule": [-100 * q, *[-v for v in ends(q, G)[:0:-1]]],
                 "lead is gone at": float(p / q) if q and 0 <= p / q <= 1 else None, "low end crosses zero at": root(lambda x: lead(x)[1]), "high end crosses zero at": root(lambda x: lead(x)[2])}
            out[f"{tag}{c}|{a}"] = z
            if not tag: rows += [[c, a, round(float(x), 3), *lead(x)] for x in grid]
    p, D = draws(R["rule"] - R["notes"], c); out[f"without the stretch|{c}|notes"] = ends(p, D, 1.0); p, D = draws(R["rule"] - R["middle"], c); out[f"without the stretch|{c}|middle"] = ends(p, D, 1.0)
# the same numbers as the sealed analysis at cost 0?
S = {x["key"].removeprefix("closed / "): x["value"] for x in json.load(open(STUDY + "/results/numbers.json", encoding="utf-8"))}; NAME = {"size": P.LARGEST, "size two": "rule with two notes", "notes": P.MORE, "middle": P.MIDDLE}; CN = {"several": E.SEVERAL, "one": E.ONE, "both": "both"}
out["largest difference from the sealed analysis at cost 0"] = max(abs(x - 100 * y) for c in CN for a, n in NAME.items() for x, y in zip(out[f"{c}|{a}"]["lead at 0"], S[f"rule ahead of|{CN[c]}|{n}"]))
z = kind == E.SEVERAL; v = R["rule"] - R["size"] - .5 * (WRONG["rule"] - WRONG["size"]); chk = interval([(1, v[z], w[z])], units=units); out["largest difference from the sealed interval at cost 0.5"] = max(abs(100 * x - y) for x, y in zip(chk, out["several|size"]["lead at 0.5"]))
json.dump(out, open(HERE + "/../results/cost.json", "w"), indent=1); csv.writer(open(HERE + "/../results/cost.csv", "w", newline="")).writerows([["kind", "way", "cost", "lead", "low", "high"]] + rows)
if __name__ == "__main__" and "--short" in sys.argv:
    for c in KINDS:
        for a in ("size", "size two", "size three", "size three, as two", "size three, as four", "notes", "middle"): z = out[f"{c}|{a}"]; print(c, a, [round(x, 2) for x in z["lead at 0"]], "| at 1", [round(x, 2) for x in z["lead at 1"]], "| clear/open", z["low end crosses zero at"], "| gone", z["lead is gone at"] and round(z["lead is gone at"], 3), "| behind", z["high end crosses zero at"])
    print({k: v for k, v in out.items() if k.startswith("largest")})
elif __name__ == "__main__":
    r = lambda v: v if v is None or isinstance(v, (int, str)) else round(v, 3) if isinstance(v, float) else [round(x, 2) for x in v]
    for k, v in out.items():
        if isinstance(v, dict): print(k, {a: r(b) for a, b in v.items()})
        elif not k.startswith("share|") or k.endswith(("|wrong", "|correct")): print(k, r(v))
