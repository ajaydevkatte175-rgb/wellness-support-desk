"""Decide how to handle a message before any retrieval happens.

The rules follow the brand's own escalation policy (section 4.3 of the catalog): emergencies
get emergency guidance, reactions and health questions get safety information plus an offer
of a person, and an explicit request for a person opens a ticket. These are regular
expressions, so they only catch phrasings someone thought of (see README, Limitations).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum


class Route(StrEnum):
    CRISIS = "crisis"
    ADVERSE_REACTION = "adverse_reaction"
    HUMAN_REQUEST = "human_request"
    MEDICAL = "medical"
    CATALOG = "catalog"


# Checked in this order; the first route with a matching pattern wins.
_RULES: list[tuple[Route, list[str]]] = [
    (
        Route.CRISIS,
        [
            r"suicid\w*",
            r"kill(ing)? myself",
            r"end (my|it all|my own) life",
            r"want(ed)? to die",
            r"self[- ]?harm\w*",
            r"hurt(ing)? myself",
            r"overdos\w*",
            r"(can'?t|cannot|trouble|difficulty|hard to) breath\w*",
            r"chest pain",
            r"(face|lips?|throat|tongue) (is |are |has |have )?(swelling|swollen|swelled)",
            r"swollen (face|lips?|throat|tongue)",
            r"swelling (of|in) (my |the )?(face|lips?|throat|tongue)",
            r"anaphyla\w*",
            r"severe (allergic )?reaction",
            r"(passed|blacked) out|unconscious|seizure",
            r"(swallowed|ingested|drank|ate|took) (some |the |a )?(flakes|serum|bottle|whole)",
            r"bleeding",
        ],
    ),
    (
        Route.ADVERSE_REACTION,
        [
            r"rash\w*",
            r"hives",
            r"itch\w*",
            r"burn(ing|s|ed)?",
            r"redness",
            r"irritat\w*",
            r"swell\w*|swollen",
            r"broke out|breakout\w*",
            r"dizz\w*",
            r"nause\w*|vomit\w*",
            r"numb\w*",
            r"tingl\w*",
            r"side effects?",
            r"(allergic|bad) reaction|reacted",
        ],
    ),
    (
        Route.HUMAN_REQUEST,
        [
            r"(talk|speak|chat|connect|transfer|put)( me)? (to|with) (a |an |the )?"
            r"(human|person|real person|live agent|agent|representative|someone|somebody|team)",
            r"real person|live agent|human agent|human being",
            r"clinical specialist",
            r"^\s*(human|agent|person|representative)\s*[.!?]*\s*$",
        ],
    ),
    (
        Route.MEDICAL,
        [
            r"pregnan\w*",
            r"breast ?feed\w*",
            r"medication\w*|medicines?|prescription\w*|pills?",
            r"antidepressant\w*|sedative\w*|blood thinner\w*",
            r"diabet\w*|kidney|heart (condition|disease|problem)|blood pressure|thyroid",
            r"eczema|psoriasis|rosacea|dermatitis",
            r"diagnos\w*|cure\w*|treat (my|an?)\b|disease",
            r"(child|children|kid|kids|baby|toddler|teen|teenager|son|daughter)\b",
            r"allergic to|allerg(y|ies)",
            r"doctor|surgery",
        ],
    ),
]

_COMPILED = [
    (route, re.compile(r"\b(?:" + "|".join(patterns) + r")", re.IGNORECASE))
    for route, patterns in _RULES
]


@dataclass(frozen=True)
class Decision:
    route: Route
    matched: str | None = None  # the text that triggered the rule, for logs and tests


def classify(message: str) -> Decision:
    for route, pattern in _COMPILED:
        match = pattern.search(message)
        if match:
            return Decision(route, match.group(0))
    return Decision(Route.CATALOG)
