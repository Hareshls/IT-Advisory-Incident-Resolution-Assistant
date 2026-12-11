"""Thread-safe ticket creation tool writing deduplicated tickets to data/tickets.csv."""

import hashlib
import os
import re
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
from filelock import FileLock

from config import DATA, EMPLOYEE_PATTERN
from utils.logger import log_event


def _sanitize_csv_cell(value) -> str:
    """Neutralize spreadsheet formula prefixes (=, +, -, @) before saving to CSV."""
    text = str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def create_ticket(employee_id: str, location: str, issue: str, priority: str, **details) -> dict:
    """Create a new Open ticket or return an existing Open ticket with the same issue_key."""
    unknown = set(details) - {"service", "category", "attempted_steps", "outage_ref"}
    if unknown:
        raise ValueError(f"Unknown fields: {unknown}")
    if not re.fullmatch(EMPLOYEE_PATTERN, employee_id):
        raise ValueError("Invalid employee ID")
    if priority not in ("Low", "Medium", "High"):
        raise ValueError("Invalid priority")

    service = details.get("service", "")
    category = details.get("category", "general")
    issue_key = hashlib.sha256(
        "|".join([employee_id, location, service, category]).lower().encode()
    ).hexdigest()

    path = DATA / "tickets.csv"
    with FileLock(str(path) + ".lock", timeout=10):
        df = pd.read_csv(path, dtype=str).fillna("")
        existing = df[(df.issue_key == issue_key) & (df.status == "Open")]
        if len(existing):
            return {**existing.iloc[0].to_dict(), "existed": True}

        row = {
            "ticket_id": str(uuid.uuid4()),
            "employee_id": employee_id,
            "location": _sanitize_csv_cell(location),
            "issue": _sanitize_csv_cell(issue),
            "priority": priority,
            "created_at": datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M"),
            "service": _sanitize_csv_cell(service),
            "status": "Open",
            "attempted_steps": ";".join(details.get("attempted_steps", [])),
            "outage_ref": details.get("outage_ref", ""),
            "issue_key": issue_key,
        }
        tmp_path = path.with_suffix(".tmp")
        pd.concat([df, pd.DataFrame([row])]).to_csv(tmp_path, index=False)
        os.replace(tmp_path, path)
        log_event("ticket_created", row["ticket_id"], priority)

    return {**row, "existed": False}
