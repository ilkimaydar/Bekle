# The experiments behind Bekle: programs, plan, data sources, results

Maintained by Ilkim Aydar, University of the District of Columbia. A manuscript that describes the method is in preparation. Contact: ilkim.aydar@udc.edu

A person asks a small assistant about their own notes and waits a few seconds, on a computer without a graphics card. Should the seconds buy a larger model or more notes? Three sizes of one model answered each question with 1 to 16 notes, thirteen combinations in all. Any waiting time can be laid over the stored answers afterwards, so the same table serves every wait and every machine. The rule was read off one collection, sealed, and tested on another one ([`plans/`](plans)).

## Start here
`python recount_from_rows.py` counts 651 of the 770 numbers in [`results/numbers.json`](results/numbers.json) again from the stored rows, one line each, PASS or FAIL. It takes about half a minute and needs numpy and scipy. The others need a text, a model or somebody else's file; they are listed at the end of its output. What was counted after the test, 397 numbers, is counted once more by `second_program/after_second.py` and `second_program/cost_second.py`, also one line each, in a few seconds.

## Folders
| folder | content |
|---|---|
| [`programs/`](programs) | the programs as they ran. `sources.py` fetches the three public collections with size and checksum, `notes.py` searches (BM25), builds the prompt, filters the questions and scores an answer, `plans.py` holds the thirteen combinations, their seconds, the rule and its rivals, `reader.py` runs a model file on the processor (llama.cpp), `read.py` lets the models answer, `timing.py` measures seconds and stored states, `count.py`, `first_curve.py` and `second_search.py` count without a language model, `seal.py` makes speeds, curves, forecasts and the gate, `evaluate.py` is the analysis that was sealed, `models.json` names the model files (1.7B and 4B compressed to 4 bits, 0.6B to 8 bits, so the small file differs from the other two in more than size), `doubtful.py` makes the lists for the two judges, who are called readers in the programs and in the plan, `power.py` made whole studies up to see what the test could show, `figures.py` draws, `home.py` measures a computer (the package does the same in `bekle/measure.py`) |
| [`programs/tests/`](programs/tests) | tests on made-up data with known answers; `test_reader.py` and `test_chain.py` need llama-cpp-python and any small model file of the Qwen family, named in the variable `TINY` |
| [`plans/`](plans) | the plan, its checksums, what was changed afterwards, and the instructions for the two judges |
| [`results/rows/`](results/rows) | one row for each question: `test_questions.csv` (kind, number of the conversation, tokens with 1, 2, 4, 8 and 16 notes, how many of the best notes hold every needed day), `test_right.csv` (right or wrong for the thirteen combinations, after the two judges), `test_right_by_program.csv` (before them), `test_refused.csv` (the answer begins with words for not knowing), `test_unsure.csv` (the words "I don't know" stand anywhere in it), `test_ranks.csv` (all 837 questions that could have been drawn), `development_*.csv` (the same for the questions from which the rule was read), `seconds.csv` (every timed step) |
| [`results/`](results) | `numbers.json` (every number by name), `seal.json` and `development.json` (written before the test: speeds, ends of the waits, 26 forecasts, the gate), `after.json`, `ranges.csv`, `waits.csv`, `machines.csv`, `cost.json`, `cost.csv` (counted after the test), `cost_second.txt` (what the second program says to `cost.json`), `defaults.tsv` (how many pieces of text four packages hand over if nothing is said, with file and line) |
| [`second_program/`](second_program) | the closed test once more with other code: own scoring, own time rule, exact integral over the waits. `recount_closed.py` needs the texts of the answers, so it runs only after `read.py`. `after_second.py` and `cost_second.py` take its time rule and its plans over the stored rows (`from_rows.py`) and check what was counted after the test; they share no line with `added_later/`. Further second counts stand in `recount_from_rows.py` and `verify_bekle_theory.py` |
| [`added_later/`](added_later) | `after.py`: what was counted after the test (three ranges of the wait, single waits, wrong and refused answers, three machines); `cost.py`: two more counts, made last (the leads if a wrong answer costs something and a refusal nothing; the largest file that has time for at least two or at least three notes) |
| `recount_from_rows.py`, `tables_from_results.py` | the numbers again from the rows; the tables of the front page |

## What is stored, and what is not
No question, note or given answer of the collections is in this repository, only lengths, places in the search and verdicts. A few short published answers of the development collection serve to test the scoring rule (`programs/tests/test_notes.py`) and stand as an example in the plan; of the test collection there is none. The names of the questions are those of the collections (`45|q5`: conversation 45, question 5), so whoever has fetched them can look up every row. The answers of the models come again with `read.py`, though not to the letter: of 144 answers that were read twice 124 had the same words and 140 the same verdict. The writers of the conversations are not told apart, neither here nor in the file that was fetched.

"By days" means: at least one note of every day that the label names is among the first k. The test collection names days, the development collection names the notes themselves.

## Repeating the runs
Python 3.11 or newer, Linux, eight threads, 10 GB of memory and 6 GB of disk. `read.py` installs the engine by itself (llama-cpp-python 0.3.38, with its checksum). Every job stops by itself and goes on from its file `done.jsonl` if it was cut off. Capital words are folders; a job writes into `out/`, which is then moved to its folder.
```bash
cd programs
python timing.py 45                                           # seconds, while nothing else computes
python read.py curve 50                                       # development: three notes that hold everything
python read.py plans 50 1; python read.py plans 50 2          # development: thirteen combinations, 48 questions
python count.py development; python count.py closed            # lengths and counts
python seal.py SEAL TIMING CURVE PLANS1 PLANS2 COUNT_DEV COUNT_CLOSED
touch OPEN; for b in $(seq 1 16); do python read.py closed 50 $b; done      # the test, about 23 minutes a block
python doubtful.py lists READERS BLOCK...; python doubtful.py merge READERS
python evaluate.py SEAL/seal.json RESULTS BLOCK... --verdicts READERS/verdicts.csv
```

## Who judged
A program compared numbers and words. Two judges then looked at every distinct answer that it had called wrong (refusals aside), every one that had passed by its words, and 120 of those that had passed by their numbers: 2,060 in all. Both were separate sessions of Claude (Anthropic), a generative artificial intelligence system; the same system had proposed how to test, and it had written the programs. They saw question, published answer and given answer, and not which combination had given it. They agreed on 99.8 percent; a third reading settled the other five. No person judged the answers. By the program alone the outcome is the same, a clear lead over the largest file and none over more notes ([`results/numbers.json`](results/numbers.json), names that begin with `closed, scored by the rule alone`).

## What came of the claims
The sealed program writes `holds` or `open`. In plain words: the main claim asked for clear leads over two habits at once and got one, so the test was **not passed**. The claim about the forecast **narrowly missed its mark**: 5.7 points of error, at most 5.6 asked for. Nothing that was counted after the test was a claim. Of the leads that `cost.py` counts, two need a remark. The largest file with time for at least two notes is the way that the sealed program calls `rule with two notes`; it had been planned. The one with at least three is an estimate, because no file read three notes: seconds and answers are the mean of two and four. On several-day questions the lead over it would be 0.5 points if three notes did only as well as two, and -0.6 if they did as well as four. An answer that says "I don't know" only at its end counts there as wrong. Taken as a refusal it moves the limits a little: the lead over the largest file is then clear up to 0.34 and gone at 0.87, in place of 0.31 and 0.78.
