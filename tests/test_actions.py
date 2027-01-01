"""Ce que chaque écran a le droit de faire, sans navigateur."""
import re

import pytest

from actions import DEMO_CODES, chauffeur, regulation
from conftest import grid_point, n


def alert(row, col, kind="cardiac_arrest"):
    lat, lon = grid_point(row, col)
    return {"type": "alert", "kind": kind, "lat": lat, "lon": lon}


def logged_in(ambulance):
    return {"ambulance": ambulance}


# ---- Chauffeur ----
def test_right_code_opens_the_post(ops):
    session = {}
    chauffeur(ops, session, {"type": "login", "ambulance": "AMB-02", "code": DEMO_CODES["AMB-02"], "id": 7}, now=0)
    assert session == {"ambulance": "AMB-02"}


@pytest.mark.parametrize("ambulance, code", [
    ("AMB-02", "1111"),  # code d'une autre ambulance
    ("AMB-02", ""),
    ("AMB-99", ""),      # ambulance inconnue : un code vide ne doit pas suffire
])
def test_wrong_code_is_refused(ops, ambulance, code):
    session = {}
    chauffeur(ops, session, {"type": "login", "ambulance": ambulance, "code": code, "id": 7}, now=0)
    assert session == {"login_error": 7}


def test_private_codes_replace_the_demo_codes(ops):
    session = {}
    event = {"type": "login", "ambulance": "AMB-02", "code": DEMO_CODES["AMB-02"], "id": 7}
    chauffeur(ops, session, event, now=0, codes={"AMB-02": "autre"})
    assert "ambulance" not in session


def test_leaving_the_post(ops):
    session = logged_in("AMB-01")
    chauffeur(ops, session, {"type": "logout"}, now=0)
    assert "ambulance" not in session


def test_nobody_acts_without_logging_in(ops):
    regulation(ops, {}, alert(2, 2), now=0)
    chauffeur(ops, {}, {"type": "close"}, now=1)
    assert ops.missions()[0]["status"] == "to_patient"


def test_a_driver_only_touches_their_own_mission(ops):
    regulation(ops, {}, alert(1, 0), now=0)
    [mission] = ops.missions()
    assert mission["ambulance_id"] == "AMB-01"
    chauffeur(ops, logged_in("AMB-02"), {"type": "close", "mission": mission["id"]}, now=1)
    assert ops.missions()[0]["status"] == "to_patient"
    chauffeur(ops, logged_in("AMB-01"), {"type": "close"}, now=1)
    assert ops.missions()[0]["status"] == "closed"


def test_an_obstacle_tells_the_driver_what_changed(ops):
    regulation(ops, {}, alert(3, 2), now=0)
    session = logged_in(ops.missions()[0]["ambulance_id"])
    chauffeur(ops, session, {"type": "obstacle", "kind": "Travaux"}, now=1)
    assert "Nouvel itinéraire" in session["notice"]["text"]


def test_an_unknown_obstacle_is_ignored(ops):
    regulation(ops, {}, alert(3, 2), now=0)
    session = logged_in(ops.missions()[0]["ambulance_id"])
    chauffeur(ops, session, {"type": "obstacle", "kind": "<b>n'importe quoi</b>"}, now=1)
    assert ops.missions()[0]["blocked"] == [] and "notice" not in session


# ---- Régulation ----
def test_a_click_on_the_map_gets_its_real_street(ops):
    session, (lat, lon) = {}, grid_point(2, 2)
    regulation(ops, session, {"type": "locate", "lat": lat, "lon": lon}, now=0)
    spot = session["spot"]
    assert (spot["lat"], spot["lon"]) == (lat, lon)
    assert spot["place"] in {d["name"] for *_, d in ops.G.edges(n(2, 2), data=True)}


def test_a_click_far_from_any_road_is_explained_at_once(ops):
    session = {"spot": {"place": "ancienne rue"}}
    regulation(ops, session, {"type": "locate", "lat": 36.5, "lon": 9.5}, now=0)
    assert session["spot"]["place"] is None and "km de la route" in session["notice"]["text"]


def test_an_alert_out_of_coverage_creates_nothing(ops):
    session = {}
    regulation(ops, session, {"type": "alert", "kind": "stroke", "lat": 36.5, "lon": 9.5}, now=0)
    assert ops.missions() == [] and re.search(r"\d,\d km de la route", session["notice"]["text"])


def test_an_unknown_emergency_is_ignored(ops):
    regulation(ops, {}, alert(2, 2, kind="inconnu"), now=0)
    assert ops.missions() == []


@pytest.mark.parametrize("asked, made", [(3, 3), (500, 8), (0, 1)])
def test_a_simulated_wave_stays_small(ops, monkeypatch, asked, made):
    lat, lon = grid_point(2, 2)
    monkeypatch.setattr("actions.generate_emergencies",
                        lambda count: [{"type": "fall", "lat": lat, "lon": lon, "place": "Ici"}] * count)
    regulation(ops, {}, {"type": "simulate", "count": asked}, now=0)
    assert len(ops.missions()) == made


def test_reset_clears_everything(ops):
    regulation(ops, {}, alert(2, 2), now=0)
    regulation(ops, {}, {"type": "reset"}, now=1)
    assert ops.missions() == [] and all(a["status"] == "available" for a in ops.ambulances())


@pytest.mark.parametrize("button", ["pick_up", "close"])
def test_a_stale_tab_cannot_touch_a_mission_erased_elsewhere(ops, button):
    """Un onglet resté ouvert affiche encore une mission effacée depuis un autre."""
    regulation(ops, {}, alert(2, 2), now=0)
    erased = ops.missions()[0]["id"]
    regulation(ops, {}, {"type": "reset"}, now=1)
    regulation(ops, {}, {"type": button, "mission": erased}, now=2)
    assert ops.missions() == []
    regulation(ops, {}, alert(2, 2), now=3)
    regulation(ops, {}, {"type": button, "mission": erased}, now=4)
    [new] = ops.missions()
    assert new["id"] != erased and new["status"] == "to_patient"
