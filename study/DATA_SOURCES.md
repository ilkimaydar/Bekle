# Data and model files: addresses, checksums, terms

| what | address and version | bytes | SHA-256 | terms |
|---|---|--:|---|---|
| test: RUMBA, English version (85 conversations of 26 people in Russian, translated by a language model) | https://huggingface.co/datasets/ai-forever/RUMBA, revision `d0480d86d4ef20701d8538dd3d50528ee065ab63`, `rumba-en.jsonl`; paper: https://arxiv.org/abs/2607.21447 | 538,820,093 | `909651a69ba4a2a9aec584371ebe7098126533e0f6c2ac552642b04cd465ac28` | MIT |
| development: LongMemEval-S, cleaned | https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned, revision `98d7416c24c778c2fee6e6f3006e7a073259d48f`; paper: https://arxiv.org/abs/2410.10813 | 277,383,467 | `d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442` | MIT |
| counts only: LoCoMo | https://github.com/snap-research/locomo, commit `cbfbc1dba6bc53d00625212a0f22d55ffee7c1fc` | 2,805,274 | `79fa87e90f04081343b8c8debecb80a9a6842b76a7aa537dc9fdf651ea698ff4` | CC BY-NC 4.0 |
| its list of errors | https://github.com/dial481/locomo-audit, commit `ded8d0f08903d72b5a5eeda4fee5ced76126e7bc` | 150,552 | `f298ef46263fada20688a1d672be37d4f488c6da3b19343eea55ae5c1b5fe55e` | CC BY-NC 4.0 |

Size and checksum are compared after every download ([`programs/sources.py`](programs/sources.py)); a file that differs is refused. The five model files (Qwen3 0.6B, 1.7B, 4B; Granite 4.0 1B and 3B; all Apache-2.0) stand with repository, commit, bytes and SHA-256 in [`programs/models.json`](programs/models.json).

**What of it is in this repository.** Of RUMBA and LongMemEval: the names of questions, their kind, lengths in tokens, places in a search, and whether an answer was right. Of LoCoMo: thirty counts. No question and no note; a few short answers of LongMemEval in the tests of the scoring rule and in the plan. The field `user_id` of RUMBA is neither stored nor printed.

**Which questions.** Left out by program and unseen: questions without an answer, those that ask for a reply of the assistant, answers that are a yes or a no, and answers of more than eight words. A question that one day can answer stays only if its published answer stands in the notes of that day. Of 1,543 questions 407 of one day and 430 of several days stayed; a hash drew 160 and 288 of them.
