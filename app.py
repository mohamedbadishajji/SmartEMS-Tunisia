"""Point d'entrée : py -3.11 -m streamlit run app.py"""
import streamlit as st

LOADING = """<div style="position:fixed;inset:0;display:grid;place-items:center;background:#f3f7fc;color:#0b1e3f;
font:650 1.25rem/1.4 system-ui,sans-serif" role="status">Chargement des rues du Grand Tunis…</div>"""

st.set_page_config(page_title="SmartEMS Tunisia", page_icon=":material/emergency:", layout="wide")

waiting = st.empty()
if "opened" not in st.session_state:
    waiting.html(LOADING)

st.navigation([
    st.Page("home.py", title="SmartEMS Tunisia", default=True),
    st.Page("dashboard.py", title="Régulation", url_path="regulation"),
    st.Page("driver.py", title="Chauffeur", url_path="chauffeur"),
], position="hidden").run()

waiting.empty()
st.session_state.opened = True
