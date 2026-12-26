"""The seal on made-up development runs whose truth is known."""
import json, os, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import notes as N, plans as P, seal as S, test_evaluate as T

if __name__ == "__main__":
    D = tempfile.mkdtemp(dir=os.environ.get("SCRATCH")); r = np.random.default_rng(1); p = lambda *a: os.path.join(D, *a); [os.makedirs(p(x)) for x in ("t", "c", "cd", "cc")]      # noqa: E731
    TRUE = {"0.6B": (.05, 180., .03), "1.7B": (.06, 100., .045), "4B": (.12, 36., .15)}; rows = []
    for m, (s, v, w) in TRUE.items():
        for n in (40, 80, 160, 320, 640, 1280):
            for k in range(-1, 5): e = r.normal(1, .02); rows += [dict(m=m, what="read", tokens=n, repeat=k, s=(s + n / v) * (e if k >= 0 else 3)), dict(m=m, what="write", tokens=8, repeat=k, s=8 * w * e)]
        rows += [dict(m=m, what="question", tokens=int(n), parts=5, s=s + n / v + 5 * w) for n in r.integers(80, 1200, 40)]; rows += [dict(m=m, what="read", tokens=n, repeat=9, s=4 * (s + n / v)) for n in (40, 80, 640)]      # and three slow bursts
    json.dump(rows, open(p("t", "times.json"), "w")); Q1, L = T.study(p("p1"), 24, T.A_, 2, 1.0); T.study(p("p2"), 24, T.A_, 3, 1.0)
    for d in ("p1", "p2"):
        X = json.load(open(p(d, "questions.json")))
        for x in X: x["id"] = d + x["id"]; x["rank_by_notes"] = x["rank_by_days"]
        json.dump(X, open(p(d, "questions.json"), "w")); z = [json.loads(l) for l in open(p(d, "answers.jsonl"))]; [l.update(q=d + l["q"]) for l in z]; open(p(d, "answers.jsonl"), "w").write("\n".join(map(json.dumps, z)))
    X = [dict(id=f"c{i}", kind=N.KINDS[i % 2], gold=str(20 + i % 60) if i != 7 else "Yes") for i in range(400)]; json.dump(X, open(p("c", "questions.json"), "w")); Z = []
    for x in X: u = r.random(); Z += [dict(q=x["id"], m=m, k=3, text=x["gold"] if u < T.A_[x["kind"]][m] else "I don't know.", parts=3, cut=False, tokens=9) for m in P.MODELS]
    open(p("c", "answers.jsonl"), "w").write("\n".join(map(json.dumps, Z))); K = []
    for i in range(3000): c = N.KINDS[i % 2]; u = r.random(); q = next((k for k in P.NOTES if u <= T.R[c][k]), 10 ** 6); K.append(dict(kind=c, rank_by_notes=q, rank_by_days=q))
    json.dump(K, open(p("cd", "ranks.json"), "w")); json.dump({"lengths": {"word parts of a note, mean of the sixteen best": {"mean": 80}, "word parts of question and closing words": {"mean": 50}}, "questions with an answer in the whole file": {"one-day": 736, "several-day": 565}}, open(p("cc", "result.json"), "w"))
    d = S.main(p("out"), p("t"), p("c"), p("p1"), p("p2"), p("cd"), p("cc")); s = json.load(open(p("out", "seal.json")))
    for m, (a, v, w) in TRUE.items(): z = s["speeds"][m]; assert abs(z["read"] / v - 1) < .04 and abs(z["write"] / w - 1) < .04 and abs(z["start"] - a) < .1, (m, z)
    assert all(v["median_error"] < .05 for v in d["check of the time rule on whole questions"].values()); assert abs(s["forecast"]["several-day"]["4B|8"] - .8 * .7) < .09 and abs(s["notes only"]["one-day"]["4B|1"] - .55) < .04 and abs(s["size only"]["one-day"]["1.7B|1"] - .85) < .08
    assert s["H2 is a claim"] and abs(s["shares"]["one-day"] - 736 / 1301) < 1e-9 and d["gate"]["open"] and max(s["floor"].values()) < .02 and d["loss with every doubling beyond three notes"]["used"] < .08; print("PASS the seal finds the speeds, both curves, the claim and the gate")
