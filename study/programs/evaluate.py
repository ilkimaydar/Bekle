"""The sealed analysis: from the stored answers of the closed collection to the outcome of every hypothesis.

usage: evaluate.py SEAL.json OUT DIR [DIR ...] [--verdicts verdicts.csv]
SEAL.json is written by seal.py before the closed collection is read. DIR: results of the reading jobs (answers.jsonl, questions.json).
verdicts.csv (question, answer, right): what the blind readers decided about doubtful answers; where a verdict stands it counts, else the scoring rule.
Writes OUT/numbers.json (every number by name), OUT/ways.csv (the main table), OUT/plans.csv (13 plans), OUT/over_time.csv (right answers over the waiting time), OUT/report.txt."""
from __future__ import annotations
import csv, hashlib, json, os, sys
import numpy as np
import notes as N, plans as P
from stats import interval, one_factor

ONE, SEVERAL = N.KINDS; SAME = (1, 2, 4, 8)                               # numbers of notes that both 1.7B and 4B read


def load(dirs: list[str]) -> tuple[list[dict], dict]:
    """questions that all 13 plans have answered, in the order of their ids, and the answers"""
    Q, A = {}, {}
    for d in dirs:
        for x in json.load(open(f"{d}/questions.json", encoding="utf-8")): Q[x["id"]] = x
        for line in open(f"{d}/answers.jsonl", encoding="utf-8"):
            if line.strip(): a = json.loads(line); A[a["q"], a["m"], a["k"]] = a
    return [Q[i] for i in sorted(Q) if all((i, m, k) in A for m, k in P.PLANS)], A


def halves(writers: np.ndarray) -> np.ndarray:
    """0 or 1 for every question; whole writers, as many in one half as in the other"""
    o = sorted(set(writers.tolist()), key=lambda w: hashlib.sha256(f"half|{w}".encode()).hexdigest()); return np.array([o.index(w) % 2 for w in writers.tolist()])


def judge(Q, A, verdicts: dict) -> tuple[dict, dict]:
    """right answers by the rule alone, and with the verdicts of the readers"""
    rule = {(m, k): np.array([N.right(x["gold"], N.first_line(A[x["id"], m, k]["text"])) for x in Q], float) for m, k in P.PLANS}
    return rule, {(m, k): np.array([verdicts.get((x["id"], N.first_line(A[x["id"], m, k]["text"])), r) for x, r in zip(Q, rule[m, k])], float) for m, k in P.PLANS}


