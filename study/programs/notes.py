"""Search over a person's notes, the two kinds of questions, the prompt, the filter of the closed collection and the rule that calls an answer right."""
from __future__ import annotations
import collections, hashlib, math, re

HEAD = "<|im_start|>user\nYou answer a question from stored notes. Each note starts with the day on which the person wrote it. The notes are in order of time; a later note can replace an earlier one.\n\nNotes:\n"
CLOSE = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\nAnswer:"      # no thinking; the word "Answer:" is given
REFUSAL = "I don't know"
SHORT = 8                                                                # words of the longest published answer that is asked
KINDS = ("one-day", "several-day")

_NUM = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}
_NUM.update(twice="2", thrice="3", third="3", fourth="4", fifth="5", sixth="6")
_STOP = set("""a an the and or but if so as at by for from in into of on onto to up with without about over under again
further then than that this these those there here when where which who whom whose what why how all any both each few more
most other some such no nor not only own same too very can will just don should now i me my mine we our you your he him his
she her it its they them their is am are was were be been being have has had having do does did doing would could may might
must shall also really actually currently recently lately still already like get got getting going went go want need think
know way thing things much many lot lots one ones day days week weeks month months year years time times ago last next since
until during while before after new""".split())


# ------------------------------------------------------------------------------------------------ words and numbers of a text
def words(s: str) -> list[str]:
    s = re.sub(r"(\d),(\d)", r"\1\2", str(s).lower().replace("\u2019", "'")); return re.findall(r"\d+(?:[.:]\d+)*|[a-z]+", s)


def stem(w: str) -> str:
    for end in ("ing", "ed", "ies", "es", "s", "ly"):
        if w.endswith(end) and len(w) - len(end) >= 4: return w[:-len(end)]
    return w


def numbers(s: str) -> set[str]:
    """also those written as words from two to twenty"""
    return {t for t in words(s) if t[0].isdigit()} | {_NUM[t] for t in words(s) if t in _NUM and t not in ("one", "zero")}


def content(s: str) -> set[str]: return {stem(t) for t in words(s) if not t[0].isdigit() and t not in _STOP and t not in _NUM and len(t) > 2}


# ------------------------------------------------------------------------------------------------ is an answer right?
def versions(gold: str) -> list[str]:
    """The published answer without its brackets, and what else it accepts: a short form such as (UCLA), or a part that begins with 'or'."""
    g = str(gold)
    if len(g) <= 12: return [g]
    first = re.split(r"\(|\bor\b", g)[0]; more = [b[3:] if b.lower().startswith("or ") else b for b in re.findall(r"\(([^()]*)\)", g) if b.lower().startswith("or ") or re.fullmatch(r"(?=(?:[^A-Z]*[A-Z]){2})[A-Za-z&.\-]{2,10}", b)]
    return [first if first.strip() else g] + more + [p for p in re.split(r"\bor\b", re.sub(r"\([^()]*\)", " ", g))[1:] if p.strip()]


def share(gold: str, text: str) -> float | None:
    """share of the numbers of an answer that a text holds; of its content words if it has no number; None if it has neither"""
    n = numbers(gold)
    if n: return len(n & numbers(text)) / len(n)
    w = content(gold); return len(w & content(text)) / len(w) if w else None


def right(gold: str, text: str) -> bool:
    """all numbers of the published answer stand in the text, or 0.6 of its content words if it has no number; one of its versions is enough"""
    return any((s := share(v, text)) is not None and s >= (.99 if numbers(v) else .6) for v in versions(gold))


def yes_or_no(gold: str) -> bool: return bool(re.match(r"(?i)\W*(?:yes|no)\b", str(gold)))      # a guess would be right half the time
def can_be_scored(gold: str) -> bool: return len(str(gold).split()) <= SHORT and share(versions(gold)[0], "") is not None
def first_line(answer: str) -> str: return next((z.strip() for z in answer.split("\n") if z.strip()), "")
def refusal(answer: str) -> bool: return bool(re.match(r"(?i)\W*(?:(?:sorry|unfortunately)\W+)?(?:I (?:do(?:n't| not|n\u2019t) (?:know|have)|can(?:not|'t|\u2019t))\b|(?:it|this|that|the (?:notes?|answer|information|exact \w+)|there) (?:is|are|was|were|do|does|did)(?:n't|n\u2019t| not| no)\b|not (?:mentioned|specified|stated|given|provided|known)|no (?:information|mention|such information|answer)\b)", answer))      # the answer begins with it


