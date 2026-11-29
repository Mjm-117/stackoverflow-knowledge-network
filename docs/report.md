# StackOverflow as a Classroom: A Knowledge Network of `[python]` Questions in 2025

**Project option 4: StackOverflow Knowledge (1-person option).** Code, data and figures: [github.com/Mjm-117/stackoverflow-knowledge-network](https://github.com/Mjm-117/stackoverflow-knowledge-network).

## 1. Question

StackOverflow can be seen as a huge, open classroom: people who are stuck post questions, and others teach them by answering. This project asks three questions about that classroom for the `[python]` tag:

1. **Who teaches whom?** What does the network of answerers and askers look like?
2. **Who matters in it?** What do in-degree, out-degree, hub and authority scores say about individual users?
3. **What kind of thinking is being asked for?** At which level of Bloom's taxonomy do the questions sit, and how do those levels spread over the network?

## 2. Data

| | |
|---|---|
| Source | Official Stack Exchange API v2.3 (`/search/advanced`, `/questions/{ids}/answers`) |
| Tag | `[python]` (the most common language in university intro courses) |
| Window | Questions created 1 Jan 2025 to 31 Dec 2025 that have an accepted answer, newest first |
| Fetched | 2,500 questions and all of their answers (`src/fetch.py`; resumable, so a run that hits the daily request limit continues where it stopped) |
| After cleaning | **2,465 questions, 3,452 answers** (`src/clean.py`), created 11 Apr – 31 Dec 2025 |

Cleaning removes HTML and code blocks from the text (the code blocks are counted but contain no Bloom's verbs), drops posts by deleted accounts, and drops questions left with no answers. The results are `data/questions.csv` and `data/answers.csv`.

**Why recent questions with an accepted answer:** all-time top-voted questions are mostly from 2008–2012 and rarely share users, while one recent year gives far more repeat asker-answerer pairs. An accepted answer guarantees that the question has at least one answer to form an edge.

## 3. Method

### 3.1 The user graph (`src/graph.py`)

- **Nodes** are users.
- An **edge u → v** means *u answered a question asked by v* (answerer → asker, as the spec says).
- **Edge weight** is the number of v's questions that u answered. Self-answers are excluded.
- **Node size** is questions asked + answers given.

**Filtering to ~20 nodes.** A plain "top 20 most active users" filter returns 20 answerers with only 3 edges between them, because the most active answerers rarely answer each other. Instead, the subgraph is grown greedily from the busiest user, always adding the neighbour with the most links into the current group. This keeps the densest connected corner of the network: 6 regular answerers and the 14 askers they share, with 35 edges.

### 3.2 Centrality (`src/centrality.py`)

For each of the 20 nodes: in-degree, out-degree (counting distinct users, plus weighted versions counting questions), and weighted HITS hub and authority scores, normalised to sum to 1. Each node's rank in the full graph of 2,920 users is reported too, because the 20-node selection affects the HITS values.

### 3.3 Bloom's taxonomy (`src/blooms.py`)

Each question gets one Bloom's level, using the ACM CCECC **Bloom's for Computing** verb table (142 verbs over six levels: Remembering, Understanding, Applying, Analyzing, Evaluating, Creating). The rules, in order:

1. **Intent cues in the title** map questions that never name a verb to the table verb they imply: error / crash / doesn't work → *debug* (Evaluating); why → *explain* (Understanding); best way / should I → *judge* (Evaluating); difference / vs → *distinguish* (Analyzing).
2. Otherwise, the **highest level among table verbs in the title**.
3. Otherwise, the **most common level among table verbs in the body** (ties go to the higher level).
4. Otherwise, **Unclassified**.

A word counts as a verb only when the part-of-speech tagger tags it as one, so *list*, *map* or *model* used as Python nouns are ignored. Past-tense verbs ("I created …"), error phrases ("not found") and "using X" are also skipped, because they describe the asker's situation, not their request.

**Bloom's graph.** Each answerer → asker edge is split into one edge per Bloom's level, with width equal to the number of questions at that level. It is drawn combined and as one panel per level.

**Validation.** Two random samples of 40 questions were labelled by hand: one used to develop the rules, and one held out and labelled blind after the rules were fixed.

## 4. Results

### 4.1 The network is a one-way lecture hall, not a seminar

| Full graph | |
|---|---|
| Users | 2,920 (1,789 only ask, 1,076 only answer, 55 do both) |
| Distinct answerer → asker pairs | 2,906 |
| Pairs with more than one interaction | 59 (2%) |
| Reciprocal pairs (A helped B *and* B helped A) | **0** |
| Share of answers given by the top answerer / top 20 answerers | 5% / 23% |
| Answerers who answered only once | 769 of 1,131 (68%) |

![User graph](../figures/user_graph.png)

Most askers appear once, get help and leave. A small group of regulars carries a large share of the teaching. Nobody helps someone who has helped them, so help only flows from experts to newcomers.

### 4.2 Centrality: teachers, learners and a few bridges

![HITS](../figures/hits.png)

| User | Role | In | Out | In-degree centrality | Out-degree centrality | Hub | Authority | Full hub rank | Full auth. rank |
|---|---|---|---|---|---|---|---|---|---|
| mozway | answerer | 0 | 9 | 0 | 0.474 | **0.271** | 0 | 21 | – |
| chrslg | answerer | 0 | 6 | 0 | 0.316 | 0.182 | 0 | 6 | – |
| Aadvik | both | 2 | 7 | 0.105 | 0.368 | 0.180 | 0.073 | 17 | **7** |
| furas | answerer | 0 | 7 | 0 | 0.368 | 0.167 | 0 | **1** | – |
| jackal | both | 1 | 3 | 0.053 | 0.158 | 0.123 | 0.075 | **2** | 237 |
| PaulS | answerer | 0 | 3 | 0 | 0.158 | 0.077 | 0 | 36 | – |
| Lucas P | asker | 4 | 0 | 0.211 | 0 | 0 | **0.098** | – | 166 |
| Despicable me | asker | 3 | 0 | 0.158 | 0 | 0 | 0.085 | – | 16 |
| Rapid1898 | asker | 2 | 0 | 0.105 | 0 | 0 | 0.074 | – | **5** |
| *(11 more askers, authority 0.042–0.062)* | | | | | | |  |  | |

The full 20-row table is in [docs/week11_centrality.md](week11_centrality.md) and `data/centrality.csv`.

Because edges point answerer → asker:

- **Out-degree** is how many people a user teaches, and **in-degree** is how many people teach them. **Degree centrality** divides these by n − 1 = 19: mozway is linked to 47% of the other users as a teacher, Lucas P to 21% as a learner.
- A **hub** answers people who are also answered by other strong hubs: an expert working on the "busy" questions.
- An **authority** is an asker whose questions draw strong hubs. It does **not** mean an expert, which is the reverse of how "authority" reads on the web.

Findings:

1. **The roles barely overlap.** 18 of 20 users score on only one of hub or authority. Fourteen have out-degree 0, and four of the six regulars have in-degree 0.
2. **Degree measures volume; HITS measures where it lands.** furas answers by far the most people (143 distinct askers, about 5% of all answers) and is hub #1 in the full graph, yet mozway leads the 20-node view. mozway answers the same askers as the other regulars, while most of furas's askers get no other answer.
3. **Aadvik and jackal are the bridges.** They are the only users who both ask and answer, the students who have started to teach. jackal is full-graph hub #2, and Aadvik is authority #7.
4. **Authority rewards variety, not volume.** Lucas P tops the subgraph because four *different* regulars answered them. Rapid1898 has as many answers, but three come from one person (jackal).

### 4.3 Bloom's levels: an applied, debugging-heavy classroom

![Bloom's distribution](../figures/blooms_distribution.png)

| Remembering | Understanding | Applying | Analyzing | Evaluating | Creating | Unclassified |
|---|---|---|---|---|---|---|
| 168 (7%) | 175 (7%) | 626 (25%) | 123 (5%) | 644 (26%) | 416 (17%) | 313 (13%) |

- **Half of the questions are Applying or Evaluating.** Three quarters of the Evaluating ones are bug reports. Pure recall and comprehension questions (14%) are rare, because search engines, documentation and LLMs answer those before anyone posts, and StackOverflow closes "too basic" duplicates.
- **Askers of higher-level questions are newer users.** The median asker reputation is about 130 for Analyzing, Evaluating and Creating, against 170–190 for the lower levels. Newcomers bring their own broken or half-built projects.
- **Debugging questions get the fewest answers** (1.34 per question, against 1.55 for Remembering): a bug usually has one fix, while a "find X" question has several valid answers.

![Bloom's graph](../figures/blooms_combined.png)

![Bloom's graph by level](../figures/blooms_by_level.png)

- On the 20 users, the 35 edges become **32 level edges**; 3 drop out because their questions are Unclassified. Since 33 of the 35 original edges have weight 1, no pair splits into several classified levels, so the combined drawing stays readable. The per-level panels show where each level sits.
- **Creating dominates the dense core:** 14 of 32 edges (44%), against 17% of questions overall. Open-ended "how do I build X" questions are the ones that draw several regulars.
- Across the full graph, only **24 of 2,524 pairs** span more than one level. Tutoring relationships that climb the taxonomy, from "what is" to "how do I build", essentially never happen between the same two people.
- **The regulars are generalists as a group.** The top 20 answerers' answers split across the levels like everyone else's. Individuals do lean: Nick ODell is a debugger (45% Evaluating), jqurious and André take Applying questions, and mozway, PaulS and chrslg lean towards Creating. furas covers every level, which helps explain furas's reach.

### 4.4 How far to trust the Bloom's labels

| Sample | Agreement with hand labels | Majority-class baseline |
|---|---|---|
| Development (40) | 52% | 48% |
| Held-out (40, labelled blind) | 48% | 55% |

The rule-based classifier agrees with a human reader about half the time, which is **no better than always guessing "Applying"**. The errors have a clear pattern:

- **Evaluating is reliable** (7/8 caught, 7/10 precise). Bug reports have a recognisable form.
- **Creating is over-assigned.** "How to make a chart" and "create a table" use Creating verbs but ask for routine Applying. The verb table was written for *learning objectives*, where "create" means producing something new. In everyday questions it just means "do".
- **Understanding is under-detected.** People ask for explanations without saying "explain".

So the Bloom's results describe **the verbs people use when asking** more than the cognitive level each question truly demands. The Evaluating results are solid. The Creating share is probably inflated at the expense of Applying.

## 5. Discussion: what kind of classroom is this?

Combining the network and the text gives a consistent picture. StackOverflow's `[python]` tag in 2025 behaves like a **large help desk staffed by a few dozen volunteer tutors**, not like a classroom where peers learn from each other:

- Knowledge flows one way (no reciprocal pairs), from a few hubs to many one-time askers.
- The askers are mostly newcomers with concrete applied or debugging problems. The low-level "what is X" questions that dominate a real first-year course are largely absent; they get answered elsewhere.
- Relationships do not deepen: 98% of pairs interact once, and almost none span more than one Bloom's level.
- The few "bridge" users who both ask and answer (Aadvik, jackal) are the clearest evidence of learning over time: students turning into teachers.

For instructors, this suggests StackOverflow is a good resource for students at the *Applying/Evaluating* stage ("my code doesn't work"). It is a poor model of the dialogue-based, multi-level learning a course aims for.

## 6. Limitations

- **Scope.** One tag, one year, and only questions with an accepted answer. Unanswered questions, and the struggling askers behind them, are missing. Comments, where much informal help happens, are not counted.
- **Subgraph.** The 20-node selection shapes the HITS values, so full-graph ranks are reported alongside.
- **Bloom's labels.** One level per question; verb matching plus hand-written intent cues; held-out agreement of 48% from a single rater on 80 questions; 13% Unclassified.
- **API limits.** Without a key, the API caps a search at 25 pages, so the year was sampled newest-first up to 2,500 questions. They cover 11 April to 31 December 2025, not the whole year.

## 7. Reproduce

```
pip install -r requirements.txt
python src/fetch.py --tag python --from-date 2025-01-01 --to-date 2026-01-01
python src/clean.py
python src/graph.py
python src/centrality.py
python src/blooms.py
```

The weekly write-ups give more detail: [week 11 (centrality)](week11_centrality.md) and [week 12 (Bloom's)](week12_blooms.md).
