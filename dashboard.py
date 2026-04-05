import streamlit as st
import folium
import math
import pandas as pd
from streamlit_folium import st_folium
from map_loader import load_tunis_map
from triage_scorer import calculate_triage_score
from dispatcher import dispatch
from router import calculate_route
from emergency_generator import generate_emergencies
 
st.set_page_config(page_title="SmartEMS Tunisia", page_icon="🚑", layout="wide")
st.title("🚑 SmartEMS Tunisia")
st.subheader("Système de Dispatch Intelligent pour Urgences Médicales")
 
# ---- SESSION STATE ----
if "decision" not in st.session_state:
    st.session_state.decision = None
if "score" not in st.session_state:
    st.session_state.score = None
if "route_coords" not in st.session_state:
    st.session_state.route_coords = None
if "df" not in st.session_state:
    st.session_state.df = None
if "patient_lat" not in st.session_state:
    st.session_state.patient_lat = 36.8350
if "patient_lon" not in st.session_state:
    st.session_state.patient_lon = 10.1900
if "amb_chosen_id" not in st.session_state:
    st.session_state.amb_chosen_id = None
if "multiple_results" not in st.session_state:
    st.session_state.multiple_results = []
if "multiple_routes" not in st.session_state:
    st.session_state.multiple_routes = []
 
ambulances = [
    {"id": "AMB-01", "lat": 36.8190, "lon": 10.1658, "status": "available"},
    {"id": "AMB-02", "lat": 36.8500, "lon": 10.1900, "status": "available"},
    {"id": "AMB-03", "lat": 36.8000, "lon": 10.1800, "status": "available"},
]
 
hopitaux = [
    {"name": "Charles Nicolle", "lat": 36.8342, "lon": 10.1730},
    {"name": "La Rabta",        "lat": 36.8200, "lon": 10.1800},
    {"name": "Mongi Slim",      "lat": 36.8600, "lon": 10.1950},
]
 
# ---- SIDEBAR ----
st.sidebar.title("🚨 Simuler une Alerte")
emergency_type = st.sidebar.selectbox("Type d'urgence", [
    "cardiac_arrest", "stroke", "severe_accident",
    "respiratory", "minor_accident", "fall", "general"
])
patient_lat = st.sidebar.number_input("Latitude patient", value=36.8350)
patient_lon = st.sidebar.number_input("Longitude patient", value=10.1900)
simulate = st.sidebar.button("🚨 Lancer l'alerte")
 
st.sidebar.markdown("---")
st.sidebar.subheader("🔄 Simulation Multiple")
n_emergencies = st.sidebar.slider("Nombre d'urgences", 2, 5, 3)
simulate_multiple = st.sidebar.button("🔄 Simuler plusieurs urgences")
 
# ---- LOGIQUE ALERTE SIMPLE ----
if simulate:
    st.session_state.multiple_results = []
    st.session_state.multiple_routes = []
 
    for amb in ambulances:
        amb["status"] = "available"
 
    G = load_tunis_map()
    triage = calculate_triage_score(emergency_type, distance_km=5)
    score = triage["score"]
 
    alert = {
        "triage_score": score,
        "patient_lat": patient_lat,
        "patient_lon": patient_lon
    }
 
    decision = dispatch(G, ambulances, alert)
 
    st.session_state.score = score
    st.session_state.decision = decision
    st.session_state.patient_lat = patient_lat
    st.session_state.patient_lon = patient_lon
 
    if decision["action"] == "dispatch":
        amb_chosen = next(a for a in ambulances if a["id"] == decision["ambulance_id"])
        st.session_state.amb_chosen_id = decision["ambulance_id"]
 
        data = []
        for amb in ambulances:
            route_info = calculate_route(G, amb["lat"], amb["lon"], patient_lat, patient_lon)
            dlat = patient_lat - amb["lat"]
            dlon = patient_lon - amb["lon"]
            dist = round(math.sqrt(dlat**2 + dlon**2) * 111, 2)
            eta = route_info["travel_time_minutes"] if route_info else "N/A"
            is_best = "✅ Choisie" if amb["id"] == decision["ambulance_id"] else ""
            data.append({
                "Ambulance": amb["id"],
                "Distance (km)": dist,
                "ETA (minutes)": eta,
                "Statut": is_best
            })
        st.session_state.df = pd.DataFrame(data)
 
        route_info = calculate_route(G, amb_chosen["lat"], amb_chosen["lon"], patient_lat, patient_lon)
        if route_info:
            st.session_state.route_coords = [
                (G.nodes[n]["y"], G.nodes[n]["x"]) for n in route_info["route"]
            ]
 
