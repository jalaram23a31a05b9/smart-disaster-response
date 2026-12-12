from typing import Literal

from fastapi import APIRouter
from pydantic import Field, PositiveInt

from backend.algorithms import rank, route
from backend.db import DB, conflict, one, roads, teams
from backend.security import Input, User, require

router = APIRouter(prefix="/api")
Severity = Literal["Critical", "High", "Medium", "Low"]


class Report(Input):
    category: Literal["Flood", "Fire", "Medical", "Storm"]
    node_id: PositiveInt
    description: str = Field(min_length=5, max_length=500)
    people: int = Field(ge=1, le=100000)
    reported: Severity


class Verification(Input):
    severity: Severity


class Rejection(Input):
    reason: str = Field(min_length=3, max_length=240)


def record(db, ref, actor, status, note=""):
    db.execute("INSERT INTO events (incident_id,actor,status,note) VALUES (%s,%s,%s,%s)",
               (ref, actor, status, note))
    return {"id": ref, "status": status}


@router.post("/reports", status_code=201)
def submit(data: Report, user: User, db: DB):
    require(user, "citizen")
    one(db, "SELECT id FROM nodes WHERE id=%s", data.node_id)
    row = one(db, """
        INSERT INTO incidents (owner_id,category,node_id,description,people,reported)
        VALUES (%s,%s,%s,%s,%s,%s) RETURNING id
    """, user["id"], data.category, data.node_id, data.description, data.people, data.reported)
    return record(db, row["id"], user["id"], "REPORTED")


def review(db, ref, user, severity=None, reason=""):
    require(user, "coordinator")
    incident = one(db, "SELECT status FROM incidents WHERE id=%s FOR UPDATE", ref)
    if incident["status"] != "REPORTED":
        conflict("This report has already been reviewed")
    status = "VERIFIED" if severity else "REJECTED"
    db.execute("UPDATE incidents SET status=%s,severity=%s WHERE id=%s", (status, severity, ref))
    return record(db, ref, user["id"], status, severity or reason)


@router.post("/reports/{ref}/verify")
def verify(ref: int, data: Verification, user: User, db: DB):
    return review(db, ref, user, severity=data.severity)


@router.post("/reports/{ref}/reject")
def reject(ref: int, data: Rejection, user: User, db: DB):
    return review(db, ref, user, reason=data.reason)


@router.get("/dashboard")
def dashboard(db: DB, user: User):
    is_staff = user["role"] == "coordinator"
    network = roads(db)
    nodes = db.execute("SELECT * FROM nodes ORDER BY id").fetchall()
    roster = teams(db) if user["role"] != "citizen" else []
    reports = db.execute("""
        SELECT i.id, i.category, i.node_id, i.description, i.people, i.reported,
               i.severity, i.status, i.created_at, i.team_id, t.name AS team,
               (SELECT json_agg(json_build_object('status', e.status, 'at', e.at,
                   'note', e.note, 'role', u.role) ORDER BY e.id)
                FROM events e JOIN users u ON u.id=e.actor WHERE e.incident_id=i.id) AS history
        FROM incidents i LEFT JOIN teams t ON t.id=i.team_id
        WHERE %s OR i.owner_id=%s OR i.team_id=%s ORDER BY i.created_at DESC, i.id DESC
    """, (is_staff, user["id"], user["team_id"])).fetchall()
    state = {"nodes": nodes, "roads": network, "reports": reports}
    if user["role"] != "citizen":
        for row in reports:
            if row["status"] in ("VERIFIED", "ASSIGNED", "EN_ROUTE"):
                row["route"] = route(row, roster, network)
    if is_staff:
        state.update(
            teams=roster,
            queue=rank(reports),
            stock=db.execute("SELECT * FROM stock ORDER BY id").fetchall(),
            movements=db.execute("""
                SELECT m.*, u.username FROM movements m JOIN users u ON m.actor=u.id
                ORDER BY m.id DESC
            """).fetchall(),
        )
    return state
