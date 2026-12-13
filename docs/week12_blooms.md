# Week 12: Bloom's taxonomy levels

Each question is classified at one Bloom's level, and the user graph from week 10 is redrawn with one edge per (answerer, asker, level). Reproduce with `python src/blooms.py`. Numbers below come from `data/question_blooms.csv`, `data/blooms_edges.csv` and `data/blooms_spotcheck.csv`.

## Verb table

The verbs come from the ACM CCECC **Bloom's for Computing** table ([ccecc.acm.org/assessment/blooms-for-computing](https://ccecc.acm.org/assessment/blooms-for-computing)). It has 142 verbs, including computing ones such as *debug*, *deploy*, *compile* and *configure*. The table is stored in `data/blooms_verbs.csv`.

| Level | Verbs | Examples |
|---|---|---|
| Remembering | 16 | define, find, identify, list, select |
| Understanding | 16 | classify, convert, describe, explain, interpret |
| Applying | 41 | apply, build, code, compute, install, modify, use, write |
| Analyzing | 28 | analyze, compare, distinguish, examine, trace, update |
| Evaluating | 23 | choose, debug, judge, justify, optimize, test, verify |
| Creating | 18 | construct, create, design, develop, generate, make |

## Classification rules

A question gets exactly one level. The rules are applied in this order:

1. **Intent cue in the title.** Most StackOverflow questions never name the thinking they ask for. "X crashes with null pointer error" names neither *debug* nor *evaluate*, but that is what it asks. So the form of the title is mapped to the table verb it implies:

   | Title cue | Implied verb | Level | Questions |
   |---|---|---|---|
   | error, exception, fails, crashes, doesn't work, wrong, unexpected, issue … | *debug* | Evaluating | 483 |
   | why … | *explain* | Understanding | 123 |
   | best way, should I, efficient, pythonic, is it safe … | *judge* | Evaluating | 68 |
   | difference, vs | *distinguish* | Analyzing | 33 |

2. **Table verbs in the title.** Otherwise, the question gets the highest level among the table verbs in its title (478 questions). Bloom's levels are cumulative, so "find and compare" needs Analyzing.
3. **Table verbs in the body.** If the title has no table verb, the body decides (967 questions). The level with the most matches wins, and ties go to the higher level.
4. **No match.** Otherwise the question is **Unclassified** (313, 13%). It stays in the user graph but gets no Bloom's edge.

Two checks stop common Python words from being counted as Bloom's verbs:

- **Only verbs count.** The text is part-of-speech tagged (nltk), so words like *list*, *map*, *graph*, *model* or *select* count only when they are used as verbs. The first word of a title always counts, because imperative titles ("Parse XML file …") are often mis-tagged as nouns.
- **Past tense, past participles and "using" are skipped.** In the body these mostly narrate what the asker already did ("I created a list …") or describe an error ("module not found", "x is not defined"), not what the question asks for. "Using" is skipped because it nearly always names a tool ("… using pandas").

Without the second check, 53% of questions came out as Applying, almost entirely from "use"/"using".

## Results

![Distribution](../figures/blooms_distribution.png)

| Level | Questions | Share |
|---|---|---|
| Remembering | 168 | 7% |
| Understanding | 175 | 7% |
| Applying | 626 | 25% |
| Analyzing | 123 | 5% |
| Evaluating | 644 | 26% |
| Creating | 416 | 17% |
| Unclassified | 313 | 13% |

**StackOverflow's `[python]` "classroom" works in the middle and upper-middle of the taxonomy.** Half of all questions are either Applying ("how do I use/install/convert X") or Evaluating, and three quarters of the Evaluating questions are bug reports (debugging). Pure recall and comprehension questions (Remembering and Understanding, 14% together) are rare. That makes sense: those are the questions a search engine, the documentation, or now an LLM answers before anyone posts. It also matches StackOverflow's rules, which close "too basic" and duplicate questions.

## Bloom's graph

Each edge from the week 10 graph is split into one edge per Bloom's level, with width equal to the number of the asker's questions at that level that the answerer answered.

