from conftest import grid_point, n
from dispatcher import by_priority, rank_ambulances


def ambulance(name, row, col, status="available"):
    lat, lon = grid_point(row, col)
    return {"id": name, "lat": lat, "lon": lon, "status": status}


def test_ambulances_are_ranked_by_travel_time_not_distance(grid):
    near, far = ambulance("NEAR", 0, 3), ambulance("FAR", 4, 4)
    for neighbour in list(grid.successors(n(0, 3))):
        grid[n(0, 3)][neighbour]["travel_time"] = 600.0
    ranked = rank_ambulances(grid, [near, far], *grid_point(0, 4))
    assert [r["id"] for r in ranked] == ["FAR", "NEAR"]
    assert ranked[0]["km"] > ranked[1]["km"]


def test_busy_ambulances_are_ignored(grid):
    ranked = rank_ambulances(grid, [ambulance("A", 0, 0, "busy"), ambulance("B", 4, 4)], *grid_point(0, 1))
    assert [r["id"] for r in ranked] == ["B"]


def test_replacement_search_respects_reported_obstacles(grid):
    """L'ambulance de remplacement doit connaître l'obstacle déjà signalé."""
    blocked = [(n(0, 1), n(0, 2))]
    ranked = rank_ambulances(grid, [ambulance("A", 0, 0)], *grid_point(0, 4), blocked=blocked)
    nodes = ranked[0]["route"]["nodes"]
    assert (n(0, 1), n(0, 2)) not in set(zip(nodes, nodes[1:]))


def test_most_severe_first_then_oldest():
    alerts = [{"id": 1, "score": 4}, {"id": 2, "score": 5}, {"id": 3, "score": 1}, {"id": 4, "score": 5}]
    assert [a["id"] for a in by_priority(alerts)] == [2, 4, 1, 3]


def test_simulated_emergencies_are_always_reachable(tunis):
    from emergency_generator import generate_emergencies
    from router import nearest_node

    for _ in range(100):
        for emergency in generate_emergencies(8):
            nearest_node(tunis, emergency["lat"], emergency["lon"])
