"""Passage search: SQLite full-text search (BM25 ranking) over timestamped transcript passages.

Two operations are offered to the agent:
  search()  finds the best passages and returns short excerpts centred on the matching words;
  read()    returns the full text around a position, for when an excerpt is cut off.

The index is built from source text only. Test questions and answer keys are never passed to it.
"""
import re
import sqlite3
import threading
from pathlib import Path

STOP = set("""a about an and are as at be been but by could did do does for from had has have how if in is it its many much not of on
or our should so that the their they this to was we were what when which who why will with would you""".split())


def build(db_path, episodes: list[dict]) -> int:
    """Create a fresh index. Each episode: {id, show, title, published, passages: [{start, end, text}]}."""
    db_path = Path(db_path)
    db_path.unlink(missing_ok=True)
    db = sqlite3.connect(db_path)
    db.execute("create table episodes(id text primary key, show text, title text, published text)")
    db.execute("create virtual table passages using fts5(text, episode_id unindexed, t_start unindexed, "
               "t_end unindexed, tokenize='porter unicode61')")
    count = 0
    for e in episodes:
        db.execute("insert into episodes values (?,?,?,?)", (e["id"], e["show"], e["title"], e["published"]))
        db.executemany("insert into passages values (?,?,?,?)",
                       [(p["text"], e["id"], p["start"], p["end"]) for p in e["passages"]])
        count += len(e["passages"])
    db.commit()
    db.close()
    return count


def query_terms(question: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", question.lower())
    return list(dict.fromkeys(w for w in words if w not in STOP and len(w) > 1))


class Searcher:
    """Safe to share between worker threads: each thread gets its own read-only connection."""

    def __init__(self, db_path):
        self.db_path = Path(db_path).resolve()
        self._local = threading.local()

    @property
    def db(self):
        if not hasattr(self._local, "db"):
            self._local.db = sqlite3.connect(f"{self.db_path.as_uri()}?mode=ro", uri=True)
        return self._local.db

    def search(self, question: str, k: int = 8, excerpt_chars: int = 500, show: str | None = None,
               published_after: str | None = None) -> list[dict]:
        terms = query_terms(question)
        if not terms:
            return []
        sql = ("select e.id, e.title, e.published, passages.t_start, passages.t_end, passages.text "
               "from passages join episodes e on e.id = passages.episode_id where passages match ?")
        args: list = [" OR ".join(f'"{t}"' for t in terms)]
        if show:
            sql += " and e.show = ?"
            args.append(show)
        if published_after:
            sql += " and e.published >= ?"
            args.append(published_after)
        sql += " order by bm25(passages) limit ?"
        args.append(k)
        return [{"episode_id": r[0], "title": r[1], "published": r[2], "t_start": r[3], "t_end": r[4],
                 "excerpt": excerpt(r[5], terms, excerpt_chars)} for r in self.db.execute(sql, args)]

    def read(self, episode_id: str, start: float, seconds: float = 180) -> dict | None:
        """The full text from `start` for `seconds` (between 30 and 300)."""
        seconds = max(30, min(300, seconds))
        rows = self.db.execute("select t_start, t_end, text from passages where episode_id = ? and t_end >= ? "
                               "and t_start <= ? order by t_start", (episode_id, start, start + seconds)).fetchall()
        if not rows:
            return None
        return {"episode_id": episode_id, "t_start": rows[0][0], "t_end": rows[-1][1],
                "text": " ".join(r[2] for r in rows)}


def excerpt(text: str, terms: list[str], n: int) -> str:
    """About n characters, centred on the densest cluster of query terms, with matches in [brackets].

    SQLite's own snippet() stops at 64 tokens, which hid answers sitting just past the cut-off.
    """
    words = text.split()
    if not words:
        return ""
    stems = [t[:5] for t in terms]
    hit = [any(w.lower().strip(".,?!'\"").startswith(s) for s in stems) for w in words]
    span = max(10, n // max(1, len(text) // len(words)))
    starts = range(max(1, len(words) - span + 1))
    at = max(starts, key=lambda i: sum(hit[i:i + span]))
    shown = [f"[{w}]" if hit[at + j] else w for j, w in enumerate(words[at:at + span])]
    return ("..." if at > 0 else "") + " ".join(shown) + ("..." if at + span < len(words) else "")
