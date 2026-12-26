#!/usr/bin/env python3
"""Checks the software: self test, tests with plain loops, all numbers again from the stored rows, what was counted after the test, the study's own tests, tables and figures. About two minutes."""
import filecmp
import importlib
import json
import os
import pkgutil
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
DONE = []


def check(name, good, more=""):
    DONE.append(bool(good))
    print(f"{'PASS' if good else 'FAIL'}  {name} {more}", flush=True)


def run(*cmd, cwd=ROOT, **more):
    return subprocess.run([sys.executable, "-B", *cmd], cwd=cwd, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", **more))


def text(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def last(r):
    return (r.stdout.strip().split("\n") or [""])[-1] + (r.stdout[-900:] + r.stderr[-700:] if r.returncode else "")


def close(a, b):
    if isinstance(a, dict):
        return isinstance(b, dict) and set(a) == set(b) and all(close(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(map(close, a, b))
    return a == b if isinstance(a, (str, bool, type(None))) else abs(float(a) - float(b)) <= 1.1e-6


def main():
    r = run("-m", "bekle.selftest")
    check("self test", r.returncode == 0, last(r))
    r = run("-m", "pytest", "-q", "-p", "no:cacheprovider", "tests")
    check("the package against its definition in plain loops, on speeds and notes that hypothesis draws", r.returncode == 0, last(r))
    r = run("sync_metadata.py", "--check")
    check("name, author, version and addresses are the same in all files", r.returncode == 0, last(r))
    import bekle as package
    names = [m.name for m in pkgutil.walk_packages(package.__path__, "bekle.") if not m.name.endswith(("selftest", "__main__"))]
    check("every module of the package can be loaded", all(importlib.import_module(n) for n in names), f"{len(names)} modules")
    r = run("recount_from_rows.py", "--quiet", cwd=os.path.join(ROOT, "study"))
    check("our numbers again from the stored rows", r.returncode == 0, last(r))
    here, there = json.loads(text("bekle", "models.json")), json.loads(text("study", "programs", "models.json"))
    seal = json.loads(text("study", "results", "seal.json"))
    check("files, speeds and answers in the package are those of the study", all(here[m] == there[m] for m in here) and seal["speeds"] == package.Machine.study().speeds
          and [x.split(",")[6:] for x in text("bekle", "answers.csv").split("\n")[1:]] == [x.split(",")[1:] for x in text("study", "results", "rows", "test_right.csv").split("\n")[1:]], f"{len(here)} files, 448 questions")
    for t in ("notes", "plans", "evaluate", "seal", "doubtful", "home"):
        r = run(f"tests/test_{t}.py", cwd=os.path.join(ROOT, "study", "programs"))
        check(f"programs of the experiments on made-up data: {t}", r.returncode == 0, last(r)[:300])
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree(os.path.join(ROOT, "study"), os.path.join(d, "study"))
        for name, what in (("after", "ranges, single waits, machines, refusals"), ("cost", "costs of a wrong answer, a minimum of two or three notes"), ("third", "a third note by estimate, fewer independent conversations, answers by the clock")):
            r = run(f"added_later/{name}.py", cwd=os.path.join(d, "study"))
            kept = json.loads(text("study", "results", name + ".json"))
            same = r.returncode == 0 and close(json.load(open(os.path.join(d, "study", "results", name + ".json"), encoding="utf-8")), kept)
            check(f"what was counted after the test, once more: {what}", same, f"{len(kept)} entries" if same else last(r))
            r = run(f"second_program/{name}_second.py", cwd=os.path.join(ROOT, "study"))
            check(f"the same by the second program: {what}", r.returncode == 0, last(r))
        r = run("tables_from_results.py", os.path.join(d, "t"), cwd=os.path.join(ROOT, "study"))
        files = sorted(f for f in os.listdir(os.path.join(d, "t")) if f.endswith(".csv"))
        off = [f for f in files if not filecmp.cmp(os.path.join(d, "t", f), os.path.join(ROOT, "results_bekle", "tables", f), shallow=False)]
        check("tables made again equal the stored ones", r.returncode == 0 and files == sorted(t["source"] for t in json.loads(text("results_bekle", "tables", "tables.json"))) and not off, f"{len(files)} tables {off or ''}")
        r = run("export_bekle_tables.py", "--out", d)
        check("printed tables equal the stored ones", r.returncode == 0 and text("results_bekle", "tables", "tables.md") == open(os.path.join(d, "tables.md"), encoding="utf-8").read(), last(r))
        r = run("plot_bekle_figures.py", "--out", d)
        check("figures", r.returncode == 0 and all(os.path.getsize(os.path.join(d, f)) > 20000 for f in ("map.png", "cost.png")), last(r))
    print(f"{sum(DONE)} of {len(DONE)} checks passed")
    return 0 if all(DONE) else 1


if __name__ == "__main__":
    sys.exit(main())
