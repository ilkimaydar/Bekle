"""Lists for two blind readers, and the merging of their verdicts.

usage: doubtful.py lists OUT DIR [DIR ...]     writes OUT/reader_1.csv and OUT/reader_2.csv (number, question, published answer, given answer; two different orders) and OUT/key.csv (not for the readers)
       doubtful.py merge OUT                   reads OUT/reader_1_done.csv and OUT/reader_2_done.csv (number, right: 1 or 0), writes OUT/differ.csv for the third reading (its verdicts: OUT/differ_done.csv)
                                               and, when nothing is open, OUT/verdicts.csv for evaluate.py
Asked: every distinct answer that the scoring rule calls wrong and that is no refusal, every one that passes by its words, and 120 of those that pass by their numbers. Neither model nor number of notes is shown."""
from __future__ import annotations
import csv, hashlib, json, os, random, sys
import evaluate as E, notes as N, plans as P

CHECKED = 120


def lists(OUT: str, dirs: list[str]) -> dict:
    Q, A = E.load(dirs); os.makedirs(OUT, exist_ok=True); h = lambda *z: hashlib.sha256("|".join(map(str, z)).encode()).hexdigest(); S = {}      # noqa: E731
    for x in Q:
        for m, k in P.PLANS: t = N.first_line(A[x["id"], m, k]["text"]); S.setdefault((x["id"], t), (x, N.right(x["gold"], t)))
    wrong = [z for z, (x, r) in S.items() if not r and z[1] and not N.refusal(z[1])]; good = sorted((z for z, (x, r) in S.items() if r), key=lambda z: h("check", *z)); by_words = [z for z in good if not N.numbers(S[z][0]["gold"])]; by_numbers = [z for z in good if N.numbers(S[z][0]["gold"])]; good = by_words + by_numbers[:CHECKED]; rows = sorted(wrong + good, key=lambda z: h("list", *z))
    with open(f"{OUT}/key.csv", "w", newline="", encoding="utf-8") as f: w = csv.writer(f); w.writerow(["number", "question", "answer", "by the rule"]); w.writerows([i, *z, int(S[z][1])] for i, z in enumerate(rows, 1))
    for r in (1, 2):
        o = list(enumerate(rows, 1)); random.Random(r).shuffle(o)
        with open(f"{OUT}/reader_{r}.csv", "w", newline="", encoding="utf-8") as f: w = csv.writer(f); w.writerow(["number", "question", "published answer", "given answer"]); w.writerows([i, S[z][0]["ask"], S[z][0]["gold"], z[1]] for i, z in o)
    n = dict(questions=len(Q), distinct_answers=len(S), called_wrong_and_asked=len(wrong), called_right_and_asked=len(good), called_right_by_words=len(by_words), called_right_by_numbers=len(by_numbers), refusals_or_empty=sum(not r and (not z[1] or N.refusal(z[1])) for z, (x, r) in S.items())); print(n); return n


def merge(OUT: str) -> dict:
    read = lambda p: {int(r["number"]): int(r["right"]) for r in csv.DictReader(open(f"{OUT}/{p}", encoding="utf-8"))}; key = {int(r["number"]): r for r in csv.DictReader(open(f"{OUT}/key.csv", encoding="utf-8"))}; a, b = read("reader_1_done.csv"), read("reader_2_done.csv")      # noqa: E731
    assert set(a) == set(b) == set(key), "a reader left numbers out"; differ = [i for i in key if a[i] != b[i]]; third = read("differ_done.csv") if os.path.exists(f"{OUT}/differ_done.csv") else {}
    if set(differ) - set(third):
        rows = {int(r["number"]): r for r in csv.DictReader(open(f"{OUT}/reader_1.csv", encoding="utf-8"))}
        with open(f"{OUT}/differ.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, ["number", "question", "published answer", "given answer"]); w.writeheader(); w.writerows(rows[i] for i in differ)
        print(len(differ), "of", len(key), "differ: a third reading is needed (differ.csv)"); return dict(differ=len(differ))
    final = {i: third.get(i, a[i]) for i in key}; po = 1 - len(differ) / len(key); p1, p2 = sum(a.values()) / len(a), sum(b.values()) / len(b); pe = p1 * p2 + (1 - p1) * (1 - p2)
    with open(f"{OUT}/verdicts.csv", "w", newline="", encoding="utf-8") as f: w = csv.writer(f); w.writerow(["question", "answer", "right"]); w.writerows([key[i]["question"], key[i]["answer"], final[i]] for i in sorted(key))
    rule = {i: int(key[i]["by the rule"]) for i in key}; n = dict(judged=len(key), readers_agree=round(po, 3), kappa=round((po - pe) / (1 - pe), 3) if pe < 1 else 1.0, called_wrong_but_right=[sum(final[i] for i in key if not rule[i]), sum(not rule[i] for i in key)], called_right_but_wrong=[sum(not final[i] for i in key if rule[i]), sum(rule[i] for i in key)])
    json.dump(n, open(f"{OUT}/readers.json", "w"), indent=0); print(n); return n


if __name__ == "__main__": lists(sys.argv[2], sys.argv[3:]) if sys.argv[1] == "lists" else merge(sys.argv[2])
