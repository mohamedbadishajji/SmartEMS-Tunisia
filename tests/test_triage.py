import inspect

import pytest

from triage_scorer import URGENCY_LEVELS, calculate_triage_score


@pytest.mark.parametrize("emergency_type, level", URGENCY_LEVELS.items())
def test_severity_is_the_clinical_level_and_nothing_else(emergency_type, level):
    assert calculate_triage_score(emergency_type)["score"] == level


def test_severity_cannot_depend_on_the_hour():
    assert "hour" not in inspect.signature(calculate_triage_score).parameters
