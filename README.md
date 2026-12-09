# Service at Home

On-demand services marketplace: customers book verified professionals by the hour, the day or a fixed price.

- `backend/` — REST API (Python, FastAPI, SQLAlchemy)
- `cli/` — `sah` command-line client
- `frontend/` — web app (React, TypeScript, Tailwind CSS)

## Setup

Requires Python 3.12+ and Node.js 20+.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1     # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cd frontend
npm install
```

If PowerShell refuses to run `Activate.ps1`, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
If `npm` is not recognized right after installing Node.js, restart VS Code (or the terminal).

## Configuration

Settings come from environment variables or a `.env` file in the project folder:

| Variable | Default |
|---|---|
| `DATABASE_URL` | SQLite file `service_at_home.db` in the project folder. PostgreSQL: `postgresql+psycopg://user:password@host:5432/service_at_home` |

## Run

Use two terminals, with the virtual environment active in the first:

```powershell
# Terminal 1 — project folder
sah-server run          # API on http://127.0.0.1:8000 — open http://127.0.0.1:8000/docs in a browser
sah status              # (any terminal) CLI: check the server is healthy

# Terminal 2
cd frontend
npm run dev             # web app — open http://localhost:5173 in a browser
```

## Check

```powershell
# Backend + CLI (project folder)
ruff format --check .
ruff check .
mypy
pytest

# Web app (frontend folder)
npm run lint
npm run build
npm test
```

After changing the API, run `npm run api:types` in `frontend/` with the server running to regenerate the TypeScript types.
