"""The rule of four and its rivals: which model file, with how many notes, for a given waiting time. Needs numpy alone.

A question about stored notes is answered in three steps: a search ranks the notes, a language model reads the best ones, and it writes one line. On a processor the second step is the slow one:
whoever wants a larger model has to give it fewer notes. The rule of four: of all files that could read the four best notes in time, take the largest; then let it read as many as its time allows."""
from __future__ import annotations

import csv
import json
import os
from typing import NamedTuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FOUR = 4                                                                 # the number in the rule
STEPS = {"0.6B": (2, 4, 8, 16), "1.7B": (1, 2, 4, 8, 16), "4B": (1, 2, 4, 8)}      # the numbers of notes that were tried with each file
ANY = (1, 2, 4, 8, 16)                                                   # steps of a model that is not one of the three
NOTE, QUESTION = 42.1, 60.6                                              # tokens of a note, and of a question with the closing words (means of the study)
STUDY = {"0.6B": {"start": 0.0, "read": 180.35, "write": 0.03325, "written": 12.21},      # the measured server: seconds of a call, tokens read per second,
         "1.7B": {"start": 0.0572, "read": 100.22, "write": 0.05134, "written": 4.43},    # seconds per written token, mean tokens of an answer
         "4B": {"start": 0.1744, "read": 38.34, "write": 0.13742, "written": 4.44}}
WRITE = 5.3                                                              # writing one token takes about as long as reading this many (5.2 to 6.0 in the study)
WAYS = ("rule", "more notes", "largest model", "middle model")
KINDS = ("one-day", "several-day")                                       # questions that the notes of one day can answer, and those that need several days


class Plan(NamedTuple):
    """what to run: the model, how many of the best notes it reads, the seconds this takes, and the model file"""
    model: str
    notes: int
    seconds: float
    file: str = ""


class Shares(NamedTuple):
    """right answers of one way to choose, in percent of the test questions of one kind"""
    several_day: float
    one_day: float


def model_files() -> dict:
    """the three files of the study: repository, commit, name, bytes, SHA-256"""
    with open(os.path.join(HERE, "models.json"), encoding="utf-8") as f:
        return json.load(f)


