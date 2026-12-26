"""python -m bekle: which model with how many notes, for every wait.

python -m bekle                                 on the server of the study
python -m bekle --read 90 50 19                 on your computer: tokens per second that it reads with the files 0.6B, 1.7B and 4B
python -m bekle --speeds models/speeds.json     the same with a measured file
python -m bekle measure models [--threads 4]    fetches the three files into the folder (4.2 GB), measures about five minutes, prints the table"""
from __future__ import annotations

import argparse
import sys

from .core import KINDS, NOTE, WAYS, Machine

WAITS = (1, 1.5, 2, 3, 4, 5, 7, 10, 15, 20, 30, 45, 60)


def table(m: Machine, note: float, waits=WAITS) -> str:
    out = [f"{'wait':>6}  {'the rule takes':22s} {'seconds':>7}   right answers in the study, percent ({KINDS[1]} | {KINDS[0]} questions)", f"{'':>6}  {'':22s} {'':>7}   " + "  ".join(f"{w:>13s}" for w in WAYS)]
    for w in waits:
        p, e = m.plan(w, note), m.expected(w)
        said = f"{p.model} with {p.notes} note{'s' if p.notes > 1 else ''}" if p else "no time for a note"
        out.append(f"{w:>5g}s  {said:22s} {f'{p.seconds:.1f}' if p else '-':>7}   " + "  ".join(f"{e[x].several_day:5.0f} | {e[x].one_day:3.0f}  " for x in WAYS))
    return "\n".join(out)


def main() -> int:
    a = argparse.ArgumentParser(prog="python -m bekle", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("what", nargs="*", help="measure FOLDER")
    a.add_argument("--read", nargs=3, type=float, metavar=("S", "M", "L"), help="tokens read per second with the three files")
    a.add_argument("--speeds", help="a file written by measure")
    a.add_argument("--wait", type=float, nargs="+", help="only these waits, in seconds")
    a.add_argument("--note", type=float, default=NOTE, help=f"mean length of your notes in tokens (default {NOTE:g})")
    a.add_argument("--threads", type=int)
    a = a.parse_args()
    if a.what and (a.what[0] != "measure" or len(a.what) != 2):
        print("say: python -m bekle measure FOLDER", file=sys.stderr)
        return 2
    m = Machine.measure(a.what[1], a.threads) if a.what else Machine.load(a.speeds) if a.speeds else Machine(dict(zip(("0.6B", "1.7B", "4B"), a.read))) if a.read else Machine.study()
    print(f"{m.name or 'your computer'}: reads " + ", ".join(f"{v['read']:.0f}" for v in m.speeds.values()) + f" tokens per second with {', '.join(m.models)}; notes of {a.note:.0f} tokens")
    print(table(m, a.note, a.wait or WAITS))
    print("time for four notes: " + ", ".join(f"{k} from {s:.1f} s" for k, s in m.limits(a.note).items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
