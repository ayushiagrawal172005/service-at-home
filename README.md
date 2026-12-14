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
pip install -e ".[dev]"          # add ,postgres (".[dev,postgres]") to use PostgreSQL
sah-server migrate               # create or update the database tables (run again after pulling changes)
sah-server seed-categories       # load the starting service categories (only into an empty catalogue)
sah-server create-admin          # optional: an administrator account (admins cannot sign up)
cd frontend
npm install
```

If PowerShell refuses to run `Activate.ps1`, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
If `npm` is not recognized right after installing Node.js, restart VS Code (or the terminal).

## Configuration

Settings come from environment variables or a `.env` file in the project folder:

| Variable | Default |
|---|---|
| `DATABASE_URL` | SQLite file `service_at_home.db` in the project folder. PostgreSQL (needs the `postgres` extra): `postgresql+psycopg://user:password@host:5432/service_at_home` |
| `SECRET_KEY` | A development-only key. **Required in production:** a random value of at least 32 characters (signs login sessions) |
| `APP_ENV` | `development`. Set to `production` on the live server (also makes session cookies HTTPS-only) |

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

CLI commands (run `sah --help` for everything). Every list and show command also takes `--json`, which prints the raw data for scripts:

```powershell
sah signup              # create an account (asks for your details)
sah login               # email or mobile number + password
sah whoami              # the account you are logged in with
sah change-password
sah logout              # logs out on all your devices
sah profile show        # your details; `sah profile update` to change name or city
sah address list        # saved addresses; also `sah address add` and `sah address remove ID`
sah categories          # browse the service categories, with their IDs and slugs
sah search -q fan --city Jaipur   # find services; filter with --category, --type, --min-price, --max-price, --sort
sah show ID             # one service: price, booking terms and who provides it
sah quote ID --start "2026-12-20 10:00" --units 4   # the full price for your time, without booking
sah provider setup      # become a provider (asks for your details); an admin verifies you first
sah provider me         # your provider profile and verification status; `sah provider update` to edit
sah provider view ID    # a verified provider's public profile and services
sah provider listings   # your services; `add-listing`, `edit-listing ID` (--paused/--active), `remove-listing ID`
sah provider hours set  # your working hours per weekday (Indian time) and booking notice; `hours show` to see them
sah provider block --from "2027-01-10 00:00" --to "2027-01-12 00:00" --reason "Holiday"   # time off; `unblock ID`
sah availability ID     # when a verified provider works
sah book ID --start "2026-12-20 10:00"   # request a booking: shows the full price and asks before sending
sah bookings            # your bookings; --as provider for ones made with you, --status pending to filter
sah booking show ID     # one booking with its history; then `accept`, `reject`, `start`, `complete` or `cancel ID --reason "why"`
```

Administrators run the platform in the web app (account menu → Admin console) or the CLI:

```powershell
sah admin dashboard                                       # platform figures: accounts, providers, bookings, money
sah admin users -q ravi --role provider                   # find accounts by name, email or mobile
sah admin suspend 7 --reason "why"                        # log someone out and keep them out; `activate 7` lets them back
sah admin bookings --status pending                       # every booking; cancel one with `sah booking cancel ID`
sah admin audit-log                                       # the latest 100 admin actions
sah admin providers                                       # providers waiting for verification (--status all for everyone)
sah admin verify 3 --approve                              # or --reject / --suspend with --note "why"; the provider sees the note
sah admin category list                                   # every category, with IDs and commission
sah admin category add --name "Gardeners" --parent 10 --commission 12.5
sah admin category edit 10 --order 1 --commission default # change only what you pass
sah admin category disable 10                             # hide from customers; `enable` shows it again
```

### Example session

The whole journey, from a new provider to an accepted booking (`tests/test_e2e_cli.py` runs it automatically):

```powershell
sah-server run                                   # terminal 1: start the backend
# Provider (terminal 2)
sah signup
sah provider setup
sah provider hours set
sah provider add-listing
# Admin
sah login
sah admin providers --status pending
sah admin verify 1 --approve
# Customer
sah signup
sah search -q nurse --city Jaipur
sah book 3 --start "2026-12-20 08:00" --units 12
# Provider again
sah bookings --as provider --status pending
sah booking accept 1
```

## Check

```powershell
# Backend + CLI (project folder)
ruff format --check .
ruff check .
mypy
pytest                  # includes the CLI end-to-end test, which starts its own server

# Web app (frontend folder)
npm run lint
npm run build
npm test
npm run e2e             # browser journeys in Microsoft Edge (see below)
```

`npm run e2e` starts its own API on port 8010 with a fresh temporary database, and the web app on port 5174,
so it never touches your data or the servers on 8000 and 5173. Run it with the virtual environment active,
because it starts the API with `sah-server`. To use Playwright's own Chromium instead of Edge, run
`npx playwright install chromium` and remove `channel: "msedge"` from `frontend/playwright.config.ts`.

### Tests on PostgreSQL

The suite runs on SQLite by default. Set `TEST_DATABASE_URL` to run it on PostgreSQL instead; every test
starts from an empty schema, so use a database that holds nothing else. With PostgreSQL installed and
`pip install -e ".[dev,postgres]"`:

```powershell
createdb -U postgres service_at_home_test
$env:TEST_DATABASE_URL = "postgresql+psycopg://postgres@127.0.0.1:5432/service_at_home_test"
pytest
Remove-Item Env:TEST_DATABASE_URL
```

Without an installed server, the PostgreSQL Windows zip (from enterprisedb.com) can be unpacked into the
git-ignored `.postgres/` folder and run only while testing:

```powershell
.\.postgres\pgsql\bin\initdb -D .postgres\data -U postgres -A trust -E UTF8   # once
.\.postgres\pgsql\bin\pg_ctl -D .postgres\data -l .postgres\log.txt start
.\.postgres\pgsql\bin\createdb -U postgres service_at_home_test              # once
# ... run pytest as above ...
.\.postgres\pgsql\bin\pg_ctl -D .postgres\data stop
```

After changing the API, run `npm run api:types` in `frontend/` with the server running to regenerate the TypeScript types.
