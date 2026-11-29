"""Bloom's taxonomy level per question, and the Bloom's user graph (week 12).

Verbs come from the ACM CCECC "Bloom's for Computing" verb table
(https://ccecc.acm.org/assessment/blooms-for-computing), stored in
data/blooms_verbs.csv as (level, verb) rows.

Classifying a question
----------------------
1. Text is lower-cased and part-of-speech tagged (nltk). A word counts as a
   table verb only when it is tagged as a present-tense, base or -ing verb
   (VB, VBP, VBZ, VBG), so "list", "map", "graph" or "model" used as Python
   nouns are ignored. Past tense and past participles (VBD, VBN) are skipped:
   in questions they narrate what the asker already did ("I created a list")
   or describe an error ("module not found", "x is not defined"). "using" is
   skipped too, as it nearly always names a tool ("... using pandas"). The
   first word of a text always counts, because imperative titles ("Parse XML
   file") are often mis-tagged as nouns. Inflected forms (uses, using;
   building; -ise spellings) map back to the table verb. "carry out" and
   "back up" are matched as two-word verbs.
2. Intent cues come first. Most questions never name what they ask the
   answerer to do, so the title's form is mapped to the table verb it
   implies (INTENT_CUES): a symptom ("error", "doesn't work", "crashes")
   implies *debug* (Evaluating), "why" implies *explain* (Understanding),
   "best way" / "should I" implies *judge* (Evaluating), and "difference" /
   "vs" implies *distinguish* (Analyzing).
3. Otherwise the title's explicit verbs decide: the question
   gets the highest level among the table verbs in its title (Bloom's levels
   build on each other, so a question asking to "find and compare" needs
   Analyzing).
4. If the title has no table verb, the body decides: the level with the most
   verb matches wins, ties going to the higher level.
5. If neither has a table verb, the question is "Unclassified". It stays in
   the full graph but gets no Bloom's edge.

A verb listed at two levels ("translate": Understanding and Analyzing)
counts for both.

Writes:
    data/question_blooms.csv     level, source (intent/title/body/none), matched verbs
    data/blooms_edges.csv        answerer -> asker edges per Bloom's level
    figures/blooms_distribution.png
    figures/blooms_combined.png  the ~20-node graph, one edge per level
    figures/blooms_by_level.png  the same nodes, one panel per level

Usage:
    python src/blooms.py --n 20
"""
import argparse
import re
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import nltk
import pandas as pd
from matplotlib.lines import Line2D

from graph import (ANSWERER_COLOR, ASKER_COLOR, BOTH_COLOR, DATA, FIGURES, build_graph,
                   interactions, load_data, role, select_top_nodes)

LEVELS = ["Remembering", "Understanding", "Applying", "Analyzing", "Evaluating", "Creating"]
UNCLASSIFIED = "Unclassified"
LEVEL_COLORS = {
    "Remembering": "#7f7f7f", "Understanding": "#1f77b4", "Applying": "#2ca02c",
    "Analyzing": "#ff7f0e", "Evaluating": "#d62728", "Creating": "#9467bd",
}
IRREGULAR = {
    "build": ["built"], "find": ["found"], "make": ["made"], "write": ["wrote", "written"],
    "choose": ["chose", "chosen"], "prove": ["proven"], "store": ["stored"],
}
PHRASES = {("carry", "out"): "carry out", ("back", "up"): "backup"}
# Many questions never name what they ask the answerer to do: a bug report
# describes a symptom, a "why" question asks for an explanation. These title
# cues map such questions to the table verb they imply. Checked in order.
INTENT_CUES = [
    (r"\b(\w*error\w*|exception\w*|traceback|crash\w*|fail\w*|bugs?|broken|wrong|incorrect|"
     r"unexpected\w*|not work\w*|(doesn't|does not|don't|isn't|won't|can't|cannot) "
     r"(work|run|find|load|import|show|display|get|connect|open|see)|issues?|problems?|"
     r"instead of|stops|hangs|freez\w*|not (showing|found|defined|recognized|updating))\b",
     "debug"),
    (r"\bwhy\b", "explain"),
    (r"\b(best|better|recommended|should i|preferred|pythonic|efficient\w*|fastest|faster|"
     r"discouraged|good practice|bad practice|is it (safe|ok|okay|possible|necessary))\b",
     "judge"),
    (r"\b(difference|differences|vs\.?|versus)\b", "distinguish"),
]
TOKEN = re.compile(r"[a-z]+(?:'[a-z]+)?")


