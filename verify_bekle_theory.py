#!/usr/bin/env python3
"""What the rule guarantees, checked by numbers: on random computers and lengths of notes, each statement at thousands of waits. A few seconds.   python verify_bekle_theory.py"""
import sys

import numpy as np

from bekle import NOTE, QUESTION, STEPS, Machine
from bekle.core import STUDY, answered, rows, waits_of_the_study

DONE = []


def check(name, good, more=""):
    DONE.append(bool(good))
    print(f"{'PASS' if good else 'FAIL'}  {name}: {more}", flush=True)


def computers(n, seed):
    r = np.random.default_rng(seed)
    for _ in range(n):
        q = float(np.exp(r.uniform(np.log(0.1), np.log(10))))
        yield Machine({m: {"start": float(r.uniform(0, 0.4)) / q, "read": v["read"] * q * float(r.uniform(0.6, 1.6)), "write": v["write"] / q * float(r.uniform(0.6, 1.6)), "written": v["written"]} for m, v in STUDY.items()}), float(r.uniform(10, 300)), float(r.uniform(30, 150)), np.exp(r.uniform(np.log(0.1), np.log(300), 60))


def main():
    n = late = wrong = few = 0
    for M, note, question, waits in computers(300, 1):
        for w in waits:
            p = M.plan(w, note, question)
            n += 1
            if p is None:
                wrong += any(M.seconds(m, question + min(STEPS[m]) * note) <= w for m in STEPS)      # no plan although a note would fit
                continue
            late += M.seconds(p.model, question + p.notes * note) > w
            bigger = [m for m in STEPS if list(STEPS).index(m) > list(STEPS).index(p.model)]
            few += p.notes >= 4 and any(M.seconds(m, question + 4 * note) <= w for m in bigger)
    check("1 the plan fits into the wait, and one is given as soon as any note fits", late == wrong == 0, f"{n:,} choices on 300 computers")
    check("2 a model that reads four notes or more is taken only if no larger one has time for four", few == 0, "in the same choices")

    back = less = 0
    for M, note, question, waits in computers(300, 2):
        limit, last = min(M.limits(note, question).values()), None
        for w in np.sort(waits):
            if w < limit:
                continue
            p = M.plan(w, note, question)
            now = (list(STEPS).index(p.model), p.notes)
            if last is not None:
                back += now[0] < last[0]
                less += now[0] == last[0] and now[1] < last[1]
            last = now
    check("3 once some file has time for four notes, a longer wait never leads back to a smaller file or, with the same file, to fewer notes", back == less == 0, "300 computers, waits in rising order")

    off = 0
    for M, note, question, _ in computers(300, 3):
        for m, s in M.limits(note, question).items():
            v = M.speeds[m]
            off = max(off, abs(s - (v["start"] + (question + 4 * note) / v["read"] + v["written"] * v["write"])))
            off = max(off, float(M.fits(s * (1 + 1e-9), note, question)[m] < 4), float(M.fits(s * (1 - 1e-9), note, question)[m] >= 4))
    check("4 the limits: start + (question + 4 notes) / reading speed + tokens of an answer x seconds for each", off < 1e-9, "a moment earlier three of four notes would not do")

    differ = 0
    for M, note, question, waits in computers(200, 4):
        for q in (0.2, 0.5, 3, 8):
            F = M.faster(q)
            differ += sum((M.plan(w, note, question) or (0, 0))[:2] != (F.plan(w / q, note, question) or (0, 0))[:2] for w in waits)
    check("5 a computer q times as fast does at w / q seconds what this one does at w", differ == 0, "200 computers, q from 0.2 to 8")

    M, R = Machine.study(), rows()
    T = waits_of_the_study()
    lo, hi = M.seconds("1.7B", QUESTION + NOTE), 1.5 * M.seconds("4B", QUESTION + 8 * NOTE)
    kind, right, _ = answered(M, T)
    exact = np.zeros(len(kind))
    for i in range(len(kind)):                                           # the plan changes only where one of the 13 combinations becomes possible: exact mean over the logarithm of the wait
        cut = sorted({lo, hi, *(s for m, ks in STEPS.items() for k in ks if lo < (s := M.seconds(m, R["tokens"][k][i])) < hi)})
        for a, b in zip(cut, cut[1:]):
            can = {m: max((k for k in ks if M.seconds(m, R["tokens"][k][i]) <= (a * b) ** 0.5), default=0) for m, ks in STEPS.items()}
            m = M.choose(can)
            exact[i] += (R["right"][m, can[m]][i] if m else 0) * np.log(b / a) / np.log(hi / lo)
    gap = max(abs(100 * float(exact[kind == k].mean() - right["rule"][kind == k].mean())) for k in ("one-day", "several-day"))
    check("6 the mean over 400 waits is the exact mean over the logarithm of the wait", gap < 0.05, f"largest difference {gap:.3f} points")

    part = [(QUESTION + k * NOTE) / M.speeds[m]["read"] / M.seconds(m, QUESTION + k * NOTE) for m in STEPS for k in (4, 8)]
    check("7 reading takes most of the wait", 0.75 < min(part) and max(part) < 0.94, f"{100 * min(part):.0f} to {100 * max(part):.0f} percent with four and eight notes on the server of the study")
    print(f"{sum(DONE)} of {len(DONE)} statements hold")
    return 0 if all(DONE) else 1


if __name__ == "__main__":
    sys.exit(main())