# ---- LOGIQUE SIMULATION MULTIPLE ----
if simulate_multiple:
    st.session_state.decision = None
    st.session_state.route_coords = None
 
    for amb in ambulances:
        amb["status"] = "available"
 
    G = load_tunis_map()
    emergencies = generate_emergencies(n_emergencies)
 
    st.session_state.multiple_results = []
    st.session_state.multiple_routes = []
 
    for emg in emergencies:
        triage = calculate_triage_score(emg["type"], distance_km=5)
        score = triage["score"]
 
        alert = {
            "triage_score": score,
            "patient_lat": emg["lat"],
            "patient_lon": emg["lon"]
        }
 
        decision = dispatch(G, ambulances, alert)
 
        st.session_state.multiple_results.append({
            "id": emg["id"],
            "zone": emg["zone"],
            "type": emg["type"],
            "score": score,
            "action": decision["action"],
            "ambulance": decision.get("ambulance_id", "N/A"),
            "eta": decision.get("eta_minutes", "N/A"),
            "lat": emg["lat"],
            "lon": emg["lon"]
        })
 
        if decision["action"] == "dispatch":
            amb_chosen = next(a for a in ambulances if a["id"] == decision["ambulance_id"])
            route_info = calculate_route(
                G,
                amb_chosen["lat"], amb_chosen["lon"],
                emg["lat"], emg["lon"]
            )
            if route_info:
                coords = [
                    (G.nodes[n]["y"], G.nodes[n]["x"])
                    for n in route_info["route"]
                ]
                st.session_state.multiple_routes.append({
                    "coords": coords,
                    "emg_id": emg["id"],
                    "color": "red" if score == 5 else "orange"
                })
 
# ---- AFFICHAGE MÉTRIQUES ALERTE SIMPLE ----
if st.session_state.decision:
    decision = st.session_state.decision
    score = st.session_state.score
 
    col1, col2, col3, col4 = st.columns(4)
 
    with col1:
        st.metric("🎯 Score Triage", f"{score}/5")
    with col2:
        if decision["action"] == "dispatch":
            st.metric("🚑 Ambulance", decision["ambulance_id"])
        else:
            st.metric("ℹ️ Action", decision["action"])
    with col3:
        if decision["action"] == "dispatch":
            st.metric("⏱️ Temps d'arrivée", f"{decision['eta_minutes']} min")
    with col4:
        if decision["action"] == "dispatch":
            amb_chosen = next(a for a in ambulances if a["id"] == decision["ambulance_id"])
            dlat = st.session_state.patient_lat - amb_chosen["lat"]
            dlon = st.session_state.patient_lon - amb_chosen["lon"]
            distance = round(math.sqrt(dlat**2 + dlon**2) * 111, 2)
            st.metric("📍 Distance", f"{distance} km")
 
    if decision["action"] == "dispatch" and st.session_state.df is not None:
        st.subheader("📊 Comparaison des ambulances")
        st.dataframe(st.session_state.df, use_container_width=True)
        st.success(f"✅ {decision['ambulance_id']} dispatché → ETA : {decision['eta_minutes']} minutes")
    elif decision["action"] == "notify_family":
        st.info("ℹ️ Niveau faible → Famille notifiée uniquement")
    elif decision["action"] == "notify_clinic":
        st.warning("⚠️ Niveau 3 → Clinique proche alertée")
 
# ---- AFFICHAGE SIMULATION MULTIPLE ----
if st.session_state.multiple_results:
    st.subheader("🔄 Résultats Simulation Multiple")
    data = []
    for r in st.session_state.multiple_results:
        data.append({
            "ID": r["id"],
            "Zone": r["zone"],
            "Type": r["type"],
            "Score": f"{r['score']}/5",
            "Ambulance": r["ambulance"],
            "ETA (min)": r["eta"],
            "Action": r["action"]
        })
    df_multi = pd.DataFrame(data)
    st.dataframe(df_multi, use_container_width=True)
 
# ---- CARTE ----
m = folium.Map(location=[36.8188, 10.1663], zoom_start=13)
 
for amb in ambulances:
    folium.Marker(
        location=[amb["lat"], amb["lon"]],
        popup=f"🚑 {amb['id']}",
        icon=folium.Icon(color="blue", icon="plus-sign")
    ).add_to(m)
 
for hop in hopitaux:
    folium.Marker(
        location=[hop["lat"], hop["lon"]],
        popup=f"🏥 {hop['name']}",
        icon=folium.Icon(color="green", icon="heart")
    ).add_to(m)
 
# Patient alerte simple
if not st.session_state.multiple_results:
    folium.Marker(
        location=[st.session_state.patient_lat, st.session_state.patient_lon],
        popup="🔴 Patient",
        icon=folium.Icon(color="red", icon="user")
    ).add_to(m)
 
if st.session_state.route_coords:
    folium.PolyLine(
        st.session_state.route_coords,
        color="red", weight=5, opacity=0.8,
        tooltip="Route optimale"
    ).add_to(m)
 
# Patients simulation multiple
colors = ["red", "orange", "purple", "darkred", "pink"]
for i, r in enumerate(st.session_state.multiple_results):
    folium.Marker(
        location=[r["lat"], r["lon"]],
        popup=f"🔴 {r['id']} - {r['type']} - Score {r['score']}/5",
        icon=folium.Icon(color=colors[i % len(colors)], icon="user")
    ).add_to(m)
 
for route in st.session_state.multiple_routes:
    folium.PolyLine(
        route["coords"],
        color=route["color"],
        weight=4, opacity=0.8,
        tooltip=route["emg_id"]
    ).add_to(m)
 
st_folium(m, width=1200, height=600)