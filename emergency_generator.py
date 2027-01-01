import random

from config import ZONES
from triage_scorer import URGENCY_LEVELS


def generate_emergencies(n=3):
    """Génère n urgences aléatoires, chacune dans une zone différente du Grand Tunis."""
    return [{
        "type": random.choice(list(URGENCY_LEVELS)),
        "lat": zone["lat"] + random.uniform(-0.003, 0.003),
        "lon": zone["lon"] + random.uniform(-0.003, 0.003),
        "place": zone["name"],
    } for zone in random.sample(ZONES, min(n, len(ZONES)))]
