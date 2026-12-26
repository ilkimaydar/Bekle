"""Notes, search, filter and scoring: small cases with known answers, and (if the older tested modules are at hand) equality with them on random data."""
import collections, datetime as dt, importlib.util, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import notes as N, sources as S


def fake_longmemeval(n=40, seed=1):
    """made-up histories in the form of the file, answers planted"""
    r = random.Random(seed); W = "bike trip Paris coffee market garden violin lesson train ticket camera lens museum photo dinner recipe friend party movie chapter novel record jogging river bridge doctor visit cousin laptop phone cover shelf plant window paint".split(); out = []
    for i in range(n):
        S_, D = [], []; m = r.choice((1, 2, 3)); hit = r.sample(range(12), m); same = r.random() < .3
        for s in range(12):
            turns = []
            for t in range(r.randint(1, 4)): turns.append({"role": "user", "content": " ".join(r.choices(W, k=r.randint(4, 30))) + "."}); turns.append({"role": "assistant", "content": "I see."})
            S_.append(turns); D.append(f"2023/05/{10 + s:02d} (Mon) {r.randint(8, 20):02d}:15")
        num = r.randint(3, 90)
        for h in ([hit[0]] * m if same else hit): S_[h].insert(0, {"role": "user", "content": f"My cousin Vera now has {num} violin records in her garden shelf.", "has_answer": True})
        out.append({"question_id": f"q{i}", "question_type": r.choice(S.LME_TYPES), "question": "How many violin records does my cousin Vera have?", "answer": r.choice((num, f"{num} records")), "question_date": "2023/06/01 (Thu) 10:00", "haystack_dates": D, "haystack_sessions": S_})
    return out


def fake_rumba():
    say = lambda *t: [z for u in t for z in ({"role": "user", "message": u}, {"role": "assistant", "message": "Noted, 77 of them."})]      # noqa: E731
    conv = [{"session_idx": i + 1, "session_datetime": f"2024-03-{i + 1:02d}T10:00:00Z", "conversation": c} for i, c in enumerate([say("I live in an apartment in Oslo.", "I like tea."), say("I bought 14 red chairs."), say("We moved to a house in Bergen."), say("My sister Ann plays chess."), say("My brother Leo plays golf.")])]
    q = lambda i, c, ask, ans, ev, date="2024-03-10T09:00:00Z", d=0, u="u7": {"id": i, "category": c, "question": ask, "answer": ans, "evidence": ev, "question_date": date, "conversation_idx": d, "conversation": conv, "user_id": u}      # noqa: E731
    return [q(1, "SingleFact", "How many chairs did I buy?", "14", [2]), q(2, "SingleFact", "How many cups?", "77", [2]), q(3, "UpdatingInfo, x", "Where do I live?", "a house in Bergen", [1, 3]), q(4, "UpdatingInfo", "Where do I live?", "a castle", "[1, 3]"),
            q(5, "MultiFact", "Which games do my sister and brother play?", "chess and golf", [4, 5]), q(6, "DeleteInfo", "Where?", "none", [1]), q(7, "Abstention", "Who?", "none", []), q(8, "AsstQuery", "What did you say?", "77 of them", [2]),
            q(9, "MultiFact", "What?", "one two three four five six seven eight nine words", [4, 5]), q(10, "SingleFact", "How many chairs did I buy?", "14", [2], "2024-03-01T23:00:00Z"), q(11, "SingleFact", "Which drink?", "tea", [1], d=1, u="u9"), q(12, "StaticUser, AsstQuery", "What did you say of tea?", "tea", [1]), q(13, "Comparison", "Is she older?", "Yes, by two years", [4, 5])]


