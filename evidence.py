"""Evidence checks done in plain code: is a quote real, and does a citation point at the right place?"""
import difflib
import re

QUOTE_THRESHOLD = 0.9      # how closely a quote must match the source (1.0 = word for word)
WINDOW_SLACK_S = 15        # seconds of leeway around the time given for a quote
CITATION_SLACK_S = 90      # seconds of leeway around the passage that holds the evidence


def normalise(text: str) -> str:
    """Lower-case, drop [music]-style tags and punctuation, collapse spaces."""
    text = re.sub(r"\[[^\]]*\]", " ", text.lower())
    text = re.sub(r"[^a-z0-9%.' ]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def check_quote(lines: list[dict], quote: str, t_start: float, t_end: float) -> dict:
    """Fuzzy-match a quote against the source lines ({start, text}).

    Looks at the claimed time first. If the quote is not there, it searches the whole source, because a model can
    copy the words correctly but give the wrong time. Returns {ok, score, at, time_corrected}.
    """
    wanted = normalise(quote).split()
    if not wanted:
        return {"ok": False, "score": 0.0, "at": None, "time_corrected": False}

    def best_match(pool):
        words = [(line["start"], w) for line in pool for w in normalise(line["text"]).split()]
        best, at = 0.0, None
        for i in range(max(1, len(words) - len(wanted) + 1)):
            window = words[i:i + len(wanted)]
            if not window or (i > 0 and window[0][1] not in wanted[:3]):
                continue                      # cheap filter: only compare where the opening words could line up
            score = difflib.SequenceMatcher(None, wanted, [w for _, w in window]).ratio()
            if score > best:
                best, at = score, window[0][0]
        return best, at

    nearby = [ln for ln in lines if t_start - WINDOW_SLACK_S <= ln["start"] <= t_end + WINDOW_SLACK_S]
    score, at = best_match(nearby)
    corrected = False
    if score < QUOTE_THRESHOLD:
        score_all, at_all = best_match(lines)
        if score_all > score:
            score, at, corrected = score_all, at_all, score_all >= QUOTE_THRESHOLD
    return {"ok": score >= QUOTE_THRESHOLD, "score": round(score, 3), "at": at, "time_corrected": corrected}


def citation_is_grounded(citations: list[dict], evidence: dict, passages: list[dict]) -> bool:
    """True if any citation ({episode_id, t}) lands in a passage that overlaps the known evidence.

    evidence: {episode_id, t_start, t_end}. Agents cite where a passage starts, which can be well before the quote,
    so the whole passage counts, plus a little leeway.
    """
    spans = [(p["start"], p["end"]) for p in passages
             if p["start"] <= evidence["t_end"] and p["end"] >= evidence["t_start"]]
    low = min([s for s, _ in spans] + [evidence["t_start"]]) - CITATION_SLACK_S
    high = max([e for _, e in spans] + [evidence["t_end"]]) + CITATION_SLACK_S
    return any(c["episode_id"] == evidence["episode_id"] and low <= c["t"] <= high for c in citations)
