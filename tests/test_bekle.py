"""Every part of the package against its definition in plain loops, on speeds, lengths and notes that hypothesis draws, and a few stored numbers (a changed constant shows there).   python -m pytest tests"""
import json
import math
import subprocess
import sys

import numpy as np
import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st

import bekle
from bekle import STEPS, WAYS, Machine, example, pick, ranking, tokens
from bekle.core import KINDS, answered, rows, waits_of_the_study
from bekle.measure import line
from bekle.search import CLOSE, HEAD, stem, tail, words

SPEED = st.floats(3, 3000)
machines = st.fixed_dictionaries({m: st.fixed_dictionaries({"read": SPEED, "write": st.floats(0.0005, 1), "start": st.floats(0, 1), "written": st.floats(1, 40)}) for m in STEPS})


def seconds(v, n):
    return v["start"] + n / v["read"] + v["written"] * v["write"]


def by_hand(V, wait, size, way):
    """size(k): tokens with k notes"""
    can = {m: max([k for k in STEPS[m] if seconds(v, size(k)) <= wait], default=0) for m, v in V.items()}
    if way == "more notes":
        return ("0.6B", can["0.6B"]) if can["0.6B"] else None
    if way == "middle model":
        return ("1.7B", can["1.7B"]) if can["1.7B"] else None
    need = 4 if way == "rule" else 1
    for m in ("4B", "1.7B", "0.6B"):
        if can[m] >= need:
            return m, can[m]
    best = None
    for m in ("0.6B", "1.7B", "4B"):                                       # none can: the one that reads the most, the larger one if two are equal
        if can[m] and (best is None or can[m] >= best[1]):
            best = (m, can[m])
    return best


@settings(max_examples=300, deadline=None)
@given(machines, st.floats(0.05, 200), st.floats(5, 500), st.floats(10, 300), st.sampled_from(WAYS))
def test_plan(V, wait, note, question, way):
    p, z = Machine(V).plan(wait, note, question, way), by_hand(V, wait, lambda k: question + k * note, way)
    assert (p and (p.model, p.notes)) == z
    if p:
        assert p.seconds <= wait + 0.0051 and p.file == bekle.model_files()[p.model]["file"]


@settings(max_examples=60, deadline=None)
@given(machines, st.lists(st.floats(0.1, 100), min_size=1, max_size=4), st.integers(0, 40))
def test_stored_answers(V, waits, start):
    """the table of right answers, question by question"""
    kind, right, who = answered(Machine(V), waits)
    R = rows()
    for i in range(start, len(kind), 41):
        for j, w in enumerate(waits):
            for way in WAYS:
                z = by_hand(V, w, lambda k: R["tokens"][k][i], way)
                assert right[way][i, j] == (R["right"][z][i] if z else 0) and who[way][i, j] == (list(STEPS).index(z[0]) if z else -1)


def test_expected():
    M = Machine.study()
    kind, right, _ = answered(M, [5.0])
    e = M.expected(5)
    for way in WAYS:
        assert e[way] == (round(100 * right[way][kind == "several-day", 0].mean(), 1), round(100 * right[way][kind == "one-day", 0].mean(), 1))
    kind, right, _ = answered(M, waits_of_the_study())
    assert [round(100 * right["rule"][kind == k].mean(), 2) for k in KINDS] == [50.38, 23.35] and [(kind == k).sum() for k in KINDS] == [160, 288]


@settings(max_examples=100, deadline=None)
@given(st.fixed_dictionaries({m: SPEED for m in STEPS}), st.floats(0.1, 9), st.floats(0.5, 60))
def test_faster(read, q, wait):
    """on a machine q times as fast everything comes q times earlier"""
    M = Machine(read)
    a, b = M.plan(wait), M.faster(q).plan(wait / q)
    assume(all(abs(M.seconds(m, 60.6 + k * 42.1) - wait) > 1e-6 for m in STEPS for k in STEPS[m]))
    assert (a and a[:2]) == (b and b[:2])
    assert all(math.isclose(M.faster(q).limits()[m] * q, s, rel_tol=1e-9) for m, s in M.limits().items())


NOTE = st.text(st.sampled_from("abcde 0123.,'"), min_size=1, max_size=60)