def inflections(verb):
    """Surface forms of a base verb: -s, -ed, -ing, British -ise, a few irregulars."""
    forms = {verb}
    stems = [verb] + ([verb[:-3] + "ise"] if verb.endswith("ize") else [])
    for v in stems:
        forms.add(v)
        if v.endswith("y") and v[-2] not in "aeiou":
            forms |= {v[:-1] + "ies", v[:-1] + "ied", v + "ing"}
        elif v.endswith("e"):
            forms |= {v + "s", v + "d", v[:-1] + "ing"}
        else:
            s = v + "es" if v.endswith(("s", "sh", "ch", "x", "z")) else v + "s"
            forms |= {s, v + "ed", v + "ing"}
            if re.search(r"[^aeiou][aeiou][bdgklmnprt]$", v):  # map -> mapped, debug -> debugging
                forms |= {v + v[-1] + "ed", v + v[-1] + "ing"}
    forms |= set(IRREGULAR.get(verb, []))
    return forms


def load_verbs(path=DATA / "blooms_verbs.csv"):
    """Return {surface form: set of levels} for single words, and {phrase: levels}."""
    table = pd.read_csv(path)
    words, phrases = {}, {}
    for r in table.itertuples(index=False):
        if " " in r.verb:
            phrases.setdefault(r.verb, set()).add(r.level)
            continue
        for form in inflections(r.verb):
            words.setdefault(form, set()).add(r.level)
    phrases.setdefault("backup", set()).update(words.get("backup", set()))
    return words, phrases


def ensure_tagger():
    try:
        nltk.pos_tag(["test"])
    except LookupError:
        nltk.download("averaged_perceptron_tagger_eng", quiet=True)


def table_verbs(text, words, phrases):
    """List of (verb form, levels) for table verbs used as verbs in `text`."""
    tokens = TOKEN.findall(str(text).lower())
    if not tokens:
        return []
    tagged = nltk.pos_tag(tokens)
    found = []
    for i, (tok, tag) in enumerate(tagged):
        nxt = tokens[i + 1] if i + 1 < len(tokens) else ""
        for (head, tail), phrase in PHRASES.items():
            if tok in inflections(head) and nxt == tail and tag.startswith("VB"):
                found.append((f"{tok} {tail}", phrases[phrase]))
        if tok not in words:
            continue
        # Titles often open with an imperative ("Parse XML file") that the tagger
        # reads as a noun, so the first word of a text counts if it is a table verb.
        if i == 0:
            found.append((tok, words[tok]))
        # Past tense and past participles narrate what the asker already did
        # ("I created a list") or describe an error state ("not found", "is not
        # defined"), not what the question asks for. "using" mostly names a tool
        # ("... using pandas") rather than the task.
        elif tag in ("VB", "VBP", "VBZ", "VBG") and tok != "using":
            found.append((tok, words[tok]))
    return found


def intent_verb(title):
    """Table verb implied by the form of the title, or None (see INTENT_CUES)."""
    t = str(title).lower()
    for pattern, verb in INTENT_CUES:
        if re.search(pattern, t):
            return verb
    return None


def classify(title, body, words, phrases):
    implied = intent_verb(title)
    if implied:
        levels = words[implied]
        return max(levels, key=LEVELS.index), "intent", [(f"({implied})", levels)]
    t = table_verbs(title, words, phrases)
    if t:
        levels = {lvl for _, lv in t for lvl in lv}
        return max(levels, key=LEVELS.index), "title", t
    b = table_verbs(body, words, phrases)
    if b:
        counts = Counter(lvl for _, lv in b for lvl in lv)
        best = max(counts, key=lambda lvl: (counts[lvl], LEVELS.index(lvl)))
        return best, "body", b
    return UNCLASSIFIED, "none", []