def test_loader_and_ranks():
    X = [N.search(x) for x in S.longmemeval(fake_longmemeval(), collections.Counter())]; assert len(X) == 40
    for x in X:
        assert sorted(x["order"]) == list(range(len(x["notes"]))); r = N.rank_by_notes(x); assert all(i in x["order"][:r] for i in x["need"]) and not all(i in x["order"][:r - 1] for i in x["need"]); assert N.rank_by_days(x) <= r
        assert N.kind(x) == ("one-day" if len({x["notes"][i]["session"] for i in x["need"]}) == 1 else "several-day")
        for k in (1, 2, 4, 8, 16): b = N.best(x, k); assert len(b) == min(k, len(x["notes"])) and b == sorted(b, key=lambda n: n["at"]) and {id(n) for n in b} == {id(x["notes"][i]) for i in x["order"][:k]}
        w = N.with_needed(x, 3); assert len(w) == 3 and all(x["notes"][i] in w for i in x["need"])


def test_rumba_and_filter():
    log = collections.Counter(); X = S.rumba(fake_rumba(), log); assert len(X) == 13 and [x["person"] for x in X] == [0] * 10 + [1, 0, 0] and [x["writer"] for x in X] == [0] * 10 + [1, 0, 0]
    assert len(X[0]["notes"]) == 6 and len(X[9]["notes"]) == 2                                   # user turns only, and nothing written after the question
    K = N.closed_filter(X, log); assert [x["id"] for x in K] == ["1", "3", "5", "11"], [x["id"] for x in K]
    assert [N.kind(x) for x in K] == ["one-day", "several-day", "several-day", "one-day"]          # 2: the number stands only in the reply; 4: not in the newest day; 10: its day comes later than the question
    assert [N.rank_by_days(N.search(x)) for x in K][0] == 1
    twice = [dict(x, id=1) if i in (0, 10) else x for i, x in enumerate(fake_rumba())]; Y = S.rumba(twice, collections.Counter()); assert len({x['id'] for x in Y}) == 13 and Y[10]['id'] == '1-1'


def test_right():
    for g, a, want in (("three", "3", True), ("$1,200", "1200 dollars", True), ("55-inch", "a 55 inch set", True), ("27 minutes and 45 seconds", "26 minutes and 30 seconds", False), ("University of California, Los Angeles (UCLA)", "UCLA.", True),
                       ("7 days (or 8 days including the last day)", "8", True), ("5 (approximately)", "approximately 9", False), ("The Glass Menagerie", "It was The Glass Menagerie", True), ("Samsung Galaxy S22", "Dell XPS 13", False),
                       ("Target", "I don't know.", False), ("red or blue shirts", "blue shirts", True), ("5-2", "3-2", False)):
        assert N.right(g, a) is want, (g, a)
    assert N.first_line("\n 3-2 \n\nExplanation: 5-2") == "3-2" and N.first_line("") == "" and all(map(N.refusal, ("I don't know.", "It is not mentioned in the notes", "Not specified.", "The notes do not say it.", "There is no information.", "I do not have that."))) and not any(map(N.refusal, ("no, a cat", "a necklace and a set that is not specified", "Nothing", "I didn't go there", "It is Peter")))
    assert N.yes_or_no("Yes, twice") and N.yes_or_no("no") and not N.yes_or_no("Norway") and not N.yes_or_no("yesterday") and N.can_be_scored("4") and not N.can_be_scored("it") and not N.can_be_scored("one two three four five six seven eight nine")


def test_draw():
    X = [dict(id=str(i), set="t", days=["1"] if i % 3 else ["1", "2"]) for i in range(60)]; D = N.drawn(X, "s"); E = N.drawn(X[::-1], "s"); assert [x["id"] for x in D["one-day"]] == [x["id"] for x in E["one-day"]] and len(D["several-day"]) == 20 and [x["id"] for x in D["one-day"]] != [x["id"] for x in N.drawn(X, "u")["one-day"]]


