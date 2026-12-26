#!/usr/bin/env python3
"""Three counts made after the test, from the stored rows (descriptions, no claims). Uses the sealed programs of the study.
(a) None of the thirteen combinations reads three notes: a file with time for three, but not for four, was counted with two. Here such a file gets the mean of its answers with two and with four, for the largest file with time for at least one, two or three notes and for the two files that are always taken.
    "rule as tested": the rule goes on with the two notes that it had (the stricter way for us). "both with a third note": the rule gets the same mean where it takes such a file.
(b) How many of the 120 questions that were answered by the clock took longer than the formula for the seconds says (results/rows/seconds.csv; mean number of written tokens as in the plan).
(c) The collection leaves open which person wrote which conversation. If every one of the 26 had written equally many, and those of one person were all alike, there would be 26 independent conversations and not 85: the same intervals with 26 of them in every draw (10,000 draws, the same widening for 26 people).
usage: python added_later/third.py   -> results/third.json
Counted a second time by second_program/third_second.py, which shares no code with this file or with the sealed programs."""
import csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); STUDY = os.path.join(HERE, ".."); sys.path.insert(0, STUDY + "/programs"); sys.dont_write_bytecode = True
import numpy as np
import evaluate as E, plans as P
from stats import interval
ROWS = lambda f: list(csv.DictReader(open(f"{STUDY}/results/rows/{f}.csv", encoding="utf-8", newline="")))      # noqa: E731
FLAGS = lambda f: {(m, k): np.array([float(r[f"{m} {k}"]) for r in ROWS(f)]) for m, k in P.PLANS}      # noqa: E731
seal = json.load(open(STUDY + "/results/seal.json")); Q = [{"id": r["question"], "kind": r["kind"], "writer": int(r["dialogue"]), "tokens": {str(k): int(r[f"tokens_{k}"]) for k in P.NOTES}} for r in ROWS("test_questions")]
right = FLAGS("test_right"); kind = np.array([x["kind"] for x in Q]); w = np.array([x["writer"] for x in Q]); share = seal["shares"]; V = seal["speeds"]; T = P.times(*seal["ends"])
tokens = {k: np.array([x["tokens"][str(k)] for x in Q], float) for k in P.NOTES}; mid = (tokens[2] + tokens[4]) / 2
refused = FLAGS("test_refused"); wrong = {p: 1 - right[p] - refused[p] for p in P.PLANS}


def with_third(value: dict) -> tuple[dict, dict]:
    """number of notes and value of every model for every question and wait, if three notes were a step whose value is the mean of two and four notes"""
    t = P.Table(value, tokens, V, T); K, G = {}, {}
    for m in P.MODELS:
        three = (P.seconds(mid, V[m])[:, None] <= T[None, :]) & (t.notes[m] < 4); K[m] = np.where(three, 3, t.notes[m]); G[m] = np.where(three, ((np.asarray(value[m, 2], float) + np.asarray(value[m, 4], float)) / 2)[:, None], t.got[m])
    return K, G


def take(K: dict, G: dict, need: int) -> np.ndarray:
    """the largest model with at least `need` notes, else the model with the most notes (the larger one if two are equal)"""
    k = np.stack([K[m] for m in P.MODELS]); g = np.stack([G[m] for m in P.MODELS]); n = len(P.MODELS); top = n - 1 - np.argmax((k >= need)[::-1], 0); most = n - 1 - np.argmax(k[::-1], 0)
    return np.where(k.max(0) == 0, 0.0, np.take_along_axis(g, np.where((k >= need).any(0), top, most)[None], 0)[0])


def ways(value: dict) -> dict:
    t = P.Table(value, tokens, V, T); K, G = with_third(value); f = {"rule": t.largest_with(4)[0], "rule, third note": take(K, G, 4), "size two, as tested": t.largest_with(2)[0], "size, as tested": t.largest_with(1)[0]}
    f |= {n: take(K, G, k) for n, k in (("size", 1), ("size two", 2), ("size three", 3))}; f |= {"notes": G["0.6B"], "middle": G["1.7B"]}; return {a: g.mean(1) for a, g in f.items()}


R, F = ways(right), ways(wrong); out = {"questions": len(Q)}; several, one = kind == E.SEVERAL, kind == E.ONE
def iv(v, c):      # the interval of the sealed analysis: 10,000 draws of whole dialogues, widened for 26 people
    parts = {"several": [(1, v[several], w[several])], "one": [(1, v[one], w[one])], "both": [(share[E.ONE], v[one], w[one]), (share[E.SEVERAL], v[several], w[several])]}[c]; return [100 * float(z) for z in interval(parts, units=seal["writers"])]
