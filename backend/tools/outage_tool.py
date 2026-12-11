"""Outage lookup tool checking data/outages.csv for active, resolved, conflicting, or stale records."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from config import STALE_HOURS
from utils.file_loader import read_csv, services


def _parse_timestamp(value: str):
    """Parse an outage timestamp ('YYYY-MM-DD HH:MM'), returning None on malformed input."""
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d %H:%M")
    except ValueError:
        return None


def _normalize_text(value: str) -> str:
    return " ".join(value.split()).lower()


def check_network_status(location: str, service: str, now=None) -> dict:
    """Return latest outage status and freshness/conflict warnings for (location, service)."""
    result = {
        "status": "Unknown",
        "reference": "",
        "update": "",
        "last_updated": "",
        "stale": False,
        "warnings": [],
    }

    try:
        df = read_csv("outages.csv")
        aliases = {
            alias.lower(): svc["name"]
            for svc in services()
            for alias in [svc["name"], *svc["aliases"]]
        }
        canonical_service = lambda v: aliases.get(_normalize_text(v), v.strip()).lower()
        target_loc = _normalize_text(location)
        target_svc = canonical_service(service)
        df = df[(df.location.map(_normalize_text) == target_loc) & (df.service.map(canonical_service) == target_svc)]
    except Exception:
        result["warnings"].append("The outage file could not be read.")
        return result

    if df.empty:
        return result

    df = df.assign(parsed_time=df.last_updated.map(lambda v: _parse_timestamp(v) or datetime.min))
    latest_rows = []
    for ref, group in df.groupby("outage_ref"):
        newest = group[group.parsed_time == group.parsed_time.max()]
        active = newest[newest.status.str.strip().str.title() == "Active"]
        if len(newest.status.unique()) > 1:
            result["warnings"].append(f"Records for {ref} conflict.")
        # Prefer Active over Resolved when timestamps tie so live disruptions are not masked.
        latest_rows.append((active if len(active) else newest).iloc[0])

    latest_rows.sort(
        key=lambda row: (row.status.strip().title() == "Active", row.parsed_time),
        reverse=True,
    )
    primary = latest_rows[0]
    status = primary.status.strip().title()
    result.update(
        status=status if status in ("Active", "Resolved") else "Unknown",
        reference=primary.outage_ref,
        update=primary.update_text,
        last_updated=primary.last_updated,
    )
    result["warnings"] += [f"Other record {row.outage_ref}: {row.status}." for row in latest_rows[1:]]

    current_time = now or datetime.now(ZoneInfo("Asia/Kolkata")).replace(tzinfo=None)
    parsed = _parse_timestamp(primary.last_updated)
    if not parsed or parsed > current_time:
        result["warnings"].append("Freshness of this record is unknown.")
    elif current_time - parsed > timedelta(hours=STALE_HOURS):
        result["stale"] = True
        result["warnings"].append("This record is stale.")

    return result
