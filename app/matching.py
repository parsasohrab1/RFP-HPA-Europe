"""Transparent rule-based mentor matching.

This is a peer-learning eligibility/ranking aid, not clinical triage or diagnosis.
Only mentors who explicitly opted in and are currently available are returned.
"""
from typing import Any


def score_match(request: dict[str, Any], mentor: dict[str, Any]) -> int:
    score = 0
    if str(request.get("specialty", "")).casefold() == str(mentor.get("specialty", "")).casefold():
        score += 50
    requested = {str(x).strip().casefold() for x in request.get("languages", []) if str(x).strip()}
    offered = {str(x).strip().casefold() for x in mentor.get("languages", []) if str(x).strip()}
    if requested & offered:
        score += 25
    if mentor.get("opt_in") is True:
        score += 15
    if str(mentor.get("availability", "")).casefold() == "available":
        score += 10
    return score


def rank_mentors(
    request: dict[str, Any],
    mentors: list[dict[str, Any]],
    limit: int | None = 10,
) -> list[dict[str, Any]]:
    """Rank eligible mentors deterministically and explain each match."""
    if limit is not None and limit < 1:
        return []

    ranked = []
    for mentor in mentors:
        if mentor.get("opt_in") is not True:
            continue
        if str(mentor.get("availability", "")).casefold() != "available":
            continue
        mentor_id = mentor.get("id")
        if mentor_id is None or not str(mentor_id).strip():
            continue

        reasons = []
        if str(request.get("specialty", "")).casefold() == str(mentor.get("specialty", "")).casefold():
            reasons.append("specialty_match")
        requested = {str(x).strip().casefold() for x in request.get("languages", []) if str(x).strip()}
        offered = {str(x).strip().casefold() for x in mentor.get("languages", []) if str(x).strip()}
        if requested & offered:
            reasons.append("language_overlap")

        ranked.append({
            "mentor_id": str(mentor_id),
            "score": score_match(request, mentor),
            "match_reasons": reasons,
            "requires_local_approval": True,
        })

    ranked.sort(key=lambda item: (-item["score"], item["mentor_id"]))
    return ranked if limit is None else ranked[: min(limit, 100)]
