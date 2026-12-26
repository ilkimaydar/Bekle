"""A language model on the processor, over stock functions of llama.cpp (llama-cpp-python 0.3.38).
The instruction in front of the notes is read once; every prompt goes on from its state in a sequence of its own. Answers are greedy and end with their first line."""
from __future__ import annotations
import ctypes, time
import numpy as np
import llama_cpp as C

MOST = 40                                                                 # word parts of an answer; longer ones are cut and counted


class Reader:
    def __init__(self, path: str, cells: int = 8192, sequences: int = 24, threads: int = 8, call: int = 512, words_only: bool = False):
        C.llama_backend_init(); mp = C.llama_model_default_params(); mp.n_gpu_layers = 0; mp.vocab_only = words_only; self.model = C.llama_model_load_from_file(path.encode(), mp)
        if not self.model: raise RuntimeError("model does not load: " + path)
        self.vocab, self.ctx = C.llama_model_get_vocab(self.model), None
        if words_only: return
        cp = C.llama_context_default_params(); cp.n_ctx, cp.n_batch, cp.n_ubatch, cp.n_seq_max, cp.n_threads, cp.n_threads_batch = cells, call, call, sequences, max(1, threads // 2), threads
        if hasattr(cp, "kv_unified"): cp.kv_unified = True
        self.ctx = C.llama_init_from_model(self.model, cp)
        if not self.ctx: raise RuntimeError("no context")
        self.mem, self.size, self.call, self.cells, self.sequences = C.llama_get_memory(self.ctx), C.llama_vocab_n_tokens(self.vocab), call, cells, sequences; self.batch = C.llama_batch_init(call, 0, 1)

    def close(self) -> None:
        if self.ctx: C.llama_batch_free(self.batch); C.llama_free(self.ctx)
        C.llama_model_free(self.model)

    # ---- word parts
    def tok(self, text: str) -> list[int]:
        b = text.encode(); n = len(b) + 16; a = (C.llama_token * n)(); k = C.llama_tokenize(self.vocab, b, len(b), a, n, False, True)
        if k < 0: raise RuntimeError("tokenize")
        return list(a[:k])

    def piece(self, t: int) -> bytes:
        buf = ctypes.create_string_buffer(256); k = C.llama_token_to_piece(self.vocab, t, buf, 256, 0, False); return buf.raw[:max(k, 0)]

    def ends(self, t: int) -> bool: return bool(C.llama_vocab_is_eog(self.vocab, t))

    # ---- cells
    def fork(self, a: int, b: int) -> None: C.llama_memory_seq_rm(self.mem, b, -1, -1); C.llama_memory_seq_cp(self.mem, a, b, -1, -1)      # shares cells, copies nothing
    def drop(self, a: int) -> None: C.llama_memory_seq_rm(self.mem, a, -1, -1)
    def clear(self) -> None: C.llama_memory_clear(self.mem, True)

    def feed(self, rows: list[tuple[int, int, int, bool]]) -> dict[int, np.ndarray]:
        """rows: (word part, position, sequence, are its scores wanted?). Read in calls of at most self.call parts. Returns the wanted scores by sequence."""
        out = {}
        for a in range(0, len(rows), self.call):
            part, b = rows[a:a + self.call], self.batch; b.n_tokens = len(part)
            for i, (t, pos, q, want) in enumerate(part): b.token[i], b.pos[i], b.n_seq_id[i], b.seq_id[i][0], b.logits[i] = t, pos, 1, q, int(want)
            e = C.llama_decode(self.ctx, b)
            if e: raise RuntimeError(f"llama_decode returned {e}")
            for i, (_, _, q, want) in enumerate(part):
                if want: out[q] = np.ctypeslib.as_array(C.llama_get_logits_ith(self.ctx, i), shape=(self.size,)).copy()
        return out

    def start(self, head: list[int]) -> None:
        """reads the instruction into sequence 0 and keeps it"""
        self.clear(); self.head = len(head); self.feed([(t, i, 0, i == len(head) - 1) for i, t in enumerate(head)])

    def answers(self, tails: list[list[int]], most: int = MOST) -> list[dict]:
        """Greedy first lines after instruction + tail, all side by side. Each: text, parts (written up to the end of the line), cut (stopped by the limit)."""
        assert len(tails) < self.sequences and self.head + sum(len(t) + most for t in tails) <= self.cells; h = self.head; S = [dict(raw=b"", parts=0, cut=False) for _ in tails]
        for q in range(1, len(tails) + 1): self.fork(0, q)
        Z = self.feed([(t, h + i, q, i == len(x) - 1) for q, x in enumerate(tails, 1) for i, t in enumerate(x)])
        while Z:
            rows = []
            for q in sorted(Z):
                s, t = S[q - 1], int(np.argmax(Z[q]))
                if self.ends(t): continue
                new = self.piece(t); line = (s["raw"] + new).lstrip()
                if b"\n" in line: s["raw"] = line.split(b"\n")[0]; continue          # the line is complete
                s["raw"] += new; s["parts"] += 1
                if s["parts"] == most: s["cut"] = True; continue
                rows.append((t, h + len(tails[q - 1]) + s["parts"] - 1, q, True))
            Z = self.feed(rows) if rows else {}
        for q in range(1, len(tails) + 1): self.drop(q)
        return [dict(text=s["raw"].decode("utf-8", "replace").strip(), parts=s["parts"], cut=s["cut"]) for s in S]

    # ---- stored states
    def save(self, path: str, seq: int, tokens: list[int]) -> int: return int(C.llama_state_seq_save_file(self.ctx, path.encode(), seq, (C.llama_token * len(tokens))(*tokens), len(tokens)))

    def load(self, path: str, seq: int, room: int) -> list[int]:
        a, n = (C.llama_token * room)(), ctypes.c_size_t(0); r = C.llama_state_seq_load_file(self.ctx, path.encode(), seq, a, room, ctypes.byref(n))
        if not r: raise RuntimeError("state does not load")
        return list(a[:n.value])


def groups(sizes: list[int], room: int, most_prompts: int) -> list[list[int]]:
    """positions of prompts that are read side by side: in the given order, as many as fit into the cells"""
    out, g, n = [], [], 0
    for i, s in enumerate(sizes):
        if g and (n + s > room or len(g) == most_prompts): out.append(g); g, n = [], 0
        g.append(i); n += s
    return out + [g] if g else out
