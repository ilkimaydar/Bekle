"""The whole chain on made-up data and a small random model (path in TINY): development, closed blocks, a stop in the middle and its continuation."""
import json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import test_notes as F
if not os.environ.get("TINY"): print("(no small model named, nothing tested)"); sys.exit()


def rumba_like(n):
    """made-up closed collection: n one-day and n several-day questions of 12 writers"""
    import random
    r = random.Random(8); out = []
    for d in range(12):
        pets = [(f"cat number {i}", r.randint(20, 99)) for i in range(n // 6)]
        conv = [{"session_idx": i + 1, "session_datetime": f"2024-03-{i + 1:02d}T10:00:00", "conversation": [{"role": "user", "message": f"My {p} weighs {w} units and sleeps near the door."}, {"role": "assistant", "message": "Good."}, {"role": "user", "message": " ".join(r.choices("rain sun wind sea hill road song bread milk lamp".split(), k=r.randint(3, 40)))}]} for i, (p, w) in enumerate(pets)]
        for i, (p, w) in enumerate(pets):
            j = (i + 1) % len(pets); a = dict(category="StaticUser", question=f"How much does {p} weigh?", answer=str(w), evidence=[i + 1]); b = dict(category="Arithmetic", question=f"How much do {p} and {pets[j][0]} weigh together?", answer=str(w + pets[j][1]), evidence=[i + 1, j + 1])
            for t, q in (("a", a), ("b", b)): out.append(dict(q, id=f"{d}{t}{i}", question_date="2024-04-01T00:00:00", conversation_idx=d, conversation=conv, user_id=f"w{d}"))
    return out


def run(D, *args, done=None):
    for f in ("out", "done.jsonl"): p = os.path.join(D, f); shutil.rmtree(p, ignore_errors=True) if f == "out" else os.path.exists(p) and os.remove(p)
    if done: open(os.path.join(D, "done.jsonl"), "w").writelines(done)
    p = subprocess.run([sys.executable, "-B", *args], cwd=D, env=dict(os.environ, STUB=D), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True); assert p.returncode == 0, p.stderr[-1500:]
    return p.stdout, [l for l in open(os.path.join(D, "out", "answers.jsonl"))], json.load(open(os.path.join(D, "out", "questions.json"))), json.load(open(os.path.join(D, "out", "log.json")))


if __name__ == "__main__":
    D = tempfile.mkdtemp(dir=os.environ.get("SCRATCH"))
    for f in os.listdir(os.path.join(HERE, "..")):
        if f.endswith((".py", ".json")): shutil.copy(os.path.join(HERE, "..", f), D)
    os.symlink(os.path.abspath(os.environ["TINY"]), os.path.join(D, "tiny.gguf")); json.dump(F.fake_longmemeval(70, 9), open(os.path.join(D, "longmemeval.json"), "w")); json.dump(rumba_like(24), open(os.path.join(D, "rumba.json"), "w"))
    json.dump([f"q{i}" for i in range(0, 30, 2)], open(os.path.join(D, "pilot_questions.json"), "w"))
    s, A, Q, L = run(D, "read.py", "curve", "30"); assert L["complete"] and len(Q) == 20 and len(A) == 3 * 20 + 2 * 6 and s.count("PACK") >= 5 and {x["kind"] for x in Q} == {"one-day", "several-day"} and sum(x["kind"] == "one-day" for x in Q) == 10; print("PASS curve", L["spent"])
    seen = []
    for b in (1, 2): s, A, Q, L = run(D, "read.py", "plans", "30", str(b)); assert L["complete"] and len(Q) == 3 and len(A) == 3 * 13 and not {x["id"] for x in Q} & set(json.load(open(os.path.join(D, "pilot_questions.json")))); seen += [x["id"] for x in Q]
    assert len(set(seen)) == 6; print("PASS plans")
    s, A, Q, L = run(D, "read.py", "closed", "30", "1"); assert L["complete"] and len(Q) == 5 and sum(x["kind"] == "one-day" for x in Q) == 2 and len(A) == 5 * 13 and {len(set(json.loads(a)["k"] for a in A if json.loads(a)["m"] == m)) for m in ("0.6B", "4B")} == {4}; print("PASS closed block")
    _, B, _, M = run(D, "read.py", "closed", "30", "1", done=A[:30]); assert M["complete"] and sorted(A[:30] + B) == sorted(A); print("PASS continuation: 30 stored answers were not read again, the rest is equal")
    s, B, _, M = run(D, "read.py", "closed", "0.02", "1"); assert not M["complete"] and len(B) < len(A) and set(B) <= set(A); print("PASS stop by the clock after", len(B), "answers"); s, B, Q2, M = run(D, "read.py", "closed", "30", "2"); assert not {x["id"] for x in Q2} & {x["id"] for x in Q}; print("PASS second block has other questions")
    # packed text can be put together again
    import base64, lzma
    got = [l for line in s.splitlines() if line.startswith("PACK") for l in lzma.decompress(base64.b64decode(line.split()[-1])).decode().splitlines()]; assert got == [b.rstrip("\n") for b in B]; print("PASS packed answers equal the stored ones")
    env = dict(os.environ, STUB=D); C = {}
    for w in ("development", "closed", "ranks"): p = subprocess.run([sys.executable, "-B", "count.py", w], cwd=D, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True); assert p.returncode == 0, p.stderr[-1500:]; C[w] = json.load(open(os.path.join(D, "out", "result.json")))
    assert C["closed"]["stay"] == {"one-day": 48, "several-day": 48} and C["closed"]["writers (values of the field user_id)"]["all"] == 12 and "cat" not in json.dumps({k: v for k, v in C["closed"].items() if k != "code"}) and C["ranks"]["questions"] == C["closed"]["stay"]; print("PASS counts, numbers only")
    os.environ.pop("STUB", None); q = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.argv = ['read.py', 'closed', '1', '1']; import read; read.tasks({})"], cwd=D, env={k: v for k, v in os.environ.items()}, stderr=subprocess.PIPE, text=True); assert "stays closed until the seal" in q.stderr; print("PASS the closed collection does not open without the seal"); shutil.rmtree(D)
