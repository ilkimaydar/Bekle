"""How likely is a clear answer? Whole closed studies are made up from the curves of the development runs and analysed as planned (same table, same ways, same intervals).

usage: power.py SEAL.json RANKS.json COUNT_CLOSED.json BLOCKS STUDIES
Note lengths follow the quartiles that the count printed; answers of neighbouring models and of the same model with other notes differ as often as in the pilot (latent correlations .70 and .70)."""
from __future__ import annotations
import json, sys
import numpy as np
from scipy.stats import norm
import evaluate as E, notes as N, plans as P
from stats import interval, one_factor

ONE, SEVERAL = N.KINDS


def lengths(count: dict, n: int, rng) -> np.ndarray:
    """word parts behind the instruction with k notes, k = 1 ... 16"""
    q = count["lengths"]["word parts of a note, mean of the sixteen best"]; x = np.interp(rng.random(n), (0, .1, .25, .5, .75, .9, 1), (15, q["tenth"], q["quarter"], q["median"], q["three_quarters"], q["nine_tenths"], 170)); s = .55
    return np.cumsum(np.clip(x[:, None] * np.exp(s * rng.standard_normal((n, 16)) - s * s / 2), 8, 290), 1) + rng.normal(count["lengths"]["word parts of question and closing words"]["mean"], 4, (n, 1))


def study(seal, ranks, count, blocks, rng, acc, loss, lost, earlier):
    n1, n2 = 10 * blocks, 18 * blocks; n = n1 + n2; kind = np.array([ONE] * n1 + [SEVERAL] * n2); tok = lengths(count, n, rng); g = rng.integers(0, 85, n); u = rng.standard_normal(n); rank = np.empty(n)
    for c, share in ((ONE, 0.0), (SEVERAL, lost)): i = np.where(kind == c)[0]; r = rng.choice(ranks[c], len(i)); r = np.where(rng.random(len(i)) < earlier, np.maximum(1, np.round(r / 2)), r); rank[i] = np.where(rng.random(len(i)) < share, 10 ** 6, r)
    right = {}
    for m in P.MODELS:
        v = rng.standard_normal(n)
        for k in P.GRID[m]: p = np.array([acc[c][m] for c in kind]) * (1 - loss * max(0, np.log2(k / 3))); z = .62 ** .5 * u + .08 ** .5 * v + .30 ** .5 * rng.standard_normal(n); right[m, k] = np.where(rank <= k, z < norm.ppf(np.clip(p, .001, .999)), rng.random(n) < np.array([seal.get("floor", {}).get(c, .03) for c in kind])).astype(float)
    t = P.Table(right, {k: tok[:, k - 1] for k in P.NOTES}, seal["speeds"], P.times(*seal["ends"], 120)); w = np.where(kind == ONE, seal["shares"][ONE] / n1, seal["shares"][SEVERAL] / n2); S = {a: v[0].mean(1) for a, v in P.ways(t, E.halves(g), w).items()}
    s, o = kind == SEVERAL, kind == ONE; iv = lambda parts: interval(parts, draws=400, units=26, seed=int(rng.integers(1 << 30))); out = {(a, c): iv([(1, (S[P.RULE] - S[a])[z], g[z])]) for a in (P.MORE, P.LARGEST, P.MIDDLE, "measured at home") for c, z in ((SEVERAL, s), (ONE, o))}      # noqa: E731
    d = np.mean([right["4B", k] - right["1.7B", k] for k in E.SAME], 0); out["H2"] = iv([(1, d[s], g[s]), (-1, d[o], g[o])]); y = [right[p][kind == c].mean() for c in N.KINDS for p in P.PLANS]; out["H3"] = [one_factor([seal[f][c][f"{m}|{k}"] for c in N.KINDS for m, k in P.PLANS], y) for f in ("forecast", "size only", "notes only")]; return out


def main(seal_at, ranks_at, count_at, blocks, studies) -> list[dict]:
    seal, count = json.load(open(seal_at)), json.load(open(count_at)); R = json.load(open(ranks_at)); ranks = {c: np.array([z["rank_by_notes"] for z in R if z["kind"] == c], float) for c in N.KINDS}; rng = np.random.default_rng(11); a = {c: {m: seal["size only"][c][f"{m}|{P.GRID[m][0]}"] for m in P.MODELS} for c in N.KINDS}
    common = {m: seal["shares"][ONE] * a[ONE][m] + seal["shares"][SEVERAL] * a[SEVERAL][m] for m in P.MODELS}; mix = lambda f: {c: {m: (1 - f) * a[c][m] + f * common[m] for m in P.MODELS} for c in N.KINDS}; L = seal.get("loss", .04); flat = {c: {m: .5 * a[c][m] + .5 * a[c]["1.7B"] for m in P.MODELS} for c in N.KINDS}      # noqa: E731
    W = [("as on the development data, a fifth of the evidence in no note", a, L, .2, 0), ("the same, a third in no note", a, L, .34, 0), ("the same, no loss by more notes", a, .0, .2, 0), ("both kinds answered alike", mix(1), L, .2, 0), ("needed notes come earlier", a, L, .2, .7), ("size brings half as much", flat, L, .2, 0)]; out = []
    for name, acc, loss, lost, earlier in W:
        O = [study(seal, ranks, count, int(blocks), rng, acc, loss, lost, earlier) for _ in range(int(studies))]; f = lambda k: np.array([o[k] for o in O]); a_, b_, m_, h_, m1 = f((P.MORE, SEVERAL)), f((P.LARGEST, SEVERAL)), f((P.MIDDLE, SEVERAL)), f(("measured at home", SEVERAL)), f((P.MIDDLE, ONE)); h2, h3 = f("H2"), f("H3")      # noqa: E731
        r = dict(world=name, H1_holds=np.mean((a_[:, 1] > 0) & (b_[:, 1] > 0)), H1_refuted=np.mean((a_[:, 0] <= 0) | (b_[:, 0] <= 0)), more_notes=(100 * a_[:, 0].mean(), 50 * (a_[:, 2] - a_[:, 1]).mean()), largest=(100 * b_[:, 0].mean(), 50 * (b_[:, 2] - b_[:, 1]).mean()), H2=(100 * h2[:, 0].mean(), 50 * (h2[:, 2] - h2[:, 1]).mean()), H2_holds=np.mean(h2[:, 1] > 0), H2_refuted=np.mean(h2[:, 0] <= 0),
                 H3_holds=np.mean(h3[:, 0] <= 2 / 3 * h3[:, 1:].min(1)), H3_refuted=np.mean(h3[:, 0] >= h3[:, 1:].min(1)), always_17B_several=(100 * m_[:, 0].mean(), 50 * (m_[:, 2] - m_[:, 1]).mean(), np.mean(m_[:, 1] > 0)), always_17B_one=(100 * m1[:, 0].mean(), 50 * (m1[:, 2] - m1[:, 1]).mean()), home_several=(100 * h_[:, 0].mean(), 50 * (h_[:, 2] - h_[:, 1]).mean()))
        out.append(r); print(" | ".join(f"{k} {v}" if isinstance(v, str) else f"{k} {v:.2f}" if np.isscalar(v) else f"{k} {v[0]:.1f} +- {v[1]:.1f}" + (f" ({v[2]:.2f})" if len(v) > 2 else "") for k, v in r.items()), flush=True)
    return out


if __name__ == "__main__": main(*sys.argv[1:])
