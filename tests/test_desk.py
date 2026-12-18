from wellness_desk.desk import EMERGENCY, HANDOFF, MEDICAL, NO_MATCH, respond
from wellness_desk.guardrails import Route


def test_crisis_gets_emergency_text_and_no_product_info(kb):
    reply = respond("I can't breathe after the bath", kb)
    assert reply.decision.route is Route.CRISIS
    assert reply.text == EMERGENCY
    assert reply.sources == []
    assert reply.offer_human


def test_reaction_shows_the_reaction_guidance(kb):
    reply = respond("I got a rash from the serum", kb)
    assert [h.heading for h in reply.sources] == [
        "Safety & Human Escalation Policy › Adverse Reaction Guidance"
    ]
    assert reply.offer_human


def test_asking_for_a_person_opens_a_ticket(kb):
    reply = respond("can I talk to a human?", kb)
    assert reply.text == HANDOFF
    assert reply.open_ticket


def test_medical_question_gets_disclaimer_then_product_info(kb):
    reply = respond("Can I use the sleep tincture while pregnant?", kb)
    assert reply.text == MEDICAL
    assert reply.sources
    assert reply.offer_human


def test_catalog_question_is_answered_from_documents(kb):
    reply = respond("How do I use the sleep tincture?", kb)
    assert reply.decision.route is Route.CATALOG
    assert "Sleep Tincture" in reply.sources[0].heading
    assert not reply.offer_human


def test_unknown_question_offers_a_person(kb):
    reply = respond("Who won the cricket match yesterday?", kb)
    assert reply.text == NO_MATCH
    assert reply.offer_human
