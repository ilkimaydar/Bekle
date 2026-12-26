"""The ways to choose a plan against plain loops, and the intervals on data with a known answer."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import plans as P, stats

V = {"0.6B": dict(start=.05, read=184., write=.03, written=6.), "1.7B": dict(start=.05, read=98., write=.045, written=6.), "4B": dict(start=.1, read=36., write=.15, written=5.)}


def world(n, rng):
    tok = {}; c = np.cumsum(rng.integers(5, 200, (n, 16)), 1) + rng.integers(30, 60, (n, 1))
    for k in P.NOTES: tok[k] = c[:, k - 1]
    return {p: (rng.random(n) < rng.random()).astype(float) for p in P.PLANS}, tok


def test_against_loops():
    rng = np.random.default_rng(2)
    for _ in range(12):
        n = 25; Y, tok = world(n, rng); T = P.times(.4, 40, 60); t = P.Table(Y, tok, V, T); half, w = rng.integers(0, 2, n), rng.random(n) + .1; val = {p: rng.random() for p in P.PLANS}; W = P.ways(t, half, w, val)
        home = [{p: sum(w[j] * Y[p][j] for j in range(n) if half[j] != h) / max(1e-12, sum(w[j] for j in range(n) if half[j] != h)) for p in P.PLANS} for h in (0, 1)]
        for q in range(n):
            for i, x in enumerate(T):
                can = {m: [k for k in ks if V[m]["start"] + tok[k][q] / V[m]["read"] + V[m]["written"] * V[m]["write"] <= x] for m, ks in P.GRID.items()}
                def of(m, ks): return Y[m, max(ks)][q] if ks else 0.0
                def rule(need):
                    for m in ("4B", "1.7B", "0.6B"):
                        if can[m] and max(can[m]) >= need: return of(m, can[m])
                    k = max((max(v) for v in can.values() if v), default=0)
                    return next((of(m, can[m]) for m in ("4B", "1.7B", "0.6B") if can[m] and max(can[m]) == k), 0.0) if k else 0.0
                def top(value): a = [(value[m, k], j) for j, (m, k) in enumerate(P.PLANS) if k in can[m]]; return Y[P.PLANS[max(a)[1]]][q] if a else 0.0
                want = {"rule of four": rule(4), "largest model that can answer": rule(1), "rule with two notes": rule(2), "rule with eight notes": rule(8), "more notes (always 0.6B)": of("0.6B", can["0.6B"]), "always 1.7B": of("1.7B", can["1.7B"]),
                        "always 1.7B, at most four notes": of("1.7B", [k for k in can["1.7B"] if k <= 4]), "chosen by the two curves": top(val), "measured at home": top(home[half[q]])}
                for name, z in want.items(): assert W[name][0][q, i] == z, (name, q, x, can)


def test_ends_and_times():
    lo, hi = P.ends(69, 62, V); assert abs(lo - (.05 + 131 / 98 + 6 * .045)) < 1e-9 and abs(hi - 1.5 * (.1 + (62 + 552) / 36 + .75)) < 1e-9; T = P.times(1, 16, 4000); assert abs(np.mean(T < 4) - .5) < 1e-3 and 1 < T[0] and T[-1] < 16


def test_known_order():
    """If only the notes count, more notes win; if only the model counts, the largest that can answer wins."""
    rng = np.random.default_rng(4); _, tok = world(400, rng); T = P.times(1.5, 27); half = np.arange(400) % 2; w = np.ones(400)
    only_notes = {(m, k): (np.log2(k) / 4 > rng.random(400)).astype(float) for m, k in P.PLANS}; W = P.ways(P.Table(only_notes, tok, V, T), half, w); s = {a: v[0].mean() for a, v in W.items()}; assert max(s, key=s.get) in ("more notes (always 0.6B)", "measured at home", "rule with eight notes") and s["more notes (always 0.6B)"] > s["rule of four"] > s["largest model that can answer"]
    only_size = {(m, k): (rng.random(400) < {"0.6B": .2, "1.7B": .5, "4B": .9}[m]).astype(float) for m, k in P.PLANS}; W = P.ways(P.Table(only_size, tok, V, T), half, w); s = {a: v[0].mean() for a, v in W.items()}; assert s["largest model that can answer"] > s["rule of four"] > s["more notes (always 0.6B)"]


def test_interval():
    """26 persons with an own level each: the interval must hold the truth in about 95 of 100 studies, and agree with the plain formula for equal persons."""
    rng = np.random.default_rng(5); hit = 0
    for s in range(300):
        g = np.repeat(np.arange(26), 7); v = .3 * rng.standard_normal(26)[g] + rng.standard_normal(len(g)) + .2; e, lo, hi = stats.interval([(1, v, g)], draws=800, seed=s); assert lo < e < hi and abs(e - v.mean()) < 1e-12; hit += lo <= .2 <= hi
    assert .91 <= hit / 300 <= .985, hit / 300
    a, b = rng.standard_normal(500), rng.standard_normal(300) + 1; e, lo, hi = stats.interval([(1, b, np.arange(300)), (-1, a, 1000 + np.arange(500))], seed=3); assert lo < 1 < hi and abs((hi - lo) / 2 - 1.96 * (1 / 500 + 1 / 300) ** .5) < .025
    assert stats.one_factor([1, 2, 3], [2, 4, 6]) < 1e-12


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); print("PASS", k)
