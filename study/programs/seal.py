"""From the development runs to the seal: speeds, both curves, the gate, the 26 forecasts and both ends of the waiting times. Nothing of the closed collection but its counts is used.

usage: seal.py OUT TIMING CURVE PLANS1 PLANS2 COUNT_DEVELOPMENT COUNT_CLOSED     (folders with the results of the jobs)
Writes OUT/seal.json (read by evaluate.py), OUT/development.json (every number by name) and prints them."""
from __future__ import annotations
import collections, json, os, sys
import numpy as np
from scipy.optimize import linprog
import evaluate as E, notes as N, plans as P
from stats import interval

ONE, SEVERAL = N.KINDS


def line(tokens, s) -> tuple[float, float]:
    """start (not negative) and seconds per word part with the smallest sum of absolute relative errors: slow bursts of a rented machine do not pull it away"""
    n, s = np.asarray(tokens, float), np.asarray(s, float); k = len(n); X = np.stack([1 / s, n / s], 1); A = np.block([[X, -np.eye(k)], [-X, -np.eye(k)]]); return tuple(linprog(np.r_[0, 0, np.ones(k)], A_ub=A, b_ub=np.r_[np.ones(k), -np.ones(k)], bounds=[(0, None)] * (k + 2)).x[:2])


def speeds(rows: list[dict], written: dict) -> tuple[dict, dict]:
    """Start and reading speed: a straight line through the measured seconds; seconds per written part: the median.
    Checked on whole questions measured alone, once with the parts that were written there and once with the mean number that the rule uses."""
    V, check = {}, {}
    for m in P.MODELS:
        a = np.array([(z["tokens"], z["s"]) for z in rows if z["m"] == m and z["what"] == "read" and z["repeat"] >= 0]); s, b = line(a[:, 0], a[:, 1])
        w = float(np.median([z["s"] / z["tokens"] for z in rows if z["m"] == m and z["what"] == "write" and z["repeat"] >= 0])); V[m] = dict(start=round(float(s), 4), read=round(float(1 / b), 2), write=round(w, 5), written=round(float(written[m]), 2))
        q = [z for z in rows if z["m"] == m and z["what"] == "question"]; f = lambda parts: np.array([(V[m]["start"] + z["tokens"] / V[m]["read"] + (z["parts"] if parts is None else parts) * V[m]["write"]) / z["s"] - 1 for z in q])      # noqa: E731
        off = np.abs(V[m]["start"] + a[:, 0] / V[m]["read"] - a[:, 1]) / a[:, 1]; e, g = f(None), f(V[m]["written"]); check[m] = dict(questions=len(q), line_median_error=round(float(np.median(off)), 3), median_error=round(float(np.median(np.abs(e))), 3), ninety_percent_below=round(float(np.quantile(np.abs(e), .9)), 3), bias=round(float(np.median(e)), 3), median_error_with_mean_parts=round(float(np.median(np.abs(g))), 3), bias_with_mean_parts=round(float(np.median(g)), 3))
    return V, check


