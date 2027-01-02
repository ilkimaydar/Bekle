"""E4b of plans/LATER_COUNTS.md (added after E1 to E8): the cost of a wrong answer when late answers score 0.
usage: python added_later/late_cost.py [FOLDER]   -> late_cost.json in FOLDER (results/ if none is named)"""
import json, os, sys
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "upgrade.py")).read()
exec(src.split("out = {}\n")[0])          # the same loading and settings, nothing else
base = P.Table(right, tokens, V, T)
S = rows("seconds")
ratios = {m: np.sort([float(r["s"]) / float(P.seconds(float(r["tokens"]), V[m])) for r in S if r["model"] == m and r["what"] == "question"]) for m in P.MODELS}
wrong = {p: (1 - right[p]) * (1 - refused[p]) for p in P.PLANS}
X, Y = four(base), four(P.Table(wrong, tokens, V, T))
OT = {}
for w in WAYS:
    who = X[w][1]
    k = np.zeros_like(who)
    for j, m in enumerate(P.MODELS):
        k = np.where(who == j, base.notes[m], k)
    it = np.zeros((Nq, len(T)))
    for j, m in enumerate(P.MODELS):
        for kk in P.GRID[m]:
            s = P.seconds(tokens[kk], V[m])[:, None]
            cdf = np.searchsorted(ratios[m], (T[None, :] / s) + 1e-12, side="right") / len(ratios[m])
            it = np.where((who == j) & (k == kk), cdf, it)
    OT[w] = it
out = {}
cs = [round(0.01 * i, 2) for i in range(101)]
for c in KINDS + ("all",):
    for r in RIVALS:
        res = {}
        for cost in cs:
            score = {w: (X[w][0] * OT[w]).mean(1) - cost * (Y[w][0] * OT[w]).mean(1) for w in ("rule", r)}
            res[cost] = iv(score["rule"] - score[r], c, draws=10000 if cost in (0, .25, .5, 1) else 2000)
        clear = [x for x in cs if res[x][1] > 0]
        ahead = [x for x in cs if res[x][2] < 0]
        out[f"{r}|{c}"] = {"at": {str(x): res[x] for x in (0, .25, .5, 1)}, "costs with rule clearly ahead": [min(clear), max(clear), len(clear)] if clear else None,
                           "costs with rival clearly ahead": [min(ahead), max(ahead), len(ahead)] if ahead else None}
json.dump(out, open(os.path.join(OUT, "late_cost.json"), "w"), indent=1)
for k, v in out.items():
    print(k, v)
