#!/usr/bin/env python3
"""Counts made after the test, from the stored rows of the test collection (descriptions, no claims). Uses the sealed programs of the study.
usage: python added_later/after.py   -> results/after.json, results/ranges.csv, results/machines.csv, results/waits.csv
A second program, which shares no code with this file or with the study, gave the same numbers; verify_bekle_harness.py runs this one again."""
import csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); STUDY = os.path.join(HERE, ".."); sys.path.insert(0, STUDY + "/programs")
import numpy as np
import evaluate as E, plans as P
from stats import interval
ROWS = lambda f: list(csv.DictReader(open(f"{STUDY}/results/rows/{f}.csv", encoding="utf-8", newline="")))      # noqa: E731
seal = json.load(open(STUDY + "/results/seal.json")); Q = [{"id": r["question"], "kind": r["kind"], "writer": int(r["dialogue"]), "tokens": {str(k): int(r[f"tokens_{k}"]) for k in P.NOTES}} for r in ROWS("test_questions")]
right = {(m, k): np.array([float(r[f"{m} {k}"]) for r in ROWS("test_right")]) for m, k in P.PLANS}; kind = np.array([x["kind"] for x in Q]); w = np.array([x["writer"] for x in Q]); units = seal["writers"]
tokens = {k: np.array([x["tokens"][str(k)] for x in Q], float) for k in P.NOTES}; T = P.times(*seal["ends"]); share = seal["shares"]
weight = np.where(kind == E.SEVERAL, share[E.SEVERAL] / (kind == E.SEVERAL).sum(), share[E.ONE] / (kind == E.ONE).sum())
WAYS = {"rule": P.RULE, "small": P.MORE, "largest": P.LARGEST, "middle": P.MIDDLE}; KINDS = {"several": E.SEVERAL, "one": E.ONE}
iv = lambda v, c: [round(100 * z, 6) for z in interval([(1, v[kind == c], w[kind == c])], units=units)]
def ways(q=1.0):
    S = {m: dict(start=v["start"] / q, read=v["read"] * q, write=v["write"] / q, written=v["written"]) for m, v in seal["speeds"].items()}
    t = P.Table(right, tokens, S, T); W = P.ways(t, E.halves(w), weight); return t, {a: W[b] for a, b in WAYS.items()}
t, W = ways(); out = {"questions": len(Q), "waits": len(T), "first wait": float(T[0]), "last wait": float(T[-1])}
# limits between the files for a question of average length
rest, note = seal.get("rest"), seal.get("note"); L = json.load(open(STUDY + "/results/development.json"))["mean note and rest, word parts"]; note, rest = L
cut = [float(P.seconds(rest + 4 * note, seal["speeds"][m])) for m in ("1.7B", "4B")]; out["limits"] = cut
R = {"below": T < cut[0], "between": (T >= cut[0]) & (T < cut[1]), "above": T >= cut[1]}; rows = []
for c, name in KINDS.items():
    for r, z in R.items():
        out[f"share of the waits|{r}"] = float(z.mean())
        for a in WAYS:
            g = W[a][0][:, z].mean(1); lev = iv(g, name); lead = iv(W["rule"][0][:, z].mean(1) - g, name) if a != "rule" else None; out[f"region|{c}|{r}|{a}"] = {"level": lev, "rule ahead": lead}
            rows.append([c, r, a, *lev, *(lead or ["", "", ""])])
        out[f"region|{c}|{r}|files"] = [round(100 * float((W["rule"][1][kind == name][:, z] == j).mean()), 6) for j in range(3)]
csv.writer(open(HERE + "/../results/ranges.csv", "w", newline="")).writerows([["kind", "waits", "way", "right", "low", "high", "ahead", "ahead_low", "ahead_high"]] + rows)
# single waits: where the habit 'largest' is weakest, and how far each way falls behind the best of the four at its worst wait
for c, name in KINDS.items():
    lev = {a: W[a][0][kind == name].mean(0) for a in WAYS}; best = np.max(list(lev.values()), 0)
    for a in WAYS:
        i = int(np.argmax(best - lev[a])); out[f"worst wait|{c}|{a}"] = {"seconds": round(float(T[i]), 6), "behind the best": round(100 * float((best - lev[a])[i]), 6), "level": round(100 * float(lev[a][i]), 6), "best": round(100 * float(best[i]), 6)}
    i = int(np.argmin(np.where(T > 2.5, lev["largest"], 9))); out[f"dip|{c}"] = {"seconds": round(float(T[i]), 6), "largest": iv(W["largest"][0][:, i], name), "rule": iv(W["rule"][0][:, i], name), "rule ahead": iv(W["rule"][0][:, i] - W["largest"][0][:, i], name),
        "largest reads, mean notes": round(float(np.where(W["largest"][1] == 2, t.notes["4B"], np.where(W["largest"][1] == 1, t.notes["1.7B"], t.notes["0.6B"]))[kind == name][:, i].mean()), 2), "largest is the 4B file, percent": round(100 * float((W["largest"][1][kind == name][:, i] == 2).mean()), 6)}
    z = np.where((T >= 2) & (T < T[i]))[0]; p = int(z[np.argmax(lev["largest"][z])]); out[f"before the dip|{c}"] = {"seconds": round(float(T[p]), 6), "largest": round(100 * float(lev["largest"][p]), 6), "rule": round(100 * float(lev["rule"][p]), 6)}
