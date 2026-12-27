"""A short tour using invented sample data. No API key, no network, no cost.

The agent's answers and the fact marks are written by hand here; in the full system, AI models produce them.
Search, evidence checks and scoring are the real code.
"""
import json
import tempfile
from pathlib import Path

import search
from evidence import check_quote, citation_is_grounded
from scoring import score

DATA = Path(__file__).parent / "sample_data" / "episodes.json"


def load_episodes() -> list[dict]:
    episodes = json.loads(DATA.read_text(encoding="utf-8"))["episodes"]
    for e in episodes:
        for p in e["passages"]:
            p["text"] = " ".join(line["text"] for line in p["lines"])
    return episodes


def main() -> None:
    episodes = load_episodes()
    bakery = episodes[0]
    lines = [line for p in bakery["passages"] for line in p["lines"]]

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "index.sqlite"
        print(f"Indexed {search.build(db, episodes)} passages from {len(episodes)} episodes\n")

        question = "How much did flour costs rise, and what did the bakery do about it?"
        print(f"1. SEARCH\n   Question: {question}")
        searcher = search.Searcher(db)
        top = searcher.search(question, k=1)[0]
        print(f"   Best passage: {top['title']}, from {top['t_start']}s\n   {top['excerpt']}\n")
        searcher.db.close()

    print("2. CHECK THE EVIDENCE")
    for label, quote in [("Real quote", "Flour costs rose eighteen percent in one year"),
                         ("Invented quote", "Flour costs doubled and we nearly closed the shop")]:
        result = check_quote(lines, quote, t_start=24, t_end=60)
        print(f"   {label}: {'accepted' if result['ok'] else 'rejected'} (match {result['score']:.2f})")
    evidence = {"episode_id": "ep-001", "t_start": 36, "t_end": 60}
    grounded = citation_is_grounded([{"episode_id": top["episode_id"], "t": top["t_start"]}], evidence,
                                    bakery["passages"])
    print(f"   Citation points at the evidence: {'yes' if grounded else 'no'}\n")

    print("3. SCORE FOUR POSSIBLE ANSWERS")
    cases = {
        "Correct and cited": score(answerable=True, declined=False, marks=["present", "present"], confidence=0.9,
                                   grounded=grounded),
        "Declined, though the answer was there": score(answerable=True, declined=True),
        "Declined, and the source had no answer": score(answerable=False, declined=True),
        "Confident but wrong": score(answerable=True, declined=False, marks=["contradicted", "absent"],
                                     confidence=0.95),
    }
    for label, result in cases.items():
        print(f"   {label:<40}{result['score']:+.1f}")


if __name__ == "__main__":
    main()
