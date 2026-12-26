"""Search over notes by words (BM25), and the prompt of the study. Needs nothing but Python."""
from __future__ import annotations

import collections
import math
import re
from typing import NamedTuple

from .core import FOUR, STEPS, Machine

HEAD = "<|im_start|>user\nYou answer a question from stored notes. Each note starts with the day on which the person wrote it. The notes are in order of time; a later note can replace an earlier one.\n\nNotes:\n"
CLOSE = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\nAnswer:"      # no thinking; the word "Answer:" is given
_STOP = set("""a an the and or but if so as at by for from in into of on onto to up with without about over under again
further then than that this these those there here when where which who whom whose what why how all any both each few more
most other some such no nor not only own same too very can will just don should now i me my mine we our you your he him his
she her it its they them their is am are was were be been being have has had having do does did doing would could may might
must shall also really actually currently recently lately still already like get got getting going went go want need think
know way thing things much many lot lots one ones day days week weeks month months year years time times ago last next since
until during while before after new""".split())


class Choice(NamedTuple):
    """what to run for one question: the model and its file, the chosen notes in order of time, their places in your list (best first), the seconds, and the prompt"""
    model: str
    file: str
    notes: list
    places: list
    seconds: float
    prompt: str


def words(text: str) -> list[str]:
    return re.findall(r"\d+(?:[.:]\d+)*|[a-z]+", re.sub(r"(\d),(\d)", r"\1\2", str(text).lower().replace("\u2019", "'")))


def stem(w: str) -> str:
    for end in ("ing", "ed", "ies", "es", "s", "ly"):
        if w.endswith(end) and len(w) - len(end) >= 4:
            return w[:-len(end)]
    return w


def ranking(question: str, texts: list[str], k1: float = 1.2, b: float = 0.75) -> list[int]:
    """positions of the texts, best first: BM25 over stems without the most common words; equal scores in the given order"""
    def terms(s):
        return [stem(t) for t in words(s) if t not in _STOP]
    q, D = terms(question), [terms(t) for t in texts]
    n, mean = len(D), sum(map(len, D)) / max(1, len(D))
    C = [collections.Counter(d) for d in D]
    df = collections.Counter(t for c in C for t in c)
    s = [sum(math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5)) * c[t] * (k1 + 1) / (c[t] + k1 * (1 - b + b * len(d) / mean)) for t in q if t in c) for c, d in zip(C, D)]
    return sorted(range(n), key=lambda i: (-s[i], i))


def tokens(text: str) -> int:
    """About how many tokens a text has for the three models: a digit, a sign and a word of up to ten letters are one each. An estimate for English: on the closing part of the 448 test questions
    it is off by 1 percent on average and by 9 at most. Give `count` to pick() for exact numbers"""
    return len(re.findall(r"<\|?/?[a-z_]+\|?>|\d|'[a-z]{1,2}\b|[^\W\d_]{1,10}|[^\w\s]|_|\n+", text))


def tail(question: str, notes: list, today: str = "") -> str:
    """everything behind the instruction: the notes, the question, the closing words"""
    lines = "\n".join(f"[{d}] {t}" if d else t for d, t in notes)
    return f"{lines}\n\n{f'Today is {today}. ' if today else ''}Question: {question}\nAnswer in a few words. If the notes do not hold the answer, say: I don't know." + CLOSE


def pick(question: str, notes: list, wait: float, machine: Machine, today: str = "", way: str = "rule", need: int = FOUR, steps: dict | None = None, count=tokens) -> Choice | None:
    """The best notes that fit into the wait, and the model that reads them. None: no model has time for a note.

    notes: texts, or pairs (day, text), the oldest first. steps: {model: numbers of notes to choose from}; by default those of the study (up to 16 notes; 8 for the largest file).
    count: a function text -> number of tokens, for exact seconds that of your model (with llama-cpp-python: lambda t: len(llm.tokenize(t.encode())))."""
    N = [("", n) if isinstance(n, str) else (str(n[0]), str(n[1])) for n in notes]
    if not N:
        raise ValueError("no notes: there is nothing to choose from")
    if not wait > 0:
        raise ValueError("the wait is a number of seconds above 0")
    order = ranking(question, [t for _, t in N])
    text = {k: tail(question, [N[i] for i in sorted(order[:k])], today) for k in sorted({min(k, len(N)) for m in machine.models for k in (steps or STEPS).get(m, STEPS["1.7B"])})}
    size = {k: count(t) for k, t in text.items()}
    can = {}
    for m in machine.models:
        fit = [min(k, len(N)) for k in (steps or STEPS).get(m, STEPS["1.7B"]) if machine.seconds(m, size[min(k, len(N))]) <= wait]
        can[m] = max(fit, default=0)
    m = machine.choose(can, way, min(need, len(N)))      # with fewer than four notes in all, all of them are enough
    if m is None:
        return None
    k = can[m]
    return Choice(m, machine.files[m], [notes[i] for i in sorted(order[:k])], order[:k], round(machine.seconds(m, size[k]), 2), HEAD + text[k])
