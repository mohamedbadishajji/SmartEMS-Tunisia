import streamlit as st

import ui
from triage_scorer import ACTIONS, URGENCY_LEVELS

LEVELS = [{"score": score, "action": ACTIONS[score], "types": [t for t, s in URGENCY_LEVELS.items() if s == score]}
          for score in sorted(ACTIONS, reverse=True)]


@st.fragment(run_every=3)
def home():
    ui.show("home", {**ui.state(ui.operations()), "levels": LEVELS})


home()
