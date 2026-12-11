"""Deterministic pattern matchers for step feedback and ticket confirmation intent."""

import re

_NOT = r"(\bnot\b|n['’]?t\b)"


def step_result(text: str):
    """Classify the user's feedback on the current troubleshooting step."""
    lowered = text.lower()
    if re.search(r"(could|can)(not| ?n['’]?t| not) try|skip", lowered):
        return "skipped"
    if re.search(_NOT + r"\s+(\w+\s+){0,2}(work|fix|resolv|solv|help)|\bstill\b|no luck", lowered):
        return "failed"
    if re.search(r"\b(worked|works|fixed|resolved|solved)\b", lowered):
        return "worked"
    return None


def ticket_intent(text: str, offered: bool):
    """Detect whether the user wants a ticket created (explicit request or reply to an offer)."""
    lowered = text.lower().strip()
    if re.search(r"\b(don['’]?t|do not|no|without)\s+(\w+\s+){0,3}ticket", lowered):
        return False
    if "ticket" in lowered:
        return True
    if offered and re.fullmatch(r"(yes|yeah|yep|ok|okay|sure|please do|yes please)[.! ]*", lowered):
        return True
    if offered and re.fullmatch(r"(no|nope|no thanks)[.! ]*", lowered):
        return False
    return None
