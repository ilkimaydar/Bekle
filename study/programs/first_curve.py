"""The first curve of LoCoMo, without any model: how often everything needed is among the first k notes (by notes and by days), for both kinds of questions.
Needs the file OPEN (written after the seal).  usage: first_curve.py OUT.json"""
import collections, json, os, sys
import notes as N, sources as S
from plans import NOTES


def curve(X: list[dict]) -> dict:
    for x in X: N.search(x)
    f = lambda rank: {c: {k: round(sum(rank(x) <= k for x in X if N.kind(x) == c) / max(1, sum(N.kind(x) == c for x in X)), 4) for k in (*NOTES, 32)} for c in N.KINDS}      # noqa: E731
    return {"questions": dict(collections.Counter(map(N.kind, X))), "by notes": f(N.rank_by_notes), "by days": f(N.rank_by_days)}


if __name__ == "__main__":
    assert os.path.exists("OPEN"), "closed until the seal"; log = collections.Counter(); X = S.locomo(S.objects("locomo"), S.objects("locomo_errors"), log); out = {"counts": dict(log), **curve(X)}
    json.dump(out, open(sys.argv[1], "w"), indent=1); print(json.dumps(out, indent=1))