wait_rows = []
for s in (1.5, 2, 3, 4, 5, 6, 8, 10, 12, 16):
    i = int(np.argmin(np.abs(np.log(T / s))))
    for c, name in KINDS.items():
        for a in WAYS: wait_rows.append([c, s, round(float(T[i]), 3), a, *iv(W[a][0][:, i], name), *(iv(W["rule"][0][:, i] - W[a][0][:, i], name) if a != "rule" else ["", "", ""])])
csv.writer(open(HERE + "/../results/waits.csv", "w", newline="")).writerows([["kind", "wait", "exact_wait", "way", "right", "low", "high", "ahead", "ahead_low", "ahead_high"]] + wait_rows)
# the same plan? share of question-waits in which the rule and the habit read the same notes with the same file
def plan(a):
    who = W[a][1]; k = np.zeros_like(who)
    for j, m in enumerate(P.MODELS): k = np.where(who == j, t.notes[m], k)
    return who * 100 + k
for c, name in KINDS.items():
    for a in ("small", "largest", "middle"): out[f"same plan|{c}|{a}"] = round(100 * float((plan("rule") == plan(a))[kind == name].mean()), 6)
    who = W["largest"][1]; k = plan("largest") - who * 100; few = (k > 0) & (k < 4); out[f"largest reads fewer than four notes|{c}"] = round(100 * float(few[kind == name].mean()), 6)
    out[f"rule reads fewer than four notes|{c}"] = round(100 * float(((plan("rule") - W["rule"][1] * 100) < 4)[kind == name].mean()), 6)
# three machines: levels and leads of the four ways
rows = []
for q, n in ((1 / 3, "third"), (1.0, "this"), (3.0, "three")):
    _, X = ways(q)
    for c, name in KINDS.items():
        for a in WAYS:
            g = X[a][0].mean(1); lead = iv(X["rule"][0].mean(1) - g, name) if a != "rule" else ["", "", ""]; rows.append([n, c, a, *iv(g, name), *lead])
        out[f"files of the rule|{n}|{c}"] = [round(100 * float((X["rule"][1][kind == name] == j).mean()), 6) for j in range(3)]
        out[f"no time for a note|{n}|{c}"] = {a: round(100 * float((X[a][1][kind == name] < 0).mean()), 6) for a in WAYS}
csv.writer(open(HERE + "/../results/machines.csv", "w", newline="")).writerows([["machine", "kind", "way", "right", "low", "high", "ahead", "ahead_low", "ahead_high"]] + rows)
json.dump(out, open(HERE + "/../results/after.json", "w"), indent=1)
for k, v in out.items(): print(k, v)
print(open(HERE + "/../results/machines.csv").read())

# ---- added later: what the other answers are, and how much a perfect choice for each question could add
ref = {(m, k): np.array([float(r[f"{m} {k}"]) for r in ROWS("test_refused")]) for m, k in P.PLANS}; tr = P.Table(ref, tokens, seal["speeds"], T); WR = P.ways(tr, E.halves(w), weight); more = {}
for c, name in KINDS.items():
    for a, b in WAYS.items():
        # the plan is chosen by the seconds alone, so the same plan is taken when "right" is replaced by "refused"
        g, r_, none = W[a][0].mean(1), WR[b][0].mean(1), (W[a][1] < 0).mean(1); more[f"answers|{c}|{a}"] = {"correct": iv(g, name), "refused": iv(r_, name), "wrong": iv(1 - g - r_ - none, name), "no time": round(100 * float(none[kind == name].mean()), 6)}
        if a != "rule":
            wr = 1 - W["rule"][0].mean(1) - WR[P.RULE][0].mean(1) - (W["rule"][1] < 0).mean(1); more[f"answers|{c}|{a}"]["wrong, more than the rule"] = iv(1 - g - r_ - none - wr, name)
    any_ = np.zeros((len(Q), len(T)))
    for m, ks in P.GRID.items():
        for i, k in enumerate(ks): any_ = np.maximum(any_, np.where(t.step[m] >= i, right[m, k][:, None], 0.0))
    more[f"any fitting plan|{c}"] = iv(any_.mean(1), name)
    more[f"refused by plan|{c}"] = {f"{m} {k}": round(100 * float(ref[m, k][kind == name].mean()), 6) for m, k in P.PLANS}
out.update(more); json.dump(out, open(HERE + "/../results/after.json", "w"), indent=1)
print("---- more"); [print(k, v) for k, v in more.items()]
