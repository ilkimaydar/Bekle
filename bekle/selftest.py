"""python -m bekle.selftest: a second program for the rule in plain loops, the numbers of the study, the search, and wrong inputs. A few seconds; needs no model and no network."""
from __future__ import annotations

import random
import sys

import numpy as np

from .core import ANY, KINDS, STEPS, STUDY, Machine, answered, rows, waits_of_the_study
from .made_up import example
from .measure import line
from .search import pick, ranking, tokens


def plain(speeds: dict, wait: float, length, need: int):
    """the rule once more: length(k) tokens with k notes; returns (model, notes) or None"""
    can = {}
    for m, v in speeds.items():
        can[m] = 0
        for k in STEPS[m]:
            if v["start"] + length(k) / v["read"] + v["written"] * v["write"] <= wait:
                can[m] = k
    for m in reversed(list(speeds)):
        if can[m] >= need:
            return m, can[m]
    top = max(can.values())
    for m in reversed(list(speeds)):
        if top and can[m] == top:
            return m, top
    return None


def check_rule():
    r = random.Random(1)
    n = 0
    for _ in range(400):
        q = r.uniform(0.05, 6)
        v = {m: {"start": r.uniform(0, 0.3), "read": q * s["read"] * r.uniform(0.6, 1.5), "write": s["write"] / q * r.uniform(0.6, 1.5), "written": s["written"]} for m, s in STUDY.items()}
        M, note, question = Machine(v), r.uniform(10, 200), r.uniform(30, 120)
        for wait in (0.5, 1.5, 3, 5, 9, 20, 60):
            for way, need in (("rule", 4), ("largest model", 1)):
                p, z = M.plan(wait, note, question, way), plain(v, wait, lambda k: question + k * note, need)
                assert (p and (p.model, p.notes)) == z, (v, wait, p, z)
                assert p is None or p.seconds <= wait + 0.01
                n += 1
    return f"{n} choices equal a second program in plain loops"


def check_study():
    M, T = Machine.study(), waits_of_the_study()
    kind, right, _ = answered(M, T)
    have = {(k, w): 100 * float(right[w][kind == k].mean()) for k in KINDS for w in right}
    want = {("several-day", "rule"): 23.3516, ("several-day", "more notes"): 19.6988, ("several-day", "largest model"): 20.2622, ("several-day", "middle model"): 21.5295,
            ("one-day", "rule"): 50.3781, ("one-day", "more notes"): 42.6422, ("one-day", "largest model"): 48.1891, ("one-day", "middle model"): 49.6531}
    assert all(abs(have[x] - y) < 5e-5 for x, y in want.items()), have
    a = M.limits()
    assert (round(a["1.7B"], 1), round(a["4B"], 1)) == (2.6, 6.8)
    R = rows()
    for i in range(0, len(kind), 7):                                     # question by question against the plain loops
        for j in range(0, len(T), 37):
            z = plain(STUDY, T[j], lambda k: R["tokens"][k][i], 4)
            assert right["rule"][i, j] == (R["right"][z][i] if z else 0)
    return f"the rule and three rivals on {len(kind)} questions at {len(T)} waits give the numbers of the study"


def check_search():
    assert ranking("Where is the red bicycle?", ["A letter came.", "The red bicycle stands in the cellar.", "Two bicycles, one of them red, were sold.", "Rain."])[0] == 1
    question, notes = example()
    for wait in (2, 4, 8, 12):
        p = pick(question, notes, wait, Machine.study(), today="2026-06-03")
        assert p.seconds <= wait and p.notes == sorted(p.notes) and len(p.notes) == len(p.places) and all(n[1] in p.prompt for n in p.notes)
    first = pick(question, notes, 8, Machine.study()).places[:2]
    assert {notes[i][0] for i in first} == {"2026-05-02", "2026-05-09"}, first
    assert pick("Anything?", ["one note only"], 30, Machine.study()).model == "4B"
    assert tokens("Two of 14.") == 5
    return "the search finds both rides, and every prompt fits into its wait"


def check_line():
    n = np.array([100, 200, 400, 800] * 4, float)
    s = 0.05 + n / 120
    s[[3, 9]] *= 2.5                                                     # two slow moments
    a, b = line(n, s)
    assert abs(a - 0.05) < 1e-9 and abs(1 / b - 120) < 1e-6
    return "two slow moments do not move the measured speed"


def check_words():
    M, bad = Machine({"small": 100, "large": 30}), 0
    assert M.plan(6).model == "small" and M.plan(9).model == "large" and M.plan(9).notes in ANY
    for f in (lambda: Machine({}), lambda: Machine({"0.6B": 0}), lambda: Machine({"0.6B": {"write": 1}}), lambda: Machine({"0.6B": {"read": 9, "speed": 1}}), lambda: M.plan(0), lambda: M.plan(5, way="best"),
              lambda: M.expected(5), lambda: pick("What?", [], 5, M), lambda: pick("What?", ["a"], -1, M)):
        try:
            f()
        except ValueError:
            bad += 1
    assert bad == 9
    return "other model names work; nine wrong inputs are refused in words"


def main() -> int:
    good, tests = 0, (check_rule, check_study, check_search, check_line, check_words)
    for t in tests:
        try:
            print("PASS ", t(), flush=True)
            good += 1
        except AssertionError as e:
            print("FAIL ", t.__name__, e, flush=True)
    from . import __version__
    print(f"bekle {__version__}: {good} of {len(tests)} checks passed")
    return 0 if good == len(tests) else 1


if __name__ == "__main__":
    sys.exit(main())
