from router import calculate_route, distance_m


def rank_ambulances(G, ambulances, patient_lat, patient_lon, blocked=(), factor=1.0):
    """
    Ambulances disponibles, de la plus rapide à la plus lente.
    Critère : temps de trajet réel, pas distance à vol d'oiseau.
    """
    ranked = []
    for amb in ambulances:
        if amb["status"] != "available":
            continue
        route = calculate_route(G, amb["lat"], amb["lon"], patient_lat, patient_lon, blocked, factor)
        if route:
            ranked.append({
                "id": amb["id"],
                "km": distance_m(amb["lat"], amb["lon"], patient_lat, patient_lon) / 1000,
                "seconds": route["seconds"],
                "route": route,
            })
    return sorted(ranked, key=lambda r: r["seconds"])


def by_priority(alerts):
    """Les cas les plus graves d'abord ; à gravité égale, le plus ancien."""
    return sorted(alerts, key=lambda a: (-a["score"], a["id"]))
