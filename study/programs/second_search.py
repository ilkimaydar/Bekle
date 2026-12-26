"""The first curve with a better search, on development data and without a language model: BM25, a small embedding model, and both joined by their ranks.
Result: out/ranks_by_search.json (rank of the last needed note for every question and search) and out/result.json.  No times are measured."""
import collections, hashlib, json, os, sys, time
sys.argv = ["read.py", "plans", "30", "1"]
import read as R
import numpy as np
import notes as N, sources as S
from plans import NOTES

MODEL, REVISION, ASK = "BAAI/bge-small-en-v1.5", "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a", "Represent this sentence for searching relevant passages: "      # MIT licence


def embed(texts: list[str]) -> np.ndarray:
    import torch
    from transformers import AutoModel, AutoTokenizer
    torch.set_num_threads(os.cpu_count() or 8); T, M = AutoTokenizer.from_pretrained(MODEL, revision=REVISION), AutoModel.from_pretrained(MODEL, revision=REVISION).eval(); o = sorted(range(len(texts)), key=lambda i: len(texts[i])); out = np.zeros((len(texts), M.config.hidden_size), np.float32)
    with torch.inference_mode():
        for a in range(0, len(o), 128):
            i = o[a:a + 128]; b = T([texts[j] for j in i], padding=True, truncation=True, max_length=320, return_tensors="pt"); h = M(**b).last_hidden_state[:, 0]; out[i] = torch.nn.functional.normalize(h, dim=1).numpy()
            if a % 12800 == 0: R.say(a, "of", len(o), "texts")
    return out


def joined(a: list[int], b: list[int]) -> list[int]:
    """ranks added as 1 / (60 + rank)"""
    s = collections.Counter()
    for o in (a, b):
        for r, i in enumerate(o, 1): s[i] += 1 / (60 + r)
    return sorted(range(len(a)), key=lambda i: (-s[i], i))


def main() -> None:
    os.makedirs("out", exist_ok=True); log = collections.Counter(); X = S.longmemeval(json.load(open(os.path.join(R.STUB, "longmemeval.json"))) if R.STUB else S.objects("longmemeval_s", R.KEPT), log); texts = sorted({n["text"] for x in X for n in x["notes"]}); at = {t: i for i, t in enumerate(texts)}; R.say(len(X), "questions,", len(texts), "different notes")
    E, Q = embed(texts), embed([ASK + x["ask"] for x in X]); rows = []
    for x, q in zip(X, Q):
        lex = N.ranking(x["ask"], [n["text"] for n in x["notes"]]); v = E[[at[n["text"]] for n in x["notes"]]] @ q; dense = sorted(range(len(v)), key=lambda i: (-float(v[i]), i)); row = dict(id=x["id"], kind=N.kind(x))
        for name, o in (("BM25", lex), ("embedding", dense), ("both", joined(lex, dense))): x["order"] = o; row[name] = [N.rank_by_notes(x), N.rank_by_days(x)]
        rows.append(row)
    f = {s: {c: {k: round(float(np.mean([z[s][0] <= k for z in rows if z["kind"] == c])), 3) for k in (*NOTES, 32)} for c in N.KINDS} for s in ("BM25", "embedding", "both")}; json.dump(rows, open("out/ranks_by_search.json", "w")); json.dump(dict(first_curve=f, questions=len(X), notes=len(texts), model=MODEL, revision=REVISION, minutes=round(R.minutes(), 1), peak_GB=R.peak()), open("out/result.json", "w"), indent=0); print(json.dumps(f, indent=1))


if __name__ == "__main__": main()
