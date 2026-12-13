# StackOverflow as a Classroom: A Knowledge Network of Python Questions

**Michael Montgomery · COSC 329 Learning Analytics · Final project report**

Project option 4, StackOverflow Knowledge (1-person option)

Code, data and figures: [github.com/Mjm-117/stackoverflow-knowledge-network](https://github.com/Mjm-117/stackoverflow-knowledge-network)

## 1. Project overview

StackOverflow is a website where programmers post questions and other people answer them. This project treats it as a large open classroom, where askers are learners and answerers are teachers. I collected 2,465 questions about Python and their 3,452 answers to look at three things:

1. Who teaches whom?
2. Which users stand out as teachers or learners?
3. What level of thinking do the questions ask for?

The first two use social network analysis, which studies who is connected to whom. The third uses text analysis based on Bloom's taxonomy, a standard way for educators to describe levels of thinking. The level of each question is then drawn onto the network.

I found that these Python questions work more like a help desk than a class discussion. No two users helped each other, 98% of asker-answerer pairs interacted only once, and about half the questions were about applying a tool or fixing something broken. The level labels are approximate, since they matched the hand labels only about half the time.

## 2. Ideas used in this report

**Nodes and edges.** Each node is a user. Each edge is an arrow from a user who answered to the user who asked. If Ana answers three of Ben's questions, there is one arrow from Ana to Ben with a **weight** of 3.

**Centrality** measures how important a node is. I used four measures:

| Measure | How it is calculated | What it means here |
|---|---|---|
| Out-degree centrality | Share of the other users this user answered | How widely someone teaches |
| In-degree centrality | Share of the other users who answered this user | How many different people teach someone |
| Hub score | High if you answer people who have high authority scores | A helper who is well connected to the busy askers |
| Authority score | High if you are answered by people who have high hub scores | An asker who is helped by the well-connected helpers |

Hub and authority scores come from an algorithm called HITS, which calculates the two together. The arrows point at the person who asked, so a high authority score here means a well-helped learner and not an expert.

**Bloom's taxonomy** orders thinking into six levels, from lowest to highest: Remembering, Understanding, Applying, Analyzing, Evaluating and Creating. Each level has typical verbs. For example, *define* belongs to Remembering and *debug* to Evaluating. I used the 142-verb [Bloom's for Computing](https://ccecc.acm.org/assessment/blooms-for-computing) table from the ACM CCECC, because it includes computing verbs such as *debug*, *install* and *compile*.

## 3. Steps in the project

Steps 1–5 each have one Python script. Steps 3–5 all read the cleaned data from step 2.

| Step | Script | Input | Output |
|---|---|---|---|
| 1. Collect | `fetch.py` | Stack Exchange API | Raw JSON files |
| 2. Clean | `clean.py` | Raw JSON | `questions.csv`, `answers.csv` |
| 3. Build and filter the network | `graph.py` | The two CSVs | `edges.csv`, `top_nodes.csv`, Figure 1 |
| 4. Measure centrality | `centrality.py` | The two CSVs | `centrality.csv`, Figure 2 |
| 5. Label questions and redraw | `blooms.py` | The two CSVs and the verb table | `question_blooms.csv`, `blooms_edges.csv`, Figures 3–5 |

### Step 1: Collect the questions and answers

StackOverflow provides an official API, a service that lets a program request its public data. I asked for questions tagged `python`, posted in 2025, that have an *accepted* answer, meaning one the asker marked as solving the problem. This guarantees that every question has at least one answer to form an edge.

The script takes the newest questions first and stops at 2,500. That limit was reached at 11 April, so **the data covers 11 April to 31 December 2025**, not the full year. The script then downloads all the answers to those questions (3,522).

I chose recent questions over the most popular ones of all time. The popular ones are mostly from 2008–2012 and rarely share users, which makes a poor network.

### Step 2: Clean the data

The script removes web formatting and blocks of code, since code contains no useful Bloom's verbs. It drops posts from deleted accounts, because they have no user to place in the network, and then drops any question left without an answer.

| | Downloaded | After cleaning | Dropped |
|---|---|---|---|
| Questions | 2,500 | **2,465** | 35 |
| Answers | 3,522 | **3,452** | 70 |

### Step 3: Build the network and filter it to 20 users

Each user becomes a node, and each "answered a question by" relationship becomes an arrow. People who answer their own question are not connected to themselves, which removes 479 of the 3,452 answers from the edges. In the drawing, a bigger node means more questions and answers, and a thicker arrow means more questions answered between that pair.

The full network has 2,920 users, far too many to draw. The obvious filter is to keep the 20 most active users, but that leaves only 3 arrows, because the busiest answerers rarely answer each other. Instead, I started from the busiest user and repeatedly added the neighbour with the most links to the group so far. This gives 20 connected users and 35 arrows.

### Step 4: Measure centrality

The script calculates the four measures from section 2 for the 20 users. It also ranks each of them by hub and authority score in the full network, because choosing only 20 users affects the scores.

### Step 5: Label each question with a Bloom's level

Each question gets one level. The script tries these rules in order and stops at the first that works:

| Order | Rule | Example | Questions decided |
|---|---|---|---|
| 1 | **Title cue.** The title's wording implies a verb: error → *debug*, why → *explain*, best way → *judge*, difference → *distinguish* | "Micromamba crashes with null pointer…" → *debug* → Evaluating | 707 (29%) |
| 2 | **Title verbs.** Take the highest level among the table verbs in the title | "How to find and compare two files" → Analyzing | 478 (19%) |
| 3 | **Body verbs.** Take the most common level among the table verbs in the text | "I want to install the package" → Applying | 967 (39%) |
| 4 | **No match.** Leave the question Unclassified | | 313 (13%) |

Rule 1 is there because many questions describe a symptom without naming a skill. Each cue points to a verb in the table.

A word only counts when it is used as a verb. A tool called a part-of-speech tagger checks this, so *list* and *map* are ignored when they are Python nouns. Past-tense verbs are skipped in most cases too, because "I created a list" describes what the asker already did.

Finally, each arrow in the network is split into one arrow per level, with thickness showing the number of questions at that level.

### Step 6: Check the labels by hand

I read 80 randomly chosen questions and labelled them by hand. I used the first 40 (the *development* sample) while writing the rules. I labelled the other 40 (the *held-out* sample) after the rules were finished, without looking at the script's answers.

## 4. Test cases and their output

All four features in the original plan are complete. The [README](../README.md#planned-features) lists the files and tests for each one.

| What is tested | Testing criterion | Data used |
|---|---|---|
| TC1–TC7: each step of the code | Unit tests: the output must equal the known right answer | Small made-up inputs, written in [test_pipeline.py](../tests/test_pipeline.py) |
| TC8–TC12: the real results | The counts must match each other and this report exactly | [questions.csv](../data/questions.csv), [answers.csv](../data/answers.csv) and the results in [data/](../data) |
| Bloom's labels | Accuracy against the hand labels, compared with always guessing the most common level (section 5.5) | [blooms_spotcheck.csv](../data/blooms_spotcheck.csv) |

No model was trained in this project. The labels come from fixed rules, and the part-of-speech tagger is a ready-made one from the nltk library.

| Test | Input | Expected output | Result |
|---|---|---|---|
| TC1 Strip formatting | A question containing bold text and a code block | Plain text, 1 code block counted | Pass |
| TC2 Drop unusable posts | 3 questions: one valid, one by a deleted asker, one answered only by a deleted user | Only the valid question is kept | Pass |
| TC3 Arrow direction and weight | User 1 answers two questions by user 2, who also answers their own | One arrow, 1 → 2, weight 2 | Pass |
| TC4 Example from the assignment | A answers 10 of B's questions: 3 Remembering, 2 Analyzing, 5 Evaluating | One arrow of weight 10, which splits into three of weight 3, 2 and 5 | Pass |
| TC5 Centrality | User 1 teaches users 2, 3 and 4; user 5 teaches only user 4 | User 1 is top hub (out-degree centrality 0.75); user 4 is top authority (in-degree centrality 0.50) | Pass |
| TC6 Bloom's rules | Six questions covering each rule in step 5 | Evaluating, Understanding, Analyzing, Analyzing, Applying, Unclassified | Pass (6 of 6) |
| TC7 Interrupted download | A lost connection, then a half-finished download | Retries, then requests only the missing question | Pass |
| TC8 Clean data | The real CSVs | 2,465 questions and 3,452 answers, no duplicates, no missing users | Pass |
| TC9 Full network | The real CSVs | 2,920 users, 2,906 arrows, 0 mutual pairs, 59 repeat pairs | Pass |
| TC10 Filtered network | The real CSVs | 20 connected users, 35 arrows; top hub mozway, top authority Lucas P | Pass |
| TC11 Bloom's network | The real CSVs | Per-level arrows plus unclassified answers add up to the original network; 32 level arrows among the 20 users | Pass |
| TC12 Label check is reproducible | The 80 hand labels | The same match counts as section 5.5: 21 of 40 (development) and 19 of 40 (held-out) | Pass |

A pass on TC12 means the counts match this report, not that the labels are accurate. On accuracy, the labels did not beat the 55% baseline.

TC6 counts as six separate tests, so the program reports:

```
======================== 17 passed, 5 xfailed ========================
```

The five "xfailed" (expected failure) tests are the known bugs in section 7.

I also re-ran steps 2–5 from the raw download in a fresh installation. All the CSV files and all five figures came out identical to the ones in the repository.

## 5. Results and interpretation

### 5.1 Who teaches whom?

| Full network | |
|---|---|
| Users | 2,920 |
| Only asked / only answered others / did both | 1,789 / 1,076 / 55 |
| Asker-answerer pairs | 2,906 |
| Pairs that interacted more than once | 59 (2%) |
| Pairs who helped **each other** | **0** |
| Answers given by the busiest answerer / the busiest 20 | 5% / 23% |
| Answerers who helped only once | 769 of 1,131 (68%) |

*Shares of answers leave out people answering their own questions.*

![Figure 1. The 20-user network. Blue users only answer, orange users only get answered, green users do both.](../figures/user_graph.png)

Only 2% of users both asked and answered. Most people appear once, while the busiest 20 answerers gave almost a quarter of the answers. In a class discussion I would expect people to swap roles and talk to each other more than once, and that rarely happens here.

### 5.2 Which users stand out?

![Figure 2. Hub and authority scores for the 20 users.](../figures/hits.png)

| User | In-degree centrality | Out-degree centrality | Hub | Authority | Hub rank, full network | Authority rank, full network |
|---|---|---|---|---|---|---|
| mozway | 0 | **0.474** | **0.271** | 0 | 21 | – |
| chrslg | 0 | 0.316 | 0.182 | 0 | 6 | – |
| Aadvik | 0.105 | 0.368 | 0.180 | 0.073 | 17 | 7 |
| furas | 0 | 0.368 | 0.167 | 0 | **1** | – |
| jackal | 0.053 | 0.158 | 0.123 | 0.075 | 2 | 237 |
| PaulS | 0 | 0.158 | 0.077 | 0 | 36 | – |
| Lucas P | **0.211** | 0 | 0 | **0.098** | – | 166 |
| Despicable me | 0.158 | 0 | 0 | 0.085 | – | 16 |
| Rapid1898 | 0.105 | 0 | 0 | 0.074 | – | 5 |
| Arafat R. | 0.105 | 0 | 0 | 0.062 | – | 235 |
| Matta | 0.105 | 0 | 0 | 0.062 | – | 232 |
| orange | 0.105 | 0 | 0 | 0.062 | – | 282 |
| Giampaolo Levorato | 0.105 | 0 | 0 | 0.062 | – | 284 |
| Jessica | 0.105 | 0 | 0 | 0.062 | – | 157 |
| learner | 0.158 | 0 | 0 | 0.051 | – | 11 |
| AL-zami | 0.105 | 0 | 0 | 0.048 | – | 18 |
| SpinningCubes | 0.105 | 0 | 0 | 0.048 | – | 23 |
| lane-h-rogers | 0.105 | 0 | 0 | 0.048 | – | 323 |
| Daniel Louw | 0.105 | 0 | 0 | 0.048 | – | 34 |
| So Few Against So Many | 0.105 | 0 | 0 | 0.042 | – | 161 |

*A dash means the score is zero, so the rank has no meaning.*

- 18 of the 20 users have either a hub score or an authority score, but not both. Teachers and learners are mostly separate groups.
- Aadvik and jackal are the only two who both ask and answer. In a class, they would be the students who have started helping others.
- furas answered the most people (143) and is the top hub in the full network, but 82 of those people got no answer from anyone else, so they don't appear in a group built around shared askers. mozway answered 45 people, and only 7 had no other helper, so mozway ranks first within the 20.
- Lucas P and Rapid1898 each received four answers within the group. Lucas P scores higher because the answers came from four people, while three of Rapid1898's came from jackal.

### 5.3 What level of thinking?

![Figure 3. Number of questions at each Bloom's level.](../figures/blooms_distribution.png)

- About half the questions were labelled Applying (25%) or Evaluating (26%). Three in four Evaluating questions are bug reports.
- Only 14% were labelled Remembering or Understanding. People may be getting simple answers from search engines or AI assistants before they post, but the data can't confirm that.
- Evaluating questions average 1.34 answers, against 1.55 for Remembering. This may be because a bug often has only one fix.

### 5.4 Putting the levels on the network

![Figure 4. The Bloom's network, with one arrow per level between each pair.](../figures/blooms_combined.png)

![Figure 5. The same network split into one panel per level.](../figures/blooms_by_level.png)

The 35 arrows become 32 level arrows. The other three disappear because their questions are Unclassified.

- In the full network, only 24 of 2,524 pairs cover more than one level, mainly because most pairs interact only once.
- Creating makes up 14 of the 32 arrows (44%), against 17% of all questions. This is weak evidence, because a question answered by four people produces four arrows. The 14 arrows come from only 7 different questions, and some of those, such as "How to fill values in a Dataframe depending on values around it", could be called Applying.

### 5.5 How far can the labels be trusted?

| Agreement with the hand labels | Development (40) | Held-out (40) |
|---|---|---|
| Verb table only, without title cues | 10 (25%) | 10 (25%) |
| **Full rules, with title cues** | **21 (52%)** | **19 (48%)** |
| Always guessing "Applying" | 19 (48%) | 22 (55%) |

The title cues roughly doubled the agreement, but the final rules still do no better than always guessing the most common level. On the held-out sample:

- Evaluating worked well. The rules found 7 of the 8 Evaluating questions, because bug reports use recognisable wording.
- Creating was over-used. I labelled 22 questions Applying, and the rules called 8 of them Creating. "How to make a chart" uses a Creating verb but asks for a routine use of a library.
- Understanding was often missed (3 of 7 found), because people ask for explanations without using the word "explain".

The Bloom's results are best read as a description of the words people use when asking.

## 6. Discussion

### 6.1 Expected and unusual results

Some results fit what a question and answer site is for. A small group of regulars gives a large share of the answers, and many questions are about code that doesn't work.

Three results were more unusual:

- **No two users helped each other.** Some imbalance is normal, but there was not one mutual pair in 2,906. Part of the reason is that only 55 users both asked and answered, so there were few chances for it to happen.
- **The top hub depends on the view.** mozway is first among the 20 users but 21st in the full network, where furas is first. Hub scores depend on who else is included, so they should be read together with the full ranks.
- **The labelling rules did worse than guessing.** Matching verbs from a published table gave 48% on the held-out sample, below the 55% from always guessing Applying.

### 6.2 Trying other settings

I re-ran the analysis with different settings to see which results hold up (`tests/compare_settings.py`).

| Setting changed | Result |
|---|---|
| Group size: 10, 15, 20, 25, 30, 40 or 50 users | mozway is the top hub every time. Lucas P is the top authority up to 25 users, and DGMS89 from 30 up. |
| Title rule: lowest or most common level, instead of highest | 20 or 19 of 40 held-out matches, against 19 now |
| Body rule: highest or lowest level, instead of most common | 19 or 17 of 40 |
| No title cues | 10 of 40 |

The top hub among the well-connected users is a stable result, but the top authority is not. For the labels, only the title cues made a real difference. Changing how the verbs are counted moves the score by two questions at most, so better accuracy would need a different technique, such as the trained classifier suggested in section 8.

### 6.3 What kind of classroom is this?

The network shows brief, one-way contacts, and the text shows mostly practical problems. Both fit a help desk, where someone arrives with a problem, gets it solved and leaves.

For teaching, this suggests StackOverflow is useful for a student who is stuck on something specific, but it doesn't replace class discussion, where the same people return to a topic and build on it. The 55 users who both ask and answer come closest to that. An instructor building a learning community could look for students like them.

## 7. Buggy code

The bugs I found while building the project have already been fixed. The ones below were found at the end, with Claude's help, by testing unusual inputs and re-reading the code. I left them unfixed so that the code still produces exactly the numbers in this report. For the labelling bugs, I measured how much a fix would change.

| # | Where | What goes wrong | Effect | Fix |
|---|---|---|---|---|
| B1 | `blooms.py`, `table_verbs` | The script is meant to ignore "using", but a separate rule always counts the first word of a title or body. "Using a column value to **find**…" is labelled Applying instead of Remembering. | 16 of 2,465 labels | Apply the "using" check to the first word too |
| B2 | `blooms.py`, `INTENT_CUES` | "Is it possible to change the font…" is treated as a judgement and labelled Evaluating. It is really a "how do I" question. | 10 labels | Remove "possible" from that cue |
| B3 | `blooms.py`, `INTENT_CUES` | Cues such as "doesn't work" only match a straight apostrophe, not a curly one (’). | 0 labels here, but could affect new data | Convert curly apostrophes first |
| B4 | `fetch.py`, `get` | The download retries after a lost connection, but stops with an error if the server is too slow to reply. | Download has to be restarted | Retry on timeouts as well |
| B5 | `fetch.py`, `main` | Questions are saved only after the last page. If the daily request limit runs out before then, they are all lost. Answers are saved as they arrive. | Lost progress | Save after every page |
| B6 | `blooms.py`, `plot_by_level` | The panel titles in Figure 5 say "14 questions" but count arrows, so a question with several answerers is counted several times. Some names are also cut off at the panel edges. | Misleading titles in Figure 5 | Count different questions; widen the margins |

**Fixing B1–B3 together would change 26 labels (1%).** No level would move by more than 12 questions, and agreement with the hand labels would stay at 21 and 19 out of 40. The conclusions would not change. B1–B5 each have a test.

## 8. Limitations and future improvements

**Limitations**

- The data covers one language, under nine months, and only questions with an accepted answer. Learners whose questions were never solved are missing.
- Comments are not included, although a lot of informal help happens there. Some two-way exchanges may therefore be hidden.
- I chose the 20-user group for being well connected, so it does not represent typical users.
- I labelled only 80 questions, and another reader might disagree with some of the labels.

**Future improvements**

1. Fix the bugs in section 7 and re-run everything.
2. Have two people label about 300 questions and measure how often they agree.
3. Replace the verb rules with a trained text classifier or a language model, and check that it beats the 55% from always guessing "Applying".
4. Include comments and unanswered questions, to see whether two-way discussion happens there and who gets no help.
5. Follow users like Aadvik and jackal over time, to see whether they ask less and answer more.
6. Compare other tags, such as `java`, to see whether the pattern is specific to Python.

## 9. Reflection

Two early approaches didn't work. Drawing the 20 most active users gave a network with only 3 arrows, because the busiest answerers rarely answer each other. I switched to growing a group from the busiest user, which made a readable graph but over-represents well-connected people. For Bloom's, matching verbs alone labelled 53% of questions as Applying, mostly because of the word "using". After I excluded that word, verbs alone still matched only 25% of the hand labels, so I added the title cues.

I also had to rethink some concepts from class. I think of an "authority" as an expert, but in this network it is the person getting the help. Bloom's verbs were written for learning objectives, so "create" in a StackOverflow question often means something much more routine than it does in a course outline.

The hand-labelled sample was the most useful check I did. The Bloom's chart looks reasonable by itself, and I would have trusted it too much without knowing that about half the labels are wrong. Next time I would label a sample before writing any rules.

The project also can't show whether anyone learned. An accepted answer means the problem was solved, but the asker may not understand why. Following the same users over time would be a better way to study that.

## 10. Running the code, and privacy

The [README](../README.md) explains how to install and run everything. The cleaned data is included, so steps 3–5 run without an API key.

The repository contains no keys or passwords. The data is public StackOverflow content (CC BY-SA) from the official API. It includes public display names and user IDs, which are needed to build the network.

More detail is in the weekly write-ups on [centrality](week11_centrality.md) and [Bloom's levels](week12_blooms.md). There is also a [presentation video](https://drive.google.com/file/d/1LfVJCKWACxNs_4oscfynylp7uPeJIh3t/view?usp=sharing).

## 11. Use of generative AI

I used Claude (Sonnet 5.5 and Opus 5.5), through Claude Code, as an assistant for the code, tests, write-ups and slides. It also helped me draft and format this report and find the remaining bugs in section 7. I reviewed and edited the work it completed and am responsible for the final content.
