"""Deterministic escalation rule selector backed by data/escalation_rules.json."""

from utils.file_loader import read_json
from utils.logger import log_event

PRIORITY_RANK = {"Low": 1, "Medium": 2, "High": 3}
DEFAULT_RULE = {"default_priority": "Medium", "escalate_after_attempts": 3}


def pick_rule(service: str, symptom: str) -> dict:
    """Pick the highest-scoring escalation rule matching service and symptom keywords."""
    data = read_json("escalation_rules.json", {})
    if not data:
        log_event("invalid_escalation_rules_using_default")

    best = data.get("default_rule", DEFAULT_RULE)
    best_score = (0, 0)
    lowered_symptom = symptom.lower()

    for rule in data.get("rules", []):
        hits = [kw for kw in rule["symptom_keywords"] if kw in lowered_symptom]
        score = (len(hits), PRIORITY_RANK[rule["default_priority"]])
        if rule["service"] == service and hits and score > best_score:
            best = {**rule, "keyword": hits[0]}
            best_score = score

    return best
