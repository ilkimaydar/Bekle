# The counts added on 1 January 2027: what was listed before they were run

This is a cleaned copy of two lists that were written before their counts were run. Names of run folders, program names of the working copies, checksums of the
files as they stood then and remarks that belong to a manuscript are replaced or left out. Sentences under a heading that begins with "Added after" were written
later and say so. Nothing in `CHECKSUMS.txt` is touched by this file: it is not part of the seal of the test.

## First list, written 1 January 2027, 14:52 UTC, before any of the counts below was run

### What is run
Counts from stored rows only. No model is run, no text is read, no new question is drawn. All of it is made after the sealed test and is marked "counted after the
test". No sealed criterion is changed; the sealed outcome (one of two leads, test not passed) stays.

Data: the rows of this repository (`results/rows/`: test_questions, test_right, test_refused, development_questions, development_right, seconds) and
`results/seal.json`. The rows had just reproduced 651 of 651 numbers of the study (`recount_from_rows.py`, 1 January 2027).

### Common settings
448 test questions, 13 plans, waits 1.3 to 16.7 s, 400 waits spaced by ratios, speeds of the seal. Intervals: the sealed function (whole dialogues drawn
10,000 times, seed 1, widened for 26 people). A lead is clear if its 95 percent interval lies above zero. No correction for the number of counts; they are
descriptions, not claims.

**E1 Where the lead over the largest file comes from (and over the other two rivals).** For every pair of a question and a wait: correct, refused, wrong with a
needed day missing among the notes read, wrong with every day read, no plan. The lead is split by whether the rival's plan had every needed day. For the
explanation "most of the loss comes from too few notes" if, on several-day questions, at least half of the lead over the largest file arises on pairs where the
rival's plan missed a needed day. Against otherwise; then the explanation is narrowed.

**E2 Choice of the range and weighting of the waits.** Ranges: lower end 1.3, 2, 3 s crossed with upper end 8, 16.7, 30 s, waits spaced by ratios; and the sealed
range with waits spaced by seconds. "Robust" for a rival: estimate above zero in all ten settings. Report the number of settings in which the lead is clear. The
sealed setting stays the main result.

**E3 Machines on which the three models are not slowed alike.** 2,000 machines, seed 20270101. Two families: (a) each model's three speeds divided by its own
factor, log-uniform in [1/3, 3], independent; (b) one common factor log-uniform in [1/3, 3] times an own factor log-uniform in [1/1.5, 1.5]. Waits as sealed.
Point leads for all machines; intervals (2,000 draws) for the first 200 of each family. For "the rule does not depend on the machine slowing all models alike" if
in family (b) the lead over each rival on several-day questions is above zero on at least 90 percent of machines; against for a rival if below 50 percent. Also
counted: machines on which any rival is clearly ahead.

**E4 Late answers.** No test answer was clocked. For each model the 40 clocked development questions give ratios measured / formula seconds (formula with the
mean number of written tokens, as used for the choice). An answer counts only if formula x ratio <= wait; the expectation over the 40 ratios is exact. Margins:
the way plans with wait / (1 + g), g = 0, 0.1, 0.25. For if the lead over the largest file on several-day questions stays clear at g = 0; against if it turns
open. The other two rivals are reported.

**E5 Selectors that get the development answers** (same information as the choice of the number four).
B1 look-up: at every wait, each model has its largest number of notes that fits; the selector takes the one whose plan was right most often on the 48 development
questions (kinds weighted by the sealed shares; equal values: the larger model).
B2 fitted law: weighted maximum likelihood on the 48 x 13 development answers, logit = b0 + b1 log2(size/0.6) + b2 log2(min(k,4)) + b3 log2(max(k,4)/4); same
choice as B1 by fitted values. One fit, no tuning.
B3 the choice by the two curves, sealed with the study.
B4 the rule with the number n that is best on the development answers, n in 1, 2, 4, 8.
Each gets the development questions and nothing of the test. For "the rule loses nothing to selectors that need labelled questions" if none of B1 to B3 is clearly
ahead of the rule on several-day, one-day or all questions. Against if one is; then that is said.

**E6 The order of plans under which the rule is the best possible choice.** The rule with n takes, at every wait on every machine, the greatest plan that fits in
this order: plans with fewer than n notes first (by notes, then size), then plans with n or more notes (by size, then notes). For n = 1, 2, 4, 8: all ordered
pairs of the 13 plans, count pairs in which the earlier plan has the higher test accuracy, and pairs in which it is clearly higher, by kind. For n = 4 if no other
n has fewer clear violations on several-day questions; otherwise it is reported which has fewer.

**E7 Dependence on single dialogues and subgroups.** Smallest and largest lead when one dialogue is left out; leads for dialogues with fewer and with more notes
than the median; for questions whose best notes are shorter and longer than the median. Descriptive.

**E8 Cost of the choice itself.** Seconds that the choice takes per question on one machine, single thread. Descriptive.

### Added after the results of E1 to E8 were seen (1 January 2027, 15:04 UTC)
**E4b.** Because E4 shows that counting late answers removes the lead over the middle file, the cost of a wrong answer is counted again with late answers (a late
answer scores 0, like a refusal), margin 0. No criterion is set; it is a description. A correction to the text above: the development rows hold 47 questions
(35 several-day, 12 one-day), not 48.

### Added after the second count (1 January 2027, 15:57 UTC)
The second program (`second_program/upgrade_second.py`) agreed with the first except in E4 at margins 0.1 and 0.25. The cause is an error in
`added_later/upgrade.py`: at a margin it took the chosen model from the table of the shortened wait but the number of notes from the table of the full wait, so
the time needed was counted for more notes than the plan reads. Margin 0 (and with it E4b) is not affected. `added_later/upgrade_e4.py` repeats E4 with this one
line changed. The definition of the margin and the criterion stay as above. The first values are kept in `results/upgrade.json`; the corrected values are in
`results/upgrade_e4.json`.

### Added after the first splits of E7 (1 January 2027, 19:01 UTC)
The splits of E7 (notes of the dialogue, length of the sixteen best notes; several-day questions) are counted a second time with the functions of the second
program (`second_program/upgrade_second_splits.py`). Descriptive, no criterion.

## Second list, written 1 January 2027, 21:55 UTC, before its counts were run

It follows a further review of the work by a session of an AI system inside the project. That session had counted A once itself (a lead of 1.1 points over the
middle file, -0.9 to 3.1), and this was seen before the list was written. Counts from stored rows only, all after the sealed test. No sealed criterion changes.

**A. Late answers, each way at the margin that serves it best.** Margins 0, 0.1, 0.25 as in E4 (no new margin). For each way and each set of questions the margin
with the highest accuracy is taken, on the same test answers (which favours every way alike). Lead of the rule over each rival, with the sealed intervals. A lead
is clear if its 95 percent interval lies above zero. Reported whatever it is.

**B. Machines of unequal speeds (E3):** the numbers of machines, of the first 200 of each family, on which the rule is clearly ahead of each rival on several-day
questions, counted a second time on the same machines with the second program's integration and other bootstrap draws. The first count stays the one reported if
the second differs by at most 5 machines; otherwise both are reported.

Second count of A: the functions of `second_program/upgrade_second.py` (own integration over the wait, own draws).

Program of both: `added_later/late_margins.py`; values in `results/late_margins.json`.
