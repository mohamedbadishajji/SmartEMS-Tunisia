"""
Prépare les fichiers que le navigateur charge directement (dossier static/) :
  - city.bin      : toutes les rues du Grand Tunis, pour la maquette 3D ;
  - story.json    : un envoi réel, calculé par le même code que l'application ;
  - streets.json  : index des rues pour la recherche d'adresse.
À relancer après chaque changement de carte : py -3.11 scripts/build_assets.py
"""
import json
import sys
import tempfile
from array import array
from math import cos, radians
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from dispatcher import rank_ambulances
from map_loader import load_tunis_map
from operations import Operations
from router import METRES_PER_DEGREE, locality, nearest_node, segment_shape

OUT = ROOT / "static"
CENTER = (36.822, 10.19)
SAME_STREET_METRES = 400  # au-delà, deux rues de même nom sont deux rues différentes
# À La Goulette, l'ambulance la plus proche doit contourner le lac : une autre arrive bien avant.
STORY_STREET, STORY_POINT, OBSTACLE_AT = "Rue Hannibal", (36.8157, 10.3030), 0.1
MAJOR = {"motorway", "trunk", "primary", "secondary", "tertiary",
         "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link"}


def metres(lon, lat):
    """Mètres vers l'est et vers le nord depuis le centre de la maquette."""
    return (round((lon - CENTER[1]) * cos(radians(CENTER[0])) * METRES_PER_DEGREE),
            round((lat - CENTER[0]) * METRES_PER_DEGREE))


def build_city(G):
    major, minor, seen = array("h"), array("h"), set()
    for u, v, d in G.edges(data=True):
        if (v, u) in seen:
            continue
        seen.add((u, v))
        points = [metres(*p) for p in segment_shape(G, u, v)]
        target = major if d.get("kind") in MAJOR else minor
        if target is minor:
            points = [points[0], points[-1]]  # les petites rues n'ont pas besoin de détail
        for a, b in zip(points, points[1:]):
            target.extend((*a, *b))
    (OUT / "city.bin").write_bytes((major + minor).tobytes())
    return len(major)


def build_streets(G):
    """
    Une ligne par rue : [nom, nom local, latitude, longitude, quartier, km du quartier].
    Les rues homonymes restent séparées ; les deux côtés d'une avenue, non.
    """
    found = {}
    for u, v, d in G.edges(data=True):
        if d.get("name"):
            found.setdefault(d["name"], {"local": d.get("local_name"), "nodes": set()})["nodes"].update((u, v))
    rows = {(name, "", 0): [name, local, lat, lon, "", 0] for name, local, lat, lon in config.LOCALITIES}
    for name, street in sorted(found.items()):
        at = np.array([(G.nodes[n]["y"], G.nodes[n]["x"]) for n in street["nodes"]])
        flat = np.array([metres(lon, lat) for lat, lon in at])
        pairs = cKDTree(flat).query_pairs(SAME_STREET_METRES, output_type="ndarray")
        links = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(at), len(at)))
        count, group = connected_components(links, directed=False)
        for g in range(count):
            members = group == g
            middle = np.linalg.norm(flat[members] - flat[members].mean(axis=0), axis=1).argmin()
            lat, lon = map(float, at[members][middle])
            zone, metres_away = locality(lat, lon)
            km = round(metres_away / 1000, 1)
            local = street["local"] if street["local"] != name else None
            rows.setdefault((name, zone, km), [name, local, round(lat, 5), round(lon, 5), zone, km])
    (OUT / "streets.json").write_text(json.dumps(list(rows.values()), ensure_ascii=False, separators=(",", ":")),
                                      encoding="utf-8")
    return len(rows)


def build_story(G, major):
    """Joue une mission complète avec les vraies règles de l'application."""
    node, _ = nearest_node(G, *STORY_POINT)
    street = next(d for _, _, d in G.out_edges(node, data=True) if d.get("name") == STORY_STREET)
    at = G.nodes[node]
    patient = {"type": "cardiac_arrest", "lat": at["y"], "lon": at["x"], "place": STORY_STREET}
    with tempfile.TemporaryDirectory() as folder:
        ops = Operations(G, Path(folder) / "story.db", traffic=lambda: 1.0)
        ranked = rank_ambulances(G, ops.ambulances(), at["y"], at["x"])
        [m] = ops.create([patient], now=0)
        first, when = m["route"], m["route"]["seconds"] * OBSTACLE_AT
        second = ops.report_obstacle(m["id"], "Travaux", now=when)
        last = ops.pick_up(m["id"], now=when + second["route"]["seconds"])
    assert second["outcome"] == "rerouted", "L'histoire ne montre plus de reroutage : changer STORY_STREET ou OBSTACLE_AT."
    a, b = second["blocked"][0]

    def line(route):
        return [[*metres(x, y), round(t, 1)] for x, y, t in route["points"]]

    story = {
        "major": major,
        "hospitals": [{"name": h["name"], "at": metres(h["lon"], h["lat"])} for h in config.HOSPITALS],
        "patient": metres(at["x"], at["y"]), "street": STORY_STREET, "local_street": street.get("local_name"),
        "sent": m["ambulance_id"],
        "ambulances": [{"id": r["id"], "km": round(r["km"], 1), "seconds": round(r["seconds"]), "route": line(r["route"])}
                       for r in ranked],
        "obstacle": {"at": round(when, 1), "street": G[a][b]["name"], "shape": [metres(*p) for p in segment_shape(G, a, b)],
                     "extra": round(when + second["route"]["seconds"] - first["seconds"])},
        "detour": line(second["route"]), "hospital": last["hospital"], "to_hospital": line(last["route"]),
    }
    (OUT / "story.json").write_text(json.dumps(story, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    config.SPEEDUP = 1  # l'histoire est calculée en temps réel
    OUT.mkdir(exist_ok=True)
    G = load_tunis_map()
    build_story(G, build_city(G))
    print(build_streets(G), "rues indexées")
