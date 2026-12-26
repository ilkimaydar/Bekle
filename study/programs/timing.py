"""Seconds on a quiet machine, one prompt at a time. Nothing else may compute while this runs; the share of the processor that others used is measured and stored.

usage: timing.py MINUTES
  1. reading: texts of 40 to 1,280 word parts behind the kept instruction, five repeats, mixed order; after each, eight word parts are written one by one
  2. whole questions: 40 development questions, for every model one plan drawn by chance, from the text of the prompt to the end of the first line
  3. stored states: all notes of one person of middle size are read once, the state goes to the disk, comes back, and a question is answered from it
Results in out/times.json (one row per measurement) and out/result.json."""
from __future__ import annotations
import collections, json, os, platform, random, statistics, sys, threading, time

ARGS = sys.argv[:]; sys.argv = ["read.py", "plans", ARGS[1], "1"]
import read as R                                                          # downloads, checks and the development questions are those of the reading jobs
sys.argv = ARGS
import notes as N
from plans import GRID

MINUTES, STUB = float(ARGS[1]), R.STUB; LENGTHS, REPEATS, PARTS, QUESTIONS = ((40, 80, 160, 320, 640, 1280), 5, 8, 40) if not STUB else ((40, 80), 2, 2, 3)


def processor() -> tuple[float, float]:
    """seconds of work of the whole machine and of this program so far, over all its threads"""
    v = list(map(float, open("/proc/stat").readline().split()[1:])); busy = sum(v) - v[3] - v[4]; t = os.times(); return busy / os.sysconf("SC_CLK_TCK"), t.user + t.system


def main() -> None:
    os.makedirs("out", exist_ok=True); files, log, rows = {}, collections.Counter(), []; th = threading.Thread(target=R.fetch_models, args=(files,), daemon=True); th.start()
    if not STUB: R.subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-cache-dir", R.WHEEL], check=True)
    D = R.development(log); new = {k: [x for x in v if x["id"] not in R.PILOT] for k, v in D.items()}; Q = [x for b in (0, 1) for x in new["one-day"][b * R.DEV_ONE:(b + 1) * R.DEV_ONE] + new["several-day"][b * R.DEV_SEVERAL:(b + 1) * R.DEV_SEVERAL]]; rnd = random.Random(20261225); rnd.shuffle(Q); Q = Q[:QUESTIONS]
    everybody = sorted((x for v in D.values() for x in v), key=lambda x: (len(x["notes"]), x["id"])); middle = everybody[len(everybody) // 2]; th.join(); assert "error" not in files, files["error"]; t = time.perf_counter()
    for x in Q + [middle]: N.search(x)
    search = (time.perf_counter() - t) / (len(Q) + 1); from reader import Reader      # noqa: E402
    busy = processor(); began = time.time(); R.say("ready, nothing is measured before this line; notes per person", len(middle["notes"]), "| seconds of a search", round(search, 4))

    def store(**more):
        b = processor(); wall = time.time() - began; others = ((b[0] - busy[0]) - (b[1] - busy[1])) / max(wall, 1e-9)
        json.dump(rows, open("out/times.json", "w"), indent=0); json.dump(dict(processor=next((l.split(":")[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), platform.processor()), threads=os.cpu_count(), started=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(R.T0)), minutes=round(R.minutes(), 1),
                  processors_used_by_others=round(others, 2), seconds_of_a_search=round(search, 4), notes_of_the_middle_person=len(middle["notes"]), rows=len(rows), peak_GB=R.peak(), **more), open("out/result.json", "w"), indent=0); return others

    for m in GRID:
        r = Reader(files[m], threads=os.cpu_count() or 8); r.start(r.tok(N.HEAD)); h = r.head; text = r.tok("\n".join(n["text"] for n in middle["notes"])); order = [(n, k) for k in range(REPEATS) for n in LENGTHS]; rnd.shuffle(order)
        for n, k in [(LENGTHS[-1], -1)] + order:                          # the first one warms up and does not count (repeat -1)
            a = rnd.randrange(max(1, len(text) - n)); p = text[a:a + n]; r.fork(0, 1); t = time.perf_counter(); z = r.feed([(v, h + i, 1, i == len(p) - 1) for i, v in enumerate(p)])[1]; t1 = time.perf_counter()
            for j in range(PARTS): z = r.feed([(int(z.argmax()), h + len(p) + j, 1, True)])[1]
            rows += [dict(m=m, what="read", tokens=len(p), repeat=k, s=t1 - t), dict(m=m, what="write", tokens=PARTS, repeat=k, s=time.perf_counter() - t1)]; r.drop(1)
        for x in Q:
            k = rnd.choice(GRID[m]); s = N.tail(x, N.best(x, k)); t = time.perf_counter(); v = r.tok(s); a = r.answers([v], R.LIMIT)[0]; rows.append(dict(m=m, what="question", q=x["id"], k=k, tokens=len(v), s=time.perf_counter() - t, **a))
        r.close(); o = store(); R.say(m, "read and asked; processors used by others so far", round(o, 2), "| peak memory", R.peak(), "GB")
    for m in GRID:                                                        # stored states, the smallest model first
        r = Reader(files[m], cells=24576 if not STUB else 8192, sequences=4, threads=os.cpu_count() or 8); H = r.tok(N.HEAD); all_notes = "\n".join(f"[{n['day']}] {n['text']}" for n in sorted(middle["notes"], key=lambda n: n["at"])); x = r.tok(all_notes); q = r.tok("\n\n" + N.tail(middle, []).lstrip("\n"))
        guess = statistics.median(z["s"] / z["tokens"] for z in rows if z["m"] == m and z["what"] == "read" and z["tokens"] == LENGTHS[-1]) * len(x) / 60
        if R.minutes() + 1.3 * guess + .7 > MINUTES: R.say(m, "no time left for its stored state (about", round(guess, 1), "minutes)"); r.close(); continue
        r.start(H); t = time.perf_counter(); r.fork(0, 1); r.feed([(v, r.head + i, 1, i == len(x) - 1) for i, v in enumerate(x)]); a = time.perf_counter() - t; t = time.perf_counter(); size = r.save("state.bin", 1, H + x); b = time.perf_counter() - t; r.clear()
        t = time.perf_counter(); r.load("state.bin", 0, r.cells); r.head = len(H) + len(x); c = time.perf_counter() - t; ans = r.answers([q], R.LIMIT)[0]; d = time.perf_counter() - t - c; os.remove("state.bin"); r.close()
        rows.append(dict(m=m, what="stored state", tokens=len(H) + len(x), read_s=a, save_s=b, load_s=c, answer_s=d, bytes=size, question_tokens=len(q), text=ans["text"], parts=ans["parts"], gold=middle["gold"], q=middle["id"])); store(); R.say(m, "stored state", rows[-1])
    o = store(complete=True); R.say("complete; processors used by others", round(o, 2)); print(json.dumps(json.load(open("out/result.json"))))
    for m in GRID: print(m, {n: round(statistics.median(z["s"] for z in rows if z["m"] == m and z["what"] == "read" and z["tokens"] == n and z["repeat"] >= 0), 3) for n in LENGTHS}, "seconds per written part", round(statistics.median(z["s"] / z["tokens"] for z in rows if z["m"] == m and z["what"] == "write" and z["repeat"] >= 0), 4))


if __name__ == "__main__": main()
