import networkx as nx
import pytest

from conftest import LAT, LON, STEP, grid_point, n
from router import OutOfCoverage, calculate_route, nearest_node, next_segment, route_between, street_at, traffic_factor


def test_finds_the_fastest_route(grid):
    route = calculate_route(grid, *grid_point(0, 0), *grid_point(0, 4))
    assert route["nodes"] == [n(0, c) for c in range(5)]
    assert route["seconds"] == pytest.approx(120)
    assert route["km"] == pytest.approx(1.2)


def test_prefers_a_longer_but_faster_road(grid):
    for c in range(4):
        grid[n(0, c)][n(0, c + 1)]["travel_time"] = 300.0
    route = calculate_route(grid, *grid_point(0, 0), *grid_point(0, 4))
    assert route["seconds"] == pytest.approx(180)  # une rue plus bas, tout droit, puis on remonte


def test_blocked_segment_is_avoided_in_both_directions(grid):
    blocked = [(n(0, 1), n(0, 2))]
    there = calculate_route(grid, *grid_point(0, 0), *grid_point(0, 4), blocked=blocked)
    back = calculate_route(grid, *grid_point(0, 4), *grid_point(0, 0), blocked=blocked)
    for route in (there, back):
        used = set(zip(route["nodes"], route["nodes"][1:]))
        assert not used & {(n(0, 1), n(0, 2)), (n(0, 2), n(0, 1))}


def test_blocking_does_not_change_the_map(grid):
    before = grid.number_of_edges()
    calculate_route(grid, *grid_point(0, 0), *grid_point(0, 4), blocked=[(n(0, 1), n(0, 2))])
    assert grid.number_of_edges() == before


def test_returns_none_when_every_way_is_blocked(grid):
    blocked = [(n(0, 0), n(0, 1)), (n(0, 0), n(1, 0))]
    assert calculate_route(grid, *grid_point(0, 0), *grid_point(0, 4), blocked=blocked) is None


def test_traffic_stretches_the_time(grid):
    calm = calculate_route(grid, *grid_point(0, 0), *grid_point(0, 4))
    busy = calculate_route(grid, *grid_point(0, 0), *grid_point(0, 4), factor=1.5)
    assert busy["seconds"] == pytest.approx(calm["seconds"] * 1.5)


def test_points_carry_the_time_at_which_they_are_reached(grid):
    route = calculate_route(grid, *grid_point(0, 0), *grid_point(0, 4))
    times = [t for _, _, t in route["points"]]
    assert times == sorted(times)
    assert times[0] == 0 and times[-1] == pytest.approx(route["seconds"])


def test_points_follow_the_shape_of_the_street(grid):
    lat, lon = grid_point(0, 0.5)
    bend = (lon, lat + 0.001)
    a, b = grid_point(0, 0), grid_point(0, 1)
    grid[n(0, 0)][n(0, 1)]["shape"] = [(a[1], a[0]), bend, (b[1], b[0])]
    route = calculate_route(grid, *a, *b)
    assert bend in [(x, y) for x, y, _ in route["points"]]


def test_refuses_a_point_far_from_any_road(grid):
    with pytest.raises(OutOfCoverage):
        nearest_node(grid, 34.74, 10.76)  # Sfax


def test_next_segment_is_the_one_after_the_coming_crossing(grid):
    route = calculate_route(grid, *grid_point(0, 0), *grid_point(0, 4))
    crossing, segment = next_segment(grid, route, elapsed=10)  # between crossings 0 and 1
    assert crossing == n(0, 1)
    assert segment == (n(0, 1), n(0, 2))


def test_next_segment_on_the_last_block_is_that_block(grid):
    route = calculate_route(grid, *grid_point(0, 0), *grid_point(0, 4))
    crossing, segment = next_segment(grid, route, elapsed=100)
    assert crossing == n(0, 3)
    assert segment == (n(0, 3), n(0, 4))


def test_every_crossing_of_tunis_can_reach_every_other(tunis):
    assert nx.is_strongly_connected(tunis)


def test_every_zone_is_on_the_map(tunis):
    from config import ZONES

    for zone in ZONES:
        _, metres = nearest_node(tunis, zone["lat"], zone["lon"])
        assert metres < 100, zone["name"]


def test_la_marsa_is_not_four_minutes_away(tunis):
    """L'ambulance la plus proche est à 12 km à vol d'oiseau."""
    from config import AMBULANCES

    minutes = [calculate_route(tunis, a["lat"], a["lon"], 36.8878, 10.3247)["seconds"] / 60
               for a in AMBULANCES]
    assert min(minutes) > 10


def test_hospitals_are_where_openstreetmap_puts_them():
    from config import HOSPITALS

    expected = {"Charles Nicolle": (36.8028, 10.1610), "La Rabta": (36.8023, 10.1550),
                "Mongi Slim": (36.8671, 10.2912)}
    found = {h["name"]: (h["lat"], h["lon"]) for h in HOSPITALS}
    for name, position in expected.items():
        assert found[name] == pytest.approx(position, abs=0.002), name


@pytest.mark.parametrize("hour, busy", [(6, False), (7, True), (8, True), (9, False),
                                        (12, False), (17, True), (18, True), (19, False)])
def test_rush_hour_slows_traffic(hour, busy):
    assert (traffic_factor(hour) > 1) is busy


def test_route_lists_each_street_once_with_the_time_it_starts(grid):
    for col, name in enumerate(["Rue A", "Rue A", "Rue B", "Rue B"]):
        grid[n(0, col)][n(0, col + 1)]["name"] = name
    route = calculate_route(grid, *grid_point(0, 0), *grid_point(0, 4))
    assert [(s["t"], s["name"]) for s in route["streets"]] == [(0, "Rue A"), (60, "Rue B")]


def test_an_unnamed_road_still_says_where_it_is(grid):
    """« Rue sans nom » seul n'aide personne à trouver le patient."""
    for _, _, edge in grid.edges(data=True):
        edge["name"] = None
    name, local_name = street_at(grid, n(0, 0))
    assert name == "Rue sans nom, Médina de Tunis" and local_name is None


def one_way_road(seconds):
    """0 → 1 → 2 → 3 : on ne peut tourner qu'au carrefour 2."""
    road = nx.DiGraph()
    for i, (x, y) in enumerate([(0, 0), (1, 0), (2, 0), (3, 0), (2, 1)]):
        road.add_node(i, x=LON + x * STEP, y=LAT + y * STEP)
    for a, b in ((0, 1), (1, 2), (2, 3), (2, 4), (4, 3)):
        road.add_edge(a, b, travel_time=seconds, length=300.0)
    return road


def test_the_obstacle_is_placed_after_a_crossing_where_one_can_turn():
    """Un « carrefour » à une seule sortie ne laisse aucun choix au chauffeur."""
    road = one_way_road(seconds=10.0)
    route = route_between(road, 0, 3)
    assert next_segment(road, route, elapsed=5) == (2, (2, 3))


def test_a_long_road_without_exit_stays_blocked_right_ahead():
    """Trop loin de la prochaine sortie : mieux vaut envoyer une autre ambulance."""
    road = one_way_road(seconds=100.0)
    route = route_between(road, 0, 3)
    assert next_segment(road, route, elapsed=50) == (1, (1, 2))
