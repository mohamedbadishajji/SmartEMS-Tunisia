from map_loader import load_tunis_map
from triage_scorer import calculate_triage_score
from dispatcher import dispatch
import json

# Ambulances de Tunis (positions réelles des stations SAMU)
ambulances = [
    {"id": "AMB-01", "lat": 36.8190, "lon": 10.1658, "status": "available"},
    {"id": "AMB-02", "lat": 36.8500, "lon": 10.1900, "status": "available"},
    {"id": "AMB-03", "lat": 36.8000, "lon": 10.1800, "status": "available"},
]

def handle_alert(emergency_type, patient_lat, patient_lon):
    print(f"\n🚨 ALERTE REÇUE : {emergency_type}")
    
    # Charge la carte
    G = load_tunis_map()
    
    # Calcule distance approx vers centre Tunis
    distance_km = 5  # simplifié
    
    # Score de triage
    triage = calculate_triage_score(emergency_type, distance_km)
    print(f"📊 Score triage : {triage['score']}/5 → {triage['action']}")
    
    # Dispatch
    alert = {
        "triage_score": triage["score"],
        "patient_lat": patient_lat,
        "patient_lon": patient_lon
    }
    
    decision = dispatch(G, ambulances, alert)
    
    if decision["action"] == "dispatch":
        print(f"🚑 {decision['ambulance_id']} dispatché")
        print(f"⏱️  ETA : {decision['eta_minutes']} minutes")
    else:
        print(f"ℹ️  Action : {decision['action']}")
    
    return decision

# Test
if __name__ == "__main__":
    handle_alert(
    emergency_type="cardiac_arrest",
    patient_lat=36.8350,
    patient_lon=10.1900
)