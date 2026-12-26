"""The lists for the blind readers and the merging of their verdicts."""
import csv, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import doubtful as B, evaluate as E, notes as N, plans as P, test_evaluate as T

if __name__ == "__main__":
    D = tempfile.mkdtemp(dir=os.environ.get("SCRATCH")); T.study(D + "/a", 60, T.A_, 7); o = D + "/j"; n = B.lists(o, [D + "/a"]); r = [list(csv.DictReader(open(f"{o}/reader_{i}.csv"))) for i in (1, 2)]; key = {z["number"]: z for z in csv.DictReader(open(o + "/key.csv"))}
    assert len(r[0]) == len(r[1]) == n["called_wrong_and_asked"] + n["called_right_and_asked"] and [z["number"] for z in r[0]] != [z["number"] for z in r[1]] and set(r[0][0]) == {"number", "question", "published answer", "given answer"} and not any(N.refusal(z["given answer"]) for z in r[0])
    for i in (1, 2):                                                      # reader 1 follows the rule but turns two verdicts, reader 2 turns one of them too
        turn = {"1", "2"} if i == 1 else {"1"}; open(f"{o}/reader_{i}_done.csv", "w").write("number,right\n" + "\n".join(f"{z['number']},{int(key[z['number']]['by the rule']) ^ (z['number'] in turn)}" for z in r[i - 1]))
    assert B.merge(o) == {"differ": 1} and [z["number"] for z in csv.DictReader(open(o + "/differ.csv"))] == ["2"]; open(o + "/differ_done.csv", "w").write(f"number,right\n2,{key['2']['by the rule']}\n"); m = B.merge(o); assert m["called_wrong_but_right"][0] + m["called_right_but_wrong"][0] == 1
    Q, A = E.load([D + "/a"]); v = {(z["question"], z["answer"]): float(z["right"]) for z in csv.DictReader(open(o + "/verdicts.csv"))}; rule, final = E.judge(Q, A, v); assert sum(abs(rule[p] - final[p]).sum() for p in P.PLANS) >= 1; print("PASS lists, merging, use of the verdicts", m)