def main(OUT: str, timing: str, curve: str, plans1: str, plans2: str, count_dev: str, count_closed: str) -> dict:
    os.makedirs(OUT, exist_ok=True); D = {}; J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8")); lines = lambda d: [json.loads(z) for z in open(f"{d}/answers.jsonl", encoding="utf-8") if z.strip()]      # noqa: E731
    ok = lambda gold, a: float(N.right(gold, N.first_line(a["text"])))     # noqa: E731
    # the 13 plans on 48 development questions; yes-or-no answers are left out here as in the closed collection
    Q, A = E.load([plans1, plans2]); Q = [x for x in Q if not N.yes_or_no(x["gold"])]; written = {m: np.mean([A[x["id"], m, k]["parts"] for x in Q for k in P.GRID[m]]) for m in P.MODELS}; rows, closed = J(timing, "times.json"), J(count_closed, "result.json")
    V, D["check of the time rule on whole questions"] = speeds(rows, written); L = closed["lengths"]; note, rest = L["word parts of a note, mean of the sixteen best"]["mean"], L["word parts of question and closing words"]["mean"]; ends = P.ends(note, rest, V); D |= {"speeds": V, "ends of the waiting times, seconds": ends, "mean note and rest, word parts": [note, rest]}
    # first curve: ranks of all development questions, by kind
    ranks = [z for z in J(count_dev, "ranks.json")]; R = {c: {k: float(np.mean([z["rank_by_notes"] <= k for z in ranks if z["kind"] == c])) for k in (*P.NOTES, 3, 32)} for c in N.KINDS}; D["first curve, by notes"] = R; D["first curve, by days"] = {c: {k: float(np.mean([z["rank_by_days"] <= k for z in ranks if z["kind"] == c])) for k in P.NOTES} for c in N.KINDS}; D["questions of the first curve"] = dict(collections.Counter(z["kind"] for z in ranks))
    # second curve: three notes that hold everything needed
    C = {x["id"]: x for x in J(curve, "questions.json") if not N.yes_or_no(x["gold"])}; a, Y = {}, {}
    for z in lines(curve):
        if z["q"] in C: Y[z["q"], z["m"]] = ok(C[z["q"]]["gold"], z)
    for c in N.KINDS:
        ids = sorted(i for i in C if C[i]["kind"] == c); a[c] = {m: float(np.mean([Y[i, m] for i in ids])) for m in P.MODELS}
        D[f"second curve|{c}"] = {m: interval([(1, [Y[i, m] for i in ids if (i, m) in Y], [i for i in ids if (i, m) in Y])]) + (sum((i, m) in Y for i in ids),) for m in (*P.MODELS, "granite 1B", "granite 3B") if any((i, m) in Y for i in ids)}
    # H2 on development data: does the step from 1.7B to 4B bring more on several-day questions?
    step = {c: ([Y[i, "4B"] - Y[i, "1.7B"] for i in sorted(C) if C[i]["kind"] == c], [i for i in sorted(C) if C[i]["kind"] == c]) for c in N.KINDS}; h2 = interval([(1, *step[SEVERAL]), (-1, *step[ONE])]); D["H2 on development data"] = h2; D["step from 1.7B to 4B"] = {c: interval([(1, *step[c])]) for c in N.KINDS}
    # loss by more notes: right answers with 4, 8 and 16 notes where everything needed is among them, against three notes
    num = den = 0.0; seen = {}
    for m, k in P.PLANS:
        if k < 4: continue
        for x in Q:
            if x["rank_by_notes"] <= k: b = a[x["kind"]][m]; u = b * np.log2(k / 3); num += u * (b - ok(x["gold"], A[x["id"], m, k])); den += u * u; seen.setdefault(k, []).append((ok(x["gold"], A[x["id"], m, k]), b))
    loss = float(np.clip(num / den, 0, .2)); D["loss with every doubling beyond three notes"] = dict(used=loss, raw=num / den, right_and_expected={k: [round(float(np.mean([z[0] for z in v])), 3), round(float(np.mean([z[1] for z in v])), 3), len(v)] for k, v in seen.items()})
    # the floor: right answers although a needed note is not among those read (one number for each kind, all models and steps together)
    miss = {c: [ok(x["gold"], A[x["id"], m, k]) for m, k in P.PLANS for x in Q if x["kind"] == c and x["rank_by_notes"] > k] for c in N.KINDS}; floor = {c: float(np.mean(v)) if v else 0.0 for c, v in miss.items()}; D["right although a needed note is missing"] = {c: [floor[c], len(miss[c])] for c in N.KINDS}
    product = {c: {f"{m}|{k}": R[c][k] * a[c][m] * (1 - loss * max(0.0, np.log2(k / 3))) for m, k in P.PLANS} for c in N.KINDS}; F = {c: {f"{m}|{k}": product[c][f"{m}|{k}"] + (1 - R[c][k]) * floor[c] for m, k in P.PLANS} for c in N.KINDS}
    whole = closed["questions with an answer in the whole file"]; share = {c: whole[c] / sum(whole.values()) for c in N.KINDS}
    seal = {"speeds": V, "ends": list(ends), "shares": share, "writers": 26, "H2 is a claim": bool(h2[1] > 0), "loss": loss, "floor": floor, "forecast": F, "product without the floor": product, "size only": {c: {f"{m}|{k}": a[c][m] for m, k in P.PLANS} for c in N.KINDS}, "notes only": {c: {f"{m}|{k}": R[c][k] for m, k in P.PLANS} for c in N.KINDS}}
    # the gate: on the several-day development questions the rule must be ahead of both habits (same way of counting as in the closed test; every question is a person of its own)
    for x in Q: x["writer"] = x["id"]
    right, _ = E.judge(Q, A, {}); n, _ = E.analyse(Q, right, {**seal, "writers": len(Q), "ends": list(P.ends(np.mean([(x["tokens"]["16"] - x["rest"]) / 16 for x in Q]), np.mean([x["rest"] for x in Q]), V))}); D["development, 13 plans"] = {k: v for k, v in n.items() if k.startswith(("level", "rule ahead of", "plan", "H3", "questions", "right when"))}
    gate = {w: n[f"rule ahead of|{SEVERAL}|{w}"] for w in (P.MORE, P.LARGEST)}; D["gate"] = {**gate, "open": all(v[0] > 0 for v in gate.values())}
    json.dump(seal, open(f"{OUT}/seal.json", "w"), indent=1); json.dump(D, open(f"{OUT}/development.json", "w"), indent=1, default=float); print(json.dumps({k: v for k, v in D.items() if k != "development, 13 plans"}, indent=1, default=float)); print("rule ahead of (several-day | one-day), points:")
    for w in sorted({k.split("|")[2] for k in n if k.startswith("rule ahead of|several-day")}): print(f"  {w:32s}", " | ".join(str([round(100 * z, 1) for z in n[f'rule ahead of|{c}|{w}']]) for c in (SEVERAL, ONE)))
    return D


if __name__ == "__main__": main(*sys.argv[1:])