for c in ("several", "one", "both"):
    for a in R: out[f"level|{c}|{a}"] = iv(R[a], c)
    for a in ("size", "size two", "size three", "notes", "middle"):
        for tag, r in (("rule as tested", "rule"), ("both with a third note", "rule, third note")):
            d, e = R[r] - R[a], F[r] - F[a]; z = {"lead": iv(d, c)}
            if c != "both": m = several if c == "several" else one; p, q = d[m].mean(), e[m].mean(); z["gone at a cost of"] = float(p / q) if q and 0 <= p / q <= 1 else None; low = [iv(d - x * e, c)[1] > 0 for x in np.linspace(0, 1, 101)]; z["clear at these costs, in steps of 0.01"] = [round(i / 100, 2) for i, y in enumerate(low) if y]; z["clear at these costs, in steps of 0.01"] = [z["clear at these costs, in steps of 0.01"][0], z["clear at these costs, in steps of 0.01"][-1], len(z["clear at these costs, in steps of 0.01"])] if any(low) else []
            out[f"{tag}|{c}|{a}"] = z
S = {x["key"].removeprefix("closed / "): x["value"] for x in json.load(open(STUDY + "/results/numbers.json", encoding="utf-8"))}; C = json.load(open(HERE + "/../results/cost.json"))
out["largest difference from the sealed analysis without the third note"] = max(abs(x - 100 * y) for c, n in (("several", "several-day"), ("one", "one-day"), ("both", "both")) for a, b in (("rule", "rule of four"), ("size, as tested", P.LARGEST), ("size two, as tested", "rule with two notes")) for x, y in zip(out[f"level|{c}|{a}"], S[f"level|{n}|{b}"]))
out["largest difference from results/cost.json, minimum of three notes"] = max(abs(x - y) for c in ("several", "one", "both") for x, y in zip(out[f"rule as tested|{c}|size three"]["lead"], C[f"{c}|size three"]["lead at 0"]))
# pairs of a question and a wait at which a model with time for three notes but not for four is the one that Size-First takes
t = P.Table(right, tokens, V, T); K, _ = with_third(right); who = t.largest_with(1)[1]; out["pairs where Size-First reads two notes but has time for three, percent"] = {c: 100 * float(np.mean(sum(((who == j) & (K[m] == 3))[z] for j, m in enumerate(P.MODELS)))) for c, z in (("several", several), ("one", one))}
# (c) 26 independent dialogues instead of 85
from scipy.stats import t as student
def as_26(v, c):
    parts = {"several": [(1, several)], "one": [(1, one)], "both": [(share[E.ONE], one), (share[E.SEVERAL], several)]}[c]; names = sorted(set(w.tolist())); ix = np.array([names.index(x) for x in w.tolist()]); C = np.random.default_rng(1).multinomial(seal["writers"], np.ones(len(names)) / len(names), size=10000).astype(float); p, D = 0.0, np.zeros(10000)
    for a, z in parts: p += a * v[z].mean(); D += a * (C @ np.bincount(ix[z], v[z], len(names))) / (C @ np.bincount(ix[z], minlength=len(names)).astype(float))
    u = seal["writers"]; f = student.ppf(.975, u - 1) / student.ppf(.975, 10 ** 9) * (u / (u - 1)) ** .5; lo, hi = np.quantile(D, (.025, .975)); return [100 * float(x) for x in (p, p + f * (lo - p), p + f * (hi - p))]
for c in ("several", "one", "both"):
    for a, b in (("size", "size, as tested"), ("size two", "size two, as tested"), ("size with a third note", "size")): out[f"as if 26 dialogues|{c}|{a}"] = as_26(R["rule"] - R[b], c)
    for a, b in (("notes", "0.6B"), ("middle", "1.7B")): out[f"as if 26 dialogues|{c}|{a}"] = as_26(R["rule"] - P.Table(right, tokens, V, T).fixed(b)[0].mean(1), c)
# (b) the clocked questions
rows = [{"m": r["model"], "tokens": int(r["tokens"]), "s": float(r["s"])} for r in ROWS("seconds") if r["what"] == "question"]; out["clocked"] = {}
for m in P.MODELS:
    q = [z for z in rows if z["m"] == m]; f = P.seconds(np.array([z["tokens"] for z in q]), V[m]); s = np.array([z["s"] for z in q]); e = f / s - 1
    out["clocked"][m] = {"questions": len(q), "slower than the formula": int((s > f).sum()), "slower by more than 10 percent of the formula": int((s > 1.1 * f).sum()), "slower by more than 20 percent of the formula": int((s > 1.2 * f).sum()), "largest excess over the formula, percent": float(100 * (s / f - 1).max()), "nine of ten end within this share of the formula": float(np.quantile(s / f, .9)), "median of formula against clock, percent": float(100 * np.median(e)), "median size of the error, percent": float(100 * np.median(np.abs(e)))}
json.dump(out, open(HERE + "/../results/third.json", "w"), indent=1)
if __name__ == "__main__":
    r = lambda v: v if v is None or isinstance(v, (int, str)) else round(v, 3) if isinstance(v, float) else [r(x) for x in v] if isinstance(v, list) else {k: r(x) for k, x in v.items()}
    for k, v in out.items(): print(k, r(v))
