from router import calculate_route

def find_best_ambulance(G, ambulances, patient_lat, patient_lon):
    """
    Choisit la meilleure ambulance disponible
    Critère : temps de trajet réel (pas distance à vol d'oiseau)
    """
    best = None
    best_time = float("inf")
    
    for amb in ambulances:
        # Ignore les ambulances occupées
        if amb["status"] != "available":
            continue
        
        # Calcule le temps de trajet réel
        route_info = calculate_route(
            G,
            amb["lat"], amb["lon"],
            patient_lat, patient_lon
        )
        
        if route_info and route_info["travel_time_seconds"] < best_time:
            best_time = route_info["travel_time_seconds"]
            best = {
                "ambulance": amb,
                "route": route_info["route"],
                "eta_minutes": route_info["travel_time_minutes"]
            }
    
    return best

def dispatch(G, ambulances, alert):
    """
    Fonction principale de dispatch
    Reçoit une alerte et retourne la décision
    """
    score = alert["triage_score"]
    
    # Niveaux 1-2 : pas de dispatch
    if score <= 2:
        return {"action": "notify_family", "ambulance": None}
    
    # Niveau 3 : clinique seulement
    if score == 3:
        return {"action": "notify_clinic", "ambulance": None}
    
    # Niveaux 4-5 : dispatch ambulance
    result = find_best_ambulance(
        G,
        ambulances,
        alert["patient_lat"],
        alert["patient_lon"]
    )
    
    if result:
        result["ambulance"]["status"] = "dispatched"
        return {
            "action": "dispatch",
            "ambulance_id": result["ambulance"]["id"],
            "eta_minutes": result["eta_minutes"],
            "route": result["route"]
        }
    
    return {"action": "no_ambulance_available", "ambulance": None}