# How to judge the answers (for two blind readers, fixed before the seal)
You get a list with a number, a question about a person's own notes, the published answer and a given answer. You do not learn which program gave it. Work alone; do not look at the list of the other reader, at key.csv or at any other file of this study.

Write a file `reader_1_done.csv` (or `reader_2_done.csv`) with two columns, `number,right`, and one line for every number. `1` means right, `0` means wrong. Leave out none.

**Right (1):** the given answer says the same as the published one.
- Other words with the same meaning are right ("sofa" for "couch", "Peter" for "Pyotr", "2 pm" for "14:00", "about ten" for "10").
- More detail is right if it does not contradict ("a red bicycle" for "bicycle").
- An answer in a whole sentence is right if the sentence holds the published answer as its answer.

**Wrong (0):**
- another value, another person, another place, another day;
- only a part, where the published answer lists several things and one of them is missing;
- several values offered side by side, where only one is right;
- a refusal, an empty answer, or a sentence that does not answer the question.

If the published answer itself looks odd, take it as given. If you cannot decide, ask yourself: would the person who asked be served by this answer in the same way as by the published one? If yes, 1; if not, 0. Do not look anything up.