def classify_all(questions):
    ensure_tagger()
    words, phrases = load_verbs()
    rows = []
    for q in questions.itertuples(index=False):
        level, source, found = classify(q.title, q.body_text, words, phrases)
        rows.append({
            "question_id": q.question_id, "asker_id": q.asker_id, "title": q.title,
            "blooms_level": level, "source": source,
            "matched_verbs": ";".join(sorted({v for v, _ in found})),
        })
    return pd.DataFrame(rows)


def blooms_edges(questions, answers, qb):
    pairs = interactions(questions, answers).merge(
        qb[["question_id", "blooms_level"]], on="question_id")
    pairs = pairs[pairs["blooms_level"] != UNCLASSIFIED]
    return (pairs.groupby(["answerer_id", "asker_id", "blooms_level"]).size()
            .rename("weight").reset_index())


def plot_distribution(qb, path):
    counts = qb["blooms_level"].value_counts().reindex(LEVELS + [UNCLASSIFIED], fill_value=0)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    bars = ax.bar(counts.index, counts.values,
                  color=[LEVEL_COLORS.get(lvl, "#cccccc") for lvl in counts.index])
    for b, v in zip(bars, counts.values):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v}\n({v / len(qb):.0%})",
                ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("questions")
    ax.set_ylim(0, counts.max() * 1.2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title(f"Bloom's level of {len(qb):,} [python] questions (2025)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _node_style(H):
    colors = {"answerer": ANSWERER_COLOR, "asker": ASKER_COLOR, "both": BOTH_COLOR}
    act = nx.get_node_attributes(H, "activity")
    return [150 + 25 * act[n] for n in H], [colors[role(H, n)] for n in H]


def plot_combined(H, be, pos, path):
    sizes, node_colors = _node_style(H)
    sub = be[be["answerer_id"].isin(H) & be["asker_id"].isin(H)]
    fig, ax = plt.subplots(figsize=(13, 10))
    for i, lvl in enumerate(LEVELS):
        e = sub[sub["blooms_level"] == lvl]
        if e.empty:
            continue
        # Each level bends by a different amount so parallel edges stay apart.
        nx.draw_networkx_edges(
            H, pos, ax=ax, edgelist=list(zip(e["answerer_id"], e["asker_id"])),
            width=[1.6 * w for w in e["weight"]], edge_color=LEVEL_COLORS[lvl],
            arrows=True, arrowstyle="-|>", arrowsize=12, node_size=sizes,
            connectionstyle=f"arc3,rad={-0.25 + 0.1 * i:.2f}")
    nx.draw_networkx_nodes(H, pos, ax=ax, node_size=sizes, node_color=node_colors,
                           edgecolors="white", linewidths=1.5)
    nx.draw_networkx_labels(H, pos, {n: H.nodes[n]["name"] for n in H}, ax=ax, font_size=8)
    handles = [Line2D([], [], color=LEVEL_COLORS[lvl], lw=3, label=lvl) for lvl in LEVELS]
    ax.legend(handles=handles, loc="lower left", frameon=False, title="Bloom's level")
    ax.set_title("Bloom's version of the user graph: one edge per (answerer → asker, level)\n"
                 "edge width = questions at that level; node size = questions asked + answers given",
                 fontsize=11)
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_by_level(H, be, pos, path):
    sizes, node_colors = _node_style(H)
    small = [s * 0.45 for s in sizes]
    sub = be[be["answerer_id"].isin(H) & be["asker_id"].isin(H)]
    fig, axes = plt.subplots(2, 3, figsize=(18, 11))
    for ax, lvl in zip(axes.flat, LEVELS):
        e = sub[sub["blooms_level"] == lvl]
        nx.draw_networkx_nodes(H, pos, ax=ax, node_size=small, node_color=node_colors,
                               edgecolors="white", linewidths=1, alpha=0.9)
        if not e.empty:
            nx.draw_networkx_edges(
                H, pos, ax=ax, edgelist=list(zip(e["answerer_id"], e["asker_id"])),
                width=[2 * w for w in e["weight"]], edge_color=LEVEL_COLORS[lvl],
                arrows=True, arrowstyle="-|>", arrowsize=12, node_size=small,
                connectionstyle="arc3,rad=0.08")
        nx.draw_networkx_labels(H, pos, {n: H.nodes[n]["name"] for n in H}, ax=ax, font_size=7)
        ax.set_title(f"{lvl}: {len(e)} edges, {int(e['weight'].sum())} questions",
                     color=LEVEL_COLORS[lvl], fontsize=12)
        ax.axis("off")
    fig.suptitle("Bloom's graph split by level (same 20 users and layout as the user graph)",
                 fontsize=14)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def answerer_mix(qb, questions, answers, top=10):
    """Share of each Bloom's level among the questions answered by the top answerers."""
    pairs = interactions(questions, answers).merge(qb[["question_id", "blooms_level"]],
                                                   on="question_id")
    top_ids = pairs["answerer_id"].value_counts().head(top).index
    p = pairs[pairs["answerer_id"].isin(top_ids)]
    mix = pd.crosstab(p["answerer_name"], p["blooms_level"])
    mix = mix.reindex(columns=LEVELS + [UNCLASSIFIED], fill_value=0)
    mix.insert(0, "answers", mix.sum(axis=1))
    return mix.sort_values("answers", ascending=False)


def level_outcomes(qb, questions):
    q = questions.merge(qb[["question_id", "blooms_level"]], on="question_id")
    out = q.groupby("blooms_level").agg(
        questions=("question_id", "size"), median_score=("score", "median"),
        median_views=("view_count", "median"), mean_answers=("answer_count", "mean"),
        median_asker_rep=("asker_reputation", "median"))
    return out.reindex(LEVELS + [UNCLASSIFIED]).round(2)


def spot_check(qb, path=DATA / "blooms_spotcheck.csv"):
    """Compare the rules with hand labels. The development set was used to
    write INTENT_CUES; the held-out set was labelled afterwards, blind."""
    if not path.exists():
        return None
    s = pd.read_csv(path).merge(qb[["question_id", "blooms_level"]], on="question_id")
    s["agree"] = s["hand_label"] == s["blooms_level"]
    rows = []
    for name, g in s.groupby("set", sort=False):
        majority = g["hand_label"].value_counts().iloc[0]
        classified = g[g["blooms_level"] != UNCLASSIFIED]
        rows.append({"set": name, "n": len(g), "agree": int(g["agree"].sum()),
                     "agreement": round(g["agree"].mean(), 2),
                     "agreement_when_classified": round(classified["agree"].mean(), 2),
                     "unclassified": len(g) - len(classified),
                     "majority_baseline": round(majority / len(g), 2)})
    held = s[s["set"] == "held-out"]
    confusion = pd.crosstab(held["hand_label"], held["blooms_level"],
                            rownames=["hand"], colnames=["rules"])
    return pd.DataFrame(rows), confusion


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, default=20)
    args = parser.parse_args()

    questions, answers = load_data()
    qb = classify_all(questions)
    qb.to_csv(DATA / "question_blooms.csv", index=False)
    print(qb["blooms_level"].value_counts().reindex(LEVELS + [UNCLASSIFIED]).to_string())
    print(qb["source"].value_counts().to_string())

    be = blooms_edges(questions, answers, qb)
    be.to_csv(DATA / "blooms_edges.csv", index=False)

    G, _ = build_graph(questions, answers)
    H = select_top_nodes(G, args.n)
    pos = nx.kamada_kawai_layout(H.to_undirected())
    plot_distribution(qb, FIGURES / "blooms_distribution.png")
    plot_combined(H, be, pos, FIGURES / "blooms_combined.png")
    plot_by_level(H, be, pos, FIGURES / "blooms_by_level.png")

    sub = be[be["answerer_id"].isin(H) & be["asker_id"].isin(H)]
    print(f"\n20-node Bloom's graph: {len(sub)} level edges over "
          f"{sub.groupby(['answerer_id', 'asker_id']).ngroups} user pairs")
    print("\nTop answerers by level:\n" + answerer_mix(qb, questions, answers).to_string())
    print("\nOutcomes by level:\n" + level_outcomes(qb, questions).to_string())
    check = spot_check(qb)
    if check:
        summary, confusion = check
        print("\nSpot check against hand labels:\n" + summary.to_string(index=False))
        print("\nHeld-out confusion (rows = hand label):\n" + confusion.to_string())


if __name__ == "__main__":
    main()
