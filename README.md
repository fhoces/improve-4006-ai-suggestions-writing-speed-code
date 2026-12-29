# Improvement of "AI Suggestions Homogenize Writing Toward Western Styles and Diminish Cultural Nuances" (Agarwal, Naaman and Vashistha)

CHI 2025, https://doi.org/10.1145/3706598.3713564

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written by the
census project from the paper, that goes from the records of the writing sessions the paper describes (participants, the log of
suggestions shown and accepted, the essays) to its main test: writing speed per accepted AI suggestion by country, compared with a
Mann-Whitney U test and Cliff's delta. The authors' records are not public, so the code has run only on made-up files and the paper's
number is not computed. Everything is in `improved/`. It holds none of the authors' files.

## Where to get the original materials

- **The paper**: https://doi.org/10.1145/3706598.3713564 (also on arXiv).
- **The data**: not published by the authors.

## Running

Python 3 with numpy and scipy. From `improved/`:

    python3 code/make_fake.py test/fake --seed 1
    python3 code/make_fake.py test/fake2 --seed 2
    python3 test/test_all.py
    python3 code/run_all.py <folder with participants.csv, events.csv and essays.csv> --out out

The two made-up sets are rebuilt byte for byte by the first two lines (they are not stored here: the event logs are over 1 MB).
