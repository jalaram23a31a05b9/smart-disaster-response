# Relay API contract

The React client and FastAPI run on the same origin. Interactive schemas are at [/docs](http://localhost:8000/docs) when the app is running. The fictional district uses node IDs and simulated minutes. Use only fictional data.

## Sessions

Send JSON and the header `X-Relay: 1` on every write. Login and signup create an eight-hour HttpOnly, SameSite=Strict session cookie. The server stores a digest of its random token. Include the returned `csrf` value in `X-CSRF-Token` on all authenticated writes. The cookie alone does not authorize a write. Passwords use Argon2. The app does not enable cross-origin writes.

| Method and path | Purpose | Input or result |
| --- | --- | --- |
| GET /api/health | Readiness | Database query, status and simulation flag |
| POST /api/signup | Create a citizen account | username and password only |
| POST /api/login | Start a session | username and password |
| GET /api/me | Current session | id, username, role, team_id and csrf |
| POST /api/logout | End a session | Clears the cookie and removes the server session |
| GET /api/dashboard | Read the signed-in user's view | nodes, roads and scoped reports. Coordinators also see teams, queue, stock and movements |

Usernames accept 3 to 32 lowercase letters, numbers, underscores, periods or hyphens. Passwords accept 10 to 128 characters. A citizen sees only reports they own. Responders see only their team's assignments. Coordinators review all reports. Public registration cannot grant a staff role.

## Reports and dispatch

| Method and path | Role | Example JSON body |
| --- | --- | --- |
| POST /api/reports | Citizen | See the example below |
| POST /api/reports/{ref}/verify | Coordinator | `{"severity":"Critical"}` |
| POST /api/reports/{ref}/reject | Coordinator | `{"reason":"Duplicate of INC-001"}` |
| POST /api/reports/{ref}/assign | Coordinator | `{"team_id":1,"path":[1,2,5,6],"minutes":11}` |
| POST /api/reports/{ref}/status | Assigned responder | `{"status":"EN_ROUTE"}` |
| PATCH /api/teams/{team_id} | Coordinator | `{"base":1,"active":true}` |
| PATCH /api/roads/{road_id} | Coordinator | `{"blocked":true}` |

A sample report submission to `POST /api/reports` follows.

```json
{
  "category": "Flood",
  "node_id": 6,
  "description": "Water is rising at the ferry terminal.",
  "people": 18,
  "reported": "Critical"
}
```

A successful submission returns HTTP 201 with a numeric reference, for example `{"id":7,"status":"REPORTED"}`. The interface displays this as INC-007. Use the numeric ID in paths. Allowed categories are Flood, Fire, Medical and Storm. A report describes 1 to 100,000 people in 5 to 500 characters. Severity options are Critical, High, Medium and Low.

```mermaid
stateDiagram-v2
    [*] --> REPORTED
    REPORTED --> VERIFIED
    REPORTED --> REJECTED
    VERIFIED --> ASSIGNED
    ASSIGNED --> EN_ROUTE
    EN_ROUTE --> ON_SITE
    ON_SITE --> RESOLVED
    REJECTED --> [*]
    RESOLVED --> [*]
```

Only a reported incident can be rejected, with a reason of 3 to 240 characters. Each transition writes the actor, status, timestamp and optional note in the same transaction. A resolved report keeps its team ID for history. The team becomes available again.

The coordinator's `queue` lists report IDs in heap order by confirmed severity, descending people affected, ascending creation time and ascending ID. The coordinator may choose a lower-ranked report if a higher one has no reachable team. A full ranking costs O(R log R) for R waiting reports.

Each verified report includes a `route` object or null. Dijkstra starts at the destination and traverses open, undirected roads with positive weights. One search covers all bases. The algorithm filters out unqualified, busy and off-duty teams, then selects the lowest travel time with team ID as a tie-breaker. A base at the incident takes zero minutes. With V locations, E roads and T teams, the search takes O((V + E) log V + T) on this simple graph.

Confirm the exact route object shown in the latest dashboard. The server locks district changes for the transaction, checks availability and recomputes the proposal. A stale choice produces HTTP 409. An unreachable report stays queued. An assigned team cannot move bases or go off duty. A partial unique index prevents double booking. For active missions the map recomputes paths from the team's base, without GPS tracking.

## Supply ledger

Only coordinators can call `POST /api/stock/{item}/movements`. The path parameter identifies one item at one depot. Positive integer quantities may be up to 100,000 units per transaction.

| Kind | Example JSON | Rule |
| --- | --- | --- |
| RESTOCK | `{"kind":"RESTOCK","quantity":20}` | No incident ID |
| ISSUE | `{"kind":"ISSUE","quantity":8,"incident_id":1}` | A verified or active incident with sufficient inventory |
| RETURN | `{"kind":"RETURN","quantity":3,"incident_id":1}` | At most the outstanding units for the same incident, item and depot, even after resolution |

The server locks the stock row before checking availability and outstanding quantities. An accepted movement returns HTTP 201 and saves a ledger entry with the actor and time. A rejected request changes neither the balance nor the ledger.

## Error handling

| HTTP status | Meaning |
| --- | --- |
| 401 | Missing or expired session, or invalid credentials |
| 403 | Wrong role, missing write header or bad CSRF token |
| 404 | Missing record or another team's assignment |
| 409 | Duplicate account, invalid transition, stale dispatch or stock conflict |
| 422 | Invalid request body or unsupported field |

Business errors have a string detail, for example `{"detail":"No reachable team"}`. Schema errors contain a list of field errors. The UI refreshes after conflicts so the operator can review changes before retrying.
