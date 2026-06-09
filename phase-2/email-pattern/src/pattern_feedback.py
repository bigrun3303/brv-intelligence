from __future__ import annotations


def _clamp(value: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    return max(minimum, min(maximum, value))


def apply_feedback(pattern_record: dict, signal: dict) -> dict:
    result = dict(pattern_record)
    result["evidence_count"] = int(result.get("evidence_count", 0) or 0) + 1
    result["success_count"] = int(result.get("success_count", 0) or 0)
    result["failure_count"] = int(result.get("failure_count", 0) or 0)
    score = float(result.get("score", 0) or 0)

    polarity = signal.get("polarity", "neutral")
    if polarity == "supporting":
        result["success_count"] += 1
        score += 0.15
    elif polarity == "opposing":
        result["failure_count"] += 1
        score -= 0.1

    result["score"] = round(_clamp(score), 3)
    result["is_impossible"] = False
    if result["success_count"] > 0 and result["score"] >= 0.5:
        result["status"] = "supported"
    else:
        result["status"] = "candidate"
    return result