def test_objects():
    """a list and lines, small blocks, a kept copy, a wrong checksum"""
    import hashlib, json, tempfile
    D = tempfile.mkdtemp(dir=os.environ.get("SCRATCH")); X = [{"a": i, "t": "\u00e9 [}] " * i} for i in range(40)]
    for form in (json.dumps(X, ensure_ascii=False), "\n".join(json.dumps(x) for x in X)):
        b = form.encode(); p = os.path.join(D, "f"); open(p, "wb").write(b); S.SOURCES["made"] = ("file://" + p, len(b), hashlib.sha256(b).hexdigest(), "none")
        assert list(S.objects("made", block=97)) == X and list(S.objects("made", D, 97)) == X and open(os.path.join(D, "made"), "rb").read() == b and list(S.objects("made", os.path.join(D, "new", form[:1].replace("{", "l").replace("[", "j")))) == X; os.remove(p); assert list(S.objects("made", D, 50)) == X; os.remove(os.path.join(D, "made")); open(p, "wb").write(b[:-1] + b" ")
        try: list(S.objects("made", D)); raise SystemExit("a wrong file was accepted")
        except ValueError: assert not os.path.exists(os.path.join(D, "made"))


def test_equal_to_older_modules():
    old = os.environ.get("OLDER")
    if not old: print("   (older modules not named, equality not tested)"); return
    sys.path.insert(0, old); import loaders as L, seconds as O      # noqa: E401
    raw = fake_longmemeval(60, 5); A, B = [N.search(x) for x in S.longmemeval(raw, collections.Counter())], O.questions(raw, collections.Counter()); assert [x["id"] for x in A] == [x["id"] for x in B]
    for a, b in zip(A, B):
        assert [n["text"] for n in (a["notes"][i] for i in a["order"])][:60] == [n["text"] for n in b["notes"]] and N.rank_by_notes(a) == max(b["ranks"])
        for k in (3, 12): assert N.HEAD + N.tail(a, N.with_needed(a, k)) == O.HEAD + O.prompt(b, O.shown(b, k)) + O.CLOSE
        assert N.right(a["gold"], f"about {a['gold']} of them") and O.right(b["gold"], f"about {b['gold']} of them")
    r = random.Random(3); W = "one twice 3 3,500 12:30 running houses quickly the London (LA) or it's café 7.5 fifth New days flies".split()
    for _ in range(4000):
        t, g = " ".join(r.choices(W, k=r.randint(1, 9))), " ".join(r.choices(W, k=r.randint(1, 5))); assert N.words(t) == L.tokens(t) and N.numbers(t) == L.numbers(t) and N.content(t) == L.content_words(t)
        if "(" not in g and " or" not in " " + g: assert N.share(g, t) == L.gold_share(g, t), (g, t)
    # the two parsers of the closed collections: same questions, days and notes
    raw = fake_rumba(); P = L.parse_rumba(raw); mine = S.rumba(raw, collections.Counter()); D = {d["did"]: d for d in P["dialogues"]}
    for q, x in zip(P["questions"], mine):
        assert (q["qid"], q["text"], q["gold"], q["qtype"]) == (int(x["id"]) if isinstance(q["qid"], int) else x["id"], x["ask"], x["gold"], x["type"])
    say = lambda i, t: {"dia_id": i, "speaker": "Ann", "text": t}      # noqa: E731
    c = [{"sample_id": "conv-1", "conversation": {"session_1_date_time": "1:56 pm on 8 May, 2023", "session_1": [say("D1:1", "I like tea"), say("D1:2", "and jazz")], "session_2_date_time": "9:05 am on 9 May, 2023", "session_2": [say("D2:1", "I moved to Oslo")]},
          "qa": [dict(question="Where?", answer="Oslo", evidence=["D2:1"], category=4), dict(question="Both?", answer="tea and Oslo", evidence=["D1:1; D2:1"], category=1), dict(question="No?", adversarial_answer="x", evidence=["D1:2"], category=5), dict(question="Bad?", answer="y", evidence=["D1:2"], category=4)]}]
    X, q = S.locomo(c, [{"question_id": "locomo_0_qa3", "error_type": "z"}], collections.Counter()), L.parse_locomo(c)["questions"]
    assert [x["id"] for x in X] == ["conv-1_q0", "conv-1_q1"] and [x["gold"] for x in X] == [q[0]["gold"], q[1]["gold"]] and [len(x["need"]) for x in X] == [1, 2] and [N.kind(x) for x in X] == ["one-day", "several-day"]


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); print("PASS", k)
