"""Reads questions with plans and stores the answers. One job is one call; it stops by itself, and the next call goes on where the last one stopped.

usage: read.py WHAT MINUTES [BLOCK]
  curve    development: 75 questions of each kind, three notes that hold everything needed, three models; then two models of a second family on 48 of them
  plans B  development: the 13 plans on 24 questions (6 one-day, 18 several-day) that the pilot did not read; B = 1 or 2
  closed B the closed collection: the 13 plans on block B of 28 questions (10 one-day, 18 several-day); needs the file OPEN (written after the seal)
Results in out/: questions.json, answers.jsonl (one line per answer), log.json. New answers are also printed as packed text every few minutes.
A file done.jsonl beside this program holds answers of earlier calls; they are not read again."""
from __future__ import annotations
import base64, collections, hashlib, json, lzma, os, resource, subprocess, sys, threading, time
import notes as N, sources as S
from plans import GRID, NOTES

WHAT, MINUTES, BLOCK = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 0
STUB, T0 = os.environ.get("STUB"), time.time()                            # STUB: folder with a small model and made-up data, for tests of the whole chain
WHEEL = ("https://github.com/abetlen/llama-cpp-python/releases/download/v0.3.38/llama_cpp_python-0.3.38-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.whl"
         "#sha256=9a27213ff2b65614f3a25d87cf1721829588ed475650e84ded16a8dedb033426")
MODELS_AT = json.load(open("models.json")); PILOT = json.load(open("pilot_questions.json")); EACH, SECOND, ONE, SEVERAL = 75, 48, 10, 18
DEV_ONE, DEV_SEVERAL, LIMIT = 6, 18, 40                                      # LIMIT: word parts of an answer
if STUB: EACH, SECOND, ONE, SEVERAL, DEV_ONE, DEV_SEVERAL, LIMIT = 10, 6, 2, 3, 1, 2, 3
KEPT = os.environ.get("KEPT_FILES") or ("/content/small_models_kept" if os.path.isdir("/content") else ".")      # files stay there for the next job on the same machine
MINE = [m for m in GRID] + (["granite 1B", "granite 3B"] if WHAT == "curve" else [])
minutes = lambda: (time.time() - T0) / 60                                  # noqa: E731
def say(*a): print(f"[{minutes():5.1f} min]", *a, flush=True)
def peak(): return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)


def fetch_models(files: dict) -> None:
    try: _fetch(files)
    except Exception as e: files["error"] = f"{type(e).__name__}: {e}"[:300]      # noqa: BLE001 - told to the main program, which stops


def _fetch(files: dict) -> None:
    for m in MINE:
        a = MODELS_AT[m]
        if STUB: files[m] = os.path.join(STUB, "tiny.gguf"); continue
        p = os.path.join(KEPT, a["file"]); os.makedirs(KEPT, exist_ok=True); was = os.path.exists(p)
        if not was: subprocess.run(["curl", "-sSfL", "--retry", "5", "-o", f"{p}.{os.getpid()}.part", f"https://huggingface.co/{a['repository']}/resolve/{a['commit']}/{a['file']}"], check=True)
        q, h = p if was else f"{p}.{os.getpid()}.part", hashlib.sha256()
        with open(q, "rb") as f:
            while b := f.read(1 << 22): h.update(b)
        assert os.path.getsize(q) == a["bytes"] and h.hexdigest() == a["sha256"], "checksum of " + a["file"]
        if not was: os.replace(q, p)
        files[m] = p; say("found" if was else "fetched", a["file"], a["bytes"], "bytes, checksum right")


def development(log) -> dict[str, list[dict]]:
    """the questions of each kind: those of the pilot first, the others in the order of a hash"""
    raw = json.load(open(os.path.join(STUB, "longmemeval.json"))) if STUB else S.objects("longmemeval_s", KEPT); X = [x for x in S.longmemeval(raw, log) if N.can_be_scored(x["gold"])]; log["can be asked and scored"] = len(X)
    return {k: sorted(v, key=lambda x: PILOT.index(x["id"]) if x["id"] in PILOT else len(PILOT)) for k, v in N.drawn(X, "development").items()}


