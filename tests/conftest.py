import sys
from pathlib import Path

import networkx as nx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402
from operations import Operations  # noqa: E402

LAT, LON, STEP = 36.80, 10.17, 0.003  # un pas vaut environ 300 m


def n(row, col):
    """Identifiant d'un carrefour de la grille (un entier, comme dans OpenStreetMap)."""
    return 10 * row + col


def grid_point(row, col):
    """Latitude et longitude d'un carrefour de la grille."""
    return LAT + row * STEP, LON + col * STEP


@pytest.fixture
def grid():
    """Quartier de 5 x 5 rues à double sens, 30 secondes par tronçon."""
    G = nx.DiGraph()
    for r in range(5):
        for c in range(5):
            lat, lon = grid_point(r, c)
            G.add_node(n(r, c), y=lat, x=lon)
    for r in range(5):
        for c in range(5):
            for other in (n(r + 1, c), n(r, c + 1)):
                if other in G:
                    for a, b in ((n(r, c), other), (other, n(r, c))):
                        G.add_edge(a, b, travel_time=30.0, length=300.0, name=f"Rue {r}-{c}")
    return G


@pytest.fixture
def ops(grid, tmp_path, monkeypatch):
    """Trois ambulances et deux hôpitaux aux coins de la grille, en temps réel."""
    spots = {"AMB-01": (0, 0), "AMB-02": (4, 4), "AMB-03": (4, 0)}
    monkeypatch.setattr(config, "AMBULANCES", [
        {"id": k, "lat": grid_point(*v)[0], "lon": grid_point(*v)[1]} for k, v in spots.items()])
    monkeypatch.setattr(config, "HOSPITALS", [
        {"name": "Nord", "lat": grid_point(4, 2)[0], "lon": grid_point(4, 2)[1]},
        {"name": "Est", "lat": grid_point(0, 4)[0], "lon": grid_point(0, 4)[1]}])
    monkeypatch.setattr(config, "SPEEDUP", 1)
    return Operations(grid, tmp_path / "live.db", traffic=lambda: 1.0)


@pytest.fixture(scope="session")
def tunis():
    """Le vrai réseau routier livré avec le projet."""
    from map_loader import load_tunis_map

    return load_tunis_map()
