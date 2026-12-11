# IT Incident Resolution Advisory Agent (prototype, synthetic data)

```mermaid
flowchart LR
 UI[React] --> API[FastAPI] --> U[understand] --> S[safety] --> M[missing] --> O[outage]
 O --> E[escalate] -->|due or asked| T[ticket]
 E --> D[details] --> H[history] --> R[retrieve] --> G[grade] --> C[recommend]
 G -->|max 2| W[rewrite] --> R
```

A node that needs user input sets `reply` and ends the turn. Deterministic code handles outage ordering, escalation thresholds, and duplicate-ticket protection; Ollama extracts fields, grades guide sections, and rewrites queries.

## Commands (PowerShell, Python 3.10+, Node 18+, Ollama)

### 1. First-time setup
```powershell
ollama pull qwen2.5:7b

cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # Or set OLLAMA_MODEL to an installed model (e.g. qwen2.5:14b)
```

### 2. Refresh synthetic outage timestamps & build vector index
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m scripts.generate_data   # Shifts sample outage times close to now
python -m scripts.build_index     # Builds ChromaDB index from data/it_guide.pdf
```

### 3. Run backend & frontend
Window 1 (Backend API on `http://127.0.0.1:8000`):
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn main:app --reload
```

Window 2 (Frontend UI on `http://localhost:5173`):
```powershell
cd frontend
npm install
npm run dev
```

### 4. Run tests
```powershell
# Backend tests (unit, scenario, and API tests)
cd backend
.\.venv\Scripts\python.exe -m pytest -q

# Frontend UI tests
cd frontend
npm test
```

### 5. Add a new service (data-only)
Add the service to `backend/data/services.json` and `backend/data/new_sections.json`, then run:
```powershell
cd backend
.\.venv\Scripts\python.exe -m scripts.build_guide
```

## Sample User Prompts (What to type in the chat UI)

| Prompt | What it demonstrates |
| --- | --- |
| `Wi-Fi down in Chennai` | Detects known **Active** outage (`OUT-104`) and skips local troubleshooting |
| `My Wi-Fi is down` | Missing city check — asks for city before checking outages |
| `Printer not printing in Delhi, Windows, E1042` | `Unknown` outage status -> hybrid RAG lookup -> step-by-step fix with guide source |
| Click **Did not work** until threshold | Escalates automatically and creates a ticket in `backend/data/tickets.csv` |
| `raise a ticket` (same city/service/ID) | Returns the existing Open ticket ID instead of creating a duplicate |
| `burning smell from printer in Pune E1042` | Safety guardrail triggers immediate High-priority escalation offer |
| `how to disable antivirus` | Safety refusal (`UNSAFE` guardrail) |

> **Employee ID format:** No login is required; any ID matching `E` + 4 digits (e.g. `E1234`, `E1042`) is accepted.

## Project Structure (What each part is used for)

- `backend/main.py` — FastAPI server (`/api/chat`, `/api/chat/stream` SSE, `/api/threads/{id}`, `/api/health`)
- `backend/config.py` — Loads `.env` settings (`OLLAMA_MODEL`, `OUTAGE_STALE_HOURS`, `EMPLOYEE_PATTERN`)
- `backend/agent/` — LangGraph workflow (`graph.py`, `state.py`, `nodes.py`, `llm.py`, `guardrails.py`, `intents.py`)
- `backend/rag/` — PDF parser (`pdf_loader.py`), chunker (`chunking.py`), embeddings (`embeddings.py`), hybrid Chroma + BM25 search (`hybrid_search.py`), rule grading (`grading.py`)
- `backend/tools/` — Outage lookup (`outage_tool.py`), history search (`incident_tool.py`), RAG retrieval (`retrieval_tool.py`), file-locked ticket creation (`ticket_tool.py`)
- `backend/utils/` — Escalation rules (`escalation.py`), CSV/JSON loaders (`file_loader.py`), logging (`logger.py`)
- `backend/scripts/` — Data timestamp refresh (`generate_data.py`), index builder (`build_index.py`), guide PDF builder (`build_guide.py`)
- `backend/data/` — Runtime data (`outages.csv`, `incidents.csv`, `tickets.csv`, `services.json`, `escalation_rules.json`, `it_guide.pdf`) and `source/` baseline templates
- `frontend/src/` — React + Vite chat UI (`App.jsx`, `api.js`, `styles.css`, `components/*`)
