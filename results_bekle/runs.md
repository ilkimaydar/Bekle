# The runs
Google Colab, runtime without a graphics processor, 8 virtual processors (AMD EPYC 7B12), Python 3.13. The commands run inside [`study/`](../study); `python run_bekle_benchmarks.py --run NAME` starts one. The model files (4.2 GB, with the second family 7.4 GB) and the collections are fetched by the programs.

| name | minutes | what | command |
|---|---|---|---|
| timing | 38.4 | how fast five lengths are read and how fast is written, 40 whole questions by the clock, a stored state of 243 notes | `cd programs; python timing.py 45` |
| curve | 39.7 | development: 150 questions with three notes that hold everything, three files, and two files of a second family on 48 of them | `cd programs; python read.py curve 50` |
| plans 1 | 29.0 | development: thirteen combinations on 24 questions | `cd programs; python read.py plans 50 1` |
| plans 2 | 42.2 | the same on 24 more | `cd programs; python read.py plans 50 2` |
| count | 0.4 | how many questions of the test collection can be asked, and their lengths; prints numbers only | `cd programs; python count.py closed` |
| second search | 26.1 | development: the search by words against a small embedding model and both joined | `cd programs; python second_search.py` |
| test | 364.4 | the test: sixteen blocks of 28 questions, thirteen combinations each (19 to 26 minutes a block) | `cd programs; touch OPEN && for b in $(seq 1 16); do python read.py closed 50 $b; done` |
