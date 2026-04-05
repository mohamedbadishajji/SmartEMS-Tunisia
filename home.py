import streamlit as st

st.set_page_config(
    page_title="SmartEMS Tunisia",
    page_icon="🚑",
    layout="wide"
)

# ---- STYLE ----
st.markdown("""
    <style>
        .main { background-color: #0e1117; }
        .card {
            background: linear-gradient(135deg, #1e2130, #2d3250);
            border-radius: 16px;
            padding: 40px;
            text-align: center;
            border: 1px solid #3d4466;
            transition: 0.3s;
        }
        .card:hover { border-color: #e63946; }
        .title {
            font-size: 3em;
            font-weight: 800;
            color: #e63946;
            text-align: center;
            margin-bottom: 0px;
        }
        .subtitle {
            font-size: 1.2em;
            color: #a0a8c0;
            text-align: center;
            margin-bottom: 40px;
        }
        .badge {
            background-color: #e63946;
            color: white;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.8em;
            font-weight: bold;
        }
        .stat-box {
            background: #1e2130;
            border-radius: 12px;
            padding: 20px;
            text-align: center;
            border: 1px solid #3d4466;
        }
    </style>
""", unsafe_allow_html=True)

# ---- HEADER ----
st.markdown('<p class="title">🚑 SmartEMS Tunisia</p>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">Système Intelligent de Dispatch et Routage des Urgences Médicales</p>', unsafe_allow_html=True)

st.markdown("---")

# ---- STATS ----
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown("""
        <div class="stat-box">
            <h2 style="color:#e63946;">3</h2>
            <p style="color:#a0a8c0;">Ambulances actives</p>
        </div>
    """, unsafe_allow_html=True)
with col2:
    st.markdown("""
        <div class="stat-box">
            <h2 style="color:#e63946;">3</h2>
            <p style="color:#a0a8c0;">Hôpitaux connectés</p>
        </div>
    """, unsafe_allow_html=True)
with col3:
    st.markdown("""
        <div class="stat-box">
            <h2 style="color:#e63946;">5</h2>
            <p style="color:#a0a8c0;">Niveaux de triage</p>
        </div>
    """, unsafe_allow_html=True)
with col4:
    st.markdown("""
        <div class="stat-box">
            <h2 style="color:#e63946;">A*</h2>
            <p style="color:#a0a8c0;">Algorithme de routing</p>
        </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ---- CARDS ----
st.markdown("## 🖥️ Choisissez votre interface")
st.markdown("")

col1, col2 = st.columns(2)

with col1:
    st.markdown("""
        <div class="card">
            <h1>🖥️</h1>
            <h2 style="color:white;">Dashboard Dispatcher</h2>
            <p style="color:#a0a8c0; margin: 20px 0;">
                Interface centrale pour le dispatch des ambulances.<br><br>
                ✅ Simuler des alertes urgences<br>
                ✅ Voir les routes optimales sur la carte<br>
                ✅ Comparer les ambulances disponibles<br>
                ✅ Simulation multiple urgences simultanées
            </p>
            <span class="badge">DISPATCHER</span>
        </div>
    """, unsafe_allow_html=True)
    st.markdown("")
    if st.button("🖥️ Ouvrir Dashboard Dispatcher", use_container_width=True):
        st.markdown('<meta http-equiv="refresh" content="0; url=http://localhost:8501">', unsafe_allow_html=True)
        st.info("👉 Ouvre http://localhost:8501 dans ton navigateur")

with col2:
    st.markdown("""
        <div class="card">
            <h1>🚑</h1>
            <h2 style="color:white;">Interface Chauffeur</h2>
            <p style="color:#a0a8c0; margin: 20px 0;">
                Interface dédiée au chauffeur de l'ambulance.<br><br>
                ✅ Voir sa route en temps réel<br>
                ✅ Signaler un obstacle sur la route<br>
                ✅ Reroutage automatique instantané<br>
                ✅ ETA mis à jour en direct
            </p>
            <span class="badge">CHAUFFEUR</span>
        </div>
    """, unsafe_allow_html=True)
    st.markdown("")
    if st.button("🚑 Ouvrir Interface Chauffeur", use_container_width=True):
        st.markdown('<meta http-equiv="refresh" content="0; url=http://localhost:8502">', unsafe_allow_html=True)
        st.info("👉 Ouvre http://localhost:8502 dans ton navigateur")

st.markdown("---")

# ---- COMMENT CA MARCHE ----
st.markdown("## ⚙️ Comment ça marche ?")
st.markdown("")

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.markdown("""
        <div class="stat-box">
            <h2>🩺</h2>
            <h4 style="color:white;">1. Patch détecte</h4>
            <p style="color:#a0a8c0; font-size:0.9em;">Le patch médical détecte une anomalie et envoie une alerte</p>
        </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
        <div class="stat-box">
            <h2>📊</h2>
            <h4 style="color:white;">2. Triage Score</h4>
            <p style="color:#a0a8c0; font-size:0.9em;">Le système calcule un score de priorité de 1 à 5</p>
        </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
        <div class="stat-box">
            <h2>🚑</h2>
            <h4 style="color:white;">3. Dispatch</h4>
            <p style="color:#a0a8c0; font-size:0.9em;">La meilleure ambulance est automatiquement sélectionnée</p>
        </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
        <div class="stat-box">
            <h2>🗺️</h2>
            <h4 style="color:white;">4. Route A*</h4>
            <p style="color:#a0a8c0; font-size:0.9em;">L'algorithme A* calcule le chemin le plus rapide</p>
        </div>
    """, unsafe_allow_html=True)

with col5:
    st.markdown("""
        <div class="stat-box">
            <h2>🔄</h2>
            <h4 style="color:white;">5. Reroutage</h4>
            <p style="color:#a0a8c0; font-size:0.9em;">Si obstacle détecté, nouvelle route calculée instantanément</p>
        </div>
    """, unsafe_allow_html=True)

st.markdown("---")
st.markdown('<p style="text-align:center; color:#a0a8c0;">SmartEMS Tunisia — Humanovators 2.0 Hackathon 🏆</p>', unsafe_allow_html=True)