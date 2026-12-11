"""Central configuration loaded from environment variables (.env) with safe defaults."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).parent
DATA = ROOT / "data"

# Ollama model and endpoint used for structured extraction and grading.
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# Outage records older than STALE_HOURS are flagged with a staleness warning.
STALE_HOURS = float(os.getenv("OUTAGE_STALE_HOURS", "4"))

# Expected employee ID format (e.g., E1234).
EMPLOYEE_PATTERN = os.getenv("EMPLOYEE_PATTERN", r"E\d{4}")
