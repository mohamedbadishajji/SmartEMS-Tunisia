"""Les trois écrans, ouverts par Streamlit comme dans l'application."""
from pathlib import Path

import pytest
from streamlit.components.v2.component_manager import BidiComponentManager
from streamlit.testing.v1 import AppTest

import ui
from operations import Operations

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def ops(tunis, tmp_path, monkeypatch):
    shared = Operations(tunis, tmp_path / "live.db", traffic=lambda: 1.0)
    monkeypatch.setattr(ui, "operations", lambda: shared)
    return shared


@pytest.fixture
def screens(monkeypatch):
    """AppTest démarre sans aucun composant : on y enregistre les nôtres."""
    manager = BidiComponentManager()
    monkeypatch.setattr("streamlit.components.v2.get_bidi_component_manager", lambda: manager)
    monkeypatch.setattr("streamlit.testing.v1.app_test.BidiComponentManager", lambda: manager)
    for name, shared in (("home", "city"), ("dispatch", "map"), ("driver", "map")):
        ui._component(name, shared)


@pytest.mark.parametrize("page", ["home.py", "dashboard.py", "driver.py"])
def test_every_screen_opens(ops, screens, page):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.switch_page(page).run()
    assert not app.exception


def test_both_screens_read_the_same_mission(ops):
    [m] = ops.create([{"type": "stroke", "lat": 36.8625, "lon": 10.1956, "place": "Ariana"}], now=0)
    view = ui.mission_view(ops, ops.mission_of(m["ambulance_id"]))
    assert view["id"] == m["id"] and view["route"]["points"][0][2] == 0


def test_an_alert_without_ambulance_draws_no_route(ops):
    """Signalé lors de l'audit : l'ancien trajet restait affiché après un malaise sans envoi."""
    ops.create([{"type": "stroke", "lat": 36.8625, "lon": 10.1956, "place": "Ariana"}], now=0)
    [m] = ops.create([{"type": "general", "lat": 36.8625, "lon": 10.1956, "place": "Ariana"}], now=0)
    assert "route" not in ui.mission_view(ops, m)


def test_french_text_never_contains_raw_html():
    """Les textes saisis passent par des nœuds texte : aucun innerHTML dans les écrans."""
    for script in (ROOT / "frontend").glob("*.js"):
        assert "innerHTML =" not in script.read_text(encoding="utf-8"), script.name


def test_a_loading_message_covers_the_first_seconds(ops, screens, monkeypatch):
    """Au premier démarrage, lire la carte prend quelques secondes : jamais d'écran vide."""
    seen = []
    html = ui.st.html
    monkeypatch.setattr(ui.st.delta_generator.DeltaGenerator, "html",
                        lambda self, body, **more: seen.append(body) or html(body, **more))
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception and "Chargement des rues du Grand Tunis" in seen[0]
    seen.clear()
    app.run()
    assert not any("Chargement" in body for body in seen)
