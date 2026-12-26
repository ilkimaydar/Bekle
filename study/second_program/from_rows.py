"""What recount_closed.py reads from the texts of the answers, here from the stored rows: the questions, right or wrong, refused or not; with its time rule and its plans (no line of the sealed programs).
Its own rules for a right answer and for a refusal need the words of the answers and cannot be repeated here. On the words, the rule for a refusal of the second count agreed with the first in all 5,824 answers."""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = [("0.6B", [2, 4, 8, 16]), ("1.7B", [1, 2, 4, 8, 16]), ("4B", [1, 2, 4, 8])]


def stored(*p):
    with open(os.path.join(HERE, "..", "results", *p), encoding="utf-8", newline="") as f:
        return json.load(f) if p[-1].endswith(".json") else list(csv.DictReader(f))


seal = stored("seal.json")
lo, hi = seal["ends"]
Q = {r["question"]: {"kind": r["kind"], "person": int(r["dialogue"]), "tokens": {k: int(r["tokens_" + k]) for k in ("1", "2", "4", "8", "16")}} for r in stored("rows", "test_questions.csv")}
ids = sorted(Q)
Y, NO = ({r["question"]: {(m, k): int(r[f"{m} {k}"]) for m, ks in STEPS for k in ks} for r in stored("rows", name)} for name in ("test_right.csv", "test_refused.csv"))


def sec(q, m, k):
    """seconds that a file needs for this question with k notes"""
    v = seal["speeds"][m]
    return v["start"] + Q[q]["tokens"][str(k)] / v["read"] + v["written"] * v["write"]


def plan(q, T, need):
    """file and number of notes that a way takes within T seconds; need: the fewest notes for which a larger file is taken, or the name of the one file that is always taken"""
    can = {m: max([k for k in ks if sec(q, m, k) <= T], default=0) for m, ks in STEPS}
    if need in can:
        return (need, can[need]) if can[need] else None
    for m, _ in STEPS[::-1]:
        if can[m] >= need:
            return m, can[m]
    top = max(can.values())
    return next((m, can[m]) for m, _ in STEPS[::-1] if can[m] == top) if top else None
