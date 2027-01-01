"""L'index de recherche d'adresse livré au navigateur."""
import json
from collections import Counter
from pathlib import Path

import config

ROWS = json.loads((Path(__file__).resolve().parents[1] / "static" / "streets.json").read_text(encoding="utf-8"))


def test_a_street_is_listed_once():
    """Deux lignes identiques à l'écran seraient impossibles à départager."""
    seen = Counter((name, zone, km) for name, _, _, _, zone, km in ROWS)
    assert [k for k, count in seen.items() if count > 1] == []


def test_every_address_can_be_reached(tunis):
    from router import nearest_node

    assert max(nearest_node(tunis, lat, lon)[1] for _, _, lat, lon, *_ in ROWS) < config.MAX_METRES_FROM_ROAD


def test_a_street_names_its_real_neighbourhood():
    """La rue Hannibal de La Goulette était annoncée « près de La Marsa », à 8 km."""
    near = [zone for name, _, lat, lon, zone, _ in ROWS
            if name == "Rue Hannibal" and abs(lat - 36.8157) < 0.002 and abs(lon - 10.303) < 0.002]
    assert near == ["La Goulette"]
