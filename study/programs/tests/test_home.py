"""The program for a computer at home: its advice against plain loops, and a real measurement on a small random model (path in TINY; without it only the advice is tested)."""
import json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import home as H, plans as P


def plain(speeds, note, wait):
    can = {m: max([k for k in ks if speeds[m]["start"] + (H.REST + k * note) / speeds[m]["read"] + speeds[m]["written"] * speeds[m]["write"] <= wait], default=0) for m, ks in P.GRID.items()}
    for m in ("4B", "1.7B", "0.6B"):
        if can[m] >= 4: return wait, m, can[m]
    top = max(can.values()); return next((wait, m, can[m]) for m in ("4B", "1.7B", "0.6B") if can[m] == top) if top else (wait, None, 0)


def test_advice():
    r = random.Random(5)
    for _ in range(300):
        f = r.uniform(.1, 5); V = {m: dict(start=r.uniform(0, .3), read=f * v * r.uniform(.7, 1.3), write=r.uniform(.02, .2) / f, written=H.WRITTEN[m]) for m, v in (("0.6B", 180), ("1.7B", 100), ("4B", 38))}; note = r.uniform(10, 200)
        assert H.advice(V, note) == [plain(V, note, w) for w in H.WAITS]


def test_study():
    """with the speeds of the study the three files follow each other, and the limits are those of the paper"""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "results", "seal.json")
    if not os.path.exists(p): return print("(no file of the study here, not tested)")
    a = {w: (m, k) for w, m, k in H.advice(json.load(open(p))["speeds"], 42)}; assert (a[1], a[2], a[3], a[5], a[7], a[15]) == ((None, 0), ("0.6B", 4), ("1.7B", 4), ("1.7B", 8), ("4B", 4), ("4B", 8)), a


def test_measure():
    if not os.environ.get("TINY"): return print("(no small model named, not measured)")
    v = H.measure(os.environ["TINY"], 2, (20, 40, 80), 2); assert v["read"] > 0 and v["write"] > 0 and v["start"] >= 0, v


for f in (test_advice, test_study, test_measure): f(); print("PASS", f.__name__)
