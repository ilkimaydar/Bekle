# Our tables
Written by `export_bekle_tables.py` from the files in this folder.

**Right answers in the test, percent of the questions, averaged over all waits from 1.3 to 16.7 seconds, with 95 percent intervals; and how many points each way lies behind the rule. The test asked for clear leads over the largest file with time for one note and over always the 0.6B file, both on several-day questions; it was not passed. Three notes: made after the test, the mean of two and four** (`ways.csv`)

| What the seconds are spent on | Several-day questions | Behind the rule | One-day questions | Behind the rule | Both, as they occur | Behind the rule |
|---|---|---|---|---|---|---|
| the rule: four notes first, then size | 23.4 [18.7, 28.0] | – | 50.4 [43.1, 57.5] | – | 38.6 [33.9, 43.4] | – |
| the largest file that has time for three notes (an estimate) | 23.4 [18.8, 28.0] | -0.1 [-0.4, 0.3] | 50.5 [43.1, 57.6] | -0.1 [-0.6, 0.4] | 38.7 [34.0, 43.4] | -0.1 [-0.4, 0.3] |
| the plan with the best forecast from the development questions | 23.0 [18.4, 27.6] | 0.4 [-0.3, 1.0] | 50.6 [43.2, 57.7] | -0.2 [-1.5, 1.1] | 38.6 [33.9, 43.3] | 0.1 [-0.8, 0.8] |
| the plan that did best on the other half of the dialogues | 23.0 [18.5, 27.5] | 0.4 [-0.6, 1.4] | 49.7 [42.4, 57.0] | 0.7 [-0.9, 2.1] | 38.1 [33.4, 42.8] | 0.6 [-0.3, 1.4] |
| the rule with eight notes in place of four | 22.5 [18.0, 27.0] | 0.9 [-0.8, 2.4] | 49.9 [43.1, 56.7] | 0.5 [-1.9, 2.8] | 38.0 [33.5, 42.4] | 0.7 [-0.7, 2.0] |
| the largest file that has time for two notes (the rule with two in place of four) | 22.3 [17.9, 26.6] | 1.1 [0.1, 2.1] | 49.2 [42.0, 56.3] | 1.1 [-0.7, 2.9] | 37.5 [32.9, 42.1] | 1.1 [-0.0, 2.2] |
| always the 1.7B file | 21.5 [17.3, 25.8] | 1.8 [-0.3, 4.0] | 49.7 [42.4, 56.9] | 0.7 [-2.9, 4.0] | 37.4 [32.7, 42.2] | 1.2 [-1.1, 3.3] |
| always the 1.7B file, at most four notes | 21.2 [16.6, 25.9] | 2.2 [-0.3, 4.5] | 47.9 [39.8, 55.6] | 2.5 [-0.7, 5.7] | 36.3 [31.3, 41.2] | 2.4 [0.2, 4.6] |
| the largest file that has time for one note | 20.3 [16.2, 24.4] | 3.1 [1.7, 4.5] | 48.2 [40.8, 55.2] | 2.2 [-0.5, 4.7] | 36.1 [31.5, 40.6] | 2.6 [1.0, 4.1] |
| always the 0.6B file | 19.7 [14.9, 24.7] | 3.7 [-0.1, 7.3] | 42.6 [35.2, 50.3] | 7.7 [1.5, 13.6] | 32.7 [28.2, 37.3] | 6.0 [2.3, 9.7] |

**Wait by wait on the measured server: what the rule takes for a question of mean length, and right answers of four ways, percent** (`waits.csv`)

| Wait (s) | The rule takes | Seconds | Several-day: rule | Several-day: largest | Several-day: always 0.6B | Several-day: always 1.7B | One-day: rule | One-day: largest | One-day: always 0.6B | One-day: always 1.7B |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.5 | 0.6B, 2 notes | 1.2 | 18 | 14 | 18 | 14 | 39 | 36 | 38 | 36 |
| 2.0 | 0.6B, 4 notes | 1.7 | 22 | 19 | 21 | 19 | 44 | 45 | 41 | 45 |
| 3.0 | 1.7B, 4 notes | 2.6 | 22 | 17 | 21 | 22 | 48 | 41 | 41 | 51 |
| 4.0 | 1.7B, 4 notes | 2.6 | 23 | 12 | 22 | 23 | 50 | 38 | 42 | 52 |
| 5.0 | 1.7B, 8 notes | 4.2 | 24 | 18 | 20 | 22 | 49 | 45 | 42 | 52 |
| 7.0 | 4B, 4 notes | 6.8 | 25 | 24 | 19 | 23 | 52 | 54 | 44 | 53 |
| 10.0 | 4B, 4 notes | 6.8 | 27 | 27 | 19 | 25 | 58 | 58 | 46 | 53 |
| 15.0 | 4B, 8 notes | 11.2 | 28 | 28 | 19 | 24 | 59 | 59 | 46 | 54 |

