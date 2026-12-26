"""The three public collections: download with size and checksum, and one common form for their questions.

A question is a dict:  id, set, type (RUMBA also: types, a question can have several), ask (the question), gold (the published answer), today (day of the question, or None),
  person (number of the dialogue), writer (number of the person who wrote it, if the source tells), notes (its history),
  need (positions in notes that hold the answer, where the source names them, else None), days (sessions that hold it), newest (only the last of these days counts).
A note is one turn of the user: day (YYYY-MM-DD), at (sortable time), session, text (cut at 200 words), long (was it cut?)."""
from __future__ import annotations
import ast, codecs, collections, datetime as dt, hashlib, http.client, json, os, re, time, urllib.error, urllib.request

HF, GH = "https://huggingface.co/datasets/", "https://raw.githubusercontent.com/"
SOURCES = {      # name: (address with a fixed revision, bytes, SHA-256, licence)
    "longmemeval_s": (HF + "xiaowu0162/longmemeval-cleaned/resolve/98d7416c24c778c2fee6e6f3006e7a073259d48f/longmemeval_s_cleaned.json",
                      277383467, "d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442", "MIT"),
    "rumba_en": (HF + "ai-forever/RUMBA/resolve/d0480d86d4ef20701d8538dd3d50528ee065ab63/rumba-en.jsonl",
                 538820093, "909651a69ba4a2a9aec584371ebe7098126533e0f6c2ac552642b04cd465ac28", "MIT"),
    "locomo": (GH + "snap-research/locomo/cbfbc1dba6bc53d00625212a0f22d55ffee7c1fc/data/locomo10.json",
               2805274, "79fa87e90f04081343b8c8debecb80a9a6842b76a7aa537dc9fdf651ea698ff4", "CC BY-NC 4.0"),
    "locomo_errors": (GH + "dial481/locomo-audit/ded8d0f08903d72b5a5eeda4fee5ced76126e7bc/errors.json",
                      150552, "f298ef46263fada20688a1d672be37d4f488c6da3b19343eea55ae5c1b5fe55e", "CC BY-NC 4.0"),
}
MOST_WORDS = 200                                                         # of a note; longer ones (pasted texts) are cut there, before the search and before reading
AGENT = {"User-Agent": "python-urllib (research data loader)"}


def objects(name: str, folder: str | None = None, block: int = 1 << 23):
    """Yields the objects of a file (a JSON list, or one object per line) one by one. A broken connection goes on at the same byte.
    Size and checksum are compared at the end: a wrong file raises an error there. folder: keeps the file there for the next program on this machine, and reads it from there."""
    if folder: os.makedirs(folder, exist_ok=True)
    addr, size, sha, _ = SOURCES[name]; kept = folder and os.path.join(folder, name); there = bool(kept) and os.path.exists(kept) and os.path.getsize(kept) == size; part = open(f"{kept}.{os.getpid()}.part", "wb") if kept and not there else None
    h, n, buf, r, bad = hashlib.sha256(), 0, "", None, 0; utf, dec = codecs.getincrementaldecoder("utf-8")(), json.JSONDecoder()
    while True:
        try:
            if r is None and there: r = open(kept, "rb")
            if r is None:
                r = urllib.request.urlopen(urllib.request.Request(addr, headers={**AGENT, **({"Range": f"bytes={n}-"} if n else {})}), timeout=600)
                if n and r.status != 206: raise RuntimeError("the server does not resume a download")
            b = r.read(block)
        except (OSError, http.client.HTTPException) as e:                # a broken line, not a wrong file
            bad, r = bad + 1, None
            if bad > 8: raise RuntimeError(f"{name}: {e}") from e
            time.sleep(min(60, 3 * 2 ** bad)); continue
        if not b and n < size and bad <= 8: bad, r = bad + 1, None; continue      # closed too early
        h.update(b); n += len(b); buf += utf.decode(b, final=not b); pos = 0
        if part: part.write(b)
        while True:
            while pos < len(buf) and buf[pos] in " \r\n\t,[]": pos += 1
            if pos == len(buf): break
            try: o, pos = dec.raw_decode(buf, pos)
            except json.JSONDecodeError:
                if not b: raise
                break                                                    # the object goes on in the next block
            yield o
        buf = buf[pos:]
        if not b: break
    if n != size or h.hexdigest() != sha: raise ValueError(f"{name}: {n} bytes with SHA-256 {h.hexdigest()}, expected {size} and {sha}")
    if part: part.close(); os.replace(part.name, kept)


def note(at: dt.datetime, order: tuple, session: str, text: str) -> dict:
    w = str(text).split(); return dict(day=at.date().isoformat(), at=(at.isoformat(), *order), session=session, text=" ".join(w[:MOST_WORDS]), long=len(w) > MOST_WORDS)


# ------------------------------------------------------------------------------------------------ LongMemEval (development)
LME_TYPES = ("single-session-user", "multi-session", "temporal-reasoning", "knowledge-update")


