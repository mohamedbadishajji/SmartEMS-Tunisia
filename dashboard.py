import streamlit as st

import actions
import ui
from triage_scorer import URGENCY_LEVELS

TYPES = [{"id": t, "score": s} for t, s in URGENCY_LEVELS.items()]


def handle(event):
    actions.regulation(ui.operations(), st.session_state, event, ui.now())


@st.fragment(run_every=2)
def dispatch():
    ui.show("dispatch", {**ui.state(ui.operations()), "types": TYPES, "spot": st.session_state.get("spot")}, handle)


dispatch()