class Machine:
    """The speeds of some model files on one computer, small models first.

    speeds: {"0.6B": 90, "1.7B": 50, "4B": 19}   tokens read per second; everything else is then estimated from the study
         or {"0.6B": {"read": 90, "write": 0.06, "start": 0.0, "written": 12}, ...}   write: seconds per token; written: mean tokens of your answers
    Names other than the three are possible; give them in the order of their size, the smallest first."""

    def __init__(self, speeds: dict, name: str = "", files: dict | None = None):
        if not speeds:
            raise ValueError("no model: give the reading speed of at least one")
        self.name, self.speeds, self.files = name, {}, dict(files or {})
        order = [m for m in STEPS if m in speeds] if set(speeds) <= set(STEPS) else list(speeds)      # the three files are put into the order of their size, other names stay as they were given
        for m in order:
            v = speeds[m]
            v = dict(v) if isinstance(v, dict) else {"read": v}
            unknown = set(v) - {"read", "write", "start", "written"}
            if unknown or "read" not in v:
                raise ValueError(f"{m}: {'unknown: ' + ', '.join(sorted(unknown)) if unknown else 'the reading speed is missing'}")
            if not float(v["read"]) > 0:
                raise ValueError(f"{m}: a reading speed is a number of tokens per second above 0")
            s = STUDY.get(m)
            q = float(v["read"]) / s["read"] if s else 1.0
            v.setdefault("write", s["write"] / q if s else WRITE / float(v["read"]))
            v.setdefault("start", s["start"] / q if s else 0.0)
            v.setdefault("written", s["written"] if s else 5.0)
            if min(float(v["write"]), float(v["start"]), float(v["written"])) < 0:
                raise ValueError(f"{m}: seconds and tokens cannot be negative")
            self.speeds[m] = {k: float(v[k]) for k in ("start", "read", "write", "written")}
        known = model_files()
        for m in self.speeds:
            self.files.setdefault(m, known[m]["file"] if m in known else "")
        self.models = tuple(self.speeds)

    # ---- where the speeds come from
    @classmethod
    def study(cls) -> Machine:
        """the rented server of the study: AMD EPYC 7B12, eight threads, no graphics card"""
        return cls(STUDY, "server of the study")

    @classmethod
    def load(cls, path: str) -> Machine:
        """a file that `python -m bekle measure FOLDER` has written"""
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return cls(d["speeds"], d.get("machine", ""))

    @classmethod
    def measure(cls, folder: str, threads: int | None = None) -> Machine:
        """measures the three files on this computer, about five minutes; needs llama-cpp-python and 4.2 GB in the folder"""
        from .measure import measure_all
        return cls.load(measure_all(folder, threads))

    def faster(self, times: float) -> Machine:
        """the same machine with every speed so many times as high (a calculation, no measurement)"""
        return Machine({m: {"start": v["start"] / times, "read": v["read"] * times, "write": v["write"] / times, "written": v["written"]} for m, v in self.speeds.items()}, f"{self.name}, {times:g} times as fast", self.files)

    # ---- seconds
    def seconds(self, model: str, tokens) -> np.ndarray | float:
        """seconds until the answer stands: the call, reading the tokens (notes, question, closing words), writing an answer of mean length. The instruction in front is the same
        for every question; it is read once and its state is kept"""
        v = self.speeds[model]
        s = v["start"] + np.asarray(tokens, float) / v["read"] + v["written"] * v["write"]
        return float(s) if np.ndim(s) == 0 else s

    def limits(self, note: float = NOTE, question: float = QUESTION, need: int = FOUR) -> dict:
        """from which wait on each model has time for `need` notes: there the rule changes the model"""
        return {m: self.seconds(m, question + need * note) for m in self.models}

    # ---- the choice
    def fits(self, wait: float, note: float = NOTE, question: float = QUESTION, steps: dict | None = None) -> dict:
        """model -> how many notes it has time for (0: none), among the steps"""
        return {m: max((k for k in (steps or STEPS).get(m, ANY) if self.seconds(m, question + k * note) <= wait), default=0) for m in self.models}

    def choose(self, can: dict, way: str = "rule", need: int = FOUR) -> str | None:
        """the model, if can[m] is the number of notes that model m has time for"""
        if way == "more notes":
            m = self.models[0]
        elif way == "middle model":
            m = "1.7B" if "1.7B" in self.models else self.models[len(self.models) // 2]
        elif way in ("rule", "largest model"):
            need = 1 if way == "largest model" else need
            enough = [m for m in self.models if can[m] >= need]
            most = max(can.values())
            m = enough[-1] if enough else [m for m in self.models if can[m] == most][-1]      # none has time for so many: the one that can read the most, the larger one if two can
        else:
            raise ValueError(f"way: one of {', '.join(WAYS)}")
        return m if can[m] else None

    def plan(self, wait: float, note: float = NOTE, question: float = QUESTION, way: str = "rule", need: int = FOUR, steps: dict | None = None) -> Plan | None:
        """What to run for a question of this length at this wait (seconds). None: no model has time for a note.
        note, question: tokens of one of your notes on average, and of the question with the closing words. steps: {model: numbers of notes to choose from}, by default those of the study"""
        if not wait > 0:
            raise ValueError("the wait is a number of seconds above 0")
        can = self.fits(wait, note, question, steps)
        m = self.choose(can, way, need)
        return Plan(m, can[m], round(self.seconds(m, question + can[m] * note), 2), self.files[m]) if m else None

    def compare(self, wait: float, note: float = NOTE, question: float = QUESTION) -> dict:
        """the plan of the rule and of its three rivals: always the smallest model with all notes it has time for; the largest model that has time for one note; always the middle model"""
        return {w: self.plan(wait, note, question, w) for w in WAYS}

    def expected(self, wait: float) -> dict:
        """Right answers in percent that each way got from the 448 test questions of the study, had they waited so long on this machine: {way: Shares}. Every question counts with its own
        length. Only for the three files of the study; no promise for your notes: the level depends on them, the order of the ways is what was tested."""
        if set(self.models) != set(STEPS):
            raise ValueError("measured answers exist for the files 0.6B, 1.7B and 4B together")
        kind, right, _ = answered(self, [wait])
        return {w: Shares(*(round(100 * float(right[w][kind == k, 0].mean()), 1) for k in reversed(KINDS))) for w in WAYS}


# ---------------------------------------------------------------------------------------------------- the answers of the study
_ROWS: dict = {}


def rows() -> dict:
    """the 448 test questions: kind, tokens with 1, 2, 4, 8 and 16 notes, right (1) or wrong (0) for each of the 13 plans"""
    if not _ROWS:
        with open(os.path.join(HERE, "answers.csv"), encoding="utf-8", newline="") as f:
            R = list(csv.DictReader(f))
        _ROWS.update(kind=np.array([r["kind"] for r in R]), tokens={k: np.array([int(r[f"tokens_{k}"]) for r in R], float) for k in ANY},
                     right={(m, k): np.array([int(r[f"{m} {k}"]) for r in R], float) for m, ks in STEPS.items() for k in ks})
    return _ROWS


def answered(machine: Machine, waits, need: int = FOUR) -> tuple[np.ndarray, dict, dict]:
    """Lays waiting times over the stored answers. Returns the kind of every question, and per way two tables, questions x waits: right (1) or not (0), number of the model (-1: none had time)."""
    R, T = rows(), np.asarray(waits, float)
    n, models = len(R["kind"]), list(STEPS)
    can, got = [], []
    for m in models:
        ks = STEPS[m]
        s = np.stack([machine.seconds(m, R["tokens"][k]) for k in ks], 1)
        i = (s[:, :, None] <= T[None, None, :]).sum(1) - 1
        can.append(np.where(i >= 0, np.array(ks)[i], 0))
        got.append(np.where(i >= 0, np.take_along_axis(np.stack([R["right"][m, k] for k in ks], 1), np.maximum(i, 0), 1), 0.0))
    can, got = np.stack(can), np.stack(got)
    last = lambda ok: np.where(ok.any(0), len(models) - 1 - np.argmax(ok[::-1], 0), -1)      # noqa: E731  the largest model for which it is true
    most = last((can == can.max(0)) & (can > 0))
    who = {"rule": np.where((can >= need).any(0), last(can >= need), most), "more notes": np.where(can[0] > 0, 0, -1), "largest model": last(can >= 1), "middle model": np.where(can[1] > 0, 1, -1)}
    right = {w: np.where(j >= 0, np.take_along_axis(got, np.maximum(j, 0)[None], 0)[0], 0.0) for w, j in who.items()}
    assert all(v.shape == (n, len(T)) for v in right.values())
    return R["kind"], right, who


def waits_of_the_study(n: int = 400) -> np.ndarray:
    """the waiting times over which the study averages, 1.3 to 16.7 seconds; every doubling counts the same"""
    lo = Machine.study().seconds("1.7B", QUESTION + NOTE)
    hi = 1.5 * Machine.study().seconds("4B", QUESTION + 8 * NOTE)
    return np.exp(np.log(lo) + (np.arange(n) + 0.5) / n * np.log(hi / lo))
