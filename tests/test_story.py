import json
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "static"


def test_home_page_claim_is_true():
    """« L'ambulance la plus proche n'est pas toujours la plus rapide. »"""
    story = json.loads((STATIC / "story.json").read_text(encoding="utf-8"))
    nearest = min(story["ambulances"], key=lambda a: a["km"])
    fastest = min(story["ambulances"], key=lambda a: a["seconds"])
    assert story["sent"] == fastest["id"] != nearest["id"]
    assert nearest["seconds"] - fastest["seconds"] > 60
