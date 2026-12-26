"""Counts that need no language model (only its table of word parts).

usage: count.py development   ranks and lengths of every development question (the first curve)
       count.py closed        NUMBERS ONLY, once, before the seal: how many questions of the closed collection stay after each step of the filter, how many writers and dialogues,
                              how long notes and questions are, and a checksum over the questions that would be drawn. No text, no name, no right answer and no rank is printed.
       count.py ranks         after the seal (needs the file OPEN): ranks and lengths of every question of the closed collection that stays (numbers)
Result in out/result.json (and out/ranks.json for the first and the last)."""
from __future__ import annotations
import collections, hashlib, json, os, sys, threading

WHAT = sys.argv[1]; sys.argv = ["read.py", "plans", "30", "1"]
import read as R
import notes as N, sources as S
from plans import NOTES

BLOCKS = 16                                                               # at most so many blocks are read


def spread(v) -> dict:
    v = sorted(v); q = lambda p: v[min(len(v) - 1, int(p * len(v)))]; return dict(n=len(v), mean=round(sum(v) / len(v), 1), tenth=q(.1), quarter=q(.25), median=q(.5), three_quarters=q(.75), nine_tenths=q(.9))      # noqa: E731


def main() -> None:
    os.makedirs("out", exist_ok=True); files, log = {}, collections.Counter(); R.MINE[:] = ["0.6B"]; th = threading.Thread(target=R.fetch_models, args=(files,), daemon=True); th.start()
    if not R.STUB: R.subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-cache-dir", R.WHEEL], check=True)
    if WHAT == "development": X = S.longmemeval(json.load(open(os.path.join(R.STUB, "longmemeval.json"))) if R.STUB else S.objects("longmemeval_s", R.KEPT), log)
    else:
        assert WHAT == "closed" or R.STUB or os.path.exists("OPEN"), "ranks of the closed collection only after the seal"
        X = S.rumba(json.load(open(os.path.join(R.STUB, "rumba.json"))) if R.STUB else S.objects("rumba_en", R.KEPT), log); every = X; X = N.closed_filter(X, log)
    th.join(); assert "error" not in files, files["error"]
    from reader import Reader                                             # after the installation
    r = Reader(files["0.6B"], words_only=True); rows, out = [], dict(what=WHAT, counts=dict(log), code={f: hashlib.sha256(open(f, "rb").read()).hexdigest() for f in sorted(os.listdir(".")) if f.endswith((".py", ".json"))}, word_parts_of_the_instruction=len(r.tok(N.HEAD)))
    for x in X:
        N.search(x); t = {k: len(r.tok(N.tail(x, N.best(x, k)))) for k in NOTES}; rest = len(r.tok(N.tail(x, [])))
        rows.append(dict(id=x["id"], kind=N.kind(x), type=x["type"], person=x["person"], writer=x["writer"], notes=len(x["notes"]), tokens=t, rest=rest, rank_by_notes=N.rank_by_notes(x), rank_by_days=N.rank_by_days(x), needed=x["need"] and len(x["need"]), days=len(x["days"]), can_be_asked=N.can_be_scored(x["gold"])))
    out["lengths"] = {"word parts of a note, mean of the sixteen best": spread([(z["tokens"][16] - z["rest"]) / min(16, z["notes"]) for z in rows]), "word parts of question and closing words": spread([z["rest"] for z in rows]), "word parts with eight notes": spread([z["tokens"][8] for z in rows]), "notes of a person": spread([z["notes"] for z in rows])}
    if WHAT == "closed":
        D = N.drawn(X, "closed"); first = D["one-day"][:BLOCKS * R.ONE] + D["several-day"][:BLOCKS * R.SEVERAL]
        out |= {"stay": {k: len(v) for k, v in D.items()}, "dialogues": {"all": len({x["person"] for x in every}), **{k: len({x["person"] for x in v}) for k, v in D.items()}}, "writers (values of the field user_id)": {"all": len({x["writer"] for x in every}), **{k: len({x["writer"] for x in v}) for k, v in D.items()}},
                "writers of more than one dialogue": sum(len({x["person"] for x in every if x["writer"] == w}) > 1 for w in {x["writer"] for x in every}), "questions with an answer in the whole file": {k: sum(N.kind(x) == k and bool(x["days"]) and not set(x["types"]) & set(N.NO_ANSWER) for x in every) for k in N.KINDS},
                "drawn": len(first), "sha256 of the drawn list": hashlib.sha256("\n".join(x["id"] for x in first).encode()).hexdigest()}
    else:
        out["found among the first k, by days"] = {k: {n: round(sum(z["rank_by_days"] <= n for z in rows if z["kind"] == k) / max(1, sum(z["kind"] == k for z in rows)), 3) for n in NOTES} for k in N.KINDS}; out["questions"] = {k: sum(z["kind"] == k for z in rows) for k in N.KINDS}; json.dump(rows, open("out/ranks.json", "w"))
    json.dump(out, open("out/result.json", "w"), indent=0); print(json.dumps({k: v for k, v in out.items() if k != "code"}, indent=1))


if __name__ == "__main__": main()