def analyse(Q: list[dict], right: dict, seal: dict, draws: int = 10000) -> tuple[dict, dict]:
    """all numbers of the study from one table of right answers"""
    kind, w = np.array([x["kind"] for x in Q]), np.array([x["writer"] for x in Q]); several, one = kind == SEVERAL, kind == ONE; units = seal["writers"]; out, V = {}, seal["speeds"]
    tokens = {k: np.array([x["tokens"][str(k)] if str(k) in x["tokens"] else x["tokens"][k] for x in Q], float) for k in P.NOTES}; T = P.times(*seal["ends"]); share = seal["shares"]; weight = np.where(several, share[SEVERAL] / max(1, several.sum()), share[ONE] / max(1, one.sum()))
    iv = lambda parts, **a: interval(parts, draws=draws, units=units, **a)      # noqa: E731
    groups = {ONE: lambda v: [(1, v[one], w[one])], SEVERAL: lambda v: [(1, v[several], w[several])], "both": lambda v: [(share[ONE], v[one], w[one]), (share[SEVERAL], v[several], w[several])]}
    curves = {(m, k): sum(share[c] * seal["forecast"][c][f"{m}|{k}"] for c in N.KINDS) for m, k in P.PLANS}
    def score(speeds, times): t = P.Table(right, tokens, speeds, times); W = P.ways(t, halves(w), weight, curves); return t, W, {a: g.mean(1) for a, (g, _) in W.items()}
    t, W, S = score(V, T); out["questions"] = {ONE: int(one.sum()), SEVERAL: int(several.sum()), "writers": len(set(w.tolist())), "dialogues": len({x["person"] for x in Q})}
    for c, g in groups.items():
        for a in S: out[f"level|{c}|{a}"] = iv(g(S[a]))
        for a in S:
            if a != P.RULE: out[f"rule ahead of|{c}|{a}"] = iv(g(S[P.RULE] - S[a]))
        for k in P.NOTES: out[f"everything needed among the first (days)|{c}|{k}"] = iv(g(np.array([x["rank_by_days"] <= k for x in Q], float)))
        for p in P.PLANS: out[f"plan|{c}|{p[0]}|{p[1]}"] = iv(g(right[p]))
    # H1, the main one: on several-day questions the rule is ahead of both habits
    a, b = (out[f"rule ahead of|{SEVERAL}|{x}"] for x in (P.MORE, P.LARGEST)); out["H1"] = "holds" if a[1] > 0 and b[1] > 0 else "refuted" if a[0] <= 0 or b[0] <= 0 else "open"
    # H2: the step from 1.7B to 4B with the same notes brings more on several-day than on one-day questions
    g = np.mean([right["4B", k] - right["1.7B", k] for k in SAME], 0); h = out["H2 difference of the steps"] = iv([(1, g[several], w[several]), (-1, g[one], w[one])]); out["H2 step"] = {c: iv([(1, g[kind == c], w[kind == c])]) for c in N.KINDS}
    out["H2"] = ("holds" if h[1] > 0 else "refuted" if h[0] <= 0 else "open") if seal["H2 is a claim"] else "no claim (the development questions did not show it)"
    # H3: the two curves with the floor against each curve alone; one common factor each
    y = [right[p][kind == c].mean() for c in N.KINDS for p in P.PLANS]; f = {n: [seal[n][c][f"{m}|{k}"] for c in N.KINDS for m, k in P.PLANS] for n in ("forecast", "size only", "notes only", "product without the floor") if n in seal}; e = {n: 100 * one_factor(v, y) for n, v in f.items()}; best = min(e["size only"], e["notes only"])
    out["H3 mean error in points"] = e; out["H3"] = "holds" if e["forecast"] <= 2 / 3 * best else "refuted" if e["forecast"] >= best else "open"
    # which curve moved: right answers when every needed day is among the notes read (four and eight notes, common to all models)
    for c in N.KINDS:
        for m in P.MODELS:
            v = [(right[m, k][i], w[i]) for k in (4, 8) for i in np.where(kind == c)[0] if Q[i]["rank_by_days"] <= k]
            if len(v) > 20: out[f"right when every day is there|{c}|{m}"] = iv([(1, [z[0] for z in v], [z[1] for z in v])])
    # machines a third and three times as fast, at the same waiting times
    for name, q in (("a third as fast", 1 / 3), ("three times as fast", 3.0)):
        _, _, s = score({m: dict(start=v["start"] / q, read=v["read"] * q, write=v["write"] / q, written=v["written"]) for m, v in V.items()}, T)
        for c in N.KINDS:
            for a in (P.MORE, P.LARGEST, P.MIDDLE, "measured at home"): out[f"machine {name}|rule ahead of|{c}|{a}"] = iv(groups[c](s[P.RULE] - s[a]))
    # the seconds of one model 15 percent lower or higher (the time rule errs by about a tenth for single questions)
    for m in P.MODELS:
        for q in (.85, 1.15):
            _, _, s = score({**V, m: dict(start=V[m]["start"] * q, read=V[m]["read"] / q, write=V[m]["write"] * q, written=V[m]["written"])}, T)
            for a in (P.MORE, P.LARGEST, P.MIDDLE): out[f"seconds of {m} times {q}|rule ahead of|{SEVERAL}|{a}"] = iv(groups[SEVERAL](s[P.RULE] - s[a]))
    over = {c: {a: v[0][kind == c].mean(0) for a, v in W.items()} for c in N.KINDS}; used = {c: {m: (W[P.RULE][1][kind == c] == j).mean(0) for j, m in enumerate(P.MODELS)} for c in N.KINDS}; return out, dict(T=T, over=over, used=used)


