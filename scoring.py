"""Turn a graded answer into a score that makes guessing a bad strategy.

  fully correct                 +1.0, plus 0.2 if it cites valid evidence
  "I don't know", answerable     0.0
  "I don't know", unanswerable  +1.0
  wrong                         -1.0, and reported as a confident error if confidence was high

Always declining scores 0 on answerable questions, so it cannot win either. In the full system a separate AI model
marks each key fact "present", "absent" or "contradicted"; this module only does the arithmetic on those marks.
"""
GROUNDED_BONUS = 0.2
HIGH_CONFIDENCE = 0.7


def share_correct(marks: list[str]) -> float:
    """Share of key facts the answer states in full. One contradicted fact makes the whole answer wrong."""
    if not marks or "contradicted" in marks:
        return 0.0
    return marks.count("present") / len(marks)


def score(*, answerable: bool, declined: bool, marks: list[str] = (), confidence: float = 0.0,
          grounded: bool = False) -> dict:
    if declined:
        return {"score": 0.0 if answerable else 1.0, "correct": 0.0, "confident_error": False}
    correct = share_correct(list(marks)) if answerable else 0.0
    if correct == 0:
        return {"score": -1.0, "correct": 0.0, "confident_error": confidence >= HIGH_CONFIDENCE}
    bonus = GROUNDED_BONUS if grounded else 0.0
    return {"score": round(2 * correct - 1 + bonus, 4), "correct": correct, "confident_error": False}
