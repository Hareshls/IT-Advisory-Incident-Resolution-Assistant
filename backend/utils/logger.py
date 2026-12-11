"""Structured event logger for advisory agent diagnostics."""

import logging

log = logging.getLogger("advisory")


def log_event(event: str, *args, level: int = logging.INFO) -> None:
    """Log an event name with optional pipe-delimited detail fields."""
    log.log(level, " | ".join([event, *map(str, args)]))
