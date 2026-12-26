"""Counts the numbers of the study again from the rows in results/rows (one row for each question: its kind, its length in tokens, right or wrong for each of the 13 plans), without any text and without a model.
usage: python recount_from_rows.py [--quiet]      one line for each number, PASS or FAIL; about half a minute

The closed test is analysed by the sealed program itself (programs/evaluate.py), fed with the rows; speeds, curves, forecasts and the gate are counted by the code below, which was written for this repository.
Numbers for which a text, a model or somebody else's file is needed (judgements of the readers, stored states, answers read twice, counts of LoCoMo, sizes of the collections) are only listed at the end."""
from __future__ import annotations

import collections
import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "programs"))
sys.path.insert(0, os.path.dirname(HERE))                                # the package: only its straight line through measured seconds
import evaluate as E  # noqa: E402
import plans as P  # noqa: E402
from stats import interval  # noqa: E402

from bekle.measure import line  # noqa: E402

ONE, SEVERAL = "one-day", "several-day"
KINDS = (ONE, SEVERAL)
NAMES = [f"{m} {k}" for m, k in P.PLANS]


def rows(name: str) -> list[dict]:
    with open(os.path.join(HERE, "results", "rows", name + ".csv"), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def table(name: str) -> dict:
    R = rows(name)
    return {p: np.array([float(r[n]) for r in R]) for p, n in zip(P.PLANS, NAMES)}


def questions(name: str) -> list[dict]:
    return [{"id": r["question"], "kind": r["kind"], "writer": int(r["dialogue"]) if "dialogue" in r else r["question"], "person": int(r["dialogue"]) if "dialogue" in r else r["question"], "rank_by_days": int(r["rank_by_days"]),
             "rank_by_notes": int(r["rank_by_notes"]) if "rank_by_notes" in r else None, "rest": int(r["rest"]) if "rest" in r else None, "tokens": {str(k): int(r[f"tokens_{k}"]) for k in P.NOTES}} for r in rows(name)]


def flat(prefix: str, x, out: dict) -> dict:
    if isinstance(x, dict):
        for k, v in x.items():
            flat(f"{prefix} / {k}", v, out)
    else:
        out[prefix] = x
    return out


def share(ranks, k: int) -> float:
    return float(np.mean([r <= k for r in ranks]))


# ---------------------------------------------------------------------------------------------------- development: speeds, both curves, loss, floor, forecasts, gate
def speeds(written: dict) -> tuple[dict, dict]:
    R, V, check = rows("seconds"), {}, {}
    for m in P.MODELS:
        read = np.array([(float(r["tokens"]), float(r["s"])) for r in R if r["model"] == m and r["what"] == "read" and int(r["repeat"]) >= 0])
        start, slope = line(read[:, 0], read[:, 1])
        write = np.median([float(r["s"]) / float(r["tokens"]) for r in R if r["model"] == m and r["what"] == "write" and int(r["repeat"]) >= 0])
        v = V[m] = {"start": round(float(start), 4), "read": round(float(1 / slope), 2), "write": round(float(write), 5), "written": round(float(written[m]), 2)}
        whole = [(float(r["tokens"]), float(r["parts"]), float(r["s"])) for r in R if r["model"] == m and r["what"] == "question"]
        off = np.abs(v["start"] + read[:, 0] / v["read"] - read[:, 1]) / read[:, 1]
        own, mean = (np.array([(v["start"] + n / v["read"] + (p if parts is None else parts) * v["write"]) / s - 1 for n, p, s in whole]) for parts in (None, v["written"]))
        check[m] = {"questions": len(whole), "line_median_error": np.median(off), "median_error": np.median(np.abs(own)), "ninety_percent_below": np.quantile(np.abs(own), 0.9), "bias": np.median(own),
                    "median_error_with_mean_parts": np.median(np.abs(mean)), "bias_with_mean_parts": np.median(mean)}
        check[m] = {k: x if k == "questions" else round(float(x), 3) for k, x in check[m].items()}
    return V, check


def development(stored: dict) -> tuple[dict, dict]:
    """what seal.py wrote before the test, from the rows of the development questions. stored: three means of the test collection that come from a count of its texts, and the shares of its two kinds"""
    D, Q, right, parts = {}, questions("development_questions"), table("development_right"), table("development_written")
    written = {m: np.mean([parts[m, k] for k in ks]) for m, ks in P.GRID.items()}
    V, D["check of the time rule on whole questions"] = speeds(written)
    note, rest = stored["note"], stored["rest"]
    ends = [float(P.seconds(rest + note, V["1.7B"])), 1.5 * float(P.seconds(rest + 8 * note, V["4B"]))]
    D.update({"speeds": V, "ends of the waiting times, seconds": ends, "mean note and rest, word parts": [note, rest]})
    # first curve: is everything needed among the first k notes?
    R = rows("development_ranks")
    by = {c: [int(r["rank_by_notes"]) for r in R if r["kind"] == c] for c in KINDS}
    first = D["first curve, by notes"] = {c: {str(k): share(by[c], k) for k in (*P.NOTES, 3, 32)} for c in KINDS}
    D["first curve, by days"] = {c: {str(k): share([int(r["rank_by_days"]) for r in R if r["kind"] == c], k) for k in P.NOTES} for c in KINDS}
    D["questions of the first curve"] = {c: len(by[c]) for c in KINDS}
    # second curve: three notes that hold everything
    C, level = rows("development_three_notes"), {}
    for c in KINDS:
        here = [r for r in C if r["kind"] == c]
        level[c] = {m: float(np.mean([float(r[m]) for r in here])) for m in P.MODELS}
        D[f"second curve|{c}"] = {m: [*interval([(1, [float(r[m]) for r in here if r[m]], [r["question"] for r in here if r[m]])]), sum(bool(r[m]) for r in here)] for m in (*P.MODELS, "granite 1B", "granite 3B")}
    step = {c: ([float(r["4B"]) - float(r["1.7B"]) for r in C if r["kind"] == c], [r["question"] for r in C if r["kind"] == c]) for c in KINDS}
    D["H2 on development data"] = list(interval([(1, *step[SEVERAL]), (-1, *step[ONE])]))
    D["step from 1.7B to 4B"] = {c: list(interval([(1, *step[c])])) for c in KINDS}
    # loss by more notes, against three notes; and right answers although a needed note is missing
    up = down = 0.0
    seen, miss = collections.defaultdict(list), {c: [] for c in KINDS}
    for m, k in P.PLANS:
        for x, y in zip(Q, right[m, k]):
            if x["rank_by_notes"] > k:
                miss[x["kind"]].append(y)
            elif k >= 4:
                b = level[x["kind"]][m]
                u = b * np.log2(k / 3)
                up, down = up + u * (b - y), down + u * u
                seen[k].append((y, b))
    loss, floor = float(np.clip(up / down, 0, 0.2)), {c: float(np.mean(v)) for c, v in miss.items()}
    D["loss with every doubling beyond three notes"] = {"used": loss, "raw": up / down, "right_and_expected": {str(k): [round(float(np.mean([a for a, _ in v])), 3), round(float(np.mean([b for _, b in v])), 3), len(v)] for k, v in seen.items()}}
    D["right although a needed note is missing"] = {c: [floor[c], len(miss[c])] for c in KINDS}
    product = {c: {f"{m}|{k}": first[c][str(k)] * level[c][m] * (1 - loss * max(0.0, np.log2(k / 3))) for m, k in P.PLANS} for c in KINDS}
    seal = {"speeds": V, "ends": ends, "shares": stored["shares"], "writers": 26, "H2 is a claim": bool(D["H2 on development data"][1] > 0), "loss": loss, "floor": floor,
            "forecast": {c: {f"{m}|{k}": product[c][f"{m}|{k}"] + (1 - first[c][str(k)]) * floor[c] for m, k in P.PLANS} for c in KINDS}, "product without the floor": product,
            "size only": {c: {f"{m}|{k}": level[c][m] for m, k in P.PLANS} for c in KINDS}, "notes only": {c: {f"{m}|{k}": first[c][str(k)] for m, k in P.PLANS} for c in KINDS}}
    # the gate: the rule on development questions that need several days
    own = P.ends(np.mean([(x["tokens"]["16"] - x["rest"]) / 16 for x in Q]), np.mean([x["rest"] for x in Q]), V)
    n, _ = E.analyse(Q, right, {**seal, "writers": len(Q), "ends": list(own)})
    D["development, 13 plans"] = {k: v for k, v in n.items() if k.startswith(("level", "rule ahead of", "plan", "H3", "questions", "right when"))}
    gate = {w: n[f"rule ahead of|{SEVERAL}|{w}"] for w in (P.MORE, P.LARGEST)}
    D["gate"] = {**gate, "open": all(v[0] > 0 for v in gate.values())}
    return seal, D


# ---------------------------------------------------------------------------------------------------- the closed test
def closed(seal: dict) -> dict:
    Q, final, alone, no = questions("test_questions"), table("test_right"), table("test_right_by_program"), table("test_refused")
    out = {**E.analyse(Q, final, seal)[0], "answers cut at the limit": sum(int(r["answers_cut"]) for r in rows("test_questions")), "refusals": {f"{m}|{k}": float(v.mean()) for (m, k), v in no.items()}}
    by_program = {k: v for k, v in E.analyse(Q, alone, seal)[0].items() if k.startswith(("rule ahead of", "H", "level"))}
    return flat("closed", out, flat("closed, scored by the rule alone", by_program, {}))


def others(seal: dict, stored: dict) -> dict:
    out, R = {}, rows("test_ranks")
    for c in KINDS:
        v = [int(r["rank_by_days"]) for r in R if r["kind"] == c]
        out[f"closed ranks / {c} / questions"] = len(v)
        for k in P.NOTES:
            out[f"closed ranks / {c} / everything needed among the first {k} (days)"] = round(share(v, k), 6)
    R = rows("development_ranks")
    for a, n in (("BM25", "words"), ("embedding", "embedding"), ("both", "both")):
        for c in KINDS:
            for k in (1, 2, 4, 8, 16, 32):
                out[f"search / {a} / {c} / {k}"] = round(share([int(r[f"rank_by_notes_{n}"]) for r in R if r["kind"] == c], k), 3)
    note, rest = stored["note"], stored["rest"]
    for name, q in (("this machine", 1.0), ("a third as fast", 1 / 3), ("three times as fast", 3.0)):
        for m, v in seal["speeds"].items():
            for k in P.GRID[m]:
                out[f"seconds of a plan, average question / {name} / {m} with {k} notes"] = round(float(P.seconds(rest + k * note, v)) / q, 4)
            out[f"reading speed, tokens per second / {name} / {m}"] = round(v["read"] * q, 1)
    for m, v in seal["speeds"].items():
        for k in (4, 8):
            out[f"share of the wait that is reading / {m} with {k} notes"] = round(float((rest + k * note) / v["read"] / P.seconds(rest + k * note, v)), 3)
    with open(os.path.join(HERE, "programs", "models.json"), encoding="utf-8") as f:
        out.update({f"model file / {m} / GB": round(a["bytes"] / 1e9, 2) for m, a in json.load(f).items()})
    return out


def same(a, b) -> bool:
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, (str, bool)) or isinstance(b, (str, bool)):
        return a == b
    return abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(b)))


