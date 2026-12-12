"""Deterministic queue and routing on the fictional district graph."""
from heapq import heapify, heappop, heappush

SEVERITIES = ("Critical", "High", "Medium", "Low")


def rank(reports):
    heap = [(SEVERITIES.index(r["severity"]), -r["people"], r["created_at"], r["id"])
            for r in reports if r["status"] == "VERIFIED" and r["team_id"] is None]
    heapify(heap)
    return [heappop(heap)[-1] for _ in range(len(heap))]


def shortest_paths(destination, roads):
    """One Dijkstra pass from the incident to all bases on undirected roads."""
    graph = {}
    for road in roads:
        if road["blocked"]:
            continue
        a, b, cost = road["a"], road["b"], road["minutes"]
        if cost <= 0:
            raise ValueError("Travel times must be positive")
        graph.setdefault(a, []).append((b, cost))
        graph.setdefault(b, []).append((a, cost))
    dist, toward = {destination: 0}, {}
    queue = [(0, destination)]
    while queue:
        total, node = heappop(queue)
        if total != dist[node]:
            continue
        for neighbor, cost in graph.get(node, []):
            candidate = total + cost
            if candidate < dist.get(neighbor, float("inf")):
                dist[neighbor] = candidate
                toward[neighbor] = node
                heappush(queue, (candidate, neighbor))
    return dist, toward


def route(report, teams, roads):
    """For active work, follow the assigned team even if another becomes closer."""
    dist, toward = shortest_paths(report["node_id"], roads)
    candidates = []
    for team in teams:
        if report["team_id"] is not None:
            eligible = team["id"] == report["team_id"]
        else:
            eligible = (team["active"] and not team["busy"]
                        and report["category"] in team["skills"])
        if eligible and team["base"] in dist:
            candidates.append((dist[team["base"]], team["id"], team["base"]))
    if not candidates:
        return None
    minutes, team_id, base = min(candidates)
    path = [base]
    while path[-1] != report["node_id"]:
        path.append(toward[path[-1]])
    return {"team_id": team_id, "minutes": minutes, "path": path}
