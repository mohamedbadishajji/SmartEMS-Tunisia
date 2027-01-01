import streamlit as st

import actions
import config
import ui


def secret_codes():
    try:
        return dict(st.secrets["driver_codes"])
    except (KeyError, FileNotFoundError):
        return None


def handle(event):
    actions.chauffeur(ui.operations(), st.session_state, event, ui.now(), secret_codes())


@st.fragment(run_every=2)
def drive():
    ops, me = ui.operations(), st.session_state.get("ambulance")
    mission = ops.mission_of(me) if me else None
    ui.show("driver", {
        **ui.state(ops, [mission] if mission else []),
        "me": me, "error": st.session_state.get("login_error"),
        "demo_codes": None if secret_codes() else actions.DEMO_CODES, "obstacles": config.OBSTACLES,
    }, handle)


drive()