# ------------------------------------------------------------------------------------------------ search
def ranking(question: str, texts: list[str], k1: float = 1.2, b: float = .75) -> list[int]:
    """Positions of the texts, best first (BM25 over stems without the most common words; equal scores in order of time)."""
    terms = lambda s: [stem(t) for t in words(s) if t not in _STOP]      # noqa: E731
    q, D = terms(question), [terms(t) for t in texts]; n, mean = len(D), sum(map(len, D)) / max(1, len(D)); C = [collections.Counter(d) for d in D]; df = collections.Counter(t for c in C for t in c)
    s = [sum(math.log(1 + (n - df[t] + .5) / (df[t] + .5)) * c[t] * (k1 + 1) / (c[t] + k1 * (1 - b + b * len(d) / mean)) for t in q if t in c) for c, d in zip(C, D)]
    return sorted(range(n), key=lambda i: (-s[i], i))


def search(x: dict) -> dict:
    """adds: order (positions of the notes, best first)"""
    x["order"] = ranking(x["ask"], [n["text"] for n in x["notes"]]); return x


# ------------------------------------------------------------------------------------------------ kinds, needed notes, what is read
def kind(x: dict) -> str: return KINDS[len(x["days"]) > 1]


def rank_by_notes(x: dict) -> int | None:
    """place of the last needed note in the search; None where the source does not name the notes"""
    return None if x["need"] is None else max(x["order"].index(i) for i in x["need"]) + 1


def rank_by_days(x: dict) -> int:
    """number of notes that must be read until every day of the evidence is there with at least one note; 10 ** 6 if a day has none"""
    first = {}
    for r, i in enumerate(x["order"], 1): first.setdefault(x["notes"][i]["session"], r)
    return max(first.get(d, 10 ** 6) for d in x["days"])


def best(x: dict, k: int) -> list[dict]:
    """the k best notes, in order of time"""
    return sorted((x["notes"][i] for i in x["order"][:k]), key=lambda n: n["at"])


def with_needed(x: dict, k: int) -> list[dict]:
    """k notes that hold everything needed: the needed ones and the best others, in order of time"""
    need = [x["notes"][i] for i in x["need"]]; rest = [x["notes"][i] for i in x["order"] if i not in x["need"]]; return sorted(need + rest[:max(0, k - len(need))], key=lambda n: n["at"])


def tail(x: dict, N: list[dict]) -> str:
    """everything behind the instruction: the notes, the question and the closing words"""
    return "\n".join(f"[{n['day']}] {n['text']}" for n in N) + f"\n\nToday is {x['today']}. Question: {x['ask']}\nAnswer in a few words. If the notes do not hold the answer, say: {REFUSAL}." + CLOSE


# ------------------------------------------------------------------------------------------------ the filter of the closed collection
NO_ANSWER, ABOUT_REPLIES = ("Abstention", "DeleteInfo"), ("AsstQuery",)


def closed_filter(X: list[dict], log: collections.Counter) -> list[dict]:
    """Keeps what can be asked and checked. A question that rests on one day, or whose newest day counts, stays only if the rule finds its published answer
    in the user's own notes of that day, as they are printed. Counts every step."""
    out = []
    for x in X:
        if set(x["types"]) & set(NO_ANSWER): log["left out: the right answer is that there is none"] += 1; continue
        if set(x["types"]) & set(ABOUT_REPLIES): log["left out: asks for a reply of the assistant"] += 1; continue
        if yes_or_no(x["gold"]): log["left out: the answer is a yes or a no"] += 1; continue
        if not can_be_scored(x["gold"]): log["left out: answer longer than eight words, or without a number or content word"] += 1; continue
        have = {n["session"] for n in x["notes"]}
        if not x["days"] or not all(d in have for d in x["days"]): log["left out: a day of the evidence has no note of the user, or none is named"] += 1; continue
        if kind(x) == "one-day" or x["newest"]:
            if not right(x["gold"], "\n".join(n["text"] for n in x["notes"] if n["session"] == x["days"][-1])): log[f"left out: answer not found in the notes of its day ({kind(x)})"] += 1; continue
        log[f"kept: {kind(x)}"] += 1; out.append(x)
    return out


def drawn(X: list[dict], salt: str) -> dict[str, list[dict]]:
    """the questions of each kind in the order of a hash; every beginning of a list is a sample too"""
    h = lambda x: hashlib.sha256(f"{salt}|{x['set']}|{x['id']}".encode()).hexdigest()      # noqa: E731
    return {k: sorted((x for x in X if kind(x) == k), key=h) for k in KINDS}
