"""Test cases for the pipeline. The IDs (TC1 ... B5) match docs/report.pdf.

TC1-TC7   small made-up inputs with a known right answer, one step at a time
TC8-TC12  the real data set: do the saved CSVs agree with each other and with
          the numbers in the report?
B1-B5     known bugs. Each test states the CORRECT behaviour and is marked
          xfail, so it shows as "xfailed" until the bug is fixed. No test
          needs the network or an API key.

Usage:
    pip install pytest
    python -m pytest tests -v
"""
import sys
from pathlib import Path

import networkx as nx
import pandas as pd
import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import blooms  # noqa: E402
import centrality  # noqa: E402
import clean  # noqa: E402
import fetch  # noqa: E402
import graph  # noqa: E402


# ---------- helpers ----------

def make_qa(rows):
    """rows = [(question_id, asker_id, [answerer_id, ...])] -> questions, answers."""
    questions = pd.DataFrame([{"question_id": q, "asker_id": asker, "asker_name": f"user{asker}"}
                              for q, asker, _ in rows])
    answers = pd.DataFrame([{"answer_id": 1000 * q + i, "question_id": q, "answerer_id": u,
                             "answerer_name": f"user{u}"}
                            for q, _, who in rows for i, u in enumerate(who)])
    return questions, answers


@pytest.fixture(scope="module")
def verbs():
    blooms.ensure_tagger()
    return blooms.load_verbs()


@pytest.fixture(scope="module")
def real():
    questions, answers = graph.load_data()
    G, edges = graph.build_graph(questions, answers)
    return {"questions": questions, "answers": answers, "G": G, "edges": edges,
            "H": graph.select_top_nodes(G, 20),
            "levels": pd.read_csv(graph.DATA / "question_blooms.csv"),
            "level_edges": pd.read_csv(graph.DATA / "blooms_edges.csv")}


class FakeResponse:
    ok = True

    def json(self):
        return {"items": [], "has_more": False, "quota_remaining": 100}


