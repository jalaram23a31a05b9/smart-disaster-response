from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field, PositiveInt

from backend.db import DB, conflict, one
from backend.security import Input, User, require

router = APIRouter(prefix="/api")


class Movement(Input):
    kind: Literal["RESTOCK", "ISSUE", "RETURN"]
    quantity: int = Field(ge=1, le=100000)
    incident_id: PositiveInt | None = None


@router.post("/stock/{item}/movements", status_code=201)
def move_stock(item: int, data: Movement, user: User, db: DB):
    require(user, "coordinator")
    if (data.kind == "RESTOCK") != (data.incident_id is None):
        raise HTTPException(422, "Only issues and returns require an incident")
    stock = one(db, "SELECT * FROM stock WHERE id=%s FOR UPDATE", item)
    if data.incident_id is not None:
        incident = one(db, "SELECT status FROM incidents WHERE id=%s FOR UPDATE", data.incident_id)
        if data.kind == "ISSUE" and incident["status"] not in (
                "VERIFIED", "ASSIGNED", "EN_ROUTE", "ON_SITE"):
            conflict("Select a verified or active incident")
    if data.kind == "RETURN":
        outstanding = one(db, """
            SELECT COALESCE(SUM(CASE WHEN kind='ISSUE' THEN quantity ELSE -quantity END),0) AS qty
            FROM movements WHERE stock_id=%s AND incident_id=%s
        """, item, data.incident_id)["qty"]
        if data.quantity > outstanding:
            conflict(f"Only {outstanding} units outstanding for this incident and depot")
    balance = stock["quantity"] + (-data.quantity if data.kind == "ISSUE" else data.quantity)
    if balance < 0:
        conflict("Insufficient stock")
    if balance > 2_147_483_647:
        conflict("Stock capacity exceeded")
    db.execute("UPDATE stock SET quantity=%s WHERE id=%s", (balance, item))
    return one(db, """
        INSERT INTO movements (stock_id,incident_id,actor,kind,quantity)
        VALUES (%s,%s,%s,%s,%s) RETURNING *
    """, item, data.incident_id, user["id"], data.kind, data.quantity)
