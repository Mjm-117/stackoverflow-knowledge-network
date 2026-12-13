# StackOverflow Knowledge Network

Build and analyze a knowledge network from StackOverflow, treating it as a massive, open-source classroom. The project combines social network analysis with text analysis to understand how users interact.

## Planned features

**Project status: complete.** All four features in the original plan work and are tested. There are six [known bugs](#known-bugs), and none of them changes the conclusions.

| Planned feature | Code | Output | Tests | Status |
|---|---|---|---|---|
| 1. **Extract data** for one tag from the Stack Exchange API and save it to CSV | `src/fetch.py`, `src/clean.py` | `data/questions.csv`, `data/answers.csv` | TC1, TC2, TC7, TC8 | Done (bugs B4, B5) |
| 2. **Directed graph** of users, answerer → asker. Node size = activity, edge thickness = questions answered, filtered to 20 users | `src/graph.py` | `data/edges.csv`, `data/top_nodes.csv`, `figures/user_graph.png` | TC3, TC9, TC10 | Done |
| 3. **Centrality report**: in-degree, out-degree, hub and authority, with an explanation | `src/centrality.py` | `data/centrality.csv`, `figures/hits.png`, [report section 5.2](docs/report.md#52-which-users-stand-out) | TC5, TC10 | Done |
| 4. **Bloom's taxonomy**: a level for each question, and one edge per level between a pair of users | `src/blooms.py`, `data/blooms_verbs.csv` | `data/question_blooms.csv`, `data/blooms_edges.csv`, `figures/blooms_*.png` | TC4, TC6, TC11, TC12 | Done (bugs B1, B2, B3, B6) |

The tests are in `tests/test_pipeline.py`, and [section 4 of the report](docs/report.md#4-test-cases-and-their-output) lists the input, expected output and result of each one. The hand labels used to check the Bloom's levels are in `data/blooms_spotcheck.csv`.

## Progress

Full spec, design decisions and weekly plan: [docs/project_plan.md](docs/project_plan.md).

| Week | Task | Status |
|---|---|---|
| 8 | Setup, API access, fetch script | done (`src/fetch.py`) |
| 9 | Pull Q&A, save to CSV, clean | done (`src/clean.py`, `data/questions.csv`, `data/answers.csv`) |
| 10 | Directed user graph, ~20-node filter, drawing | done (`src/graph.py`, `figures/user_graph.png`) |
| 11 | In/out-degree, hub and authority, interpretation | done (`src/centrality.py`, [docs/week11_centrality.md](docs/week11_centrality.md)) |
| 12 | Bloom's classification and per-level graphs | done (`src/blooms.py`, [docs/week12_blooms.md](docs/week12_blooms.md)) |
| 13 | Final write-up and presentation | done ([docs/report.md](docs/report.md), [PDF](docs/report.pdf), [presentation/](presentation/), [video](https://drive.google.com/file/d/1LfVJCKWACxNs_4oscfynylp7uPeJIh3t/view?usp=sharing)) |
| 14 | Test cases, final checks and submission | done (`tests/`, [docs/report.pdf](docs/report.pdf)) |

## Structure

```
data/          cleaned CSVs and results (raw API JSON goes in data/raw/, git-ignored)
src/           fetch.py -> clean.py -> graph.py -> centrality.py -> blooms.py
tests/         test cases for each feature and known bug, and a comparison of settings
figures/       generated plots
docs/          final report, project plan, weekly write-ups
presentation/  slides
```

## How to run the code

You need git and Python 3.11 or newer (tested with 3.14). Run everything from the repository folder.

**1. Get the code and install the packages**

```
git clone https://github.com/Mjm-117/stackoverflow-knowledge-network.git
cd stackoverflow-knowledge-network
python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # macOS / Linux
pip install -r requirements.txt
```

**2. Run the analysis on the included data.** No API key or download of StackOverflow data is needed, because the cleaned CSVs are in `data/`.

```
python src/graph.py         # data/edges.csv, data/top_nodes.csv, figures/user_graph.png
python src/centrality.py    # data/centrality.csv, figures/hits.png
python src/blooms.py        # data/question_blooms.csv, data/blooms_edges.csv, figures/blooms_*.png
```

`graph.py` should print `full graph: 2920 users, 2906 edges` and `filtered: 20 users, 35 edges`. `blooms.py` downloads nltk's part-of-speech tagger (a few MB) the first time it runs.

**3. Run the tests**

```
pip install pytest
python -m pytest tests -v
```

Expected result: `17 passed, 5 xfailed`. The five "xfailed" tests are known bugs B1–B5 below. `python tests/compare_settings.py` reproduces the settings comparison in section 6.2 of the report.

**4. Optional: collect the data again**

```
python src/fetch.py --tag python --from-date 2025-01-01 --to-date 2026-01-01 --max-questions 2500
python src/clean.py         # raw JSON -> data/questions.csv, data/answers.csv
```

This overwrites the included CSVs. The numbers will differ a little from the report, because questions and answers on StackOverflow keep changing. `fetch.py` gets the newest questions in the date window that have an accepted answer, then all their answers. If the daily request limit runs out while it is fetching answers, run the same command again to resume.

It works without an API key (300 requests a day, at most 2,500 questions). For a higher limit, copy `.env.example` to `.env` and paste in a free [Stack Apps](https://stackapps.com/apps/oauth/register) key.

## Known bugs

None of these is fixed, so that the code still produces exactly the numbers in the report. B1–B5 each have a test in `tests/test_pipeline.py`. [Section 7 of the report](docs/report.md#7-buggy-code) explains them all, with their effects and fixes.

| # | Where | Bug |
|---|---|---|
| B1 | `blooms.py`, `table_verbs` | "Using" is meant to be ignored but still counts as a verb when it is the first word |
| B2 | `blooms.py`, `INTENT_CUES` | "Is it possible to ..." questions are labelled Evaluating |
| B3 | `blooms.py`, `INTENT_CUES` | Title cues miss curly apostrophes ("doesn’t work") |
| B4 | `fetch.py`, `get` | A read timeout stops the download instead of being retried |
| B5 | `fetch.py`, `main` | Running out of quota while fetching *questions* loses the pages already fetched |
| B6 | `blooms.py`, `plot_by_level` | Panel titles count arrows but say "questions", and some names are cut off |

## Data and privacy

- No keys or passwords are in this repository. `.env` (API key) and `data/raw/` (raw download) are git-ignored.
- The data is public StackOverflow content from the official API, licensed [CC BY-SA](https://stackoverflow.com/help/licensing). It includes public display names and user IDs, which are needed to build the network. Each question's `link` column points to the original post and its authors.

The Bloom's verbs (`data/blooms_verbs.csv`) come from the ACM CCECC [Bloom's for Computing](https://ccecc.acm.org/assessment/blooms-for-computing) table.

## Use of generative AI

I used Claude (Sonnet 5.5 and Opus 5.5) as an assistant for the code, tests, write-ups, slides and report. See [section 11 of the report](docs/report.md#11-use-of-generative-ai) for details.
