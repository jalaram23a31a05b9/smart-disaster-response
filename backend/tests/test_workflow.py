"""Use a disposable schema in a separate database ending in _test."""
import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from backend.db import connect
from backend.main import app
from backend.seed import seed

PASSWORD = secrets.token_urlsafe(16)
SAMPLE = dict(category="Flood", description="Water across the bridge", node_id=1,
              people=7, reported="High")


@pytest.fixture(scope="module", autouse=True)
def sandbox():
    url = os.environ.get("TEST_DATABASE_URL", "")
    if not url or not conninfo_to_dict(url).get("dbname", "").endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must target a separate database ending in _test")
    schema = sql.Identifier("relay_" + secrets.token_hex(8))
    with psycopg.connect(url, autocommit=True) as admin, pytest.MonkeyPatch.context() as env:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(schema))
        env.setenv("DATABASE_URL", make_conninfo(url, options=f"-csearch_path={schema.as_string(admin)}"))
        env.setenv("DEMO_PASSWORD", PASSWORD)
        try:
            with connect() as db:
                seed(db)
                seed(db)
            yield
        finally:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(schema))


@pytest.fixture(autouse=True)
def reset_examples(sandbox):
    with connect() as db:
        db.execute("DELETE FROM movements WHERE incident_id IS NOT NULL")
        db.execute("DELETE FROM events WHERE incident_id > 6")
        db.execute("DELETE FROM events WHERE incident_id <= 5 AND status NOT IN ('REPORTED','VERIFIED')")
        db.execute("DELETE FROM incidents WHERE id > 6")
        db.execute("UPDATE incidents SET team_id=NULL,status='VERIFIED' WHERE id <= 3")
        db.execute("UPDATE roads SET blocked=false")
        db.execute("UPDATE teams SET active=true")
        db.execute("UPDATE stock SET quantity=120 WHERE id=1")


def client(username=None, endpoint="login"):
    c = TestClient(app, headers={"X-Relay": "1"})
    if username:
        result = c.post("/api/" + endpoint, json={"username": username, "password": PASSWORD})
        assert result.is_success, result.text
        c.headers["X-CSRF-Token"] = result.json()["csrf"]
    return c


def state(c):
    res = c.get("/api/dashboard")
    assert res.status_code == 200, res.text
    return res.json()


def incident(c, ref):
    return next(r for r in state(c)["reports"] if r["id"] == ref)


def test_session_and_privileges():
    assert client().get("/api/dashboard").status_code == 401
    assert client().post("/api/signup", json=dict(username="abc", password=PASSWORD,
                                                  role="coordinator")).status_code == 422
    citizen = client("visitor", "signup")
    assert state(citizen)["reports"] == [] and "stock" not in state(citizen)
    assert citizen.get("/api/me").json()["role"] == "citizen"
    assert citizen.patch("/api/roads/1", json={"blocked": True}).status_code == 403
    assert citizen.post("/api/reports", json=SAMPLE, headers={"X-CSRF-Token": "bad"}).status_code == 403
    assert citizen.post("/api/logout").is_success
    assert citizen.get("/api/me").status_code == 401


def test_end_to_end_and_role_scope():
    citizen, staff, crew = client("citizen"), client("coordinator"), client("delta")
    assert len(state(staff)["reports"]) == 6
    assert state(crew)["reports"] == []
    ref = citizen.post("/api/reports", json=SAMPLE).json()["id"]
    url = f"/api/reports/{ref}"
    assert staff.post(url + "/verify", json={"severity": "Critical"}).is_success
    assert state(staff)["queue"][:2] == [1, ref]
    proposal = incident(staff, ref)["route"]
    assert proposal == {"team_id": 1, "minutes": 0, "path": [1]}
    assert staff.post(url + "/assign", json=proposal).is_success
    assert staff.patch("/api/teams/1", json={"active": False, "base": 1}).status_code == 409
    assert client("tide").post(url + "/status", json={"status": "EN_ROUTE"}).status_code == 404
    assert crew.post(url + "/status", json={"status": "RESOLVED"}).status_code == 409
    for step in ("EN_ROUTE", "ON_SITE", "RESOLVED"):
        assert crew.post(url + "/status", json={"status": step}).is_success
    assert [e["status"] for e in incident(citizen, ref)["history"]] == [
        "REPORTED", "VERIFIED", "ASSIGNED", "EN_ROUTE", "ON_SITE", "RESOLVED"]
    assert not state(staff)["teams"][0]["busy"]


def test_rejection_and_validation():
    c, staff = client("citizen"), client("coordinator")
    assert c.post("/api/reports", json=dict(SAMPLE, people=0)).status_code == 422
    ref = c.post("/api/reports", json=SAMPLE).json()["id"]
    url = f"/api/reports/{ref}"
    assert staff.post(url + "/reject", json={"reason": "   "}).status_code == 422
    assert staff.post(url + "/reject", json={"reason": "Duplicate report"}).is_success
    assert incident(c, ref)["history"][-1]["note"] == "Duplicate report"
    assert staff.post(url + "/verify", json={"severity": "High"}).status_code == 409


def test_road_changes_invalidate_proposals():
    c = client("coordinator")
    old = incident(c, 1)["route"]
    assert old["minutes"] == 11
    assert c.patch("/api/roads/1", json={"blocked": True}).is_success
    new = incident(c, 1)["route"]
    assert new == {"team_id": 4, "minutes": 12, "path": [7, 4, 5, 6]}
    assert c.post("/api/reports/1/assign", json=old).status_code == 409
    for rid in (5, 9, 11):
        assert c.patch(f"/api/roads/{rid}", json={"blocked": True}).is_success
    assert incident(c, 1)["route"] is None
    assert c.post("/api/reports/1/assign", json=new).status_code == 409
    assert 1 in state(c)["queue"]


def race(requests):
    gate = Barrier(2)

    def run(args):
        c, url, data = args
        gate.wait(timeout=10)
        return c.post(url, json=data).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        return sorted(pool.map(run, requests))


def test_simultaneous_dispatch():
    a, b = client("coordinator"), client("coordinator")
    first, second = incident(a, 1)["route"], incident(b, 2)["route"]
    assert first["team_id"] == second["team_id"] == 1
    assert race([(a, "/api/reports/1/assign", first),
                 (b, "/api/reports/2/assign", second)]) == [200, 409]
    assert sum(r["team_id"] == 1 for r in state(a)["reports"]) == 1


def test_stock_limits_and_races():
    a, b = client("coordinator"), client("coordinator")
    url = "/api/stock/1/movements"
    issue = dict(kind="ISSUE", quantity=80, incident_id=1)
    assert race([(a, url, issue), (b, url, issue)]) == [201, 409]
    assert state(a)["stock"][0]["quantity"] == 40
    assert a.post(url, json=dict(issue, kind="RETURN", incident_id=2)).status_code == 409
    ret = dict(issue, kind="RETURN", quantity=60)
    assert race([(a, url, ret), (b, url, ret)]) == [201, 409]
    assert a.post(url, json={"kind": "RESTOCK", "quantity": 10}).is_success
    assert state(b)["stock"][0]["quantity"] == 110
    assert client("delta").post(url, json=issue).status_code == 403


def test_no_cross_site_writes_or_expired_session():
    c = client("citizen")
    assert c.post("/api/reports", json=SAMPLE, headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    with connect() as db:
        db.execute("UPDATE sessions SET expires_at=now() - interval '1 minute'")
    assert c.get("/api/me").status_code == 401
