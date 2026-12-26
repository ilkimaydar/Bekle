"""The sealed analysis on made-up closed collections whose truth is known."""
import json, os, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import evaluate as E, notes as N, plans as P

V = {"0.6B": dict(start=.05, read=184., write=.03, written=6.), "1.7B": dict(start=.05, read=98., write=.045, written=6.), "4B": dict(start=.1, read=36., write=.15, written=5.)}
R = {"one-day": {1: .55, 2: .7, 4: .8, 8: .88, 16: .92}, "several-day": {1: .02, 2: .3, 4: .6, 8: .8, 16: .87}}
A_ = {"one-day": {"0.6B": .6, "1.7B": .85, "4B": .85}, "several-day": {"0.6B": .25, "1.7B": .45, "4B": .7}}


def study(D, n, acc, seed, factor=.8):
    """writes answers and questions as the reading jobs do; the right answer is a number, a wrong one another number"""
    r = np.random.default_rng(seed); Q, L = [], []
    for i in range(n):
        c = N.KINDS[i % 14 >= 5]; g = str(int(r.integers(20, 90))); u, rank = r.random(), None; x = r.random() / factor; rank = next((k for k in P.NOTES if x <= R[c][k]), 10 ** 6); tok = np.cumsum(r.integers(20, 140, 16)) + 50
        Q.append(dict(id=f"q{i:04d}", kind=c, type="t", person=int(r.integers(85)), writer=int(r.integers(26)), ask="How many?", gold=g, notes=200, needed=None, rank_by_notes=None, rank_by_days=int(rank), tokens={str(k): int(tok[k - 1]) for k in P.NOTES}, rest=50))
        for m, k in P.PLANS: ok = rank <= k and (.7 * u + .3 * r.random()) < acc[c][m]; L.append(dict(q=Q[-1]["id"], m=m, k=k, tokens=int(tok[k - 1]), text=f"{g} of them" if ok else "I don't know." if r.random() < .5 else str(int(g) + 100), parts=4, cut=False))
    os.makedirs(D, exist_ok=True); json.dump(Q, open(f"{D}/questions.json", "w")); open(f"{D}/answers.jsonl", "w").write("\n".join(map(json.dumps, L))); return Q, L


def seal(acc, claim=True):
    f = lambda g: {c: {f"{m}|{k}": g(c, m, k) for m, k in P.PLANS} for c in N.KINDS}      # noqa: E731
    return {"speeds": V, "ends": list(P.ends(80, 50, V)), "shares": {"one-day": .57, "several-day": .43}, "writers": 26, "H2 is a claim": claim, "forecast": f(lambda c, m, k: R[c][k] * acc[c][m]), "size only": f(lambda c, m, k: acc[c][m]), "notes only": f(lambda c, m, k: R[c][k])}


if __name__ == "__main__":
    D = tempfile.mkdtemp(dir=os.environ.get("SCRATCH")); Q, L = study(D + "/a", 560, A_, 1); json.dump(seal(A_), open(D + "/seal.json", "w"))
    n = E.main([D + "/seal.json", D + "/out", D + "/a"]); assert n["H1"] == "holds" and n["H2"] == "holds" and n["H3"] == "holds", (n["H1"], n["H2"], n["H3"]); print("PASS a world in which all three are true")
    # levels against a plain count over questions and waiting times
    T = P.times(*seal(A_)["ends"]); right = {(l["q"], l["m"], l["k"]): l["text"].startswith(next(q["gold"] for q in Q if q["id"] == l["q"]) + " ") for l in L}; tot, cnt = 0.0, 0
    for q in Q[:200]:
        if q["kind"] != "several-day": continue
        for x in T:
            can = {m: max([k for k in ks if P.seconds(q["tokens"][str(k)], V[m]) <= x], default=0) for m, ks in P.GRID.items()}; m = next((m for m in ("4B", "1.7B", "0.6B") if can[m] >= 4), None) or max(("4B", "1.7B", "0.6B"), key=lambda m: can[m]); tot += right[q["id"], m, can[m]] if can[m] else 0; cnt += 1
    os.makedirs(D + "/b"); ids = {q["id"] for q in Q[:200]}; json.dump(Q[:200], open(D + "/b/questions.json", "w")); open(D + "/b/answers.jsonl", "w").write("\n".join(json.dumps(l) for l in L if l["q"] in ids)); m_ = E.main([D + "/seal.json", D + "/out", D + "/b"]); assert abs(m_["level|several-day|rule of four"][0] - tot / cnt) < 1e-9; print("PASS the level of the rule equals a plain count")
    flat = {c: {"0.6B": .7, "1.7B": .7, "4B": .7} for c in N.KINDS}; study(D + "/c", 560, flat, 3); json.dump(seal(A_), open(D + "/seal.json", "w")); n = E.main([D + "/seal.json", D + "/out", D + "/c"]); assert n["H1"] == "refuted" and n["H2"] != "holds" and n["H3"] != "holds"; print("PASS a world in which size brings nothing")
    study(D + "/d", 560, A_, 4); json.dump(seal(A_, claim=False), open(D + "/seal.json", "w")); n = E.main([D + "/seal.json", D + "/out", D + "/d"]); assert n["H2"].startswith("no claim")
    # verdicts of readers win over the rule; an incomplete question is left out
    Q, L = study(D + "/e", 60, A_, 5); bad = next(l for l in L if l["text"].endswith("of them")); open(D + "/v.csv", "w").write(f"question,answer,right\n{bad['q']},{bad['text']},0\n"); lines = open(D + "/e/answers.jsonl").read().splitlines(); open(D + "/e/answers.jsonl", "w").write("\n".join(lines[:-1]))
    Q2, A2 = E.load([D + "/e"]); assert len(Q2) == 59; rule, final = E.judge(Q2, A2, {(bad["q"], bad["text"]): 0.0}); assert sum((rule[p] - final[p]).sum() for p in P.PLANS) >= 1; E.main([D + "/seal.json", D + "/out", D + "/e", "--verdicts", D + "/v.csv"]); print("PASS verdicts and incomplete questions")
    h = E.halves(np.array([3, 3, 5, 7, 7, 9, 11, 2])); assert h[0] == h[1] and h[3] == h[4] and abs(len({(w, x) for w, x in zip([3, 3, 5, 7, 7, 9, 11, 2], h) if x}) - 3) < 1e-9; print("PASS halves of the writers")
