"""How much do the results depend on the settings? (section 6.2 of docs/report.pdf)

1. Rebuilds the filtered network with 10 to 50 users and prints the top hub
   and top authority each time.
2. Re-labels the 80 hand-labelled questions with other versions of the Bloom's
   rules and counts how many match. Writes no files.

Usage:
    python tests/compare_settings.py
"""
import sys
from collections import Counter
from pathlib import Path

import networkx as nx
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import blooms  # noqa: E402
import graph  # noqa: E402

PICK = {
    "highest": lambda levels: max(levels, key=blooms.LEVELS.index),
    "lowest": lambda levels: min(levels, key=blooms.LEVELS.index),
    "most common": lambda levels: max(
        levels, key=lambda lvl: (Counter(levels)[lvl], blooms.LEVELS.index(lvl))),
}


def label(title, body, words, phrases, title_rule="highest", body_rule="most common", cues=True):
    """Same steps as blooms.classify, with the rules as options."""
    implied = blooms.intent_verb(title) if cues else None
    if implied:
        return PICK["highest"](list(words[implied]))
    for rule, text in ((title_rule, title), (body_rule, body)):
        levels = [lvl for _, lv in blooms.table_verbs(text, words, phrases) for lvl in lv]
        if levels:
            return PICK[rule](levels)
    return blooms.UNCLASSIFIED


def main():
    questions, answers = graph.load_data()
    G, _ = graph.build_graph(questions, answers)
    print("Users  Arrows  Top hub / top authority")
    for n in (10, 15, 20, 25, 30, 40, 50):
        H = graph.select_top_nodes(G, n)
        hubs, auths = nx.hits(H, max_iter=1000)
        print(f"{n:5}  {H.number_of_edges():6}  {G.nodes[max(hubs, key=hubs.get)]['name']} / "
              f"{G.nodes[max(auths, key=auths.get)]['name']}")

    blooms.ensure_tagger()
    words, phrases = blooms.load_verbs()
    sample = pd.read_csv(graph.DATA / "blooms_spotcheck.csv").merge(
        questions[["question_id", "body_text"]], on="question_id")
    print("\nMatches with the hand labels, out of 40 each")
    for name, options in {
        "rules used in the report": {},
        "title: lowest level": {"title_rule": "lowest"},
        "title: most common level": {"title_rule": "most common"},
        "body: highest level": {"body_rule": "highest"},
        "body: lowest level": {"body_rule": "lowest"},
        "no title cues": {"cues": False},
    }.items():
        match = [label(r.title, r.body_text, words, phrases, **options) == r.hand_label
                 for r in sample.itertuples()]
        print(f"{name:26}", pd.Series(match).groupby(sample["set"]).sum().to_dict())


if __name__ == "__main__":
    main()