class FlakySession:
    """Raises `error` on the first call and succeeds on the second."""

    def __init__(self, error):
        self.error, self.calls = error, 0

    def get(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            raise self.error
        return FakeResponse()


# ---------- TC1-TC7: each step on small inputs ----------

def test_TC1_html_and_code_are_stripped():
    text, n_code = clean.strip_html("<p>Why does <b>this</b> fail?</p><pre>create()</pre>")
    assert (text, n_code) == ("Why does this fail?", 1)


def test_TC2_deleted_users_and_unanswered_questions_are_dropped():
    questions = pd.DataFrame({"question_id": [1, 2, 3], "asker_id": [10, None, 30],
                              "accepted_answer_id": [100, 200, 300]})
    # Q1 is fine, Q2's asker is deleted, Q3's only answerer is deleted.
    answers = pd.DataFrame({"answer_id": [100, 200, 300], "question_id": [1, 2, 3],
                            "answerer_id": [50, 50, None]})
    q, a = clean.clean(questions, answers)
    assert list(q["question_id"]) == [1]
    assert list(a["answer_id"]) == [100]


def test_TC3_edge_direction_weight_and_self_answers():
    # User 1 answers two of user 2's questions; user 2 also answers their own.
    G, _ = graph.build_graph(*make_qa([(1, 2, [1, 2]), (2, 2, [1])]))
    assert list(G.edges(data="weight")) == [(1, 2, 2)]


def test_TC4_worked_example_from_the_project_spec():
    """A answers 10 of B's questions: 3 Remembering, 2 Analyzing, 5 Evaluating."""
    A, B = 1, 2
    questions, answers = make_qa([(i, B, [A]) for i in range(1, 11)])
    levels = ["Remembering"] * 3 + ["Analyzing"] * 2 + ["Evaluating"] * 5
    qb = pd.DataFrame({"question_id": range(1, 11), "blooms_level": levels})
    G, _ = graph.build_graph(questions, answers)
    assert G[A][B]["weight"] == 10
    be = blooms.blooms_edges(questions, answers, qb)
    assert dict(zip(be["blooms_level"], be["weight"])) == {
        "Remembering": 3, "Analyzing": 2, "Evaluating": 5}


def test_TC5_centrality_on_a_network_with_a_known_answer():
    # User 1 teaches 2, 3 and 4; user 5 teaches only 4.
    G, _ = graph.build_graph(*make_qa([(1, 2, [1]), (2, 3, [1]), (3, 4, [1, 5])]))
    df = centrality.centrality_table(G, G).set_index("user_id")
    assert df.loc[1, "out_degree_centrality"] == pytest.approx(3 / 4)
    assert df.loc[4, "in_degree_centrality"] == pytest.approx(2 / 4)
    assert df["hub"].idxmax() == 1
    assert df["authority"].idxmax() == 4


@pytest.mark.parametrize("title, body, level, source", [
    ("Micromamba crashes with null pointer dereference", "", "Evaluating", "intent"),
    ("Why does my loop run twice", "", "Understanding", "intent"),
    ("Difference between a list and a tuple", "", "Analyzing", "intent"),
    ("How to find and compare two files", "", "Analyzing", "title"),
    ("Pandas dataframe columns", "I want to install the package", "Applying", "body"),
    ("Pandas dataframe columns", "", "Unclassified", "none"),
])
def test_TC6_each_blooms_rule(verbs, title, body, level, source):
    got_level, got_source, _ = blooms.classify(title, body, *verbs)
    assert (got_level, got_source) == (level, source)


def test_TC7_fetch_retries_and_resumes(monkeypatch, tmp_path):
    monkeypatch.setattr(fetch.time, "sleep", lambda s: None)
    session = FlakySession(requests.ConnectionError())
    assert fetch.get(session, "x", {}, None)["quota_remaining"] == 100
    assert session.calls == 2
    # Question 1 was already fetched, so only question 2 may be requested.
    asked = []
    monkeypatch.setattr(fetch, "get", lambda s, path, p, k: asked.append(path) or {
        "items": [{"question_id": 2}], "has_more": False, "quota_remaining": 9})
    got = fetch.fetch_answers(None, [1, 2], [{"question_id": 1}], tmp_path / "a.json", None)
    assert asked == ["questions/2/answers"]
    assert [a["question_id"] for a in got] == [1, 2]


# ---------- TC8-TC12: the real data set ----------

def test_TC8_clean_data_is_consistent(real):
    q, a = real["questions"], real["answers"]
    assert (len(q), len(a)) == (2465, 3452)
    assert q["question_id"].is_unique and a["answer_id"].is_unique
    assert set(q["question_id"]) == set(a["question_id"])
    assert q["asker_id"].notna().all() and a["answerer_id"].notna().all()


def test_TC9_full_network(real):
    G = real["G"]
    roles = pd.Series(nx.get_node_attributes(G, "role")).value_counts().to_dict()
    assert (G.number_of_nodes(), G.number_of_edges()) == (2920, 2906)
    assert roles == {"asker": 1789, "answerer": 1076, "both": 55}
    assert sum(G.has_edge(v, u) for u, v in G.edges) == 0  # no reciprocal pairs
    assert (real["edges"]["weight"] > 1).sum() == 59


def test_TC10_filtered_network_and_centrality(real):
    H = real["H"]
    assert (H.number_of_nodes(), H.number_of_edges()) == (20, 35)
    assert nx.is_weakly_connected(H)
    df = centrality.centrality_table(H, real["G"])
    assert df["hub"].sum() == pytest.approx(1) and df["authority"].sum() == pytest.approx(1)
    assert df.loc[df["hub"].idxmax(), "name"] == "mozway"
    assert df.loc[df["authority"].idxmax(), "name"] == "Lucas P"
    assert df["in_degree"].sum() == df["out_degree"].sum() == 35


def test_TC11_blooms_edges_add_up_to_the_user_graph(real):
    q, a, qb = real["questions"], real["answers"], real["levels"]
    assert qb["blooms_level"].value_counts().to_dict() == {
        "Evaluating": 644, "Applying": 626, "Creating": 416, "Unclassified": 313,
        "Understanding": 175, "Remembering": 168, "Analyzing": 123}
    pairs = graph.interactions(q, a).merge(qb[["question_id", "blooms_level"]], on="question_id")
    unclassified = (pairs["blooms_level"] == "Unclassified").sum()
    assert real["level_edges"]["weight"].sum() + unclassified == real["edges"]["weight"].sum()
    H, be = real["H"], real["level_edges"]
    assert len(be[be["answerer_id"].isin(H) & be["asker_id"].isin(H)]) == 32


def test_TC12_agreement_with_hand_labels(real):
    summary, _ = blooms.spot_check(real["levels"])
    assert dict(zip(summary["set"], summary["agree"])) == {"development": 21, "held-out": 19}


# ---------- B1-B5: known bugs (correct behaviour, expected to fail) ----------

@pytest.mark.xfail(strict=True, reason="B1: first-word rule bypasses the 'using' exclusion")
def test_B1_using_at_the_start_of_a_title_is_ignored(verbs):
    title = "Using a column value to find the Column header name in Pandas"
    assert blooms.classify(title, "", *verbs)[0] == "Remembering"  # find


@pytest.mark.xfail(strict=True, reason="B2: 'is it possible' is in the judge cue")
def test_B2_is_it_possible_is_not_a_judgement(verbs):
    title = "Is it possible to change the font of a st.button in Streamlit?"
    assert blooms.classify(title, "", *verbs)[0] != "Evaluating"


@pytest.mark.xfail(strict=True, reason="B3: cues only match straight apostrophes")
def test_B3_curly_apostrophes_match_the_cues():
    assert blooms.intent_verb("My script doesn\u2019t work") == "debug"


@pytest.mark.xfail(strict=True, raises=requests.ReadTimeout,
                   reason="B4: ReadTimeout is not a ConnectionError, so it is not retried")
def test_B4_read_timeouts_are_retried(monkeypatch):
    monkeypatch.setattr(fetch.time, "sleep", lambda s: None)
    assert fetch.get(FlakySession(requests.ReadTimeout()), "x", {}, None)


@pytest.mark.xfail(strict=True, raises=SystemExit,
                   reason="B5: questions are only saved after the last page")
def test_B5_questions_survive_running_out_of_quota(monkeypatch, tmp_path):
    monkeypatch.setattr(fetch, "get", lambda *a: {
        "items": [{"question_id": 1}], "has_more": True, "quota_remaining": 0})
    monkeypatch.setattr(sys, "argv", ["fetch.py", "--out-dir", str(tmp_path)])
    try:
        fetch.main()
    except SystemExit:
        if not list(tmp_path.glob("*_questions.json")):
            raise
