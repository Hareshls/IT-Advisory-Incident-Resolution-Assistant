"""Shift sample outage timestamps in data/source/outages.csv near now and save to data/outages.csv."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import pandas as pd

from config import DATA

df = pd.read_csv(DATA / "source" / "outages.csv", dtype=str).fillna("")
times = pd.to_datetime(df.last_updated, format="%Y-%m-%d %H:%M", errors="coerce")
now = datetime.now(ZoneInfo("Asia/Kolkata")).replace(tzinfo=None)
shifted = (times + (now - timedelta(minutes=10) - times.max())).dt.strftime("%Y-%m-%d %H:%M")
df["last_updated"] = shifted.where(times.notna(), df.last_updated)
df.to_csv(DATA / "outages.csv", index=False)
print(f"Updated {len(df)} outage rows")