def tasks(log) -> tuple[list[dict], list[tuple]]:
    """questions, and (question, model, notes read, the notes) in the order of reading"""
    if WHAT == "closed":
        assert STUB or os.path.exists("OPEN"), "the closed collection stays closed until the seal"
        raw = json.load(open(os.path.join(STUB, "rumba.json"))) if STUB else S.objects("rumba_en", KEPT); D = N.drawn(N.closed_filter(S.rumba(raw, log), log), "closed"); b = BLOCK - 1; Q = D["one-day"][b * ONE:(b + 1) * ONE] + D["several-day"][b * SEVERAL:(b + 1) * SEVERAL]
    else:
        D = development(log); new = {k: [x for x in v if x["id"] not in PILOT] for k, v in D.items()}; log.update({f"development, {k}": len(v) for k, v in D.items()}); b = BLOCK - 1
        Q = [x for k in N.KINDS for x in D[k][:EACH]] if WHAT == "curve" else new["one-day"][b * DEV_ONE:(b + 1) * DEV_ONE] + new["several-day"][b * DEV_SEVERAL:(b + 1) * DEV_SEVERAL]
    for x in Q: N.search(x)
    if WHAT != "curve": return Q, [(x, m, k, N.best(x, k)) for m, ks in GRID.items() for x in Q for k in ks]
    mixed = [x for p in zip(D["one-day"][:EACH], D["several-day"][:EACH]) for x in p]; rest = [x for x in Q if not any(x is y for y in mixed)]
    return Q, [(x, m, 3, N.with_needed(x, 3)) for m in GRID for x in mixed + rest] + [(x, m, 3, N.with_needed(x, 3)) for m in MINE[len(GRID):] for x in mixed[:SECOND]]


def main() -> None:
    os.makedirs("out", exist_ok=True); files, log, spent = {}, collections.Counter(), collections.Counter(); threading.Thread(target=fetch_models, args=(files,), daemon=True).start()
    if not STUB: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-cache-dir", WHEEL], check=True)
    Q, L = tasks(log); say(len(Q), "questions,", len(L), "answers to read |", dict(log), "| peak memory", peak(), "GB")
    from reader import Reader, groups                                      # after the installation
    old = {(d["q"], d["m"], d["k"]) for d in map(json.loads, open("done.jsonl"))} if os.path.exists("done.jsonl") else set(); info, fresh, packs, last = {}, [], 0, time.time(); f = open("out/answers.jsonl", "w")

    def pack():
        nonlocal packs, last, fresh
        if fresh: z = lzma.compress("\n".join(fresh).encode()); packs += 1; print(f"PACK {packs} {len(fresh)} answers {hashlib.sha256(z).hexdigest()[:12]} {base64.b64encode(z).decode()}", flush=True)
        fresh, last = [], time.time()

    def store(done=False):
        json.dump(dict(what=WHAT, block=BLOCK, started=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(T0)), minutes=round(minutes(), 1), complete=done, counts=dict(log), spent={k: round(v, 2) for k, v in spent.items()}, peak_GB=peak(),
                       code={g: hashlib.sha256(open(g, "rb").read()).hexdigest()[:16] for g in sorted(os.listdir(".")) if g.endswith((".py", ".json"))}), open("out/log.json", "w"), indent=0)
        json.dump(list(info.values()), open("out/questions.json", "w"), ensure_ascii=False, indent=0)

    full = True
    for m in MINE:
        while m not in files and "error" not in files: time.sleep(.2)
        if m not in files: raise RuntimeError("a model file did not come: " + files["error"])
        mine = [t for t in L if t[1] == m and (t[0]["id"], m, t[2]) not in old]
        if not mine or not full: continue
        r = Reader(files[m], threads=os.cpu_count() or 8); head = r.tok(N.HEAD); r.start(head); room, pace = r.cells - len(head), 0.0
        T = [r.tok(N.tail(x, best)) for x, _, _, best in mine]
        for x in Q:
            if m in GRID and x["id"] not in info:
                info[x["id"]] = dict(id=x["id"], kind=N.kind(x), type=x["type"], person=x["person"], writer=x["writer"], ask=x["ask"], gold=x["gold"], notes=len(x["notes"]), needed=x["need"] and len(x["need"]), rank_by_notes=N.rank_by_notes(x), rank_by_days=N.rank_by_days(x),
                                     tokens={k: len(r.tok(N.tail(x, N.best(x, k)))) for k in NOTES}, rest=len(r.tok(N.tail(x, []))))
        for g in groups([len(t) + LIMIT for t in T], room, 14):
            size = sum(len(T[i]) for i in g)
            if pace and minutes() + 1.1 * pace * size > MINUTES: full = False; say("stopped before the time is over"); break
            t = time.time(); A = r.answers([T[i] for i in g], LIMIT); s = time.time() - t; pace = s / 60 / size; spent[m + ", seconds"] += s; spent[m + ", tokens read"] += size; spent[m + ", tokens written"] += sum(a["parts"] for a in A)
            for i, a in zip(g, A):
                d = json.dumps(dict(q=mine[i][0]["id"], m=m, k=mine[i][2], tokens=len(T[i]), **a), ensure_ascii=False); f.write(d + "\n"); fresh.append(d)
            f.flush()
            if time.time() - last > 240: pack(); store(); say(m, "read", sum(1 for _ in open("out/answers.jsonl")), "answers so far, peak memory", peak(), "GB")
        r.close(); pack(); store()
    store(full); say("complete" if full else "NOT complete", dict(spent)); json.dump(json.load(open("out/log.json")), open("out/result.json", "w"), indent=0)


if __name__ == "__main__": main()
