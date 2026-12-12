# Relay · Smart Disaster & Crisis Response Platform

[![Test Relay](https://github.com/jalaram23a31a05b9/smart-disaster-response/actions/workflows/ci.yml/badge.svg)](https://github.com/jalaram23a31a05b9/smart-disaster-response/actions/workflows/ci.yml)

**Relay** is a full-stack disaster response simulation built with **React, FastAPI and PostgreSQL**. Citizens report incidents. A coordinator verifies each report, assigns a qualified rescue team and tracks supplies. Responders update their mission until the citizen can see the outcome.

[Download the 8-slide PowerPoint with speaker notes](https://github.com/jalaram23a31a05b9/smart-disaster-response/raw/refs/heads/main/docs/Relay.pptx) · [API contract](docs/contract.md) · [Run locally](#run-locally) · [Demo walkthrough](#demo-walkthrough)

> **Simulation only.** The district, reports and travel times are fictional. Relay has no connection to emergency services. Use sample data and local credentials only.

## What happens when a road closes?

A flood at East Bank affects 18 people. With all roads open, Delta can reach the terminal in 11 simulated minutes. Close the West Base to Old Mill road and Delta now needs 14 minutes. Relay recommends Tide at 12 minutes. The coordinator reviews the change before assigning anyone.

| All roads open · Delta in 11 minutes | West Base to Old Mill closed · Tide in 12 minutes |
| --- | --- |
| ![Delta travels via Old Mill and Central](docs/delta-route.jpg) | ![Tide travels via Pine Park and Central](docs/tide-route.jpg) |

The maps come from the React district view. Teal marks the proposed route, orange marks the incident and the dashed red line marks a closure.

## Run locally

Install Git and Docker Desktop with Docker Compose v2. Start Docker Desktop, then use PowerShell in a folder where you keep projects.

```powershell
git clone https://github.com/jalaram23a31a05b9/smart-disaster-response.git
cd smart-disaster-response
Copy-Item .env.example .env
notepad .env
```

Choose separate local values for `POSTGRES_PASSWORD` and `DEMO_PASSWORD` before the first run. The demo password needs 10 to 128 characters. Save the file, close the editor and start the app.

```powershell
docker compose up --build
```

Open [Relay](http://localhost:8000), [API documentation](http://localhost:8000/docs) or [health status](http://localhost:8000/api/health). On macOS or Linux, use `cp .env.example .env` and your preferred editor in place of the two PowerShell file commands.

The build compiles React, then FastAPI serves the web app and API on the same origin. Compose waits for PostgreSQL, initializes the schema and seeds six incidents, four teams, six inventory records and a network of nine locations with thirteen roads. Restarting preserves edits in a named database volume.

### Demo accounts

Use the **DEMO_PASSWORD** from the first launch. The sign-in shortcuts select a username. A new registration creates a citizen account only.

| Username | Role | What to try |
| --- | --- | --- |
| `coordinator` | Coordinator | Verify reports, inspect the queue, confirm a route or issue supplies |
| `citizen` | Citizen | Submit a new incident, follow its tracking ID and view status history |
| `delta` | Responder | Flood and storm response from West Base |
| `tide` | Responder | Flood and medical response from South Pier |
| `pulse` | Responder | Medical response from Hill Clinic |
| `ember` | Responder | Fire and storm response from Harbor, starting with an assigned incident |

### Demo walkthrough

1. Sign in as **coordinator**. Under **Dispatch**, select **INC-001** and check the 11-minute route.
2. Under **Teams & roads**, block **West Base – Old Mill**. Return to Dispatch and confirm **Tide**. The assignment now belongs to Tide.
3. Under **Supplies**, select **Water packs** at West Base. Issue eight units to INC-001. Record a return of three. The balance changes from 120 to 112 to 115, with five units outstanding.
4. Sign out. Sign in as **tide**, then select **Start journey**, **Mark on site** and **Resolve incident**. This releases the team for another assignment.
5. Sign in as **citizen** and expand the status history for INC-001. Submit a new report using the map and note its tracking ID.
6. Sign in as **coordinator**. Open **Reports**, search for that ID and verify its severity. Check where it ranks in **Dispatch**.

Use separate browser profiles for simultaneous roles. Tabs in one profile share the session cookie. Dashboards refresh after changes and poll every ten seconds.

## Engineering decisions

| Component | Responsibility |
| --- | --- |
| [React and Vite](frontend/src) | Role-specific screens, selectable SVG map, search, filters and form state |
| [FastAPI](backend/main.py) | Pydantic request validation, session and role checks, same-origin REST endpoints |
| [Priority queue and Dijkstra](backend/algorithms.py) | Rank by confirmed severity, people affected, age and ID. Compare open routes to available, qualified teams |
| [Dispatch](backend/dispatch.py) | Recalculate proposals under a transaction lock. Reject stale assignments and invalid status changes |
| [PostgreSQL](db/001_schema.sql) | Preserve history and enforce one active incident per team with a partial unique index |
| [Inventory ledger](backend/resources.py) | Lock the depot stock row before issuing or returning units. Reject excess returns and negative balances |

The coordinator makes the final dispatch decision. An unreachable incident stays in the queue. Locations are fixed points in a small simulated network. Routes start at team bases and do not track devices.

## Configuration

| Variable | Purpose |
| --- | --- |
| `POSTGRES_PASSWORD` | Local database password used when the named volume is created |
| `DEMO_PASSWORD` | Password for the six seeded accounts at first initialization |
| `COOKIE_SECURE` | Leave false for local HTTP. Set true behind HTTPS |
| `PORT` | Local port, default 8000. Compose binds only to 127.0.0.1 |
| `DATABASE_URL` | Optional connection string for running the Python service outside Compose |
| `TEST_DATABASE_URL` | Dedicated database ending in `_test` for integration tests. The Compose test service sets this automatically |

The server hashes passwords with Argon2. Session cookies expire after eight hours. Keep `.env` local. Use a separate database and operator-specific accounts before considering any shared deployment.

## Tests

Run the API tests against the isolated Compose test database.

```powershell
docker compose --profile test run --build --rm test
```

For the React tests and a production build outside Docker, use Node.js 24.

```powershell
cd frontend
npm ci
npm test
npm run build
cd ..
```

The suite includes four algorithm tests, seven API and PostgreSQL tests and five React tests. It covers simultaneous dispatch, stock conflicts, role isolation, expired sessions, blocked roads and the report-to-resolution workflow. Integration tests create and remove a unique schema in the test database.

## Local development

With Python 3.12 and PostgreSQL 16 installed, create a dedicated empty database named `relay`. Set `DATABASE_URL` to its connection string and `DEMO_PASSWORD` in your shell. From the repository root, run the following in PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m backend.seed
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

In a second terminal, run `npm ci` and `npm run dev` in `frontend`. Open the local Vite URL. The dev server proxies `/api` requests to FastAPI on port 8000.

## Troubleshooting

- **A service failed to start.** Run `docker compose ps` and `docker compose logs app db`. Check that Docker Desktop is running.
- **Port 8000 is busy.** Change `PORT` in `.env` and restart. Open the matching localhost port.
- **The password changed in .env.** Existing users retain the password from the first seed. Changing environment variables does not reset stored accounts. For a separate fresh exercise, stop the original stack and run `docker compose -p relayfresh up --build` with a new project name.
- **A team disappeared from the suggestions.** Check its active mission, base, duty status, skills and road closures. A different coordinator may have taken it.
- **Stop the app.** Press Ctrl+C, then use `docker compose down`. The named data volume remains available for the next run.
