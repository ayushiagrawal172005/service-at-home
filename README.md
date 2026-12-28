# Service at Home

An on-demand services marketplace for India. Customers find verified professionals (electricians, nurses,
tutors, photographers and more) and book them by the hour, by the day or for a fixed-price job.
Providers list their services and manage their bookings; administrators verify providers and run the platform.

Everything can be done in a web browser or from the `sah` command line. Both talk to the same REST API,
so every business rule lives once, in the backend.

| Part | Folder | Built with |
|---|---|---|
| REST API | `backend/` | Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, Pydantic, bcrypt, JWT |
| Command line | `cli/` | Typer, Rich, HTTPX |
| Web app | `frontend/` | React 19, TypeScript, Vite, Tailwind CSS 4, React Router, TanStack Query |
| Database | — | SQLite for development, PostgreSQL for production |

## What it does

One account can be both a customer and a provider. Administrators are created on the server, not by signing up.

### Customers

- **Account:** sign up with name, email, mobile number and password; log in with email *or* mobile number;
  change password; log out. Sessions last 7 days. After 5 wrong passwords, logging in is paused for 15 minutes.
- **Profile:** name and city, plus up to 10 saved service addresses.
- **Browse and search:** a catalogue of 8 category groups and 41 categories. Search by keyword, category,
  city, price range and pricing type; sort by recommended, price, experience or newest (20 results a page).
- **Price before booking:** pick a start time and length and see the full price breakdown before sending anything.
- **Book:** choose a saved address, add notes and send a request. Follow each booking and its full history,
  and cancel it (with a reason) while it is pending or accepted.

### Providers

- **Become a provider:** display name, title, bio, years of experience and city. The profile stays
  hidden until an administrator verifies it; the administrator's note is shown to the provider.
- **Services:** list as many as needed, each with one pricing model:
  - *Hourly* — 1 to 24 hours a booking
  - *Daily* — 1 to 30 days a booking (every day must be a working day)
  - *Fixed* — one defined job with a set price and duration

  Set the minimum and maximum a customer can book, and pause, edit or remove a service at any time.
- **Availability:** working hours for each weekday (Indian time), minimum booking notice (default 2 hours)
  and how far ahead customers may book (default 90 days). Block time off; the reason stays private.
- **Bookings:** accept or reject requests, start the work and mark it as done. An accepted booking holds
  the time, so no two accepted bookings can overlap.
- **Public profile:** verified providers get a public page with their services and working hours.

### Administrators

- **Dashboard:** accounts, providers, pending verifications, live services, bookings by status,
  value of completed bookings and commission earned.
- **Providers:** approve, reject or suspend, with a note to the provider.
- **Accounts:** search by name, email or mobile; suspend an account (logs it out everywhere and hides its
  services) or activate it again.
- **Bookings:** see every booking on the platform and cancel one with a reason.
- **Categories:** add, rename, reorder, disable and enable categories, and set each one's commission
  (0–50%). A category without its own rate uses its parent's, otherwise the platform default of 10%.
- **Audit log:** every administrator action, with who did it and when.

### Booking lifecycle

```
pending ──accept──▶ accepted ──start──▶ in progress ──complete──▶ completed
   │                   │
   ├──reject──▶ rejected
   └──cancel───────────┴──▶ cancelled      (customer, provider or administrator)
```

A booking keeps its own copy of the service title, price lines and address, so later edits to the listing
or address never change it. Customers never see the platform commission. Money is stored in paise.

### Security

- Passwords are hashed with bcrypt; login sessions are signed JWTs.
- The web app uses an HTTP-only session cookie, and every change it makes must carry a custom header
  that other websites cannot send (CSRF protection). The CLI sends a bearer token instead.
- Logging out, changing the password or being suspended ends existing sessions.
- In production the server refuses to start without a strong `SECRET_KEY`.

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

The CLI keeps its login and settings in `~/.service-at-home` (change the folder with `SAH_HOME`).
Point it at another server with `sah config --api-url URL`.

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

### Web app pages

| Who | Pages |
|---|---|
| Everyone | Home `/`, category `/categories/:slug`, search `/search`, service `/services/:id`, provider `/providers/:id`, sign up `/signup`, log in `/login` |
| Logged in | Book `/services/:id/book`, your bookings `/bookings`, one booking `/bookings/:id`, account `/account` (profile, addresses, security) |
| Providers | `/provider` — profile, bookings, services (add and edit), availability |
| Administrators | `/admin` — dashboard, accounts, bookings, providers, categories, audit log (also in the account menu) |

Pages for logged-in people send visitors to log in first and return them afterwards.

### Command line

Run `sah --help` for everything. Every list and show command also takes `--json`, which prints the raw data for scripts:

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

### API

Interactive documentation for every endpoint is at http://127.0.0.1:8000/docs while the server runs.
Errors always have the same shape: `{"error": {"message": "...", "field": "..."}}`.

| Area | Endpoints |
|---|---|
| Health | `GET /api/health` |
| Accounts | `/api/auth/register`, `login`, `token` (CLI), `logout`, `me`, `change-password` |
| Profile | `PUT /api/users/profile`, `/api/users/addresses` |
| Catalogue | `GET /api/categories`, `GET /api/categories/{slug}` |
| Services | `/api/services` (search, create), `/api/services/mine`, `/api/services/{id}` |
| Providers | `/api/providers/profile`, `/api/providers/me`, `/api/providers/{id}`, `/api/providers/availability` (and `/blocks`), `/api/providers/{id}/availability` |
| Bookings | `POST /api/bookings/quote`, `/api/bookings`, `/api/bookings/{id}`, `PUT /api/bookings/{id}/{accept\|reject\|start\|complete\|cancel}` |
| Admin | `/api/admin/dashboard`, `users` (+ `suspend`, `activate`), `bookings`, `audit-log`, `providers` (+ `verify`), `categories` |

## Project structure

```
backend/
  core/            settings, database, security, errors, shared helpers
  modules/<area>/  auth, users, categories, providers, listings, pricing, availability, bookings, admin
    domain.py      business rules as plain Python classes (no web or database code)
    mapping.py     how those classes are saved to tables
    repository.py  database queries
    service.py     one use case per method
    schemas.py     request and response shapes
    router.py      HTTP endpoints
  manage.py        the sah-server command
cli/               the sah command: one file per area in commands/
frontend/src/
  features/<area>/ pages, hooks and tests for each area
  components/ui/   shared buttons, fields, panels and alerts
  api/             API client and types generated from the backend
migrations/        Alembic database migrations
tests/             backend, CLI and end-to-end CLI tests
```

Each request flows router → service → domain → repository. The domain classes depend on nothing else,
so business rules are unit-tested without a server or database.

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

After changing the API, run `npm run api:types` in `frontend/` with the server running to regenerate the TypeScript types.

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

## Branches

- `main` — released code only. It changes only through a pull request from `dev`.
- `dev` — the latest work. New features start here on their own branch (`feature/...`, `fix/...`, `docs/...`)
  and are merged back into `dev`.

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/), for example
`feat(bookings): ...` or `fix(auth): ...`.

## Not in version 1

Online payments and payouts, OTP login by SMS, ratings and reviews, email/SMS notifications, in-app chat,
document upload, maps and distance search, coupons, weekly/monthly pricing and mobile apps.
The design leaves room for each of them.
