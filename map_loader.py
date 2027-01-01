import gzip
import pickle
from pathlib import Path

import config

ROOT = Path(__file__).resolve().parent
MAP_FILE = ROOT / "data" / "tunis_graph.pkl.gz"


def load_tunis_map():
    """Réseau routier du Grand Tunis. Téléchargé une seule fois, puis lu sur le disque."""
    if not MAP_FILE.exists():
        G = build_map()
        MAP_FILE.parent.mkdir(exist_ok=True)
        MAP_FILE.write_bytes(gzip.compress(pickle.dumps(G, protocol=pickle.HIGHEST_PROTOCOL)))
    return pickle.loads(gzip.decompress(MAP_FILE.read_bytes()))


def build_map():
    """Télécharge les routes depuis OpenStreetMap et ne garde que ce qui sert au calcul."""
    import networkx as nx
    import osmnx as ox

    ox.settings.useful_tags_way = [*ox.settings.useful_tags_way, "name:fr"]
    raw = ox.graph_from_bbox(config.MAP_BOUNDS, network_type="drive")
    # Chaque carrefour restant peut rejoindre tous les autres : plus de patient injoignable.
    raw = ox.truncate.largest_component(raw, strongly=True)
    raw = ox.add_edge_travel_times(ox.add_edge_speeds(raw))
    raw = ox.convert.to_digraph(raw, weight="travel_time")  # garde la plus rapide des rues parallèles

    G = nx.DiGraph()
    for node, d in raw.nodes(data=True):
        G.add_node(node, x=round(d["x"], 6), y=round(d["y"], 6))
    for u, v, d in raw.edges(data=True):
        names = [_first(d.get("name:fr")), _first(d.get("name"))]
        edge = {"travel_time": round(d["travel_time"], 2), "length": round(d["length"], 1),
                "kind": _first(d.get("highway")), "name": names[0] or names[1], "local_name": names[1]}
        if "geometry" in d:
            edge["shape"] = [(round(x, 5), round(y, 5)) for x, y in d["geometry"].coords]
        G.add_edge(u, v, **{k: value for k, value in edge.items() if value is not None})
    return G


def _first(value):
    return value[0] if isinstance(value, list) else value
