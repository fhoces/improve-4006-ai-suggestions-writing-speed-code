# Improvement report: AI suggestions and writing speed per accepted suggestion, India and the United States

| | |
|---|---|
| Study | AI Suggestions Homogenize Writing Toward Western Styles and Diminish Cultural Nuances |
| Authors | Dhruv Agarwal, Mor Naaman and Aditya Vashistha, 2025 (CHI 2025) |
| Version used | arXiv 2409.11360 version 3, 12 March 2025, the text of the CHI 2025 article: https://arxiv.org/abs/2409.11360v3 (publisher's page: https://doi.org/10.1145/3706598.3713564) |
| Census score before | 3 of 7: method described in detail; the experiment, its measures and its tests are printed; no code or data published |
| Census score after | 4 of 7 (proposed): code written from the paper, from the session records it describes to the main number, tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 29 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 3.24 dollars at API list prices: 1.57 for the searches, the code and its checks and 1.67 for the second check and this repository |

## 1. Summary
The authors published no code and no data, so the main number could not be run by anyone. This improvement adds code that goes from the records the paper describes (a participant table, the log of the writing portal, the final essays) to the main number: productivity per accepted suggestion by country and the Mann-Whitney U test with Cliff's delta. The code is tested on made-up files only, so the new score means the analysis can now be run as soon as the records exist, not that the number was obtained again.

## 2. What the authors published
The paper (arXiv version 3 and the CHI 2025 article) prints the design, the measures, the tests and the prompt of the language model. No code or data. Searched on 29 December 2026: GitHub repository search by title words and by arXiv number (no result), the list of public repositories of the first author on GitHub (a text box component with AI suggestions, not named in the paper and with no data or analysis; nothing for this study), DataCite (no candidate), the arXiv record (version 3 is the latest), Zenodo by title (no record of this study). The census reading of 25 December 2026 had opened the first author's web page (links to the paper, a video and press items for this study, no code or data) and run two web searches, which returned copies of the paper (one in the National Science Foundation repository) and a university news story, with no code or data. The publisher's page refuses automated access, so its supplementary files are not checked here.

## 3. What was improved
`code/pipeline.py` and `code/run_all.py` compute, for each writing task, the number of words in the essay, the seconds taken, and the suggestions shown and accepted, from the portal log and the essays. They keep the AI condition and the four writing tasks, compute words per second divided by suggestions accepted, keep essays with up to seven accepted suggestions, and test India against the United States with the Mann-Whitney U test and Cliff's delta (section 3.5.1, section 4.1.3, footnotes 6 and 7, Figure 5(c)).

`code/settings.json` holds every choice the paper leaves open as a named switch, with its place in the paper.

`code/make_fake.py` makes made-up files with the paper's group sizes (60 Indian and 58 American participants; 36 and 29 in the AI condition), four writing tasks and an attention check each, and a log ordered by time as a database export would be. Every other value in them is invented.

## 4. How it was checked
The builder ran 17 checks on 29 December 2026 and all passed. The second check added one more; 18 of 18 now pass (`out/checks.txt`).
- Four small cases worked out by hand (`test/tiny/`): the default settings and three other settings give the hand values of U, Cliff's delta and the sizes of the groups.
- The paper's two other U tests of section 4.1.1 (U = 10614 with D = 0.27; U = 10748 with D = 0.29) agree with our convention D = 2U/(n1 n2) - 1 for the Indian sample, with n1 n2 = 144 x 116 tasks. This supports the task as the unit of the test and the direction of U.
- A second version of the main step, written separately in plain Python (`test/reference.py`), agrees with the code in all 24 combinations of the switches, on two made-up sets.
- Nine planted errors, each a changed copy of the code, must disagree with the second version: attention check kept, cap "less than seven" instead of "up to seven", No AI condition kept, essays matched to tasks by participant only, country groups swapped, participant means in place of tasks, division by suggestions shown instead of accepted, submit time of the participant's last task, essays with no accepted suggestion not dropped. All nine are caught. Eight are caught under the default settings. Keeping the No AI condition changes nothing under the defaults, because those essays have no accepted suggestion and are dropped by the rule for zero; it is caught under the settings that keep such essays.
- A rerun from a clean copy gave identical made-up files, results and checks.
- Second check, by a separate agent on 29 December 2026: its own short version of the main step, written from the paper before it opened this code, gives the same groups, U, p and Cliff's delta on the made-up files (India 86 essays, United States 81, U = 2662.0, p = 0.0086, D = -0.236). It planted six more errors: a cap on suggestions shown, accepted suggestions counted per participant, rejected suggestions added to the denominator, one writing task left out, the cap applied to the whole participant, and time left in milliseconds. The first five were caught. The last passed, because U, p and D depend on ranks only; it would still change the group means, the bar heights of Figure 5(c). A test on the means of the hand case now catches it.

## 5. What it does not do
It does not reproduce the number printed by the authors (U = 5424.0, p below 0.001, D = -0.27). The records are private; the code has never run on the authors' data. The numbers in `out/made-up-run/` come from made-up files and say nothing about the study. The measure is productivity in the AI condition divided by the suggestions accepted, as the paper defines it; it is not a difference against the No AI condition. The other results of the paper (similarity of essays from text embeddings, the reading of cultural content) are not covered. No language model is called.

## 6. Choices the paper does not state
Each is a switch in `code/settings.json`; the list with places is `out/choices.tsv`.
- Essays with no accepted suggestion: dropped by default, because the measure is undefined there and the bars of Figure 5(c) are finite. Alternatives: kept as infinite (what a plain division would give) or kept as zero. The printed U and D imply that some essays were left out (n1 n2 between about 14,760 and 14,960, against 16,704 for all tasks), by the cap and perhaps by the rule for zero, but cannot tell which rule for zero was used.
- Unit of the test: the task (essay), by default, from the arithmetic of section 4.1.1 above. Alternative: the mean of each participant.
- Up to seven accepted suggestions: inclusive.
- Words in the essay: split on white space by default; alternative: word characters only.
- Which words count: all words of the final essay, as in the formula of section 3.5.1 (item 4). The prose of the same item says "words written by the user per second", which could mean only the words the participant typed, without the accepted suggestions. That reading is not a switch: it needs the text of each accepted suggestion, which the log may hold.
- Seconds taken: from the start of the task to its submission by default; alternative: from the first character typed.
- Direction: U and D are those of the Indian sample. Two-sided test; the p value method is the default of the statistics library.

## 7. How to get the data
The participant table, the portal log and the essays are held by the authors (Cornell University). No access route is published; a request to the authors is the only way. The code expects three files, `participants.csv`, `events.csv` and `essays.csv`, with the columns listed at the top of `code/pipeline.py`; real records will need their column names mapped to these. The repository holds no data.

## 8. How to run it
Python 3.11 with pandas 2.2, numpy 1.26 and scipy 1.13.
- Made-up files: `python3 code/make_fake.py test/fake --seed 1` (and `test/fake2 --seed 2`).
- The main number: `python3 code/run_all.py <inputs folder>` (optional `--settings` and `--out`).
- The tests: `python3 test/test_all.py`.

## 9. Files
original/: none (the authors published no code or data).
improved/: `code/` (pipeline, runner, settings, generator of made-up files), `test/` (hand cases, second version, planted errors, made-up files), `out/` (checks, choices, the made-up run), `log/frozen.txt` (the choices fixed before any run).
