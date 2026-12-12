import os
from typing import Annotated

import psycopg
from fastapi import Depends, HTTPException
from psycopg.rows import dict_row


def connect():
    url = os.getenv("DATABASE_URL")
    if url:
        return psycopg.connect(url, row_factory=dict_row)
    return psycopg.connect(row_factory=dict_row)  # PG* settings from Compose


def transaction():
    with connect() as conn:
        yield conn


DB = Annotated[psycopg.Connection, Depends(transaction, scope="function")]


def one(db, sql, *params):
    row = db.execute(sql, params).fetchone()
    if row is None:
        raise HTTPException(404, "Record not found")
    return row


def conflict(message):
    raise HTTPException(409, message)


def dispatch_lock(db):
    # Serialize availability, route changes and assignment rechecks in this district.
    db.execute("SELECT pg_advisory_xact_lock(47301)")


def teams(db):
    return db.execute("""
        SELECT t.*, EXISTS (SELECT 1 FROM incidents i WHERE i.team_id=t.id
               AND i.status IN ('ASSIGNED','EN_ROUTE','ON_SITE')) AS busy
          FROM teams t ORDER BY t.id
    """).fetchall()


def roads(db):
    return db.execute("SELECT * FROM roads ORDER BY id").fetchall()
