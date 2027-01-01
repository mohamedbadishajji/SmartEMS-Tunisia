# Niveau de gravité clinique par type d’urgence.
# À faire valider par un médecin régulateur avant tout usage réel.
URGENCY_LEVELS = {
    "cardiac_arrest": 5,
    "stroke": 5,
    "severe_accident": 4,
    "respiratory": 4,
    "minor_accident": 3,
    "fall": 2,
    "general": 1,
}

ACTIONS = {
    1: "Prévenir la famille",
    2: "Prévenir la famille",
    3: "Alerter une clinique proche",
    4: "Envoyer une ambulance",
    5: "Envoyer une ambulance et prévenir l’hôpital",
}


def calculate_triage_score(emergency_type):
    """
    Score de priorité de 1 à 5.
    Il ne dépend que de l’état du patient : l’heure de pointe et la distance
    changent le temps de trajet (voir router.traffic_factor), pas la gravité.
    """
    score = URGENCY_LEVELS.get(emergency_type, 3)
    return {"score": score, "emergency_type": emergency_type, "action": ACTIONS[score]}


def needs_ambulance(score):
    return score >= 4
