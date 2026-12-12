"""Set up a fresh simulation once. A restart preserves edits and demo passwords."""
import os
from pathlib import Path

from backend.db import connect, one
from backend.reports import record
from backend.security import hasher

SCHEMA = Path(__file__).resolve().parents[1] / "db" / "001_schema.sql"
NODES = [
    (1, "West Base", 66, 65), (2, "Old Mill", 247, 48), (3, "Hill Clinic", 450, 66),
    (4, "Pine Park", 113, 193), (5, "Central", 274, 161), (6, "East Bank", 474, 204),
    (7, "South Pier", 68, 304), (8, "Lake Gate", 233, 291), (9, "Harbor", 423, 314),
]
ROADS = [(1, 2, 4), (1, 4, 6), (2, 3, 7), (2, 5, 3), (3, 6, 5), (4, 5, 4),
         (4, 7, 4), (4, 8, 5), (5, 6, 4), (5, 8, 6), (6, 9, 7), (7, 8, 3), (8, 9, 5)]
TEAMS = [(1, "Delta", 1, ["Flood", "Storm"]), (2, "Ember", 9, ["Fire", "Storm"]),
         (3, "Pulse", 3, ["Medical"]), (4, "Tide", 7, ["Flood", "Medical"])]
ACCOUNTS = [("citizen", "citizen", None), ("coordinator", "coordinator", None)]
STOCK = [("Water packs", 1, 120, 30), ("Blankets", 1, 36, 15), ("First aid kits", 3, 8, 10),
         ("Life jackets", 7, 42, 12), ("Water packs", 7, 60, 15), ("Torches", 9, 22, 8)]
CASES = [
    ("Flood", 6, 18, "Critical", "Water has reached the upper steps of the ferry terminal.", "VERIFIED"),
    ("Storm", 4, 12, "High", "Fallen trees have cut off the park entrance.", "VERIFIED"),
    ("Medical", 2, 3, "High", "Visitors at the mill have requested medical assistance.", "VERIFIED"),
    ("Fire", 8, 6, "High", "Smoke is visible near the lakeside warehouse.", "REPORTED"),
    ("Flood", 7, 9, "Medium", "The lower pier is under water. The group is on high ground.", "REPORTED"),
    ("Fire", 5, 4, "High", "The central market has reported smoke in an empty stall.", "ASSIGNED"),
]


def seed(db):
    db.execute("SELECT pg_advisory_xact_lock(47300)")
    db.execute(SCHEMA.read_text(encoding="utf-8"))
    if not db.execute("INSERT INTO seed_versions VALUES (1) ON CONFLICT DO NOTHING RETURNING version").fetchone():
        return
    password = os.environ["DEMO_PASSWORD"]
    if not 10 <= len(password) <= 128:
        raise ValueError("DEMO_PASSWORD must contain 10 to 128 characters")
    with db.cursor() as cur:
        cur.executemany("INSERT INTO nodes VALUES (%s,%s,%s,%s)", NODES)
        cur.executemany("INSERT INTO roads VALUES (%s,%s,%s,%s,false)",
                        [(i, *edge) for i, edge in enumerate(ROADS, 1)])
        cur.executemany("INSERT INTO teams (id,name,base,skills) VALUES (%s,%s,%s,%s)", TEAMS)
    accounts = ACCOUNTS + [(name.lower(), "responder", tid) for tid, name, *_ in TEAMS]
    ids = {}
    for name, role, tid in accounts:
        ids[name] = one(db, """
            INSERT INTO users (username,password_hash,role,team_id) VALUES (%s,%s,%s,%s) RETURNING id
        """, name, hasher.hash(password), role, tid)["id"]
    for idx, (item, node, count, threshold) in enumerate(STOCK, 1):
        db.execute("INSERT INTO stock VALUES (%s,%s,%s,%s,%s)", (idx, item, node, count, threshold))
        db.execute("""INSERT INTO movements (stock_id,actor,kind,quantity)
                      VALUES (%s,%s,'RESTOCK',%s)""", (idx, ids["coordinator"], count))
    for i, (category, node, people, severity, detail, state) in enumerate(CASES):
        ref = one(db, """
            INSERT INTO incidents (owner_id,category,node_id,people,reported,description,status,
                                    severity,team_id,created_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,now() - %s * interval '1 minute') RETURNING id
        """, ids["citizen"], category, node, people, severity, detail, state,
                  None if state == "REPORTED" else severity, 2 if state == "ASSIGNED" else None,
                  8 + i * 6)["id"]
        db.execute("""INSERT INTO events (incident_id,actor,status,at)
                      SELECT id,owner_id,'REPORTED',created_at FROM incidents WHERE id=%s""", (ref,))
        if state != "REPORTED":
            record(db, ref, ids["coordinator"], "VERIFIED", severity)
        if state == "ASSIGNED":
            record(db, ref, ids["coordinator"], "ASSIGNED", "Ember at Central")


if __name__ == "__main__":
    with connect() as db:
        seed(db)