**The thirteen combinations: seconds for a question of mean length, right answers with 95 percent intervals, and what had been forecast before the test (without the common factor)** (`plans.csv`)

| File | Notes | Seconds | Several-day questions | One-day questions | Forecast, several-day | Forecast, one-day |
|---|---|---|---|---|---|---|
| 0.6B | 2 | 1.2 | 15 [11, 19] | 31 [23, 40] | 21 | 46 |
|  | 4 | 1.7 | 20 [15, 26] | 41 [32, 49] | 25 | 48 |
|  | 8 | 2.6 | 20 [15, 26] | 43 [35, 52] | 25 | 47 |
|  | 16 | 4.5 | 19 [14, 24] | 46 [37, 55] | 23 | 42 |
| 1.7B | 1 | 1.3 | 9 [6, 13] | 35 [27, 43] | 17 | 49 |
|  | 2 | 1.7 | 17 [12, 21] | 41 [32, 49] | 27 | 56 |
|  | 4 | 2.6 | 23 [18, 29] | 50 [41, 58] | 37 | 58 |
|  | 8 | 4.2 | 23 [17, 29] | 51 [43, 60] | 38 | 57 |
|  | 16 | 7.6 | 26 [21, 31] | 54 [45, 63] | 36 | 51 |
| 4B | 1 | 3.5 | 6 [3, 9] | 34 [25, 42] | 17 | 50 |
|  | 2 | 4.6 | 19 [14, 24] | 42 [34, 50] | 30 | 57 |
|  | 4 | 6.8 | 24 [19, 29] | 52 [44, 61] | 43 | 59 |
|  | 8 | 11.2 | 28 [22, 34] | 60 [52, 68] | 46 | 58 |

**Lead of the rule in three ranges of the wait, points with 95 percent intervals (counted after the test)** (`ranges.csv`)

| Questions | Wait | Rule, right (%) | over the largest file with time for a note | over always 0.6B | over always 1.7B |
|---|---|---|---|---|---|
| several-day | up to 2.6 seconds | 19.4 | +2.6 [-0.2, +5.4] | +0.3 [-1.7, +2.5] | +2.7 [-0.2, +5.5] |
|  | 2.6 to 6.8 seconds | 23.1 | +6.0 [+3.3, +8.6] | +2.3 [-2.3, +7.0] | +1.0 [-0.4, +2.3] |
|  | 6.8 seconds and more | 26.6 | +0.4 [-0.7, +1.5] | +7.5 [+2.1, +12.7] | +2.1 [-2.6, +6.6] |
| one-day | up to 2.6 seconds | 43.1 | +0.7 [-4.2, +5.2] | +3.7 [+0.3, +7.1] | +1.3 [-3.6, +5.8] |
|  | 2.6 to 6.8 seconds | 49.2 | +5.6 [+1.0, +10.1] | +6.9 [-0.4, +14.0] | -2.2 [-5.3, +0.6] |
|  | 6.8 seconds and more | 57.1 | -0.4 [-2.1, +1.0] | +11.6 [+2.3, +20.5] | +3.3 [-2.8, +9.1] |

**Lead of the rule on three machines, points with 95 percent intervals (two of them calculated: every speed a third, or three times as high)** (`machines.csv`)

| Machine | Questions | Rule, right (%) | over the largest file with time for a note | over always 0.6B | over always 1.7B |
|---|---|---|---|---|---|
| a third as fast (calculated) | several-day | 13.2 | +3.1 [+1.7, +4.5] | +0.6 [-1.2, +2.5] | +1.7 [+0.7, +2.7] |
|  | one-day | 28.7 | +2.6 [+0.2, +5.0] | +3.2 [+0.4, +5.9] | +1.2 [-0.7, +3.1] |
| the measured server | several-day | 23.4 | +3.1 [+1.7, +4.5] | +3.7 [-0.1, +7.3] | +1.8 [-0.3, +4.0] |
|  | one-day | 50.4 | +2.2 [-0.5, +4.7] | +7.7 [+1.5, +13.6] | +0.7 [-2.9, +4.0] |
| three times as fast (calculated) | several-day | 26.7 | +1.1 [+0.3, +2.0] | +7.5 [+2.6, +12.4] | +2.4 [-1.6, +6.2] |
|  | one-day | 56.6 | +0.6 [-0.8, +1.8] | +11.7 [+3.0, +19.9] | +3.1 [-2.3, +8.2] |

