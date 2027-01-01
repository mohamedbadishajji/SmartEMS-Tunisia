"""Données de référence, définies une seule fois pour toute l’application."""
import json
from pathlib import Path

# Positions de démonstration : OpenStreetMap ne recense aucune station à ces endroits.
AMBULANCES = [
    {"id": "AMB-01", "lat": 36.8190, "lon": 10.1658},
    {"id": "AMB-02", "lat": 36.8500, "lon": 10.1900},
    {"id": "AMB-03", "lat": 36.8000, "lon": 10.1800},
]

# Coordonnées relevées sur OpenStreetMap.
HOSPITALS = [
    {"name": "Charles Nicolle", "lat": 36.8027, "lon": 10.1607},
    {"name": "La Rabta", "lat": 36.8023, "lon": 10.1550},
    {"name": "Mongi Slim", "lat": 36.8671, "lon": 10.2913},
    {"name": "Ben Arous", "lat": 36.7325, "lon": 10.2478},
]

ZONES = [
    {"name": "Centre Ville", "lat": 36.8188, "lon": 10.1663},
    {"name": "Ariana", "lat": 36.8625, "lon": 10.1956},
    {"name": "La Marsa", "lat": 36.8878, "lon": 10.3247},
    {"name": "Ben Arous", "lat": 36.7533, "lon": 10.2289},
    {"name": "Manouba", "lat": 36.8100, "lon": 10.0969},
    {"name": "Bardo", "lat": 36.8094, "lon": 10.1408},
    {"name": "El Menzah", "lat": 36.8450, "lon": 10.1850},
    {"name": "La Soukra", "lat": 36.8742, "lon": 10.2156},
]

# Villes et quartiers relevés sur OpenStreetMap : nom, nom local, latitude, longitude.
LOCALITIES = json.loads((Path(__file__).parent / "data" / "localities.json").read_text(encoding="utf-8"))

OBSTACLES = ["Route bloquée", "Accident", "Travaux", "Embouteillage", "Route inondée"]

# Un obstacle signalé « devant » est situé au plus à cette distance, en secondes de trajet.
OBSTACLE_SIGHT_SECONDS = 30

# Carte du Grand Tunis : ouest, sud, est, nord.
MAP_BOUNDS = (10.06, 36.71, 10.37, 36.93)

# Au-delà, on considère que le point n’est desservi par aucune route connue.
MAX_METRES_FROM_ROAD = 500

# Aux heures de pointe, les trajets durent plus longtemps.
# Hypothèse à calibrer avec de vrais temps de trajet du SAMU.
PEAK_HOURS = [(7, 9), (17, 19)]
PEAK_FACTOR = 1.5

# Une seconde réelle vaut SPEEDUP secondes simulées.
SPEEDUP = 10
