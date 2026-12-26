"""Plans (a model and a number of notes), the seconds they take, and the ways to choose a plan for a given waiting time.

Every question is answered once by every plan of GRID. The waiting time is laid over the stored answers afterwards: at T seconds a model has the largest
of its steps that takes at most T seconds for this question. So no waiting time is chosen for the test, and the same answers serve every machine."""
from __future__ import annotations
import numpy as np

GRID = {"0.6B": (2, 4, 8, 16), "1.7B": (1, 2, 4, 8, 16), "4B": (1, 2, 4, 8)}      # small models first
MODELS, PLANS = tuple(GRID), [(m, k) for m, ks in GRID.items() for k in ks]
NOTES = (1, 2, 4, 8, 16)
FOUR = 4                                                                  # the number in the rule; read off the development curves


def seconds(tokens, v: dict):
    """v: start (seconds of a call), read (tokens per second), write (seconds per written token), written (mean tokens up to the end of the first line).
    tokens: everything behind the instruction. The instruction is the same for every question: it is read once and its state is kept."""
    return v["start"] + np.asarray(tokens, float) / v["read"] + v["written"] * v["write"]


def ends(note: float, rest: float, V: dict) -> tuple[float, float]:
    """The range of waiting times: from the seconds in which 1.7B reads one note of mean length to one and a half times those in which 4B reads eight."""
    return float(seconds(rest + note, V["1.7B"])), 1.5 * float(seconds(rest + 8 * note, V["4B"]))


def times(lo: float, hi: float, n: int = 400) -> np.ndarray:
    """n waiting times; every doubling counts the same"""
    return np.exp(np.log(lo) + (np.arange(n) + .5) / n * np.log(hi / lo))


class Table:
    """right[m, k]: 1 or 0 for every question; tokens[k]: tokens behind the instruction with k notes, for every question."""

    def __init__(self, right: dict, tokens: dict, V: dict, T: np.ndarray):
        self.n, self.T, self.right, self.tokens, self.V = len(tokens[1]), np.asarray(T, float), right, tokens, V; self.step, self.notes, self.got = {}, {}, {}
        for m, ks in GRID.items():
            s = np.stack([seconds(tokens[k], V[m]) for k in ks], 1); i = (s[:, :, None] <= self.T[None, None, :]).sum(1) - 1; self.step[m] = i      # questions x times; -1: no time for a note
            self.notes[m] = np.where(i >= 0, np.array(ks)[i], 0); a = np.stack([np.asarray(right[m, k], float) for k in ks], 1); self.got[m] = np.where(i >= 0, np.take_along_axis(a, np.maximum(i, 0), 1), 0.0)

    def fixed(self, m: str, most: int | None = None) -> tuple[np.ndarray, np.ndarray]:
        """always model m, with all the notes it has time for (or at most `most`): right answers, number of the model"""
        if most is None: g = self.got[m]
        else:
            top = max(i for i, k in enumerate(GRID[m]) if k <= most); a = np.stack([np.asarray(self.right[m, k], float) for k in GRID[m]], 1); i = np.minimum(self.step[m], top); g = np.where(i >= 0, np.take_along_axis(a, np.maximum(i, 0), 1), 0.0)
        return g, np.where(self.step[m] >= 0, MODELS.index(m), -1)

    def largest_with(self, need: int) -> tuple[np.ndarray, np.ndarray]:
        """The largest model that has time for the `need` best notes of this question, with all the notes it has time for.
        If no model has, the one that can read the most (the larger one if two can read equally many). need = 4 is THE RULE, need = 1 the habit 'the largest model that can answer'."""
        g, who = np.zeros((self.n, len(self.T))), np.full((self.n, len(self.T)), -1); K = np.stack([self.notes[m] for m in MODELS])
        most = len(MODELS) - 1 - np.argmax(K[::-1], 0); most = np.where(K.max(0) > 0, most, -1)
        for j, m in enumerate(MODELS): take = (self.notes[m] >= need); who = np.where(take, j, who)      # later models are larger and win
        who = np.where(who >= 0, who, most)
        for j, m in enumerate(MODELS): g = np.where(who == j, self.got[m], g)
        return g, who

    def by_table(self, value: dict, rows=None) -> tuple[np.ndarray, np.ndarray]:
        """For every waiting time the plan with the highest value among those that this question has time for (equal values: the later plan of PLANS)."""
        rows = np.arange(self.n) if rows is None else np.asarray(rows); g, who, b = (np.full((len(rows), len(self.T)), x) for x in (0.0, -1, -np.inf))
        for m, ks in GRID.items():
            for i, k in enumerate(ks):
                ok = (self.step[m][rows] >= i) & (value[m, k] >= b); g = np.where(ok, np.asarray(self.right[m, k], float)[rows][:, None], g); who = np.where(ok, MODELS.index(m), who); b = np.where(ok, value[m, k], b)
        return g, who

    def measured_at_home(self, half: np.ndarray, weight: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The plans are ranked by their right answers on the other half of the writers (half: 0 or 1 for every question; weight: brings the two kinds into their natural shares)."""
        g, who = np.zeros((self.n, len(self.T))), np.full((self.n, len(self.T)), -1)
        for h in (0, 1):
            mine, other = np.where(half == h)[0], np.where(half != h)[0]
            if len(mine) and len(other): g[mine], who[mine] = self.by_table({p: float(np.average(np.asarray(self.right[p], float)[other], weights=weight[other])) for p in PLANS}, mine)
        return g, who


def ways(t: Table, half: np.ndarray, weight: np.ndarray, curves: dict | None = None) -> dict:
    """name -> (right answers, model used), each questions x waiting times"""
    out = {"rule of four": t.largest_with(FOUR), "more notes (always 0.6B)": t.fixed("0.6B"), "largest model that can answer": t.largest_with(1), "always 1.7B": t.fixed("1.7B"), "always 1.7B, at most four notes": t.fixed("1.7B", 4),
           "rule with two notes": t.largest_with(2), "rule with eight notes": t.largest_with(8), "measured at home": t.measured_at_home(half, weight)}
    if curves: out["chosen by the two curves"] = t.by_table(curves)
    return out


RULE, MORE, LARGEST, MIDDLE = "rule of four", "more notes (always 0.6B)", "largest model that can answer", "always 1.7B"
