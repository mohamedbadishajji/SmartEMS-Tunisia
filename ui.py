"""Lien entre Python et les écrans du dossier frontend/."""
import time
from pathlib import Path

import streamlit as st

import config
from map_loader import load_tunis_map
from operations import MOVING, Operations
from router import traffic_factor

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"
# Change avec les fichiers de static/ : le navigateur ne garde jamais une ancienne version.
VERSION = int(max((f.stat().st_mtime for f in (ROOT / "static").iterdir()), default=0))
PAGES = {"home": "home.py", "dispatch": "dashboard.py", "driver": "driver.py"}

# Streamlit ne sert que de serveur : chaque écran dessine toute la fenêtre.
SHELL = """<style>
header[data-testid="stHeader"], [data-testid="stStatusWidget"] { display: none; }
.stApp { background: var(--smartems-fond, #f3f7fc); }
.stMainBlockContainer { max-width: none; padding: 0; }
.stMainBlockContainer [data-testid="stVerticalBlock"] { gap: 0; }
[data-testid="stElementContainer"] { opacity: 1 !important; }
</style>"""


def _read(*names):
    return "\n".join((FRONTEND / name).read_text(encoding="utf-8") for name in names)


def _component(name, shared):
    """Un écran = base + module partagé (carte ou maquette 3D) + page."""
    styles = [f"{part}.css" for part in ("base", shared, name) if (FRONTEND / f"{part}.css").exists()]
    return st.components.v2.component(
        f"smartems_{name}",
        html=_read(f"{name}.html"),
        css=_read(*styles),
        js=f'const VERSION = "{VERSION}";\n' + _read("base.js", f"{shared}.js", f"{name}.js"),
    )


SCREENS = {
    "home": _component("home", "city"),
    "dispatch": _component("dispatch", "map"),
    "driver": _component("driver", "map"),
}


@st.cache_resource(show_spinner="Chargement des rues du Grand Tunis…")
def operations():
    return Operations(load_tunis_map(), ROOT / "data" / "live.db")


def now():
    return time.time()


def mission_view(ops, m):
    """Ce que le navigateur a besoin de savoir d'une mission."""
    keys = ("id", "type", "score", "lat", "lon", "place", "local_place", "status", "ambulance_id", "hospital",
            "started_at", "created_at", "candidates", "events", "outcome")
    view = {k: m.get(k) for k in keys}
    if m["status"] in MOVING:
        r = m["route"]
        view["route"] = {"points": [[round(x, 6), round(y, 6), round(t, 1)] for x, y, t in r["points"]],
                         "streets": r["streets"], "seconds": r["seconds"], "km": r["km"]}
        view["blocked"] = [ops.segment_shape(a, b) for a, b in m["blocked"]]
    return view


def state(ops, missions=None):
    """État commun à tous les écrans."""
    factor = traffic_factor(time.localtime().tm_hour)
    return {
        "now": now(), "speedup": config.SPEEDUP, "traffic": factor,
        "ambulances": ops.ambulances(), "hospitals": config.HOSPITALS,
        "missions": [mission_view(ops, m) for m in (ops.missions() if missions is None else missions)],
        "notice": st.session_state.get("notice"),
    }


def show(name, data, on_event=None):
    """Affiche un écran et transmet à Python ce que la personne y fait."""
    st.html(SHELL)

    def callback():
        event = st.session_state[f"screen_{name}"].event
        if event and event["type"] != "open" and on_event:
            on_event(event)

    result = SCREENS[name](key=f"screen_{name}", data=data, on_event_change=callback)
    if result.event and result.event["type"] == "open":
        st.switch_page(PAGES[result.event["page"]])
