"""How fast the three model files read and write on this computer. Needs llama-cpp-python (the study used 0.3.38) and the files, 4.2 GB, which are fetched from huggingface.co with size and checksum.
Nothing else should compute while it runs, about five minutes. On a laptop with slow and fast processors try fewer threads too and keep the faster result. It uses no data of yours and sends nothing."""
from __future__ import annotations

import ctypes
import hashlib
import json
import os
import platform
import random
import time
import urllib.request

import numpy as np

from .core import STUDY, model_files
from .search import HEAD

LENGTHS, REPEATS, PARTS = (100, 200, 400, 800), 4, 8                      # tokens read at a time, how often, tokens written after each
_QUIET: list = []
WORDS = "garden river train letter kitchen window doctor summer bicycle market ticket teacher blanket morning concert bridge lemon paper station coffee".split()


def fetch(folder: str, model: str) -> str:
    """the path of a model file; a file that is not there yet is fetched, and one with a wrong size or checksum is refused"""
    a = model_files()[model]
    p = os.path.join(folder, a["file"])
    q = p if os.path.exists(p) else p + ".part"
    if q != p:
        print("fetching", a["file"], round(a["bytes"] / 1e9, 2), "GB", flush=True)
        urllib.request.urlretrieve(f"https://huggingface.co/{a['repository']}/resolve/{a['commit']}/{a['file']}", q)
    h = hashlib.sha256()
    with open(q, "rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    if os.path.getsize(q) != a["bytes"] or h.hexdigest() != a["sha256"]:
        raise ValueError(f"size or checksum is wrong: {q}")
    if q != p:
        os.replace(q, p)
    return p


def line(tokens, seconds) -> tuple[float, float]:
    """start (not negative) and seconds per token: the straight line with the smallest sum of relative errors, so that a slow moment does not pull it away. Such a line goes through two
    of the points, or through one of them and the origin, or it is level at one of them; all of these are tried"""
    n, s = np.asarray(tokens, float), np.asarray(seconds, float)
    tries = [(0.0, y / x) for x, y in zip(n, s)] + [(y, 0.0) for y in s]
    for i in range(len(n)):
        for j in range(i):
            if n[i] != n[j]:
                b = (s[i] - s[j]) / (n[i] - n[j])
                a = s[i] - b * n[i]
                if a >= 0 and b >= 0:
                    tries.append((a, b))
    return min(tries, key=lambda t: float(np.sum(np.abs((t[0] + t[1] * n) / s - 1))))


class Engine:
    """one model file on the processor, over stock functions of llama.cpp: reads tokens behind a kept instruction and says how long it took"""

    def __init__(self, path: str, threads: int, cells: int, call: int = 512):
        import llama_cpp as C
        self.C, self.call = C, call
        if not _QUIET:                                                   # the engine's own messages are not shown; the list keeps the function alive as long as the engine may call it
            _QUIET.append(C.llama_log_callback(lambda *_: None))
        C.llama_log_set(_QUIET[0], None)
        C.llama_backend_init()
        mp = C.llama_model_default_params()
        mp.n_gpu_layers = 0
        self.model = C.llama_model_load_from_file(path.encode(), mp)
        if not self.model:
            raise RuntimeError("model does not load: " + path)
        self.vocab = C.llama_model_get_vocab(self.model)
        cp = C.llama_context_default_params()
        cp.n_ctx, cp.n_batch, cp.n_ubatch, cp.n_seq_max, cp.n_threads, cp.n_threads_batch = cells, call, call, 3, max(1, threads // 2), threads
        if hasattr(cp, "kv_unified"):
            cp.kv_unified = True
        self.ctx = C.llama_init_from_model(self.model, cp)
        if not self.ctx:
            raise RuntimeError("no context")
        self.mem, self.size, self.batch = C.llama_get_memory(self.ctx), C.llama_vocab_n_tokens(self.vocab), C.llama_batch_init(call, 0, 1)

    def close(self) -> None:
        self.C.llama_batch_free(self.batch)
        self.C.llama_free(self.ctx)
        self.C.llama_model_free(self.model)

    def tokens(self, text: str) -> list[int]:
        b = text.encode()
        n = len(b) + 16
        a = (self.C.llama_token * n)()
        k = self.C.llama_tokenize(self.vocab, b, len(b), a, n, False, True)
        if k < 0:
            raise RuntimeError("tokenize")
        return list(a[:k])

    def feed(self, part: list[int], first: int, sequence: int) -> int:
        """reads the tokens from this position on; returns the likeliest next one"""
        best = 0
        for a in range(0, len(part), self.call):
            piece, b = part[a:a + self.call], self.batch
            b.n_tokens = len(piece)
            for i, t in enumerate(piece):
                b.token[i], b.pos[i], b.n_seq_id[i], b.seq_id[i][0], b.logits[i] = t, first + a + i, 1, sequence, int(a + i == len(part) - 1)
            e = self.C.llama_decode(self.ctx, b)
            if e:
                raise RuntimeError(f"llama_decode returned {e}")
            if a + len(piece) == len(part):
                best = int(np.ctypeslib.as_array(ctypes.cast(self.C.llama_get_logits_ith(self.ctx, len(piece) - 1), ctypes.POINTER(ctypes.c_float)), shape=(self.size,)).argmax())
        return best


def measure(path: str, threads: int, lengths=LENGTHS, repeats: int = REPEATS) -> dict:
    """start of a call (seconds), reading (tokens per second), writing (seconds per token) of one file"""
    r, rnd = Engine(path, threads, max(lengths) + 256), random.Random(1)
    head = r.tokens(HEAD)
    r.feed(head, 0, 0)
    read, write = [], []
    for k, n in [(-1, lengths[-1])] + [(k, n) for k in range(repeats) for n in rnd.sample(lengths, len(lengths))]:      # the first one warms up and does not count
        x = r.tokens(" ".join(rnd.choices(WORDS, k=2 * n)))[:n]
        r.C.llama_memory_seq_rm(r.mem, 1, -1, -1)
        r.C.llama_memory_seq_cp(r.mem, 0, 1, -1, -1)
        t = time.perf_counter()
        z = r.feed(x, len(head), 1)
        a = time.perf_counter()
        for j in range(PARTS):
            z = r.feed([z], len(head) + n + j, 1)
        b = time.perf_counter()
        r.C.llama_memory_seq_rm(r.mem, 1, -1, -1)
        if k >= 0:
            read.append((n, a - t))
            write.append((b - a) / PARTS)
    r.close()
    start, slope = line(*np.array(read).T)
    return {"start": round(max(0.0, float(start)), 4), "read": round(1 / float(slope) if slope > 1e-9 else float(np.median([n / t for n, t in read])), 2), "write": round(float(np.median(write)), 5)}


def measure_all(folder: str, threads: int | None = None) -> str:
    """measures the three files and writes folder/speeds.json; returns its path"""
    os.makedirs(folder, exist_ok=True)
    threads, speeds = threads or os.cpu_count() or 4, {}
    for m in STUDY:
        speeds[m] = {**measure(fetch(folder, m), threads), "written": STUDY[m]["written"]}
        print(f"{m}: reads {speeds[m]['read']:.0f} tokens per second, writes {1 / speeds[m]['write']:.0f} per second", flush=True)
    p = os.path.join(folder, "speeds.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"machine": platform.processor() or platform.machine(), "system": platform.system(), "threads": threads, "speeds": speeds}, f, indent=1)
    return p