def main() -> int:
    with open(os.path.join(HERE, "results", "numbers.json"), encoding="utf-8") as f:
        N = {x["key"]: x["value"] for x in json.load(f)}
    stored = {"note": N["development / mean note and rest, word parts"][0], "rest": N["development / mean note and rest, word parts"][1], "shares": {c: N[f"seal / shares / {c}"] for c in KINDS}}
    seal, D = development(stored)
    got = {**flat("seal", seal, {}), **flat("development", D, {}), **closed(seal), **others(seal, stored)}
    good, bad = 0, 0
    for k, v in N.items():
        if k in got:
            ok = same(got[k], v)
            good, bad = good + ok, bad + (not ok)
            if not ok or "--quiet" not in sys.argv:
                show = [round(x, 6) if isinstance(x, float) else x for x in (v if isinstance(v, list) else [v])]
                print("PASS" if ok else "FAIL", k, *show, *([] if ok else ["counted here:", got[k]]))
    rest = collections.Counter(k.split(" / ")[0] for k in N if k not in got)
    print(f"{good} of {good + bad} numbers agree; stored only: {sum(rest.values())} ({', '.join(f'{k} {n}' for k, n in rest.items())})")
    return 1 if bad or set(got) - set(N) else 0


if __name__ == "__main__":
    sys.exit(main())
