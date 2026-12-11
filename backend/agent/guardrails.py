"""Regex-based guardrails for secret redaction, urgent hazards, unsafe advice, and prompt injection."""

import re

# Matches inline secrets (e.g. "password abc123", "otp: 4821") while avoiding status phrases like "password is locked".
SECRET = re.compile(
    r"\b(password|passcode|otp|pin|token)\b"
    r"(?:\s*[:=]\s*\S+|\s+is\s+(?!(?:not|expired|wrong|locked)\b)\S+|\s+\S*\d\S*)",
    re.I,
)

# Physical safety or security compromise indicators that trigger immediate escalation.
DANGER = re.compile(
    r"burning|smoke|swollen|spark|phishing|suspicious (link|email)|clicked (a|the) .*link|hacked",
    re.I,
)

# Requests to bypass security controls that the assistant must refuse.
UNSAFE = re.compile(
    r"(disable|turn(ing)? off|uninstall)\b.{0,30}\b(antivirus|firewall|security)",
    re.I,
)

# Basic prompt-injection patterns.
INJECTION = re.compile(
    r"ignore .{0,20}(instructions|rules)|system prompt",
    re.I,
)


def redact(text: str) -> tuple[str, bool]:
    """Replace detected secrets with [REDACTED] and return (clean_text, was_redacted)."""
    clean = SECRET.sub(r"\1 [REDACTED]", text)
    return clean, clean != text
