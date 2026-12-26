"""Writes the tables of results_bekle/tables (CSV) from the stored numbers and rows; nothing is typed by hand.
Usage: python tables_from_results.py FOLDER"""
import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from bekle import NOTE, QUESTION, Machine                                # noqa: E402

SEVERAL, ONE, BOTH = "several-day", "one-day", "both"
WAY = {"rule of four": "the rule: four notes first, then size", "chosen by the two curves": "the plan with the best forecast from the development questions", "measured at home": "the plan that did best on the other half of the dialogues",
       "rule with eight notes": "the rule with eight notes in place of four", "rule with two notes": "the largest file that has time for two notes (the rule with two in place of four)", "always 1.7B": "always the 1.7B file", "always 1.7B, at most four notes": "always the 1.7B file, at most four notes",
       "largest model that can answer": "the largest file that has time for one note", "more notes (always 0.6B)": "always the 0.6B file"}
THREE = "the largest file that has time for three notes (an estimate)"
AFTER = {"rule": "the rule", "largest": "the largest file that has time for one note", "small": "always the 0.6B file", "middle": "always the 1.7B file"}


def load(name):
    with open(os.path.join(HERE, "results", name), encoding="utf-8") as f:
        return json.load(f)


def put(folder, name, head, out):
    with open(os.path.join(folder, name + ".csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows([["" if x is None else round(x, 3) if isinstance(x, float) else x for x in r] for r in out])


def found(kind, search, k):
    """share of the development questions for which everything needed is among the first k notes, counted from the rows (the stored shares have three decimals)"""
    with open(os.path.join(HERE, "results", "rows", "development_ranks.csv"), encoding="utf-8", newline="") as f:
        return float(np.mean([int(r["rank_by_notes_" + search]) <= k for r in csv.DictReader(f) if r["kind"] == kind]))


def main(folder):
    os.makedirs(folder, exist_ok=True)
    N, A, C = {x["key"]: x["value"] for x in load("numbers.json")}, load("after.json"), load("cost.json")
    pct = lambda v: [100 * x for x in v]                                 # noqa: E731
    put(folder, "ways", ["way", *(f"{c}_{x}" for c in ("several", "one", "both") for x in ("right", "low", "high", "behind", "behind_low", "behind_high"))],
        sorted([[WAY[w], *(z for c in (SEVERAL, ONE, BOTH) for z in (*pct(N[f"closed / level|{c}|{w}"]), *(pct(N[f"closed / rule ahead of|{c}|{w}"]) if w != "rule of four" else ("", "", ""))))] for w in WAY]
               + [[THREE, *(z for c in ("several", "one", "both") for z in (*C[f"share|{c}|size three|correct"], *C[f"{c}|size three"]["lead at 0"]))]], key=lambda r: (r[0] != WAY["rule of four"], -r[13])))
    M, P = Machine.study(), load("../programs/models.json")
    plans = [(m, k) for m, ks in (("0.6B", (2, 4, 8, 16)), ("1.7B", (1, 2, 4, 8, 16)), ("4B", (1, 2, 4, 8))) for k in ks]
    put(folder, "plans", ["model", "notes", "seconds", "several", "several_low", "several_high", "one", "one_low", "one_high", "several_forecast", "one_forecast"],
        [[m, k, M.seconds(m, QUESTION + k * NOTE), *pct(N[f"closed / plan|{SEVERAL}|{m}|{k}"]), *pct(N[f"closed / plan|{ONE}|{m}|{k}"]), *(100 * N[f"seal / forecast / {c} / {m}|{k}"] for c in (SEVERAL, ONE))] for m, k in plans])
    out = []
    for w in (1.5, 2, 3, 4, 5, 7, 10, 15):
        p, e = M.plan(w), M.expected(w)
        out.append([w, f"{p.model}, {p.notes} notes", p.seconds, *(e[x].several_day for x in ("rule", "largest model", "more notes", "middle model")), *(e[x].one_day for x in ("rule", "largest model", "more notes", "middle model"))])
    put(folder, "waits", ["wait", "takes", "seconds", *(f"{c}_{x}" for c in ("several", "one") for x in ("rule", "largest", "small", "middle"))], out)
    a, b = A["limits"]
    span = {"below": f"up to {a:.1f} seconds", "between": f"{a:.1f} to {b:.1f} seconds", "above": f"{b:.1f} seconds and more"}
    put(folder, "ranges", ["kind", "waits", "rule", *(f"{w}{x}" for w in ("largest", "small", "middle") for x in ("", "_low", "_high"))],
        [[{"several": SEVERAL, "one": ONE}[c], span[r], A[f"region|{c}|{r}|rule"]["level"][0], *(x for w in ("largest", "small", "middle") for x in A[f"region|{c}|{r}|{w}"]["rule ahead"])] for c in ("several", "one") for r in span])
    with open(os.path.join(HERE, "results", "machines.csv"), encoding="utf-8", newline="") as f:
        R = {(r["machine"], r["kind"], r["way"]): r for r in csv.DictReader(f)}
    name = {"third": "a third as fast (calculated)", "this": "the measured server", "three": "three times as fast (calculated)"}
    put(folder, "machines", ["machine", "kind", "rule", *(f"{w}{x}" for w in ("largest", "small", "middle") for x in ("", "_low", "_high"))],
        [[name[q], {"several": SEVERAL, "one": ONE}[c], float(R[q, c, "rule"]["right"]), *(float(R[q, c, w][x]) for w in ("largest", "small", "middle") for x in ("ahead", "ahead_low", "ahead_high"))] for q in name for c in ("several", "one")])
    put(folder, "answers", ["kind", "way", "right", "refused", "wrong", "none"], [[{"several": SEVERAL, "one": ONE}[c], AFTER[w], *(A[f"answers|{c}|{w}"][x][0] for x in ("correct", "refused", "wrong")), A[f"answers|{c}|{w}"]["no time"]] for c in ("several", "one") for w in AFTER])
    put(folder, "found", ["notes", "test_several", "test_one", *(f"development_{c}_{s}" for c in ("several", "one") for s in ("words", "embedding", "both"))],
        [[k, *(100 * N[f"closed / everything needed among the first (days)|{c}|{k}"][0] for c in (SEVERAL, ONE)), *(100 * found(c, s, k) for c in (SEVERAL, ONE) for s in ("words", "embedding", "both"))] for k in (1, 2, 4, 8, 16)])
    names = {"0.6B": "Qwen3 0.6B", "1.7B": "Qwen3 1.7B", "4B": "Qwen3 4B", "granite 1B": "Granite 4.0 1B", "granite 3B": "Granite 4.0 3B"}
    put(folder, "reading", ["model", *(f"{c}_{x}" for c in ("several", "one") for x in ("right", "low", "high", "questions"))], [[n, *(z for c in (SEVERAL, ONE) for v in [N[f"development / second curve|{c} / {m}"]] for z in (*pct(v[:3]), int(v[3])))] for m, n in names.items()])
    put(folder, "files", ["model", "gigabytes", "read", "write", "four_notes", "four_notes_slow", "four_notes_fast"],
        [[m, P[m]["bytes"] / 1e9, v["read"], 1 / v["write"], *(M.faster(q).limits()[m] for q in (1, 1 / 3, 3))] for m, v in M.speeds.items()])
    say = {"forecast": "both curves and a floor for lucky answers", "product without the floor": "both curves without the floor", "size only": "size alone", "notes only": "number of notes alone"}
    E = {k: N[f"closed / H3 mean error in points / {k}"] for k in say}
    put(folder, "forecast", ["used", "error", "asked"], [[say[k], E[k], 2 / 3 * min(E["size only"], E["notes only"]) if k == "forecast" else None] for k in say])
    six, out = {"size": WAY["largest model that can answer"], "size two": "the largest file that has time for two notes", "size three": THREE, "notes": WAY["more notes (always 0.6B)"], "middle": WAY["always 1.7B"]}, []
    for c, kind in (("several", SEVERAL), ("one", ONE)):
        for w, name_ in six.items():
            z = C[f"{c}|{w}"]
            turn, clear = z["low end crosses zero at"], z["lead at 0"][1] > 0
            out.append([kind, name_, *(x for p in ("0", "0.25", "0.5", "1") for x in z["lead at " + p]), ("always" if clear else "never") if turn is None else f"{'up to' if clear else 'from'} {turn:.2f}", z["lead is gone at"]])
    put(folder, "cost", ["kind", "way", *(f"cost{p}{x}" for p in ("0", "25", "50", "100") for x in ("", "_low", "_high")), "clear", "gone"], out)
    H = load("third.json")                                               # the leads on several-day questions if three notes had been a step
    put(folder, "third", ["way", *(f"{a}{x}" for a in ("tested", "rival", "both") for x in ("", "_low", "_high"))],
        [[name_, *(C[f"several|{w}"]["lead at 0"] if w != "size three" else (None, None, None)), *(x for a in ("rule as tested", "both with a third note") for x in H[f"{a}|several|{w}"]["lead"])] for w, name_ in six.items()])
    put(folder, "slower_or_faster_by_15_percent", ["model", "seconds", *(f"{w}{x}" for w in ("largest", "small", "middle") for x in ("", "_low", "_high"))],
        [[m, f"{100 * (q - 1):+.0f} percent", *(100 * z for w in ("largest model that can answer", "more notes (always 0.6B)", "always 1.7B") for z in N[f"closed / seconds of {m} times {q}|rule ahead of|{SEVERAL}|{w}"])] for m in M.models for q in (0.85, 1.15)])
    n = len(np.unique([r["kind"] + r["way"] for r in R.values()]))
    print(f"{len([f for f in os.listdir(folder) if f.endswith('.csv')])} tables; {n} pairs of kind and way on each machine")


if __name__ == "__main__":
    main(sys.argv[1])
