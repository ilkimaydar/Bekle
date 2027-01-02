# Bekle

**A small assistant on your own computer answers questions about your notes, and you are willing to wait a few seconds. Bekle tells you how to spend them: which of three model files to load, and how many notes it should read.**

Maintained by Ilkim Aydar, University of the District of Columbia. A manuscript that describes the method is in preparation.

<!-- project: badges -->
[![Website](https://img.shields.io/badge/Website-open-1f4b7a)](https://ilkimaydar.github.io/Bekle/)
[![Code: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE)
[![verification](https://github.com/ilkimaydar/Bekle/actions/workflows/ci.yml/badge.svg)](https://github.com/ilkimaydar/Bekle/actions/workflows/ci.yml)
[![Quickstart in Colab](https://img.shields.io/badge/Colab-Quickstart-F9AB00)](https://colab.research.google.com/github/ilkimaydar/Bekle/blob/main/Bekle_Quickstart.ipynb)
[![Benchmarks in Colab](https://img.shields.io/badge/Colab-Benchmarks-F9AB00)](https://colab.research.google.com/github/ilkimaydar/Bekle/blob/main/Bekle_Benchmarks.ipynb)
[![Demo](https://img.shields.io/badge/Hugging_Face-Demo-FFD21E)](https://huggingface.co/spaces/ilkimaydar/Bekle-demo)
<!-- end -->

**Bekle** (Turkish for *wait*) is for people who run a language model without a graphics card. The search for the best notes takes milliseconds; most of the wait then goes into reading them. On our server five seconds buy a small model that reads sixteen notes, a middle one that reads eight, or a large one that reads two. Which is best? We had thirteen such combinations answer the same 448 questions about the notes of other people, and then laid every waiting time over the stored answers.

<p align="center"><img src="results_bekle/figures/map.png" width="760" alt="Left: a map of waiting time and reading speed with three diagonal bands. Short waits or slow computers belong to the 0.6B file, the middle band to the 1.7B file, long waits or fast computers to the 4B file. Right: right answers of four ways to spend the wait, for questions that need several days of notes and for questions that one day can answer. The rule is ahead in all six comparisons, by one to eight points. Two of these leads are clear: the one over the largest file where several days are needed, and the one over the small file with more notes where one day is enough. The other four are open. All this takes every answer as in time. With late answers counted as missed (counted after the test), the middle file is ahead on one-day questions by 2.6 points, which is open; on these questions the lead over the small file turns open and the one over the largest file turns clear."></p>

1. **Four notes first, then size.** Take the largest file that has time for the four best notes, and let it read all notes it still has time for. All you have to measure at home is how fast the files read. The test speaks for more than one note. It does not single out the number four: two or three may do as well.
2. **Do not put the whole wait into size**, as long as only right answers count. Loading the largest file that can answer in time at all, be it with a single note, gave 3.1 fewer right answers in a hundred questions that need notes of several days (95 percent interval 1.7 to 4.5). Two of these three points come from answers that were read from a single note: if the largest file must have time for two notes, 1.1 points remain (0.1 to 2.1). No combination read three notes, though. If a file with time for three is given the mean of its results with two and four notes, 0.6 remain (-0.3 to 1.5), and that is no longer clear. So the safe part of the advice is: as long as a wrong answer costs little, avoid a file that has time for just one note. Between 2.6 and 6.8 seconds the loss was six.
3. **What we cannot promise.** We had asked for two clear leads at once, over the largest file and over more notes for the smallest one, and got the first alone: the test was not passed. Against more notes the rule was 3.7 points ahead, with an interval from -0.1 to 7.3. And if a wrong answer costs nothing, you do about as well on that server by always keeping the middle file: it was 1.8 points behind (-0.3 to 4.0).
4. **Ask what a wrong answer costs you.** With every answer counted as in time, the rule is clearly ahead of the middle file on questions over several days as soon as a wrong answer costs a twentieth of what a right one brings; with late answers counted as missed, only from a fifth. With every answer in time again, the largest file has caught up at a cost of four fifths, because it declines more often; but from about one half on, an assistant that never answers does better on such questions. [More on this below](#wrong-or-no-answer), counted after the test.

## Installation and quick start

```bash
# Python 3.10 or newer; needs numpy alone
pip install git+https://github.com/ilkimaydar/Bekle
python -m bekle.selftest  # a few seconds
```

```python
from bekle import Machine

# the rented server of our study: the three files read 180, 100 and 38 tokens a second
server = Machine.study()
for wait in (1.5, 3, 5, 10):
    plan, right = server.plan(wait), server.expected(wait)["rule"]
    print(f"{wait:4} s: {plan.model} with {plan.notes} notes, {plan.seconds} s;",
          f"right in our test: {right.several_day} and {right.one_day} of 100")

# another computer: name its three reading speeds
laptop = Machine({"0.6B": 90, "1.7B": 50, "4B": 19})
print(laptop.plan(5))
print({model: round(s, 1) for model, s in laptop.limits().items()})
```

prints

```text
 1.5 s: 0.6B with 2 notes, 1.21 s; right in our test: 18.4 and 39.4 of 100
   3 s: 1.7B with 4 notes, 2.57 s; right in our test: 21.9 and 48.1 of 100
   5 s: 1.7B with 8 notes, 4.25 s; right in our test: 23.6 and 48.8 of 100
  10 s: 4B with 4 notes, 6.76 s; right in our test: 27.1 and 58.1 of 100
Plan(model='0.6B', notes=4, seconds=3.36, file='Qwen3-0.6B-Q8_0.gguf')
{'0.6B': 3.4, '1.7B': 5.2, '4B': 13.6}
```

The two shares belong to questions that need the notes of several days, and to those that one day can answer. The last line says from which wait on each file has time for four notes: there the rule changes the file.

### With your own notes

```python
from bekle import Machine, example, pick

# twenty invented notes, each with its day, and a question that needs two of them
question, notes = example()
laptop = Machine({"0.6B": 90, "1.7B": 50, "4B": 19})
best = pick(question, notes, wait=5.5, machine=laptop, today="2026-06-03")

print(question)
print(best.file, "reads", len(best.notes), "notes in", best.seconds, "seconds")
for day, text in best.notes:
    print(" ", day, text)
```

prints

```text
How many kilometres did I ride to the lake in May altogether?
Qwen3-1.7B-Q4_K_M.gguf reads 4 notes in 4.49 seconds
  2026-04-18 The new bicycle has arrived. It is blue, 24 gears, and I still have to find a good lock for it.
  2026-04-19 Mira called. She moves to Porto in June and wants help with the boxes.
  2026-05-02 First bicycle ride to the lake, 18 kilometres. The left brake squeaks.
  2026-05-09 Rode to the lake again, the long way round this time, 27 kilometres, with a stop at the mill.
```

`best.prompt` is the text for the model, in the form of our experiments (Qwen3, no thinking, an answer of one line). `pick` finds the notes by their words (BM25) and estimates the tokens from the letters; give `count=` the tokenizer of your engine for exact seconds, and `steps=` if you want other numbers of notes than 1, 2, 4, 8 and 16. Other models work too: `Machine({"small": 100, "large": 30})`, smallest first.

### How fast is your computer?

```bash
pip install llama-cpp-python==0.3.38
python -m bekle measure models      # fetches the three files (4.2 GB), measures about five minutes, prints a table
python -m bekle --read 90 50 19     # or name three speeds that you know already
```

It needs no data of yours and sends nothing. On a laptop with fast and slow processors try fewer threads as well (`--threads 4`) and keep the better result. The programs of llama.cpp print the reading speed after every answer, as tokens per second of the prompt.

We let this part run once on Google Colab with the three real files (26 December 2026, 8 threads of an AMD EPYC 7B12, the processor of our server). Fetching and measuring took 6.7 minutes and gave 163, 94 and 41 tokens a second, where the study had 180, 100 and 38. The chosen file then answered the invented question above rightly at each of three waits. By the clock it took longer than planned: 3.4, 7.0 and 10.9 seconds in place of 2.3, 5.2 and 8.1, for waits of 2.5, 6 and 14 seconds: the first two answers came too late. The plan reckons with an answer of average length and leaves out the instruction in front of the notes, which a running assistant keeps ready. If yours starts anew for every question, name a shorter wait.

## What we measured

Three sizes of Qwen3 answered. The files 1.7B and 4B are compressed to 4 bits and 0.6B to 8 bits, so the small one differs from the others in more than its size. Twenty-six people had written the notes in Russian, as parts of 85 long conversations; we used their English machine translation, which people had checked. A question with its closing words has 61 tokens, a note 42. Rule, programs and the way of counting were sealed with checksums before a question of this collection was opened for this study; our group had used the collection before for another question. Right answers in percent, averaged over all waits from 1.3 to 16.7 seconds:

| what the seconds are spent on | several-day questions | points behind | one-day questions | points behind |
|---|---|---|---|---|
| **four notes first, then size** | **23.4** | | **50.4** | |
| always the middle file (1.7B), all notes it has time for | 21.5 | 1.8 [-0.3, 4.0] | 49.7 | 0.7 [-2.9, 4.0] |
| the largest file that has time for one note | 20.3 | 3.1 [1.7, 4.5] | 48.2 | 2.2 [-0.5, 4.7] |
| the largest file that has time for two notes | 22.3 | 1.1 [0.1, 2.1] | 49.2 | 1.1 [-0.7, 2.9] |
| the same, and a third note where there is time for it (an estimate) | 22.7 | 0.6 [-0.3, 1.5] | 49.9 | 0.5 [-1.1, 1.9] |
| the largest file that has time for three notes (an estimate) | 23.4 | -0.1 [-0.4, 0.3] | 50.5 | -0.1 [-0.6, 0.4] |
| always the small file (0.6B), all notes it has time for | 19.7 | 3.7 [-0.1, 7.3] | 42.6 | 7.7 [1.5, 13.6] |
| for every wait the combination that did best on the other half of the conversations | 23.0 | 0.4 [-0.6, 1.4] | 49.7 | 0.7 [-0.9, 2.1] |

In brackets: 95 percent intervals; a lead is clear if its whole interval lies above zero. We had asked for a clear lead over two habits at once on several-day questions, over the largest file and over more notes. One of the two is clear, so the test was **not passed**; what we had claimed does not hold as a whole. The rows with two and three notes show where the clear lead comes from. No file ever read three notes: the two rows with an estimate were made after the test, with the mean of two and four. With it the lead over the largest file stays clear (2.7 points, 1.4 to 4.1), and the one over a file with time for two notes does not. All tables: [`results_bekle/tables/tables.md`](results_bekle/tables/tables.md).

**Where the habits lose.** The largest file loses at middle waits, when it has just enough time for one or two notes. The small file loses at long waits: it hardly gains from what comes after its first four notes. Above 6.8 seconds it was 7.5 points behind on questions over several days (counted after the test).

**On other computers** (calculated: the same answers, every speed a third or three times as high). On a machine a third as fast the middle file falls clearly behind, by 1.7 points on several-day questions; on one three times as fast the small file does, by 7.5. If you keep one file for ever, you have to know which one fits your machine. That is what the rule reads off the speeds.

### Wrong or no answer?

Often a file says that it does not know. The rule gave a wrong answer to 45 of 100 several-day questions and declined 31. The middle file alone was wrong more often, 53, and declined 24; the largest file was wrong less often, 41, and declined 38. So we counted all answers once more after the test: a right one brings one point, a refusal nothing, and a wrong one takes its cost away. The figure and the points under it take every answer as in time, except where late answers are named.

<p align="center"><img src="results_bekle/figures/cost.png" width="760" alt="Six small charts: how many points the rule is ahead of the largest file, of the middle file alone and of the small file alone, for costs of a wrong answer from 0 to 1, with 95 percent bands. Upper row, several days needed: against the largest file the line sinks from 3.1 to -0.9 and is clear until 0.31; against the middle file it climbs from 1.8 to 9.6, clear from 0.05 on if every answer counts as in time; against the small file it climbs from 3.7 to 6.4 and is never clear. Lower row, one day is enough, again with every answer in time: only the lead over the small file is clear at every cost, the one over the middle file from 0.73 on."></p>

* **Against the largest file** we can be sure of the lead on several-day questions as long as the cost stays below 0.31; at 0.78 nothing is left of it. The small lead that remains when this file must have time for two notes is open from 0.02 on as tested, and at every cost with the estimated third note.
* **Against the middle file** the lead on several-day questions is clear from 0.05 on if every answer counts as in time, and from 0.20 on if late answers count as missed (0.2 points at no cost, -1.7 to 2.1). With every answer in time, a wrong answer that takes half a point away makes the lead 5.7 points (2.9 to 8.6). On one-day questions it then takes a cost of 0.73; with late answers counted as missed the lead there is not clear at any cost up to 1.
* **Against more notes for the small file** the cost settles nothing: open at every cost on several-day questions, clear at every cost on one-day questions. With late answers counted as missed it is clear on several-day questions from a cost of 0.79 on, and on one-day questions at no cost up to 1.
* **Is an answer worth having?** From 0.52 on the rule ends below zero on several-day questions, the three others already from 0.50, 0.41 and 0.41. If wrong answers hurt that much, let the assistant show the notes. On one-day questions no way ends below zero.

## Where it does not help

* **It does not make the answers good.** Even the rule is right on 23 of 100 questions that need several days and on 50 of 100 that need one. Everything needed is among the first four notes for at most 45 and 79 of 100 (the collection names the days of the needed notes, not the notes): where reading is no trouble, show the notes themselves, that costs no wait.
* **At some waits another way may be better.** Between 2.6 and 6.8 seconds the middle file alone was two points ahead of the rule on one-day questions; that lead is open (counted after the test).
* **One family, one server.** Three sizes of Qwen3 on eight threads of a rented AMD EPYC 7B12. Whether a phone or a laptop slows all three down alike has to be measured there. The seconds come from measured speeds; on 40 whole questions they missed the clock by 5 to 13 percent in the median. The error has a side: for 69 of 120 answers the clock showed more than the formula, and for 13 of these at least a fifth more (a count made after the test). The answers of the test were not clocked.
* **Late answers.** The waits of the test were calculated. More than half of 120 answers that we clocked took longer than the formula says. Counted afterwards with such answers as missed (estimated from the clocked times of development questions), the rule stays 2.9 points ahead of the largest file on several-day questions (1.7 to 4.1), its lead over the middle file nearly goes (0.2, -1.7 to 2.1), and on one-day questions the middle file is 2.6 points ahead, which is open. Over all questions the middle file is then 1.4 points ahead, also open. If every way plans for less than the wait, each with the margin that served it best on these answers, the rule is 1.1 points ahead of the middle file on several-day questions (-0.8 to 3.1), which is open.
* **All three files stay loaded** if the rule is to choose for every question: 4.2 GB of files against 1.1 GB for the middle one alone.
* **Short notes.** With pages in place of notes of 42 tokens four of them cost far more time, and every limit moves: say `--note 300`. Four may also hold too little: in a third collection (LoCoMo, counted only) everything needed was among them for 6 of 100 several-day questions.
* **Four was found by looking** at other questions and then tested. With two or with eight in its place the rule was right about a point less often on several-day questions; the first of these differences is just clear as tested and open with the estimated third note, the second is open. By the same estimate three would have done as well as four. For other models or languages another number may be right.
* **Conversations, not people.** The collection leaves open who wrote which of the 85 conversations, so our intervals take them as independent. Had each of the 26 people written equally many, and were those of one person all alike, there would be only 26. Then the lead over the largest file on several-day questions stays clear (0.5 to 5.7 points) and every other lead is open (counted after the test).
* **No person judged the answers.** Two separate sessions of a language model (Claude Opus 5.6) compared 2,060 of them with the published answers, without knowing the model or the number of notes. They agreed on all but five.
* **A stored state is no way around the wait.** A model can keep what it has read. For 243 notes that took 1.65 GB and five to seven minutes once, and then still 7.7 (0.6B) and 9.0 seconds (1.7B) for each answer, more than reading the best sixteen notes.

## Older work

That size and evidence can be traded is known. FiD-Light (S. Hofstätter and others, [arXiv 2209.14290](https://arxiv.org/abs/2209.14290)) showed that at equal time a larger trained reader with squeezed input beats a smaller one. S. Zhou and others ([doi 10.1609/aaai.v40i19.38692](https://doi.org/10.1609/aaai.v40i19.38692)) derive from fitted laws what a latency budget means on servers. RAG-Stack (H. Zhang and others, [arXiv 2608.03487](https://arxiv.org/abs/2608.03487)) searches such servers for good mixes of size and passages. G. Feretzakis and A. Papaspyridis ([arXiv 2610.33732](https://arxiv.org/abs/2610.33732)) time five mixes on a Raspberry Pi. What we add is a rule that needs three numbers from your machine, and its test on questions that had no part in making it. Common tools hand over 2, 4, 10 or 20 pieces of text by default, whatever the model ([`study/results/defaults.tsv`](study/results/defaults.tsv)).

## Notebooks for Google Colab

[`Bekle_Quickstart.ipynb`](Bekle_Quickstart.ipynb) plays the rule on invented notes, in under a minute; with `MEASURE = True` it also fetches the three files, measures that machine and lets the chosen one answer. [`Bekle_Benchmarks.ipynb`](Bekle_Benchmarks.ipynb) counts 651 numbers of our experiments again from the stored rows, and compares 616 that were counted after the test with a second program, one line each, PASS or FAIL, in about a minute. No sign-in to any service is needed.

## Repeating the experiments

| part | machine | time |
|---|---|---|
| package, verification, tables, figures | any computer with Python | two minutes |
| all runs | Google Colab, runtime without a graphics processor: 8 virtual processors (AMD EPYC 7B12), Python 3.13 | nine hours together |

```bash
git clone https://github.com/ilkimaydar/Bekle && cd Bekle
pip install ".[dev]"
python verify_bekle_theory.py         # what the rule guarantees, checked by numbers
python verify_bekle_harness.py        # tests, all numbers again from the stored rows, tables, figures
python run_bekle_benchmarks.py --list # the runs with their commands and minutes
```

### The counts added on 1 January 2027

These counts were made after the sealed test and change nothing in its outcome. They read only the stored rows and `results/seal.json`; no model and no text is needed. [`study/plans/LATER_COUNTS.md`](study/plans/LATER_COUNTS.md) says what was listed before they were run and what was added afterwards.

| program in `study/` | what it computes |
|---|---|
| `added_later/upgrade.py` | where the answers of each way go and where the leads come from; ten ranges and weightings of the wait; 2,000 machines whose three files are not slowed alike; late answers counted as missed; choosers that learn from the development answers; how far accuracy rises along the order of plans that the rule follows, with a check on random speeds that the rule takes the last fitting plan of that order; one conversation left out and two splits; the time the choice takes |
| `added_later/upgrade_e4.py` | the late answers again: the first program was wrong when a way plans for less than the wait; these are the values that count |
| `added_later/late_cost.py` | the cost of a wrong answer with late answers counted as missed |
| `added_later/late_margins.py` | each way with the margin for late answers that serves it best; on how many machines the rule is clearly ahead, counted twice |
| `second_program/upgrade_second.py`, `upgrade_second_splits.py` | most of the first three once more, and the splits once more, with other code (not the timing, the check on random speeds, or the leads over two of the choosers) |

```bash
cd study
python check_upgrade.py   # runs the six programs and compares with results/, a few minutes; needs numpy and scipy
```

Each of the first four can also be run alone; name a folder after it, or it writes over its file in `results/`. From public files you cannot derive the verdicts themselves again: the files with the models' answers to the test questions are not here and could not be recovered. Whether an answer would have been late is estimated from 40 clocked development questions for each file; no answer of the test was clocked. The time that the choice takes (1.4 microseconds stored) depends on the machine.

## What is where

* [`bekle/`](bekle): the package. `core.py` (speeds, seconds, the rule and its rivals, the stored answers), `search.py` (search by words, the prompt), `measure.py` (how fast the files are here), `made_up.py` (invented notes), `answers.csv` (448 questions: length, right or wrong), `models.json` (the three files with checksums), `selftest.py`.
* [`study/`](study): programs, plan and results of the experiments; start with [`study/README.md`](study/README.md). [`study/DATA_SOURCES.md`](study/DATA_SOURCES.md) names the data and their terms.
* [`results_bekle/`](results_bekle): tables, figures, list of the runs, and [`measured_on_colab.json`](results_bekle/measured_on_colab.json), the one run of the measuring part.
* [`tests/`](tests): every part of the package against plain loops.
* [`project.json`](project.json) with name, author, version and addresses; [`sync_metadata.py`](sync_metadata.py) writes them into all other files.

## Questions and faults

Open an issue at https://github.com/ilkimaydar/Bekle/issues with the command, its output and the versions of Python and numpy, or write to ilkim.aydar@udc.edu. Leave your notes out. Measured speeds of your computer are welcome (`models/speeds.json`).

## Citation

<!-- project: citation -->
```bibtex
@software{aydar2026bekle,
  author = {Aydar, Ilkim},
  title = {Bekle: which local language model, and how many notes it should read, for the seconds that you are willing to wait},
  year = {2026},
  version = {0.1.0},
  url = {https://github.com/ilkimaydar/Bekle},
  note = {a manuscript that describes the method is in preparation}
}
```
<!-- end -->

## Licence

Programs: [MIT](LICENSE). Texts, plans, figures and results: [CC BY 4.0](LICENSE-TEXTS.md). The questions of the test come from RUMBA and those of the development from LongMemEval, both under the MIT licence; no question and no note of them is contained, only their lengths and what became of them, and a few short answers of LongMemEval in the tests of the scoring rule. From LoCoMo (CC BY-NC 4.0) there are counts alone. The model files are not contained either: Qwen3 and Granite 4.0, Apache-2.0. See [`THIRD_PARTY.md`](THIRD_PARTY.md).

## How it was made

Claude (Anthropic), a generative artificial intelligence system, wrote and ran the programs under the direction of the authors, who take full responsibility for the content.
