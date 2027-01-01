import pytest

import config
from conftest import grid_point, n
from operations import Operations


def alert(kind, row, col):
    lat, lon = grid_point(row, col)
    return {"type": kind, "lat": lat, "lon": lon}


def status(ops, ambulance_id):
    return next(a["status"] for a in ops.ambulances() if a["id"] == ambulance_id)


def test_severe_alert_sends_the_fastest_ambulance(ops):
    [m] = ops.create([alert("cardiac_arrest", 0, 2)], now=0)
    assert (m["status"], m["ambulance_id"]) == ("to_patient", "AMB-01")
    assert status(ops, "AMB-01") == "busy"


def test_mild_alert_sends_nobody(ops):
    [m] = ops.create([alert("general", 0, 2)], now=0)
    assert m["status"] == "closed" and m["ambulance_id"] is None
    assert all(a["status"] == "available" for a in ops.ambulances())


def test_level_five_is_served_before_level_four(ops):
    """Trois alertes de niveau 4 arrivent d'abord ; ce n'est pas au niveau 5 d'attendre."""
    missions = ops.create([alert("severe_accident", 1, 1), alert("respiratory", 2, 2),
                           alert("severe_accident", 3, 3), alert("cardiac_arrest", 2, 1)], now=0)
    waiting = [m for m in missions if m["status"] == "waiting"]
    assert len(waiting) == 1 and waiting[0]["score"] == 4


def test_waiting_alert_is_served_when_an_ambulance_is_freed(ops):
    missions = ops.create([alert("cardiac_arrest", 1, c) for c in range(4)], now=0)
    waiting = next(m for m in missions if m["status"] == "waiting")
    busy = next(m for m in missions if m["status"] == "to_patient")
    ops.close(busy["id"], now=10)
    served = ops.mission(waiting["id"])
    assert served["status"] == "to_patient" and served["ambulance_id"] == busy["ambulance_id"]


def test_alert_outside_the_map_is_refused(ops):
    from router import OutOfCoverage

    with pytest.raises(OutOfCoverage):
        ops.create([{"type": "stroke", "lat": 34.74, "lon": 10.76}], now=0)
    assert ops.missions() == []


def test_obstacle_gives_the_same_ambulance_a_new_route(ops):
    [m] = ops.create([alert("cardiac_arrest", 0, 3)], now=0)
    after = ops.report_obstacle(m["id"], "Travaux", now=10)
    assert after["ambulance_id"] == m["ambulance_id"]
    assert after["outcome"] == "rerouted"
    a, b = after["blocked"][0]
    nodes = after["route"]["nodes"]
    assert (a, b) not in set(zip(nodes, nodes[1:]))
    assert nodes[-1] == m["route"]["nodes"][-1]


def test_new_route_starts_where_the_ambulance_is(ops):
    [m] = ops.create([alert("cardiac_arrest", 0, 3)], now=0)
    after = ops.report_obstacle(m["id"], "Travaux", now=15)  # au milieu du premier tronçon
    lon, lat, t = after["route"]["points"][0]
    assert (lat, lon) == pytest.approx(grid_point(0, 0.5))
    assert t == 0


def test_two_obstacles_are_both_remembered(ops):
    [m] = ops.create([alert("cardiac_arrest", 0, 3)], now=0)
    ops.report_obstacle(m["id"], "Travaux", now=10)
    after = ops.report_obstacle(m["id"], "Accident", now=20)
    assert len(after["blocked"]) == 2


def test_another_ambulance_takes_over_when_there_is_no_way_through(ops, grid):
    [m] = ops.create([alert("cardiac_arrest", 0, 3)], now=0)
    for col in (0, 1):  # il ne reste à AMB-01 que la rue qui va être bloquée
        grid.remove_edge(n(0, col), n(1, col))
    after = ops.report_obstacle(m["id"], "Route inondée", now=10)
    assert after["outcome"] == "replaced"
    assert after["ambulance_id"] in ("AMB-02", "AMB-03")
    assert status(ops, "AMB-01") == "available"
    assert status(ops, after["ambulance_id"]) == "busy"


def test_mission_waits_when_nobody_else_can_go(ops, grid):
    [m] = ops.create([alert("cardiac_arrest", 0, 3)], now=0)
    for col in (0, 1):
        grid.remove_edge(n(0, col), n(1, col))
    for a in ("AMB-02", "AMB-03"):
        ops.set_status(a, "busy")
    after = ops.report_obstacle(m["id"], "Route inondée", now=10)
    assert after["status"] == "waiting" and after["ambulance_id"] is None