def longmemeval(raw, log: collections.Counter) -> list[dict]:
    """Questions whose answer stands in one to three turns of the user, none of them cut."""
    when = lambda s: dt.datetime.strptime(re.sub(r"\s*\([A-Za-z]+\)\s*", " ", s).strip(), "%Y/%m/%d %H:%M"); out = []      # noqa: E731
    for p, x in enumerate(raw):
        log["questions in the file"] += 1
        if x["question_type"] not in LME_TYPES or x["question_id"].endswith("_abs"): log["other type"] += 1; continue
        if any(t.get("has_answer") and t["role"] != "user" for s in x["haystack_sessions"] for t in s): log["evidence in a reply"] += 1; continue
        N, need = [], []
        for i, (d, s) in enumerate(zip(x["haystack_dates"], x["haystack_sessions"])):
            for j, t in enumerate(s):
                if t["role"] != "user" or not str(t["content"]).strip(): continue
                if t.get("has_answer"): need.append(len(N))
                N.append(note(when(d), (i, j), str(i), t["content"]))
        if not 1 <= len(need) <= 3: log["no or more than three needed notes"] += 1; continue
        if any(N[i]["long"] for i in need): log["a needed note is cut"] += 1; continue
        out.append(dict(id=x["question_id"], set="longmemeval", type=x["question_type"], ask=x["question"], gold=str(x["answer"]), today=when(x["question_date"]).date().isoformat(),
                        person=p, writer=None, notes=N, need=need, days=sorted({N[i]["session"] for i in need}), newest=False))
    return out


# ------------------------------------------------------------------------------------------------ RUMBA, English (closed until the seal)
def rumba(rows, log: collections.Counter) -> list[dict]:
    """Every line repeats its whole dialogue; each dialogue is kept once. The source names the days of the evidence, not the turns. Notes later than the question's day are left out."""
    D, people, number, out = {}, {}, {}, []; when = lambda s: dt.datetime.fromisoformat(s.replace("Z", ""))      # noqa: E731
    for x in rows:
        log["questions in the file"] += 1; c = x["conversation_idx"]
        if c not in D:
            D[c] = sorted((note(when(s["session_datetime"]), (int(s["session_idx"]), j), str(s["session_idx"]), u["message"]) for s in x["conversation"] for j, u in enumerate(s["conversation"])
                           if u["role"] == "user" and str(u["message"]).strip()), key=lambda n: n["at"])
        today = when(x["question_date"]).date().isoformat(); ev = x["evidence"] if isinstance(x["evidence"], list) else ast.literal_eval(x["evidence"] or "[]"); at = {n["session"]: n["at"] for n in D[c]}
        days = sorted({str(e) for e in ev}, key=lambda s: at.get(s, ("9",))); types = [t.strip() for t in x["category"].split(",")]
        out.append(dict(id=str(x["id"]), set="rumba", type=types[0], types=types, ask=x["question"], gold=str(x["answer"]), today=today, person=number.setdefault(c, len(number)),
                        writer=people.setdefault(str(x.get("user_id")), len(people)), notes=[n for n in D[c] if n["day"] <= today], need=None, days=days, newest="UpdatingInfo" in types))
    if len({x["id"] for x in out}) < len(out):                            # numbers that repeat from dialogue to dialogue are made unique
        for x in out: x["id"] = f"{x['person']}-{x['id']}"
    return out


# ------------------------------------------------------------------------------------------------ LoCoMo (first curve only, no model reads it)
def locomo(raw, errors, log: collections.Counter) -> list[dict]:
    """Two people talk; a note is a turn of either. Evidence is named by turn. Questions on the published list of errors and those without an answer are left out."""
    bad, out = {e["question_id"] for e in errors}, []
    for p, c in enumerate(raw):
        v, N, where = c["conversation"], [], {}
        for k in sorted(int(k.split("_")[1]) for k in v if re.fullmatch(r"session_\d+", k)):
            at = dt.datetime.strptime(v[f"session_{k}_date_time"], "%I:%M %p on %d %B, %Y")
            for j, m in enumerate(v[f"session_{k}"]):
                where[m["dia_id"]] = len(N); N.append(note(at, (k, j), str(k), m["speaker"] + ": " + m["text"] + (f" [shares an image: {m['blip_caption']}]" if m.get("blip_caption") else "")))
        for i, q in enumerate(c["qa"]):
            log["questions in the file"] += 1
            if q["category"] == 5: log["no answer in the notes"] += 1; continue
            if f"locomo_{p}_qa{i}" in bad: log["on the list of errors"] += 1; continue
            ids = [f"D{int(a)}:{int(b)}" for e in q.get("evidence") or [] for a, b in re.findall(r"D:?(\d+):(\d+)", str(e))]; need = sorted({where[t] for t in ids if t in where})
            if not need or len({t for t in ids}) != len(need): log["evidence not named, or an unknown turn"] += 1; continue
            out.append(dict(id=f"{c['sample_id']}_q{i}", set="locomo", type=str(q["category"]), ask=q["question"], gold=str(q.get("answer", "")), today=None, person=p, writer=p,
                            notes=N, need=need, days=sorted({N[t]["session"] for t in need}), newest=False))
    return out