@settings(max_examples=120, deadline=None)
@given(st.lists(NOTE, min_size=1, max_size=25), NOTE, st.floats(0.5, 40), st.fixed_dictionaries({m: SPEED for m in STEPS}), st.booleans())
def test_pick(texts, question, wait, read, dated):
    notes = [(f"2026-01-{i + 1:02d}", t) for i, t in enumerate(texts)] if dated else texts
    pairs = notes if dated else [("", t) for t in texts]
    M, order = Machine(read), ranking(question, texts)
    best = pick(question, notes, wait, M, today="2026-02-01")
    can, need = {}, min(4, len(texts))
    for m in STEPS:                                                      # every number of notes tried one by one
        can[m] = max([min(k, len(texts)) for k in STEPS[m] if M.seconds(m, tokens(tail(question, [pairs[i] for i in sorted(order[:k])], "2026-02-01"))) <= wait], default=0)
    enough = [m for m in ("4B", "1.7B", "0.6B") if can[m] >= need]
    model = enough[0] if enough else max(("4B", "1.7B", "0.6B"), key=lambda m: can[m])
    if not can[model]:
        assert best is None
        return
    assert (best.model, len(best.notes)) == (model, can[model])
    assert best.places == order[:can[model]] and best.notes == [notes[i] for i in sorted(best.places)]
    assert best.prompt == HEAD + tail(question, [pairs[i] for i in sorted(best.places)], "2026-02-01") and best.prompt.endswith(CLOSE) and best.seconds <= wait + 0.0051


@settings(max_examples=150, deadline=None)
@given(st.lists(st.text(st.sampled_from("garden river train ing ed 12"), max_size=50), min_size=1, max_size=12), st.text(st.sampled_from("garden river train ing ed 12"), max_size=40))
def test_ranking(texts, question):
    """BM25 written out word by word"""
    from bekle.search import _STOP
    T = [[stem(w) for w in words(t) if w not in _STOP] for t in texts]
    Q = [stem(w) for w in words(question) if w not in _STOP]
    mean = sum(len(t) for t in T) / max(1, len(T))
    score = []
    for t in T:
        s = 0.0
        for q in Q:
            n, f = sum(q in x for x in T), t.count(q)
            if f:
                s += math.log(1 + (len(T) - n + 0.5) / (n + 0.5)) * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * len(t) / mean))
        score.append(s)
    order = ranking(question, texts)
    assert sorted(order) == list(range(len(texts)))
    assert all(score[a] > score[b] - 1e-9 for a, b in zip(order, order[1:]))


def test_the_rides_are_found():
    question, notes = example()
    assert sorted(notes[i][0] for i in ranking(question, [t for _, t in notes])[:2]) == ["2026-05-02", "2026-05-09"]
    assert [d for d, _ in notes] == sorted(d for d, _ in notes)


@settings(max_examples=100, deadline=None)
@given(st.lists(st.tuples(st.sampled_from([50, 100, 200, 400, 800]), st.floats(0.01, 30)), min_size=2, max_size=14))
def test_line(points):
    """no line that was tried on a fine grid is better"""
    n, s = np.array([p[0] for p in points], float), np.array([p[1] for p in points])
    a, b = line(n, s)
    cost = lambda a, b: float(np.sum(np.abs((a + b * n) / s - 1)))        # noqa: E731
    assert a >= 0 and b >= 0 and cost(a, b) <= min(cost(x, y) for x in np.linspace(0, s.max(), 40) for y in np.linspace(0, (s / n).max(), 40)) + 1e-9


def test_speeds_file(tmp_path):
    p = tmp_path / "speeds.json"
    p.write_text(json.dumps({"machine": "x", "system": "y", "threads": 4, "speeds": Machine.study().speeds}))
    M = Machine.load(str(p))
    assert M.speeds == Machine.study().speeds and M.name == "x"
    r = subprocess.run([sys.executable, "-B", "-m", "bekle", "--speeds", str(p), "--wait", "5"], capture_output=True, text=True)
    assert r.returncode == 0 and "1.7B with 8 notes" in r.stdout
    r = subprocess.run([sys.executable, "-B", "-m", "bekle", "--read", "90", "50", "19", "--note", "300"], capture_output=True, text=True)
    assert r.returncode == 0 and "notes of 300 tokens" in r.stdout


def test_estimated_speeds():
    """one number for each file: the rest comes from the study, in the same proportion"""
    M = Machine({"0.6B": 180.35 / 2, "1.7B": 100.22 / 2, "4B": 38.34 / 2})
    H = Machine.study().faster(0.5)
    assert all(math.isclose(M.speeds[m][k], H.speeds[m][k], rel_tol=1e-12) for m in STEPS for k in ("start", "read", "write", "written"))


@pytest.mark.parametrize("bad", [{}, {"0.6B": 0}, {"0.6B": -3}, {"0.6B": {"write": 1}}, {"0.6B": {"read": 5, "tokens": 3}}, {"0.6B": {"read": 5, "write": -1}}])
def test_wrong_speeds(bad):
    with pytest.raises(ValueError):
        Machine(bad)
