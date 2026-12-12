from typing import Literal

from fastapi import APIRouter
from pydantic import Field, PositiveInt

from backend.algorithms import route
from backend.db import DB, conflict, dispatch_lock, one, roads, teams
from backend.reports import record
from backend.security import Input, User, require

router = APIRouter(prefix="/api")


class Proposal(Input):
    team_id: PositiveInt
    path: list[PositiveInt] = Field(min_length=1, max_length=100)
    minutes: int = Field(ge=0)


class Progress(Input):
    status: Literal["EN_ROUTE", "ON_SITE", "RESOLVED"]


class Availability(Input):
    active: bool
    base: PositiveInt


class Closure(Input):
    blocked: bool


@router.post("/reports/{ref}/assign")
def assign(ref: int, data: Proposal, db: DB, user: User):
    require(user, "coordinator")
    dispatch_lock(db)
    incident = one(db, "SELECT * FROM incidents WHERE id=%s FOR UPDATE", ref)
    if incident["status"] != "VERIFIED":
        conflict("Only verified, unassigned incidents can receive a team")
    choice = route(incident, teams(db), roads(db))
    if choice is None:
        conflict("No reachable team")
    if choice != data.model_dump():
        conflict("Team or route changed. Review the latest recommendation")
    db.execute("UPDATE incidents SET team_id=%s,status='ASSIGNED' WHERE id=%s",
               (data.team_id, ref))
    return record(db, ref, user["id"], "ASSIGNED", f"{data.minutes} simulated min at dispatch")


@router.post("/reports/{ref}/status")
def progress(ref: int, data: Progress, db: DB, user: User):
    require(user, "responder")
    dispatch_lock(db)
    incident = one(db, "SELECT * FROM incidents WHERE id=%s AND team_id=%s FOR UPDATE",
                   ref, user["team_id"])
    steps = {"ASSIGNED": "EN_ROUTE", "EN_ROUTE": "ON_SITE", "ON_SITE": "RESOLVED"}
    if steps.get(incident["status"]) != data.status:
        conflict("Invalid status transition")
    if data.status == "EN_ROUTE" and route(incident, teams(db), roads(db)) is None:
        conflict("No open route. Contact the coordinator")
    db.execute("UPDATE incidents SET status=%s WHERE id=%s", (data.status, ref))
    return record(db, ref, user["id"], data.status)


@router.patch("/roads/{road_id}")
def set_road(road_id: int, data: Closure, db: DB, user: User):
    require(user, "coordinator")
    dispatch_lock(db)
    return one(db, "UPDATE roads SET blocked=%s WHERE id=%s RETURNING *", data.blocked, road_id)


@router.patch("/teams/{team_id}")
def update_team(team_id: int, data: Availability, db: DB, user: User):
    require(user, "coordinator")
    dispatch_lock(db)
    one(db, "SELECT id FROM nodes WHERE id=%s", data.base)
    if any(t["id"] == team_id and t["busy"] for t in teams(db)):
        conflict("A team on a mission cannot be moved or taken off duty")
    return one(db, "UPDATE teams SET base=%s,active=%s WHERE id=%s RETURNING *",
               data.base, data.active, team_id)
