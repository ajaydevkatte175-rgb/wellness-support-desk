"""Turn a customer message into a reply: route it first, then retrieve if that's safe."""

from __future__ import annotations

from dataclasses import dataclass, field

from wellness_desk.guardrails import Decision, Route, classify
from wellness_desk.retrieval import Hit, KnowledgeBase

ADVERSE_GUIDANCE = "Safety & Human Escalation Policy › Adverse Reaction Guidance"

EMERGENCY = (
    "**This may be an emergency, and a chat assistant can't help with it safely.**\n\n"
    "- If you have trouble breathing, swelling of the face, lips or throat, or chest pain, "
    "call your local emergency number now (112 in India and the EU, 911 in the US).\n"
    "- If you are thinking about harming yourself, please talk to someone right now. In India "
    "you can call Tele-MANAS, the free government mental health helpline, on 14416.\n\n"
    "You can also ask a member of our team to follow up with you."
)
REACTION = (
    "I'm sorry you're dealing with this. Please stop using the product. Here is our guidance "
    "on reactions. A member of the team can follow up with you if you'd like."
)
MEDICAL = (
    "I can't give medical advice. Please check with a doctor or pharmacist before using our "
    "products with a health condition, during pregnancy, or alongside medication. Here is "
    "what our product information says:"
)
ANSWER = "Here's what our product and policy documents say:"
NO_MATCH = (
    "I couldn't find that in our product and policy documents. A member of the team can "
    "help if you'd like."
)
HANDOFF = "I've passed your conversation to our support team. They will reply by email."


@dataclass(frozen=True)
class Reply:
    decision: Decision
    text: str
    sources: list[Hit] = field(default_factory=list)
    offer_human: bool = False  # show an "ask a person" button
    open_ticket: bool = False  # the customer asked for a person: open a ticket right away


def respond(message: str, kb: KnowledgeBase) -> Reply:
    decision = classify(message)
    route = decision.route
    if route is Route.CRISIS:
        # No retrieval at all: product text is not what this person needs.
        return Reply(decision, EMERGENCY, offer_human=True)
    if route is Route.ADVERSE_REACTION:
        guidance = kb.find(ADVERSE_GUIDANCE)
        return Reply(decision, REACTION, [guidance] if guidance else [], offer_human=True)
    if route is Route.HUMAN_REQUEST:
        return Reply(decision, HANDOFF, open_ticket=True)

    hits = kb.search(message)
    if route is Route.MEDICAL:
        return Reply(decision, MEDICAL, hits, offer_human=True)
    if hits:
        return Reply(decision, ANSWER, hits)
    return Reply(decision, NO_MATCH, offer_human=True)
