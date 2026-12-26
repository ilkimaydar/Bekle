"""What the rule of four means on your own computer: measures how fast the three model files read and write here, and prints which file to take, with how many notes, for each waiting time.

usage: python home.py FOLDER [--threads N] [--note 42]
FOLDER holds the three files of models.json (0.6, 1.1 and 2.5 GB) or gets them from huggingface.co, with size and checksum. --note: mean length of a note in tokens.
Nothing else should compute while this runs (about five minutes after the download). On a laptop with slow and fast processors try fewer threads too and keep the faster result.
Needs numpy, scipy and llama-cpp-python 0.3.38. It uses no data of anybody and sends nothing. Result: FOLDER/speeds.json, in the form that evaluate.py reads."""
from __future__ import annotations
import argparse, hashlib, json, os, platform, random, sys, time, urllib.request
import numpy as np
import notes as N, plans as P
from seal import line

REST, WRITTEN = 61, {"0.6B": 12.21, "1.7B": 4.43, "4B": 4.44}               # tokens of a question with the closing words; mean tokens of an answer (both from the study)
LENGTHS, REPEATS, PARTS, WAITS = (100, 200, 400, 800), 4, 8, (1, 1.5, 2, 3, 5, 7, 10, 15, 20, 30, 45, 60)
WORDS = "garden river train letter kitchen window doctor summer bicycle market ticket teacher blanket morning concert bridge lemon paper station coffee".split()


def fetch(folder: str, m: str) -> str:
    a = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "models.json")))[m]; p = os.path.join(folder, a["file"]); q = p if os.path.exists(p) else p + ".part"
    if q != p: print("fetching", a["file"], round(a["bytes"] / 1e9, 2), "GB", flush=True); urllib.request.urlretrieve(f"https://huggingface.co/{a['repository']}/resolve/{a['commit']}/{a['file']}", q)
    h = hashlib.sha256()
    with open(q, "rb") as f:
        while b := f.read(1 << 22): h.update(b)
    if os.path.getsize(q) != a["bytes"] or h.hexdigest() != a["sha256"]: sys.exit("size or checksum is wrong: " + q)
    if q != p: os.replace(q, p)
    return p


def measure(path: str, threads: int, lengths=LENGTHS, repeats: int = REPEATS) -> dict:
    """start of a call (seconds), reading (tokens per second), writing (seconds per token)"""
    import llama_cpp as C
    from reader import Reader
    global QUIET; QUIET = C.llama_log_callback(lambda *_: None); C.llama_log_set(QUIET, None)      # the engine's own messages are not shown; the name keeps the function alive
    r, rnd = Reader(path, cells=max(lengths) + 256, sequences=3, threads=threads), random.Random(1); r.start(r.tok(N.HEAD)); read, write = [], []
    for k, n in [(-1, lengths[-1])] + [(k, n) for k in range(repeats) for n in rnd.sample(lengths, len(lengths))]:      # the first one warms up and does not count
        x = r.tok(" ".join(rnd.choices(WORDS, k=2 * n)))[:n]; r.fork(0, 1); t = time.perf_counter(); z = r.feed([(v, r.head + i, 1, i == n - 1) for i, v in enumerate(x)])[1]; a = time.perf_counter()
        for j in range(PARTS): z = r.feed([(int(z.argmax()), r.head + n + j, 1, True)])[1]
        b = time.perf_counter(); r.drop(1)
        if k >= 0: read.append((n, a - t)); write.append((b - a) / PARTS)
    r.close(); s, slope = line(*np.array(read).T); return dict(start=round(max(0.0, float(s)), 4), read=round(1 / float(slope) if slope > 1e-9 else float(np.median([n / t for n, t in read])), 2), write=round(float(np.median(write)), 5))


def advice(speeds: dict, note: float, waits=WAITS) -> list[tuple]:
    """for every waiting time: model and number of notes that the rule takes for a question of mean length (None: no file has time for a note)"""
    t = P.Table({p: [0] for p in P.PLANS}, {k: np.array([REST + k * note]) for k in P.NOTES}, speeds, np.array(waits, float)); who = t.largest_with(P.FOUR)[1][0]
    return [(w, P.MODELS[j], int(t.notes[P.MODELS[j]][0, i])) if j >= 0 else (w, None, 0) for i, (w, j) in enumerate(zip(waits, who))]


def main() -> None:
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q.add_argument("folder"); q.add_argument("--threads", type=int, default=os.cpu_count() or 4); q.add_argument("--note", type=float, default=42); a = q.parse_args(); os.makedirs(a.folder, exist_ok=True); V = {}
    for m in P.MODELS: V[m] = {**measure(fetch(a.folder, m), a.threads), "written": WRITTEN[m]}; print(f"{m}: reads {V[m]['read']:.0f} tokens per second, writes {1 / V[m]['write']:.0f} per second", flush=True)
    json.dump(dict(machine=platform.processor() or platform.machine(), system=platform.system(), threads=a.threads, speeds=V), open(os.path.join(a.folder, "speeds.json"), "w"), indent=1); print(f"\nThe rule of four, notes of {a.note:.0f} tokens:")
    for w, m, k in advice(V, a.note): print(f"  {w:>4g} seconds: " + (f"{m} with {k} note{'s' if k > 1 else ''}" if m else "no file has time for a note"))
    print("\n".join(f"{m} has time for four notes from {float(P.seconds(REST + P.FOUR * a.note, V[m])):.1f} seconds on." for m in P.MODELS[1:]))


if __name__ == "__main__": main()
