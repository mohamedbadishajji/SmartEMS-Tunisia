import streamlit as st
import folium
import osmnx as ox
from streamlit_folium import st_folium
from map_loader import load_tunis_map
from router import calculate_route, reroute

st.set_page_config(page_title="SmartEMS - Chauffeur", page_icon="🚑", layout="wide")

# ---- DONNÉES AMBULANCES ----
AMBULANCES = {
    "AMB-01": {"lat": 36.8190, "lon": 10.1658, "status": "available", "driver": "Chauffeur 1"},
    "AMB-02": {"lat": 36.8500, "lon": 10.1900, "status": "available", "driver": "Chauffeur 2"},
    "AMB-03": {"lat": 36.8000, "lon": 10.1800, "status": "available", "driver": "Chauffeur 3"},
}

# ---- SESSION STATE ----
defaults = {
    "logged_in": False,
    "ambulance_id": None,
    "driver_route": None,
    "driver_route_coords": None,
    "original_route_coords": None,
    "rerouted": False,
    "obstacle_type": None,
    "pat_lat": 36.8350,
    "pat_lon": 10.1900,
    "blocked_edges_log": [],
    "fallback_used": False,
    "fallback_amb": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ==============================
# 🔐 PAGE LOGIN
# ==============================
if not st.session_state.logged_in:
    st.title("🚑 SmartEMS Tunisia — Interface Chauffeur")
    st.markdown("---")

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("### 🔐 Connexion Chauffeur")
        st.markdown("Entrez votre numéro d'ambulance pour accéder à votre interface.")

        amb_choice = st.selectbox(
            "Numéro d'ambulance",
            list(AMBULANCES.keys()),
            index=0
        )

        password = st.text_input("Code d'accès", type="password", placeholder="Entrez votre code")

        # Code simple par ambulance
        CODES = {
            "AMB-01": "1111",
            "AMB-02": "2222",
            "AMB-03": "3333",
        }

        login_btn = st.button("🔓 Se connecter", use_container_width=True)

        if login_btn:
            if password == CODES[amb_choice]:
                st.session_state.logged_in = True
                st.session_state.ambulance_id = amb_choice
                st.success(f"✅ Connecté en tant que {amb_choice}")
                st.rerun()
            else:
                st.error("❌ Code incorrect. Réessayez.")

        st.markdown("---")
        st.markdown("""
            <div style='text-align:center; color:#a0a8c0; font-size:0.85em;'>
            Codes de test : AMB-01 → 1111 | AMB-02 → 2222 | AMB-03 → 3333
            </div>
        """, unsafe_allow_html=True)

# ==============================
# 🚑 INTERFACE CHAUFFEUR
# ==============================
else:
    amb_id = st.session_state.ambulance_id
    amb_data = AMBULANCES[amb_id]

    # Header
    col_title, col_logout = st.columns([5, 1])
    with col_title:
        st.title(f"🚑 Interface Chauffeur — {amb_id}")
    with col_logout:
        if st.button("🚪 Déconnexion"):
            for k in defaults:
                st.session_state[k] = defaults[k]
            st.rerun()

    st.markdown(f"**Chauffeur :** {amb_data['driver']} | **Ambulance :** {amb_id}")
    st.markdown("---")

    # ---- SIDEBAR ----
    st.sidebar.title(f"🚑 {amb_id}")
    st.sidebar.markdown(f"**Chauffeur :** {amb_data['driver']}")
    st.sidebar.markdown("---")

    pat_lat = st.sidebar.number_input("Patient (Lat)", value=36.8350)
    pat_lon = st.sidebar.number_input("Patient (Lon)", value=10.1900)
    start = st.sidebar.button("📍 Calculer ma route")

    st.sidebar.markdown("---")
    st.sidebar.subheader("🚧 Signaler un problème")

    obstacle_type = st.sidebar.selectbox("Type d'obstacle", [
        "Route bloquée",
        "Accident sur la route",
        "Travaux",
        "Embouteillage sévère",
        "Route inondée"
    ])

    current_lat = st.sidebar.number_input("Ma position actuelle (Lat)", value=36.8250, key="cur_lat")
    current_lon = st.sidebar.number_input("Ma position actuelle (Lon)", value=10.1750, key="cur_lon")

    report_obstacle = st.sidebar.button("🚨 Signaler et Recalculer")

    # ---- CALCUL ROUTE INITIALE ----
    if start:
        st.session_state.rerouted = False
        st.session_state.obstacle_type = None
        st.session_state.blocked_edges_log = []
        st.session_state.fallback_used = False
        st.session_state.fallback_amb = None

        G = load_tunis_map()
        route_info = calculate_route(
            G,
            amb_data["lat"], amb_data["lon"],
            pat_lat, pat_lon
        )

        if route_info:
            coords = [(G.nodes[n]["y"], G.nodes[n]["x"]) for n in route_info["route"]]
            st.session_state.driver_route = route_info
            st.session_state.driver_route_coords = coords
            st.session_state.original_route_coords = coords
            st.session_state.pat_lat = pat_lat
            st.session_state.pat_lon = pat_lon

    # ---- REROUTAGE + FALLBACK ----
    if report_obstacle:
        if st.session_state.driver_route:
            G = load_tunis_map()

            blocked_node = ox.distance.nearest_nodes(G, current_lon, current_lat)
            neighbors = list(G.neighbors(blocked_node))
            new_blocked = [(blocked_node, n) for n in neighbors]
            new_blocked += [(n, blocked_node) for n in neighbors]
            st.session_state.blocked_edges_log.extend(new_blocked)

            # Essaie de trouver une nouvelle route pour cette ambulance
            new_route = reroute(
                G,
                current_lat, current_lon,
                st.session_state.pat_lat,
                st.session_state.pat_lon,
                blocked_edges=st.session_state.blocked_edges_log
            )

            if new_route:
                # ✅ Route alternative trouvée
                new_coords = [(G.nodes[n]["y"], G.nodes[n]["x"]) for n in new_route["route"]]
                st.session_state.driver_route = new_route
                st.session_state.driver_route_coords = new_coords
                st.session_state.rerouted = True
                st.session_state.obstacle_type = obstacle_type
                st.session_state.fallback_used = False

            else:
                # ❌ Aucune route → cherche une autre ambulance
                st.session_state.obstacle_type = obstacle_type
                best_fallback = None
                best_time = float("inf")

                for other_id, other_data in AMBULANCES.items():
                    if other_id == amb_id:
                        continue

                    fallback_route = calculate_route(
                        G,
                        other_data["lat"], other_data["lon"],
                        st.session_state.pat_lat,
                        st.session_state.pat_lon
                    )

                    if fallback_route and fallback_route["travel_time_seconds"] < best_time:
                        best_time = fallback_route["travel_time_seconds"]
                        best_fallback = {
                            "amb_id": other_id,
                            "route": fallback_route,
                            "coords": [(G.nodes[n]["y"], G.nodes[n]["x"]) for n in fallback_route["route"]]
                        }

                if best_fallback:
                    st.session_state.driver_route = best_fallback["route"]
                    st.session_state.driver_route_coords = best_fallback["coords"]
                    st.session_state.fallback_used = True
                    st.session_state.fallback_amb = best_fallback["amb_id"]
                    st.session_state.rerouted = True
                else:
                    st.error("❌ Aucune ambulance disponible !")
        else:
            st.sidebar.warning("⚠️ Calcule d'abord ta route !")

    # ---- AFFICHAGE STATUT ----
    if st.session_state.driver_route:
        col1, col2, col3 = st.columns(3)

        with col1:
            if st.session_state.fallback_used:
                st.metric("🚑 Ambulance dispatché", st.session_state.fallback_amb)
            else:
                st.metric("🚑 Ambulance", amb_id)

        with col2:
            eta = st.session_state.driver_route["travel_time_minutes"]
            st.metric("⏱️ ETA", f"{eta} min")

        with col3:
            if st.session_state.fallback_used:
                st.metric("🔄 Statut", "Ambulance changée ⚠️")
            elif st.session_state.rerouted:
                st.metric("🔄 Statut", "Rerouté ✅")
            else:
                st.metric("📍 Statut", "En route 🟢")

        # Messages
        if st.session_state.fallback_used:
            st.error(
                f"🚨 Aucune route disponible pour {amb_id} ! "
                f"→ **{st.session_state.fallback_amb}** dispatché automatiquement "
                f"(ETA : {st.session_state.driver_route['travel_time_minutes']} min)"
            )
        elif st.session_state.rerouted:
            st.warning(
                f"🚧 Obstacle : **{st.session_state.obstacle_type}** "
                f"→ Nouvelle route calculée automatiquement !"
            )
        else:
            st.success("✅ Route optimale calculée — Bonne route !")

    # ---- CARTE ----
    m = folium.Map(location=[36.8188, 10.1663], zoom_start=14)

    # Toutes les ambulances
    colors_amb = {"AMB-01": "blue", "AMB-02": "darkblue", "AMB-03": "cadetblue"}
    for a_id, a_data in AMBULANCES.items():
        folium.Marker(
            location=[a_data["lat"], a_data["lon"]],
            popup=f"🚑 {a_id}",
            icon=folium.Icon(color=colors_amb[a_id], icon="plus-sign")
        ).add_to(m)

    # Patient
    folium.Marker(
        location=[st.session_state.pat_lat, st.session_state.pat_lon],
        popup="🔴 Patient",
        icon=folium.Icon(color="red", icon="user")
    ).add_to(m)

    # Route originale en gris
    if st.session_state.rerouted and st.session_state.original_route_coords:
        folium.PolyLine(
            st.session_state.original_route_coords,
            color="gray",
            weight=4,
            opacity=0.4,
            tooltip="❌ Route originale bloquée",
            dash_array="10"
        ).add_to(m)

    # Nouvelle route
    if st.session_state.driver_route_coords:
        color = "orange" if st.session_state.rerouted else "red"
        if st.session_state.fallback_used:
            color = "purple"
        label = (
            f"🔄 {st.session_state.fallback_amb} dispatché"
            if st.session_state.fallback_used
            else ("🔄 Nouvelle route" if st.session_state.rerouted else "📍 Route optimale")
        )
        folium.PolyLine(
            st.session_state.driver_route_coords,
            color=color,
            weight=6,
            opacity=0.9,
            tooltip=label
        ).add_to(m)

    st_folium(m, width=1200, height=600)