def test_patient_goes_to_the_fastest_hospital(ops):
    [m] = ops.create([alert("cardiac_arrest", 0, 3)], now=0)
    after = ops.pick_up(m["id"], now=90)
    assert after["status"] == "to_hospital" and after["hospital"] == "Est"


def test_obstacle_on_the_way_to_hospital_never_drops_the_patient(ops):
    [m] = ops.create([alert("cardiac_arrest", 0, 1)], now=0)
    ops.pick_up(m["id"], now=60)
    after = ops.report_obstacle(m["id"], "Travaux", now=65)
    assert after["status"] == "to_hospital" and after["ambulance_id"] == m["ambulance_id"]


def test_ambulance_is_free_at_the_hospital_when_done(ops):
    [m] = ops.create([alert("cardiac_arrest", 0, 3)], now=0)
    ops.pick_up(m["id"], now=90)
    ops.close(m["id"], now=130)
    a = next(a for a in ops.ambulances() if a["id"] == m["ambulance_id"])
    assert a["status"] == "available"
    assert (a["lat"], a["lon"]) == pytest.approx(grid_point(0, 4))


def test_state_is_shared_between_two_sessions(ops, grid):
    other = Operations(grid, ops.path, traffic=lambda: 1.0)
    [m] = ops.create([alert("cardiac_arrest", 0, 2)], now=0)
    assert other.mission_of(m["ambulance_id"])["id"] == m["id"]


def test_reset_clears_everything(ops):
    ops.create([alert("cardiac_arrest", 0, 2)], now=0)
    ops.reset()
    assert ops.missions() == []
    assert all(a["status"] == "available" for a in ops.ambulances())


def test_blocked_ambulance_is_freed_where_it_is(ops, grid):
    [m] = ops.create([alert("cardiac_arrest", 0, 3)], now=0)
    for col in (0, 1):
        grid.remove_edge(n(0, col), n(1, col))
    ops.report_obstacle(m["id"], "Accident", now=15)
    stuck = next(a for a in ops.ambulances() if a["id"] == "AMB-01")
    assert (stuck["lat"], stuck["lon"]) == pytest.approx(grid_point(0, 0.5))


def test_patient_cannot_be_picked_up_before_the_ambulance_arrives(ops):
    [m] = ops.create([alert("cardiac_arrest", 0, 3)], now=0)
    assert ops.pick_up(m["id"], now=20)["status"] == "to_patient"


def test_cancelled_ambulance_is_freed_where_it_is(ops):
    [m] = ops.create([alert("cardiac_arrest", 0, 3)], now=0)
    ops.close(m["id"], now=15)
    a = next(a for a in ops.ambulances() if a["id"] == "AMB-01")
    assert (a["lat"], a["lon"]) == pytest.approx(grid_point(0, 0.5))
    assert ops.mission(m["id"])["events"][-1]["text"] == "Mission annulée."


def test_alert_without_address_gets_the_name_of_its_street(ops, grid):
    grid[n(2, 2)][n(2, 3)].update(name="Rue de Marseille", local_name="نهج مرسيليا")
    for a, b in list(grid.out_edges(n(2, 2))) + list(grid.in_edges(n(2, 2))):
        if (a, b) != (n(2, 2), n(2, 3)):
            grid[a][b].pop("name")
    [m] = ops.create([alert("general", 2, 2)], now=0)
    assert (m["place"], m["local_place"]) == ("Rue de Marseille", "نهج مرسيليا")


def test_blocked_segment_can_be_drawn(ops, grid):
    shape = ops.segment_shape(n(0, 0), n(0, 1))
    (lat1, lon1), (lat2, lon2) = grid_point(0, 0), grid_point(0, 1)
    assert shape == [(lon1, lat1), (lon2, lat2)]


def test_a_free_detour_is_said_in_words(ops):
    """Dans une grille, tourner une rue plus tôt ne coûte rien : pas de « +0,0 min »."""
    [m] = ops.create([alert("cardiac_arrest", 2, 2)], now=0)
    after = ops.report_obstacle(m["id"], "Travaux", now=1)
    assert after["events"][-1]["text"] == "Nouvel itinéraire, même durée."
