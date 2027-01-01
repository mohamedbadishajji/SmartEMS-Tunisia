"""
Ce que chaque écran peut demander. `session` est la mémoire de la personne
connectée, `event` ce qu’elle vient de faire dans son navigateur.
"""
import hmac

import config
from emergency_generator import generate_emergencies
from router import OutOfCoverage, nearest_node, street_at
from triage_scorer import URGENCY_LEVELS

# Codes de démonstration, affichés à l’écran. Pour de vrais codes, les écrire dans
# .streamlit/secrets.toml, qui n’est jamais envoyé sur GitHub :
#   [driver_codes]
#   AMB-01 = "…"
DEMO_CODES = {"AMB-01": "1111", "AMB-02": "2222", "AMB-03": "3333"}

MAX_WAVE = 8

NOTICES = {
    "replaced": "{other} prend le relais. Vous êtes de nouveau disponible.",
    "waiting": "Aucun passage, et aucune autre ambulance libre. L’alerte est remise en attente.",
    "stuck": "Aucun autre itinéraire vers un hôpital. Prévenez la régulation.",
    "arrived": "Vous êtes déjà sur place.",
}


def notify(session, text, now):
    """Message affiché une seule fois à cette personne."""
    session["notice"] = {"id": now, "text": text}


def regulation(ops, session, event, now):
    kind = event["type"]
    if kind == "locate":
        session["spot"] = _locate(ops, session, event, now)
    elif kind == "alert" and event["kind"] in URGENCY_LEVELS:
        try:
            ops.create([{"type": event["kind"], "lat": event["lat"], "lon": event["lon"],
                         "place": event.get("place"), "local_place": event.get("local_place")}], now)
        except OutOfCoverage as error:
            notify(session, f"{error} Choisissez un lieu plus près d’une rue.", now)
    elif kind == "simulate":
        ops.create(generate_emergencies(min(MAX_WAVE, max(1, int(event["count"])))), now)
    elif kind in ("pick_up", "close"):
        if any(m["id"] == event["mission"] for m in ops.missions()):  # peut avoir été effacée depuis un autre onglet
            getattr(ops, kind)(event["mission"], now)
    elif kind == "reset":
        ops.reset()


def _locate(ops, session, event, now):
    """Nom de la rue où l’on vient de cliquer, ou `None` si aucune route n’y passe."""
    spot = {"lat": event["lat"], "lon": event["lon"], "place": None, "local_place": None}
    try:
        node, _ = nearest_node(ops.G, event["lat"], event["lon"])
    except OutOfCoverage as error:
        notify(session, f"{error} Choisissez un lieu plus près d’une rue.", now)
        return spot
    spot["place"], spot["local_place"] = street_at(ops.G, node)
    return spot


def chauffeur(ops, session, event, now, codes=None):
    kind, me = event["type"], session.get("ambulance")
    if kind == "login":
        expected = (codes or DEMO_CODES).get(event["ambulance"], "")
        if expected and hmac.compare_digest(str(event["code"]).encode(), expected.encode()):
            session["ambulance"] = event["ambulance"]
        else:
            session["login_error"] = event["id"]
    elif kind == "logout":
        session.pop("ambulance", None)
    elif me and (mission := ops.mission_of(me)):  # un chauffeur n’agit que sur sa propre mission
        if kind == "obstacle" and event["kind"] in config.OBSTACLES:
            after = ops.report_obstacle(mission["id"], event["kind"], now)
            text = NOTICES.get(after["outcome"], after["events"][-1]["text"])
            notify(session, text.format(other=after["ambulance_id"]), now)
        elif kind == "pick_up":
            ops.pick_up(mission["id"], now)
        elif kind == "close":
            ops.close(mission["id"], now)