**What the other answers are: right, refused (the model says that it does not know), wrong, and no time for a note, percent, mean over all waits (counted after the test)** (`answers.csv`)

| Questions | Way | Right | Refused | Wrong | No time |
|---|---|---|---|---|---|
| several-day | the rule | 23.4 | 30.9 | 44.7 | 1.0 |
|  | the largest file that has time for one note | 20.3 | 37.9 | 40.8 | 1.0 |
|  | always the 0.6B file | 19.7 | 31.5 | 47.5 | 1.3 |
|  | always the 1.7B file | 21.5 | 24.4 | 52.5 | 1.6 |
| one-day | the rule | 50.4 | 25.6 | 23.8 | 0.3 |
|  | the largest file that has time for one note | 48.2 | 29.1 | 22.4 | 0.3 |
|  | always the 0.6B file | 42.6 | 29.7 | 26.7 | 0.9 |
|  | always the 1.7B file | 49.7 | 20.2 | 29.3 | 0.8 |

**How many points the rule is ahead if a right answer brings one point, a refusal nothing, and a wrong answer takes a part of a point away, with 95 percent intervals; where the lead is clear, and at which cost it is gone (counted after the test)** (`cost.csv`)

| Questions | Ahead of | Costs nothing | A quarter | One half | One point | Clear | Gone at |
|---|---|---|---|---|---|---|---|
| several-day | the largest file that has time for one note | 3.1 [1.7, 4.5] | 2.1 [0.3, 3.9] | 1.1 [-1.0, 3.3] | -0.9 [-3.8, 2.1] | up to 0.31 | 0.78 |
|  | the largest file that has time for two notes | 1.1 [0.1, 2.1] | 0.5 [-0.7, 1.7] | -0.1 [-1.6, 1.4] | -1.2 [-3.3, 0.8] | up to 0.02 | 0.47 |
|  | the largest file that has time for three notes (an estimate) | -0.1 [-0.4, 0.3] | -0.3 [-0.7, 0.2] | -0.5 [-1.0, 0.0] | -1.0 [-1.7, -0.2] | never | – |
|  | always the 0.6B file | 3.7 [-0.1, 7.3] | 4.3 [-0.0, 8.5] | 5.0 [-0.2, 10.0] | 6.4 [-0.7, 13.2] | never | – |
|  | always the 1.7B file | 1.8 [-0.3, 4.0] | 3.8 [1.3, 6.3] | 5.7 [2.9, 8.6] | 9.6 [5.9, 13.5] | from 0.05 | – |
| one-day | the largest file that has time for one note | 2.2 [-0.5, 4.7] | 1.8 [-1.1, 4.6] | 1.5 [-1.8, 4.6] | 0.8 [-3.3, 4.8] | never | – |
|  | the largest file that has time for two notes | 1.1 [-0.7, 2.9] | 1.2 [-0.8, 3.2] | 1.3 [-1.0, 3.5] | 1.4 [-1.4, 4.2] | never | – |
|  | the largest file that has time for three notes (an estimate) | -0.1 [-0.6, 0.4] | -0.1 [-0.7, 0.4] | -0.2 [-0.8, 0.4] | -0.3 [-1.1, 0.5] | never | – |
|  | always the 0.6B file | 7.7 [1.5, 13.6] | 8.5 [1.6, 14.9] | 9.2 [1.6, 16.4] | 10.7 [1.1, 19.8] | always | – |
|  | always the 1.7B file | 0.7 [-2.9, 4.0] | 2.1 [-1.8, 5.7] | 3.5 [-0.8, 7.5] | 6.3 [0.9, 11.4] | from 0.73 | – |

**How many points the rule is ahead on several-day questions if a third note had been a step: a file with time for three then gets the mean of its answers with two and with four (an estimate, counted after the test), with 95 percent intervals** (`third.csv`)

