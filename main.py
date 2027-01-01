"""Démonstration en ligne de commande : py -3.11 main.py"""
from datetime import datetime

from config import AMBULANCES
from dispatcher import rank_ambulances
from map_loader import load_tunis_map
from router import traffic_factor
from triage_scorer import calculate_triage_score, needs_ambulance


def handle_alert(emergency_type, patient_lat, patient_lon):
    triage = calculate_triage_score(emergency_type)
    print(f"Alerte : {emergency_type}, niveau {triage['score']}/5. {triage['action']}.")
    if not needs_ambulance(triage["score"]):
        return None
    fleet = [{**a, "status": "available"} for a in AMBULANCES]
    ranked = rank_ambulances(load_tunis_map(), fleet, patient_lat, patient_lon,
                             factor=traffic_factor(datetime.now().hour))
    for r in ranked:
        print(f"  {r['id']} : {r['seconds'] / 60:.1f} min ({r['km']:.1f} km à vol d'oiseau)")
    print(f"{ranked[0]['id']} est envoyée.")
    return ranked[0]


if __name__ == "__main__":
    handle_alert("cardiac_arrest", patient_lat=36.8157, patient_lon=10.3030)
