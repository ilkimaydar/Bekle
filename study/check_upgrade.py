"""Runs the counts of plans/LATER_COUNTS.md again from the stored rows and compares every value with the stored file, one line for each file, PASS or FAIL.
usage: python check_upgrade.py      a few minutes; needs numpy and scipy; writes nothing into this folder
Not compared: the two timings (seconds of the run, microseconds per choice), which depend on the machine."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")
NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def differences(a, b) -> int:
    """values that differ by more than the fourth decimal"""
    if isinstance(a, dict):
        if not isinstance(b, dict) or set(a) != set(b):
            return 1
        return sum(differences(a[k], b[k]) for k in a if k != "seconds of this run" and not k.startswith("microseconds"))
    if isinstance(a, list):
        return 1 if not isinstance(b, list) or len(a) != len(b) else sum(map(differences, a, b))
    if isinstance(a, float):
        return int(abs(a - float(b)) > 2e-4)
    return int(a != b)


def lines_differ(a: str, b: str) -> bool:
    """two printed outputs: the same words, and numbers that agree to the fourth decimal (older numpy prints np.float64 without its name)"""
    a, b = (re.sub(r"np\.float64\(([^)]*)\)", r"\1", x) for x in (a, b))
    x, y = NUMBER.findall(a), NUMBER.findall(b)
    return NUMBER.sub("#", a) != NUMBER.sub("#", b) or len(x) != len(y) or any(abs(float(i) - float(j)) > 2e-4 for i, j in zip(x, y))


def run(*cmd) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", *cmd], cwd=HERE, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))


def main() -> int:
    good = []

    def check(name, ok, more=""):
        good.append(bool(ok))
        print("PASS" if ok else "FAIL", name, more, flush=True)

    def read(folder, name):
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            return f.read()

    with tempfile.TemporaryDirectory() as out:
        for program, files in (("upgrade", ["upgrade.json", "e3_leads_own.csv", "e3_leads_common.csv"]), ("upgrade_e4", ["upgrade_e4.json"]),
                               ("late_cost", ["late_cost.json"]), ("late_margins", ["late_margins.json"])):
            r = run(f"added_later/{program}.py", out)
            for name in files:
                if r.returncode:
                    check(name, False, r.stderr[-700:])
                elif name.endswith(".json"):
                    n = differences(json.loads(read(RESULTS, name)), json.loads(read(out, name)))
                    check(name, n == 0, f"{n} values differ" if n else "")
                else:
                    check(name, not lines_differ(read(RESULTS, name), read(out, name)))
        for program in ("upgrade_second", "upgrade_second_splits"):
            r = run(f"second_program/{program}.py")
            ok = r.returncode == 0 and "| DIFFERENT: 0" in r.stdout and not lines_differ(read(RESULTS, program + ".txt"), r.stdout)
            check(f"second program: {program}", ok, "" if ok else r.stdout[-300:] + r.stderr[-700:])
    print(f"{sum(good)} of {len(good)} checks passed")
    return 0 if all(good) else 1


if __name__ == "__main__":
    sys.exit(main())