| The other way | As tested | The other way gets a third note | The rule gets one, too |
|---|---|---|---|
| the largest file that has time for one note | 3.1 [1.7, 4.5] | 2.7 [1.4, 4.1] | 3.0 [1.6, 4.4] |
| the largest file that has time for two notes | 1.1 [0.1, 2.1] | 0.6 [-0.3, 1.5] | 0.8 [-0.1, 1.8] |
| the largest file that has time for three notes (an estimate) | – | -0.1 [-0.4, 0.3] | 0.2 [-0.2, 0.6] |
| always the 0.6B file | 3.7 [-0.1, 7.3] | 3.5 [-0.2, 7.2] | 3.8 [0.1, 7.4] |
| always the 1.7B file | 1.8 [-0.3, 4.0] | 1.6 [-0.5, 3.8] | 1.8 [-0.3, 4.0] |

**How often everything that a question needs is among the first notes of a search, percent (test: a note of every needed day; development: every needed note)** (`found.csv`)

| First notes | Test, several-day | Test, one-day | Development, several-day: by words | Development, several-day: by a small embedding model | Development, several-day: both joined | Development, one-day: by words | Development, one-day: by a small embedding model | Development, one-day: both joined |
|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 69 | 0 | 0 | 0 | 59 | 46 | 47 |
| 2 | 26 | 74 | 30 | 20 | 31 | 71 | 61 | 65 |
| 4 | 45 | 79 | 63 | 53 | 65 | 78 | 73 | 75 |
| 8 | 54 | 86 | 82 | 81 | 86 | 86 | 79 | 84 |
| 16 | 61 | 88 | 87 | 92 | 92 | 86 | 88 | 90 |

**Development questions with three notes that hold everything: how often a model then answers rightly, percent with 95 percent intervals** (`reading.csv`)

| Model | Several-day questions | Questions | One-day questions | Questions |
|---|---|---|---|---|
| Qwen3 0.6B | 30 [20, 41] | 73 | 59 [48, 71] | 74 |
| Qwen3 1.7B | 49 [38, 61] | 73 | 73 [62, 83] | 74 |
| Qwen3 4B | 60 [49, 71] | 73 | 74 [63, 84] | 74 |
| Granite 4.0 1B | 57 [33, 80] | 23 | 83 [64, 97] | 23 |
| Granite 4.0 3B | 48 [24, 71] | 23 | 78 [59, 97] | 23 |

**The three files (1.7B and 4B compressed to 4 bits, 0.6B to 8 bits) on the measured server, and the wait from which each has time for four notes of mean length, also on a machine a third and three times as fast** (`files.csv`)

| File | GB | Tokens read per second | Tokens written per second | Four notes from (s) | A third as fast | Three times as fast |
|---|---|---|---|---|---|---|
| 0.6B | 0.6 | 180 | 30 | 1.7 | 5.0 | 0.6 |
| 1.7B | 1.1 | 100 | 19 | 2.6 | 7.7 | 0.9 |
| 4B | 2.5 | 38 | 7 | 6.8 | 20.3 | 2.3 |

**How far forecasts written down before the test missed the 26 measured shares, points (each with one common factor), and how much had been allowed: two thirds of the error of size alone. The forecast narrowly missed its mark** (`forecast.csv`)

| Forecast from | Mean error | At most, asked for |
|---|---|---|
| both curves and a floor for lucky answers | 5.7 | 5.6 |
| both curves without the floor | 5.2 | – |
| size alone | 8.4 | – |
| number of notes alone | 9.3 | – |

**Lead of the rule on several-day questions if the seconds of one file are 15 percent lower or higher than measured, points with 95 percent intervals** (`slower_or_faster_by_15_percent.csv`)

| File | Its seconds | over the largest file with time for a note | over always 0.6B | over always 1.7B |
|---|---|---|---|---|
| 0.6B | -15 percent | +3.3 [+1.8, +4.8] | +3.8 [-0.1, +7.5] | +2.1 [-0.0, +4.2] |
|  | +15 percent | +2.9 [+1.5, +4.2] | +3.7 [+0.0, +7.2] | +1.6 [-0.5, +3.7] |
| 1.7B | -15 percent | +2.6 [+1.3, +3.9] | +3.9 [-0.1, +7.7] | +1.2 [-0.9, +3.3] |
|  | +15 percent | +3.6 [+2.1, +5.1] | +3.6 [-0.0, +7.0] | +2.8 [+0.6, +5.0] |
| 4B | -15 percent | +3.1 [+1.7, +4.4] | +4.0 [+0.3, +7.6] | +2.2 [-0.1, +4.6] |
|  | +15 percent | +3.1 [+1.6, +4.5] | +3.4 [-0.4, +7.0] | +1.5 [-0.5, +3.5] |
