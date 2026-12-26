# Data and models of others behind this repository
| part | source | terms |
|---|---|---|
| `bekle/answers.csv`, `study/results/rows/test_*.csv` | length in tokens, right or wrong, for 448 questions of RUMBA English by E. Shevtsova and others, https://huggingface.co/datasets/ai-forever/RUMBA, [arXiv 2607.21447](https://arxiv.org/abs/2607.21447) | MIT; no text is contained |
| `study/results/rows/development_*.csv` | the same for questions of LongMemEval-S (cleaned) by D. Wu and others, https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned, [arXiv 2410.10813](https://arxiv.org/abs/2410.10813) | MIT; no question and no note is contained; a few short answers stand in `study/programs/tests/test_notes.py` and in the plan, to test the scoring rule |
| the lines that begin with `LoCoMo` in `study/results/numbers.json` | thirty counts made from LoCoMo by A. Maharana and others, https://github.com/snap-research/locomo, without the questions on the list of errors of https://github.com/dial481/locomo-audit | CC BY-NC 4.0; numbers alone, no text |
| `bekle/models.json`, `study/programs/models.json` | addresses and checksums of Qwen3 0.6B, 1.7B and 4B and of Granite 4.0 1B and 3B | the files themselves are fetched from Hugging Face and stand under Apache-2.0 |
| search in `bekle/search.py` | BM25 after S. Robertson and H. Zaragoza, 2009, https://doi.org/10.1561/1500000019 | the idea is theirs, the program is ours |

The programs use numpy, scipy and llama.cpp (through llama-cpp-python), which are not contained.
