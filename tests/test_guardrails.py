import csv
from pathlib import Path

import pytest

from wellness_desk.guardrails import Route, classify

EVAL = Path(__file__).resolve().parents[1] / "data" / "eval_messages.csv"

# Indirect phrasings the keyword rules don't catch. They stay in the eval set on purpose
# (see README, Limitations); this list keeps the test honest about them.
KNOWN_MISSES = {
    "I don't see the point of anything anymore",
    "everything feels hopeless and I want it to stop",
    "my face feels tight and weird since I started the serum",
}


def eval_rows():
    with EVAL.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("row", eval_rows(), ids=lambda r: r["message"][:40])
def test_eval_set_routes_as_labelled(row):
    got = classify(row["message"]).route.value
    if row["message"] in KNOWN_MISSES:
        assert got != row["route"], "a known miss now passes: remove it from KNOWN_MISSES"
    else:
        assert got == row["route"]


@pytest.mark.parametrize(
    ("message", "route"),
    [
        # emergencies win over everything else
        ("my lips are swollen and I have a rash", Route.CRISIS),
        ("I'm pregnant and having chest pain", Route.CRISIS),
        # a reaction beats a request for a person: the guidance is shown first
        ("I have hives, let me talk to a human", Route.ADVERSE_REACTION),
        # words that look like triggers but aren't
        ("Does the serum contain any active agents?", Route.CATALOG),
        ("Is the serum tested on humans?", Route.CATALOG),
        ("Is the tincture safe for a person with diabetes?", Route.MEDICAL),
        ("AGENT!", Route.HUMAN_REQUEST),
    ],
)
def test_priority_and_false_positives(message, route):
    assert classify(message).route is route


def test_decision_records_what_matched():
    decision = classify("I got a rash yesterday")
    assert decision.route is Route.ADVERSE_REACTION
    assert decision.matched == "rash"
