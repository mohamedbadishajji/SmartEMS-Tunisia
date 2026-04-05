from datetime import datetime

# Mapping type urgence → niveau de base
URGENCY_LEVELS = {
    "cardiac_arrest": 5,
    "stroke": 5,
    "severe_accident": 4,
    "respiratory": 4,
    "minor_accident": 3,
    "fall": 2,
    "general": 1
}

def calculate_triage_score(emergency_type, distance_km, hour=None):
    """
    Calcule un score de priorité de 1 à 5
    Prend en compte : type, distance, heure de pointe
    """
    if hour is None:
        hour = datetime.now().hour
    
    # Score de base selon type
    base_score = URGENCY_LEVELS.get(emergency_type, 3)
    
    # Bonus si heure de pointe (embouteillages Tunis)
    # 7h-9h et 17h-19h = heures critiques
    peak_hours = (7 <= hour <= 9) or (17 <= hour <= 19)
    peak_bonus = 1 if peak_hours else 0
    
    # Bonus si patient loin (risque accru)
    distance_bonus = 1 if distance_km > 10 else 0
    
    final_score = min(5, base_score + peak_bonus + distance_bonus)
    
    return {
        "score": final_score,
        "emergency_type": emergency_type,
        "peak_hour": peak_hours,
        "action": get_action(final_score)
    }

def get_action(score):
    actions = {
        1: "Notifier famille uniquement",
        2: "Notifier famille uniquement",
        3: "Alerter clinique proche",
        4: "Dispatcher ambulance",
        5: "Dispatcher ambulance + pré-notifier hôpital"
    }
    return actions[score]