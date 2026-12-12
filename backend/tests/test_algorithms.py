import pytest
from backend.algorithms import rank, route, shortest_paths


def report(i=1, severity="High", people=10, time=100, status="VERIFIED"):
    return dict(id=i, severity=severity, people=people, created_at=time,
                status=status, team_id=None, node_id=3, category="Flood")


def test_severity_people_age_and_id_are_stable():
    rows = [report(4), report(3), report(6, people=11), report(2, time=99),
            report(8, "Critical", 1), report(1, "Low", 999),
            report(10, status="REPORTED"), report(9, status="RESOLVED")]
    assert rank(rows) == [8, 6, 2, 3, 4, 1]
    assert rank([]) == []


def test_reroute_and_isolation():
    roads = [dict(a=a, b=b, minutes=m, blocked=False)
             for a, b, m in [(1, 2, 1), (2, 3, 1), (1, 3, 5)]]
    teams = [dict(id=1, base=1, active=True, busy=False, skills=["Flood"])]
    assert route(report(), teams, roads) == dict(team_id=1, minutes=2, path=[1, 2, 3])
    roads[1]["blocked"] = True
    assert route(report(), teams, roads)["minutes"] == 5
    roads[2]["blocked"] = True
    assert route(report(), teams, roads) is None
    teams[0]["base"] = 3
    assert route(report(), teams, roads)["minutes"] == 0


def test_only_available_qualified_teams_and_stable_ties():
    team = dict(id=7, base=3, active=True, busy=False, skills=["Flood"])
    others = [dict(team, id=1, busy=True), dict(team, id=2, active=False),
              dict(team, id=3, skills=["Fire"])]
    assert route(report(), others, []) is None
    assert route(report(), [team, *others, dict(team, id=6)], [])["team_id"] == 6


def test_positive_travel_times():
    with pytest.raises(ValueError):
        shortest_paths(1, [dict(a=1, b=2, minutes=0, blocked=False)])
