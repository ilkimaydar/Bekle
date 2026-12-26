"""The reader on a small random model (path in TINY): side by side and alone must give the same answers, the first-line rule must hold, a stored state must go on where it stopped."""
import os, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import notes as N
from reader import Reader, groups

path = os.environ.get("TINY")
if not path: print("(no small model named, nothing tested)"); sys.exit()
r = Reader(path, cells=4096, sequences=12, threads=2); H = r.tok(N.HEAD); T = [r.tok(f"[2024-01-{i + 1:02d}] note number {i} about the garden {'and more ' * (7 * i)}\n\nQuestion: which?" + N.CLOSE) for i in range(9)]


def test_words():
    t = r.tok("I bought 14 chairs.\nThen we left."); assert b"".join(map(r.piece, t)).decode() == "I bought 14 chairs.\nThen we left."; v = Reader(path, words_only=True); assert v.tok("I bought 14 chairs.\nThen we left.") == t; v.close(); print("   word parts of the instruction", len(H))


def test_side_by_side():
    r.start(H); alone = [r.answers([t])[0] for t in T]; many = r.answers(T); back = r.answers(T[::-1])[::-1]; assert [a["text"] for a in alone] == [a["text"] for a in many] == [a["text"] for a in back] and [a["parts"] for a in alone] == [a["parts"] for a in many]
    again = r.answers(T); assert again == many


def test_first_line():
    """plain loop: the whole prompt read alone, tokens taken one by one"""
    r.start(H); got = r.answers(T, 25)
    for t, a in zip(T, got):
        r.clear(); x = H + t; z = r.feed([(v, i, 0, i == len(x) - 1) for i, v in enumerate(x)])[0]; raw, n = b"", 0
        while n < 25:
            k = int(np.argmax(z))
            if r.ends(k) or b"\n" in (raw + r.piece(k)).lstrip(): raw = (raw if r.ends(k) else raw + r.piece(k)).lstrip().split(b"\n")[0]; break
            raw += r.piece(k); n += 1; z = r.feed([(k, len(x) + n - 1, 0, True)])[0]
        assert a["text"] == raw.decode("utf-8", "replace").strip() and a["parts"] == n and a["cut"] == (n == 25), (a, raw, n)


def test_state():
    r.start(H); x = T[8]; r.fork(0, 1); r.feed([(v, len(H) + i, 1, i == len(x) - 1) for i, v in enumerate(x)]); p = tempfile.mktemp(dir=os.environ.get("SCRATCH")); b = r.save(p, 1, H + x); assert b > 0
    q = r.tok(" And the second question?" + N.CLOSE); z = r.feed([(v, len(H) + len(x) + i, 1, i == len(q) - 1) for i, v in enumerate(q)])[1]; r.clear(); assert r.load(p, 2, 4096) == H + x
    y = r.feed([(v, len(H) + len(x) + i, 2, i == len(q) - 1) for i, v in enumerate(q)])[2]; assert np.abs(y - z).max() < 1e-3 * np.abs(z).max(); print("   bytes of a stored state per word part", round(os.path.getsize(p) / len(H + x))); os.remove(p)


def test_groups(): assert groups([5, 5, 5, 20, 1], 12, 9) == [[0, 1], [2], [3], [4]] and groups([1] * 5, 100, 2) == [[0, 1], [2, 3], [4]] and groups([], 5, 5) == []


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); print("PASS", k)
