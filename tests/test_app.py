"""Run app.py headlessly with Streamlit's AppTest, using the hashing embeddings."""

from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from wellness_desk.tickets import TicketStore

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture
def db(tmp_path):
    return tmp_path / "tickets.db"


@pytest.fixture
def app(db, monkeypatch):
    monkeypatch.setenv("DESK_EMBEDDINGS", "hashing")
    monkeypatch.setenv("DESK_TICKETS_DB", str(db))
    st.cache_resource.clear()
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    assert not at.exception
    return at


def all_text(at):
    return "\n".join(m.value for m in at.markdown)


def button(at, label):
    return next(b for b in at.button if b.label == label)


def test_catalog_question_shows_source(app):
    app.chat_input[0].set_value("What is your return policy?").run()
    assert not app.exception
    assert any("Return Policy" in e.label for e in app.expander)


def test_reaction_shows_policy_section_without_a_score(app):
    app.chat_input[0].set_value("I got a rash after using the serum").run()
    assert any(e.label.endswith("policy section") for e in app.expander)


def test_crisis_message_then_follow_up_ticket(app, db):
    app.chat_input[0].set_value("I can't breathe after the bath").run()
    assert "112" in all_text(app)
    button(app, "Ask a person to follow up").click().run()
    assert "Ticket #1 saved" in all_text(app)
    assert TicketStore(db).all()[0]["reason"] == "offered after: crisis"


def test_asking_for_a_human_opens_ticket(app, db):
    app.chat_input[0].set_value("can I talk to a human?").run()
    assert "Ticket #1 saved" in all_text(app)
    assert TicketStore(db).all()[0]["message"] == "can I talk to a human?"


def test_sidebar_button_opens_ticket(app, db):
    button(app, "Talk to a person").click().run()
    assert len(TicketStore(db).all()) == 1