![Bloom's graph, combined](../figures/blooms_combined.png)

![Bloom's graph, by level](../figures/blooms_by_level.png)

- On the 20 users, the 35 original edges become **32 level edges**. Three edges disappear because their only questions are Unclassified.
- **The combined drawing is not cluttered.** 33 of the 35 original edges have weight 1, so each pair has a single level. The three heavier edges each split into one classified level plus Unclassified (jackal → Rapid1898: Remembering + 2 Unclassified; mozway → jackal: Evaluating + Unclassified; chrslg → Aadvik: Evaluating + Unclassified). The per-level panels are included anyway, as the spec suggests, because they show where each level sits in the network.
- In the whole graph, only **24 of 2,524 answerer-asker pairs** span more than one level. Repeated help between the same two people is rare (week 11), so a "multi-level tutoring relationship" almost never happens.
- **Creating dominates the dense core.** 14 of the 32 edges (44%) are Creating, against 17% of questions overall. The askers that several regulars have in common tend to ask "how do I make/build/generate …" questions. These are open-ended enough to draw more than one regular answerer. **Caution (added in week 14):** the 14 edges come from only 7 different questions, because one question with several answerers gives several edges, so this is weak evidence.

## Which levels the top answerers handle

Share of each answerer's answers by the asker's Bloom's level (top 10 answerers by answers given; full dataset):

| Answerer | Answers | Rem. | Und. | App. | Ana. | Eval. | Cre. | Uncl. |
|---|---|---|---|---|---|---|---|---|
| furas | 149 | 5% | 7% | 23% | 7% | **29%** | 17% | 13% |
| mozway | 51 | 8% | 4% | 22% | 6% | 14% | **24%** | 24% |
| jackal | 45 | 11% | 7% | 20% | 0% | 18% | 20% | 24% |
| Ajeet Verma | 35 | 6% | 3% | 29% | 3% | **34%** | 11% | 14% |
| jqurious | 32 | 13% | 3% | **41%** | 3% | 19% | 16% | 6% |
| PaulS | 30 | 17% | 10% | 13% | 7% | 7% | **23%** | 23% |
| jsbueno | 30 | 10% | 10% | 20% | 7% | 20% | 20% | 13% |
| Nick ODell | 29 | 7% | 7% | 17% | 10% | **45%** | 10% | 3% |
| André | 27 | 7% | 7% | **37%** | 4% | 26% | 15% | 4% |
| chrslg | 27 | 15% | 0% | 15% | 4% | 11% | **30%** | 26% |

- **As a group, the regulars are not specialists.** The top 20 answerers' answers split across the levels almost exactly like everyone else's (e.g. Evaluating 23% vs 25%, Creating 19% vs 18%). Regulars answer whatever comes in.
- **Individual regulars do lean.** Nick ODell is a debugger (45% Evaluating). jqurious and André handle Applying "how do I do X in pandas/polars" questions. mozway, PaulS and chrslg lean towards Creating. furas, the biggest hub (week 11), covers every level, which is part of why furas reaches so many askers.

## Other patterns by level

| Level | Median views | Mean answers | Median asker reputation |
|---|---|---|---|
| Remembering | 157 | 1.55 | 169 |
| Understanding | 153 | 1.42 | 171 |
| Applying | 170 | 1.37 | 190 |
| Analyzing | 159 | 1.43 | 131 |
| Evaluating | 163 | 1.34 | 128 |
| Creating | 142 | 1.46 | 128 |

The differences are small. Two are worth noting:

- **Remembering questions attract the most answers and Evaluating (debugging) questions the fewest.** A "find/identify X" question has several quick valid answers, while a bug usually has one fix.
- **Askers of the higher-level questions (Analyzing, Evaluating, Creating) have lower reputation.** Newer users bring their own broken or half-built projects. Experienced users more often ask focused "how does X behave" questions.

## Spot check

Classification was checked by hand on two random samples of 40 questions. One person (single rater) read each question's title and body and assigned the level it actually asks for.

- The **development** sample was used while writing the rules, and the intent cues were added after reading it.
- The **held-out** sample was drawn and labelled only after the rules were fixed, without looking at the predictions.

| Sample | Agreement | Agreement on classified questions | Unclassified | "Always Applying" baseline |
|---|---|---|---|---|
| Development | 21/40 (52%) | 62% | 6 | 48% |
| Held-out | 19/40 (48%) | 50% | 2 | 55% |

Held-out confusion (rows = hand label, columns = rules):

| | Ana. | App. | Cre. | Eval. | Rem. | Uncl. | Und. |
|---|---|---|---|---|---|---|---|
| Analyzing | 1 | 1 | | | | | |
| Applying | 3 | 7 | **8** | 1 | 2 | 1 | |
| Creating | | | 1 | | | | |
| Evaluating | | | | **7** | | 1 | |
| Understanding | | 1 | 1 | 2 | | | 3 |

**The verb rules agree with a human reader about half the time, which is no better than always guessing the most common level.** That is an important finding in itself, and the errors have a clear pattern:

- **Evaluating is reliable.** 7 of 8 hand-labelled Evaluating questions were caught, and 7 of the 10 questions predicted Evaluating were right. Bug reports have a recognisable form.
- **Creating is over-assigned.** "How to make a chart", "create a table" or "build a script" use Creating verbs, but to a reader they ask for a routine application of a library (8 of the 22 hand-labelled Applying questions). The verb table was written for *learning objectives*, where "create" means producing something new. In a question, "create" is just an everyday word for "do".
- **Understanding is under-detected.** People ask for an explanation without saying "explain" ("Subtlety in initializing attributes …", "In-place vs O(1) space").

So the Bloom's results above are best read as **"what verbs people use when asking"**, not a precise measure of the thinking each question demands. The level distribution and the Evaluating findings are the most trustworthy. The Creating share is likely inflated at the expense of Applying.

## Limitations

- Single rater for the spot check, with 80 labelled questions. No inter-rater agreement was measured.
- One level per question, although real questions often mix levels (e.g. "why does this fail and how do I fix it").
- Intent cues are hand-written heuristics on top of the verb table, and the spec asks for the verb table. They are reported separately (`source = intent` in `data/question_blooms.csv`), so the pure verb-table result can be recovered.
- Code blocks are removed before matching. Some questions are almost entirely code and end up Unclassified.
