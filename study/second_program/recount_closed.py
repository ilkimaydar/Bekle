"""Second count of the closed study with other code: own scoring rule, own time rule, exact integral over the logarithm of the waiting time instead of a grid, plain loops, own drawing of persons.
Written before the closed collection was read. usage: recount_closed.py SEAL.json NUMBERS.json DIR [DIR ...] [--verdicts file.csv]"""
import csv, json, math, random, re, sys
argv = sys.argv[1:]; V = {}
if "--verdicts" in argv: i = argv.index("--verdicts"); V = {(r["question"], r["answer"]): int(float(r["right"])) for r in csv.DictReader(open(argv[i + 1], encoding="utf-8"))}; argv = argv[:i] + argv[i + 2:]
seal, theirs, Q, A = json.load(open(argv[0])), json.load(open(argv[1])), {}, {}
for d in argv[2:]:
    for x in json.load(open(d + "/questions.json", encoding="utf-8")): Q[x["id"]] = x
    for l in open(d + "/answers.jsonl", encoding="utf-8"):
        if l.strip(): a = json.loads(l); A.setdefault(a["q"], {})[a["m"], a["k"]] = a
STEPS = [("0.6B", [2, 4, 8, 16]), ("1.7B", [1, 2, 4, 8, 16]), ("4B", [1, 2, 4, 8])]
NUM = dict(zip("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(), range(21))); NUM.update(twice=2, thrice=3, third=3, fourth=4, fifth=5, sixth=6)
STOP = set(open(__file__.replace("second_program/recount_closed.py", "programs/notes.py"), encoding="utf-8").read().split('_STOP = set("""')[1].split('"""')[0].split())


def split(s): return re.findall(r"[0-9]+(?:[.:][0-9]+)*|[a-z]+", re.sub(r"(?<=\d),(?=\d)", "", s.lower().replace("\u2019", "'")))
def figures(s): return {w for w in split(s) if w[0].isdigit()} | {str(NUM[w]) for w in split(s) if w in NUM and NUM[w] > 1}
def cut(w):
    for e in ("ing", "ed", "ies", "es", "s", "ly"):
        if w.endswith(e) and len(w) >= len(e) + 4: return w[:len(w) - len(e)]
    return w
def meaning(s): return {cut(w) for w in split(s) if w[0].isalpha() and len(w) > 2 and w not in STOP and w not in NUM}
def one(g, a):
    n = figures(g)
    if n: return n <= figures(a)
    w = meaning(g); return bool(w) and len(w & meaning(a)) / len(w) >= .6
def scored(g, a):
    if len(g) <= 12: return one(g, a)
    out = [re.split(r"\(|\bor\b", g)[0]]; out[0] = out[0] if out[0].strip() else g; plain = re.sub(r"\([^()]*\)", " ", g); out += [p for p in re.split(r"\bor\b", plain)[1:] if p.strip()]
    for b in re.findall(r"\(([^()]*)\)", g):
        if b[:3].lower() == "or ": out.append(b[3:])
        elif 2 <= len(b) <= 10 and re.fullmatch(r"[A-Za-z&.\-]+", b) and sum(c.isupper() for c in b) >= 2: out.append(b)
    return any(one(v, a) for v in out)
def line(t):
    for z in t.split("\n"):
        if z.strip(): return z.strip()
    return ""


ids = sorted(q for q in Q if q in A and all((m, k) in A[q] for m, ks in STEPS for k in ks)); Y = {q: {p: V.get((q, line(a["text"])), int(scored(Q[q]["gold"], line(a["text"])))) for p, a in A[q].items()} for q in ids}; lo, hi = seal["ends"]


def sec(q, m, k): v = seal["speeds"][m]; return v["start"] + Q[q]["tokens"][str(k)] / v["read"] + v["written"] * v["write"]
def plan(q, T, need):
    can = {m: max([k for k in ks if sec(q, m, k) <= T], default=0) for m, ks in STEPS}
    if need == "0.6B" or need == "1.7B": return (need, can[need]) if can[need] else None
    for m in ("4B", "1.7B", "0.6B"):
        if can[m] >= need: return m, can[m]
    top = max(can.values()); return next((m, can[m]) for m in ("4B", "1.7B", "0.6B") if can[m] == top) if top else None
def level(q, need):
    """exact mean over ln T: the plan changes only where one of the 13 plans becomes possible"""
    cuts = sorted({lo, hi, *(s for m, ks in STEPS for k in ks if lo < (s := sec(q, m, k)) < hi)}); tot = 0.0
    for a, b in zip(cuts, cuts[1:]): p = plan(q, a * (b / a) ** .5, need); tot += (Y[q][p] if p else 0) * math.log(b / a)
    return tot / math.log(hi / lo)


W = {"rule of four": 4, "largest model that can answer": 1, "more notes (always 0.6B)": "0.6B", "always 1.7B": "1.7B", "rule with two notes": 2, "rule with eight notes": 8}; S = {w: {q: level(q, n) for q in ids} for w, n in W.items()}
print(len(ids), "questions;", {c: sum(Q[q]["kind"] == c for q in ids) for c in ("one-day", "several-day")}); worst = 0.0
for c in ("several-day", "one-day"):
    I = [q for q in ids if Q[q]["kind"] == c]
    for w in W: m = sum(S[w][q] for q in I) / len(I); t = theirs[f"level|{c}|{w}"][0]; worst = max(worst, abs(m - t)); print(f"  {c:12s} {w:32s} here {100 * m:6.2f}  sealed analysis {100 * t:6.2f}")
people = sorted({Q[q]["person"] for q in ids}); r = random.Random(7); by = {p: [q for q in ids if Q[q]["person"] == p] for p in people}
def ahead(w, c, B=2000):
    d = {q: S["rule of four"][q] - S[w][q] for q in ids if Q[q]["kind"] == c}; e = sum(d.values()) / len(d); Z = []
    for _ in range(B): z = [d[q] for p in r.choices(people, k=len(people)) for q in by[p] if q in d]; Z.append(sum(z) / len(z))
    Z.sort(); f = 2.0595 / 1.95996 * (26 / 25) ** .5; return e, e + f * (Z[int(.025 * B)] - e), e + f * (Z[int(.975 * B) - 1] - e)      # 2.0595: t quantile for 25 degrees
for c, w in (("several-day", "more notes (always 0.6B)"), ("several-day", "largest model that can answer"), ("several-day", "always 1.7B"), ("one-day", "always 1.7B")): print(f"  rule ahead of {w} ({c}): here", [round(100 * x, 1) for x in ahead(w, c)], "sealed analysis", [round(100 * x, 1) for x in theirs[f"rule ahead of|{c}|{w}"]])
g = {q: sum(Y[q]["4B", k] - Y[q]["1.7B", k] for k in (1, 2, 4, 8)) / 4 for q in ids}; m = {c: sum(g[q] for q in ids if Q[q]["kind"] == c) / sum(Q[q]["kind"] == c for q in ids) for c in ("one-day", "several-day")}; print("  H2, difference of the steps: here", round(100 * (m["several-day"] - m["one-day"]), 2), "sealed analysis", round(100 * theirs["H2 difference of the steps"][0], 2))
P = [(c, m_, k) for c in ("one-day", "several-day") for m_, ks in STEPS for k in ks]; y = [sum(Y[q][m_, k] for q in ids if Q[q]["kind"] == c) / sum(Q[q]["kind"] == c for q in ids) for c, m_, k in P]
for n in ("forecast", "size only", "notes only", "product without the floor"): f = [seal[n][c][f"{m_}|{k}"] for c, m_, k in P]; b = sum(a * z for a, z in zip(f, y)) / sum(a * a for a in f); print(f"  H3 {n}: here", round(100 * sum(abs(b * a - z) for a, z in zip(f, y)) / len(y), 2), "sealed analysis", round(theirs["H3 mean error in points"][n], 2))
print("largest difference of a level, points:", round(100 * worst, 3), "PASS" if worst < .004 else "LOOK")
