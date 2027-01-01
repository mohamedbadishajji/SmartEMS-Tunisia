from bisect import bisect_right
from math import cos, hypot, radians

import networkx as nx
import numpy as np
from scipy.spatial import cKDTree

import config

METRES_PER_DEGREE = 111_195


class OutOfCoverage(ValueError):
    """Le point demandé est trop loin de toute route connue."""


def distance_m(lat1, lon1, lat2, lon2):
    """Distance à vol d’oiseau, suffisamment précise à l’échelle d’une ville."""
    dx = (lon2 - lon1) * cos(radians((lat1 + lat2) / 2))
    return hypot(lat2 - lat1, dx) * METRES_PER_DEGREE


def traffic_factor(hour):
    """Coefficient appliqué aux temps de trajet selon l’heure."""
    return config.PEAK_FACTOR if any(a <= hour < b for a, b in config.PEAK_HOURS) else 1.0


def nearest_node(G, lat, lon):
    """Carrefour le plus proche et sa distance en mètres."""
    if "index" not in G.graph:
        ids = list(G.nodes)
        scale = cos(radians(sum(G.nodes[n]["y"] for n in ids) / len(ids)))
        points = np.array([(G.nodes[n]["x"] * scale, G.nodes[n]["y"]) for n in ids])
        G.graph["index"] = (cKDTree(points * METRES_PER_DEGREE), ids, scale)
    tree, ids, scale = G.graph["index"]
    metres, i = tree.query((lon * scale * METRES_PER_DEGREE, lat * METRES_PER_DEGREE))
    if metres > config.MAX_METRES_FROM_ROAD:
        km = f"{metres / 1000:.1f}".replace(".", ",")
        raise OutOfCoverage(f"Ce point est à {km} km de la route connue la plus proche.")
    return ids[i], metres


def street_at(G, node):
    """Nom français et nom local d’une rue qui passe par ce carrefour, ou à défaut son quartier."""
    edges = [d for *_, d in G.out_edges(node, data=True)] + [d for *_, d in G.in_edges(node, data=True)]
    for d in edges:
        if d.get("name"):
            return d["name"], d.get("local_name")
    at = G.nodes[node]
    return f"Rue sans nom, {locality(at['y'], at['x'])[0]}", None


def locality(lat, lon):
    """Ville ou quartier le plus proche, et sa distance en mètres."""
    metres, name = min((distance_m(lat, lon, y, x), name) for name, _, y, x in config.LOCALITIES)
    return name, metres


def segment_shape(G, u, v):
    """Tracé d’un tronçon : liste de (longitude, latitude)."""
    return G[u][v].get("shape") or [(G.nodes[n]["x"], G.nodes[n]["y"]) for n in (u, v)]


def route_between(G, origin, destination, blocked=(), factor=1.0):
    """
    Route la plus rapide entre deux carrefours (Dijkstra bidirectionnel),
    sans emprunter les tronçons bloqués, ni dans un sens ni dans l’autre.
    Retourne None si aucun chemin n’existe.
    """
    banned = {(a, b) for a, b in blocked} | {(b, a) for a, b in blocked}

    def cost(u, v, edge):
        return None if (u, v) in banned else edge["travel_time"]

    try:
        _, nodes = nx.bidirectional_dijkstra(G, origin, destination, weight=cost if banned else "travel_time")
    except nx.NetworkXNoPath:
        return None

    start = G.nodes[origin]
    points, node_times, streets, clock, metres = [(start["x"], start["y"], 0.0)], [0.0], [], 0.0, 0.0
    for u, v in zip(nodes, nodes[1:]):
        edge = G[u][v]
        shape = segment_shape(G, u, v)
        lengths = [distance_m(a[1], a[0], b[1], b[0]) for a, b in zip(shape, shape[1:])]
        name = edge.get("name")
        if name and (not streets or streets[-1]["name"] != name):
            streets.append({"t": clock, "name": name, "local_name": edge.get("local_name")})
        total, done, duration = sum(lengths) or 1.0, 0.0, edge["travel_time"] * factor
        for (x, y), length in zip(shape[1:], lengths):
            done += length
            points.append((x, y, clock + duration * done / total))
        clock += duration
        metres += edge["length"]
        node_times.append(clock)
    points[-1] = (*points[-1][:2], clock)
    return {"nodes": nodes, "node_times": node_times, "points": points, "streets": streets,
            "seconds": clock, "km": metres / 1000}


def calculate_route(G, origin_lat, origin_lon, dest_lat, dest_lon, blocked=(), factor=1.0):
    """Route la plus rapide entre deux positions."""
    origin, _ = nearest_node(G, origin_lat, origin_lon)
    destination, _ = nearest_node(G, dest_lat, dest_lon)
    return route_between(G, origin, destination, blocked, factor)


def position_at(route, elapsed):
    """Longitude et latitude sur la route après `elapsed` secondes."""
    points = route["points"]
    i = bisect_right([t for *_, t in points], elapsed)
    if i == 0 or i == len(points):
        return tuple(points[min(i, len(points) - 1)][:2])
    (x1, y1, t1), (x2, y2, t2) = points[i - 1], points[i]
    k = (elapsed - t1) / (t2 - t1)
    return x1 + (x2 - x1) * k, y1 + (y2 - y1) * k


def next_segment(G, route, elapsed):
    """
    Tronçon que l’ambulance a devant elle : celui qui suit le prochain carrefour
    où l’on peut tourner, ou le tronçon en cours si c’est le dernier. Retourne
    (carrefour d’où contourner, tronçon), ou None si l’ambulance est arrivée.
    """
    nodes, times = route["nodes"], route["node_times"]
    i = bisect_right(times, elapsed)
    if i >= len(nodes):
        return None
    if i == len(nodes) - 1:
        return nodes[i - 1], (nodes[i - 1], nodes[i])
    # Beaucoup de « carrefours » n’ont qu’une sortie : on regarde un peu plus loin, sans dépasser la vue du chauffeur.
    for k in range(i, len(nodes) - 1):
        if times[k] - elapsed > config.OBSTACLE_SIGHT_SECONDS:
            break
        if any(v not in (nodes[k - 1], nodes[k + 1]) for v in G.successors(nodes[k])):
            i = k
            break
    return nodes[i], (nodes[i], nodes[i + 1])


def detour(G, route, elapsed, crossing, destination, blocked, factor=1.0):
    """Nouvelle route qui part de la position actuelle et passe par `crossing`."""
    rest = route_between(G, crossing, destination, blocked, factor)
    if rest is None:
        return None
    at = route["node_times"][route["nodes"].index(crossing)]
    lead = abs(at - elapsed)
    between = [(x, y, abs(t - elapsed)) for x, y, t in route["points"]
               if min(at, elapsed) < t < max(at, elapsed)]
    if at < elapsed:  # le carrefour est derrière : on fait demi-tour
        between.reverse()
    return {
        "nodes": rest["nodes"],
        "node_times": [lead + t for t in rest["node_times"]],
        "points": [(*position_at(route, elapsed), 0.0), *between,
                   *((x, y, lead + t) for x, y, t in rest["points"])],
        "streets": [{**s, "t": lead + s["t"]} for s in rest["streets"]],
        "seconds": lead + rest["seconds"],
        "km": rest["km"],
    }
