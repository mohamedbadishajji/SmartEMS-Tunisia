import random

# Zones de Tunis avec coordonnées réalistes
TUNIS_ZONES = [
    {"name": "Centre Ville",    "lat": 36.8188, "lon": 10.1663},
    {"name": "Ariana",          "lat": 36.8625, "lon": 10.1956},
    {"name": "La Marsa",        "lat": 36.8878, "lon": 10.3247},
    {"name": "Ben Arous",       "lat": 36.7533, "lon": 10.2289},
    {"name": "Manouba",         "lat": 36.8100, "lon": 10.0969},
    {"name": "Bardo",           "lat": 36.8094, "lon": 10.1408},
    {"name": "El Menzah",       "lat": 36.8450, "lon": 10.1850},
    {"name": "La Soukra",       "lat": 36.8742, "lon": 10.2156},
]

EMERGENCY_TYPES = [
    "cardiac_arrest",
    "stroke",
    "severe_accident",
    "respiratory",
    "minor_accident",
    "fall",
    "general"
]

def generate_emergencies(n=3):
    """
    Génère n urgences aléatoires dans différentes zones de Tunis
    """
    emergencies = []
    zones = random.sample(TUNIS_ZONES, min(n, len(TUNIS_ZONES)))

    for i, zone in enumerate(zones):
        # Ajoute un petit décalage aléatoire pour varier les positions
        lat_offset = random.uniform(-0.01, 0.01)
        lon_offset = random.uniform(-0.01, 0.01)

        emergency = {
            "id": f"EMG-{i+1}",
            "type": random.choice(EMERGENCY_TYPES),
            "lat": zone["lat"] + lat_offset,
            "lon": zone["lon"] + lon_offset,
            "zone": zone["name"]
        }
        emergencies.append(emergency)

    return emergencies