def main(argv: list[str]) -> dict:
    verdicts = {}
    if "--verdicts" in argv: i = argv.index("--verdicts"); verdicts = {(r["question"], r["answer"]): float(r["right"]) for r in csv.DictReader(open(argv[i + 1], encoding="utf-8"))}; argv = argv[:i] + argv[i + 2:]
    seal, OUT, Q_A = json.load(open(argv[0])), argv[1], load(argv[2:]); Q, A = Q_A; os.makedirs(OUT, exist_ok=True); rule, final = judge(Q, A, verdicts); R, F = analyse(Q, final, seal); R0, _ = analyse(Q, rule, seal) if verdicts else (R, F)
    n = {**R, "verdicts used": len(verdicts), "answers cut at the limit": sum(A[x["id"], m, k]["cut"] for x in Q for m, k in P.PLANS), "refusals": {f"{m}|{k}": float(np.mean([N.refusal(A[x["id"], m, k]["text"]) for x in Q])) for m, k in P.PLANS}, "by the rule alone": {k: v for k, v in R0.items() if k.startswith(("rule ahead of", "H", "level"))}}
    json.dump(n, open(f"{OUT}/numbers.json", "w"), indent=0)
    f3 = lambda v: [round(100 * x, 1) for x in v]                          # noqa: E731
    with open(f"{OUT}/ways.csv", "w", newline="") as f:
        z = csv.writer(f); z.writerow(["kind", "way", "right, percent", "low", "high", "rule ahead by, points", "low", "high"])
        for c in (SEVERAL, ONE, "both"):
            for a in sorted((k.split("|")[2] for k in R if k.startswith(f"level|{c}|")), key=lambda a: -R[f"level|{c}|{a}"][0]): z.writerow([c, a, *f3(R[f"level|{c}|{a}"]), *(f3(R[f"rule ahead of|{c}|{a}"]) if a != P.RULE else ["", "", ""])])
            for k in SAME: z.writerow([c, f"no model: everything needed among the first {k} notes (by days)", *f3(R[f"everything needed among the first (days)|{c}|{k}"]), "", "", ""])
    with open(f"{OUT}/plans.csv", "w", newline="") as f:
        z = csv.writer(f); z.writerow(["kind", "model", "notes", "right, percent", "low", "high", "forecast, percent", "seconds (mean)"]); tk = {k: np.mean([x["tokens"][str(k)] for x in Q]) for k in P.NOTES}
        for c in N.KINDS:
            for m, k in P.PLANS: z.writerow([c, m, k, *f3(R[f"plan|{c}|{m}|{k}"]), round(100 * seal["forecast"][c][f"{m}|{k}"], 1), round(float(P.seconds(tk[k], seal["speeds"][m])), 2)])
    with open(f"{OUT}/over_time.csv", "w", newline="") as f:
        z = csv.writer(f); ways = list(F["over"][ONE]); z.writerow(["kind", "seconds", *ways, *(f"rule uses {m}" for m in P.MODELS)])
        for c in N.KINDS:
            for i, x in enumerate(F["T"]): z.writerow([c, round(float(x), 3), *(round(float(F["over"][c][a][i]), 4) for a in ways), *(round(float(F["used"][c][m][i]), 4) for m in P.MODELS)])
    L = [f"questions {R['questions']}; verdicts of the readers used: {len(verdicts)}", f"H1 {R['H1']}: on several-day questions the rule is ahead of 'more notes' by {f3(R[f'rule ahead of|{SEVERAL}|{P.MORE}'])} and of 'the largest model' by {f3(R[f'rule ahead of|{SEVERAL}|{P.LARGEST}'])} points [estimate, low, high]",
         f"H2 {R['H2']}: difference of the steps {f3(R['H2 difference of the steps'])}; several-day {f3(R['H2 step'][SEVERAL])}, one-day {f3(R['H2 step'][ONE])}", f"H3 {R['H3']}: mean error {({k: round(v, 1) for k, v in R['H3 mean error in points'].items()})}",
         f"ahead of always 1.7B: several-day {f3(R[f'rule ahead of|{SEVERAL}|{P.MIDDLE}'])}, one-day {f3(R[f'rule ahead of|{ONE}|{P.MIDDLE}'])}", f"against measured at home: several-day {f3(R[f'rule ahead of|{SEVERAL}|measured at home'])}, one-day {f3(R[f'rule ahead of|{ONE}|measured at home'])}"]
    z = {a: [R[k][:2] for k in R if k.startswith("seconds of") and k.endswith("|" + a)] for a in (P.MORE, P.LARGEST)}; L += ["with the seconds of one model 15 percent lower or higher (six cases): " + ", ".join(f"ahead of {a} by {100 * min(v[0] for v in x):.1f} to {100 * max(v[0] for v in x):.1f}, interval above 0 in {sum(v[1] > 0 for v in x)} of {len(x)}" for a, x in z.items())]
    if verdicts: L += [f"by the rule of scoring alone: H1 {R0['H1']}, more notes {f3(R0[f'rule ahead of|{SEVERAL}|{P.MORE}'])}, largest {f3(R0[f'rule ahead of|{SEVERAL}|{P.LARGEST}'])}; H2 {R0['H2']}; H3 {R0['H3']}"]
    open(f"{OUT}/report.txt", "w").write("\n".join(L) + "\n"); print("\n".join(L)); return n


if __name__ == "__main__": main(sys.argv[1:])
