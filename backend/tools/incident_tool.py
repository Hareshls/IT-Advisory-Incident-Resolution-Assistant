"""Past incident lookup tool reading data/incidents.csv without exposing employee IDs."""

from utils.file_loader import read_csv


def search_incident_history(service: str, location: str, symptom: str, limit: int = 3) -> list[dict]:
    """Return top matching past incidents for the service, prioritizing same city and shared words."""
    try:
        df = read_csv("incidents.csv")
    except Exception:
        return []

    query_words = set(symptom.lower().split())
    rows = df[df.service == service].to_dict("records")
    rows.sort(
        key=lambda row: (
            row["location"].lower() == location.lower(),
            len(query_words & set(row["symptom"].lower().split())),
        ),
        reverse=True,
    )
    fields = ("incident_id", "location", "symptom", "resolution")
    return [{key: row[key] for key in fields} for row in rows[:limit]]
