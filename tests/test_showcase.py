import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import demo
import search
from evidence import check_quote, citation_is_grounded
from scoring import score


@pytest.fixture
def episodes():
    return demo.load_episodes()


@pytest.fixture
def searcher(episodes, tmp_path):
    search.build(tmp_path / "index.sqlite", episodes)
    return search.Searcher(tmp_path / "index.sqlite")


@pytest.fixture
def lines(episodes):
    return [line for p in episodes[0]["passages"] for line in p["lines"]]


def test_search_ranks_the_right_passage_first(searcher):
    top = searcher.search("how much did flour costs rise")[0]
    assert (top["episode_id"], top["t_start"]) == ("ep-001", 24)
    assert "[Flour]" in top["excerpt"]


def test_common_words_do_not_outrank_the_subject(searcher):
    top = searcher.search("How much did flour costs rise, and what did the bakery do about it?")[0]
    assert (top["episode_id"], top["t_start"]) == ("ep-001", 24)


def test_search_filters_and_empty_queries(searcher):
    assert {h["episode_id"] for h in searcher.search("bakery van")} == {"ep-001", "ep-002"}
    assert {h["episode_id"] for h in searcher.search("bakery van", published_after="2026-05-01")} == {"ep-002"}
    assert searcher.search("bakery", show="Another Show") == []
    assert searcher.search("what is the") == []


def test_query_punctuation_cannot_break_the_search(searcher):
    assert searcher.search('flour" OR (NEAR* "costs')[0]["episode_id"] == "ep-001"


def test_read_returns_the_whole_passage(searcher):
    text = searcher.read("ep-001", 30, 30)["text"]
    assert "Flour costs rose eighteen percent" in text and "six month contract" in text
    assert searcher.read("missing", 0) is None


def test_long_excerpts_are_centred_on_the_match():
    text = " ".join(["before"] * 300 + ["the", "policy", "mistake"] + ["after"] * 300)
    result = search.excerpt(text, ["policy", "mistake"], 500)
    assert "[policy] [mistake]" in result and 350 < len(result) < 650


def test_searcher_can_be_shared_between_threads(searcher):
    with ThreadPoolExecutor(8) as pool:
        counts = set(pool.map(lambda _: len(searcher.search("bakery van")), range(200)))
    assert len(counts) == 1 and counts != {0}


def test_real_quote_passes_and_invented_quote_fails(lines):
    assert check_quote(lines, "Flour costs rose eighteen percent in one year", 24, 60)["ok"]
    assert not check_quote(lines, "Flour costs doubled and we nearly closed the shop", 24, 60)["ok"]
    assert not check_quote(lines, "", 24, 60)["ok"]


def test_right_quote_with_wrong_time_is_found_and_corrected(lines):
    result = check_quote(lines, "Flour costs rose eighteen percent in one year", 500, 520)
    assert result["ok"] and result["time_corrected"] and result["at"] == 36


def test_citation_must_match_episode_and_time():
    evidence = {"episode_id": "ep-001", "t_start": 400, "t_end": 420}
    passages = [{"start": 200, "end": 500}]
    assert citation_is_grounded([{"episode_id": "ep-001", "t": 200}], evidence, passages)
    assert not citation_is_grounded([{"episode_id": "ep-002", "t": 400}], evidence, passages)
    assert not citation_is_grounded([{"episode_id": "ep-001", "t": 900}], evidence, passages)
    assert not citation_is_grounded([], evidence, passages)


def test_guessing_scores_worse_than_declining():
    wrong = score(answerable=True, declined=False, marks=["absent"], confidence=0.9)
    assert wrong["score"] < score(answerable=True, declined=True)["score"]
    assert wrong["confident_error"]


def test_correct_partial_and_contradicted_answers():
    assert score(answerable=True, declined=False, marks=["present"], grounded=True)["score"] == 1.2
    assert score(answerable=True, declined=False, marks=["present", "absent"])["score"] == 0.0
    assert score(answerable=True, declined=False, marks=["present", "contradicted"])["score"] == -1.0


def test_unanswerable_questions_reward_declining():
    assert score(answerable=False, declined=True)["score"] == 1.0
    assert score(answerable=False, declined=False, confidence=0.9)["score"] == -1.0
