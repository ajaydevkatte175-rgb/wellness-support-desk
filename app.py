"""Streamlit chat front end for the support desk."""

from __future__ import annotations

import re
from html import escape

import streamlit as st

from wellness_desk.config import load_settings
from wellness_desk.desk import respond
from wellness_desk.knowledge import load_documents
from wellness_desk.retrieval import KnowledgeBase, make_embeddings
from wellness_desk.tickets import TicketStore

BRAND = "Hearthleaf Wellness"
QUICK_PROMPTS = {
    "Hydration serum": "Tell me about the Glow Hydration Serum",
    "Return policy": "What is your return policy?",
    "Sleep tincture directions": "How do I use the sleep tincture?",
}
WELCOME = f"Hello! I can answer questions about {BRAND} products, shipping and returns."

st.set_page_config(page_title=f"{BRAND} support", page_icon="🌿", layout="centered")
settings = load_settings()


@st.cache_resource
def get_knowledge_base() -> KnowledgeBase:
    embeddings, min_score = make_embeddings(settings.embeddings)
    return KnowledgeBase(load_documents(settings.documents_dir), embeddings, min_score)


@st.cache_resource
def get_tickets() -> TicketStore:
    return TicketStore(settings.tickets_db)


kb = get_knowledge_base()
tickets = get_tickets()
state = st.session_state
state.setdefault("messages", [{"role": "assistant", "content": WELCOME}])


def open_ticket(reason: str) -> None:
    last_user = next((m["content"] for m in reversed(state.messages) if m["role"] == "user"), "")
    number = tickets.open(reason, last_user, state.messages)
    state.messages.append(
        {
            "role": "assistant",
            "content": f"Ticket #{number} saved for the support team, with this conversation.",
        }
    )


def as_markdown(body: str) -> str:
    # Escape HTML, keep line breaks, and start each **Sub-heading** on its own paragraph
    # so it doesn't render inside the list item above it.
    text = escape(body).replace("\n", "  \n")
    return re.sub(r"\s*(\*\*[^*]+\*\*)", r"\n\n\1", text).strip()


def show(message: dict) -> None:
    with st.chat_message(message["role"]):
        if message["role"] == "user":
            st.text(message["content"])  # plain text: user input is never rendered as markdown
        else:
            st.markdown(message["content"])
        for src in message.get("sources", []):
            score = src["score"]
            label = "policy section" if score is None else f"similarity {score:.2f}"
            with st.expander(f"{src['heading']}  ·  {label}"):
                st.markdown(as_markdown(src["body"]))


with st.sidebar:
    st.markdown(f"### {BRAND}")
    st.caption("Fictional brand, sample data.")
    if st.button("Talk to a person", width="stretch"):
        open_ticket("customer clicked 'Talk to a person'")
    st.markdown("### Quick questions")
    picked = None
    for label, question in QUICK_PROMPTS.items():
        if st.button(label, width="stretch"):
            picked = question
    st.divider()
    st.caption(
        f"{kb.size} document sections indexed · {settings.embeddings} embeddings. "
        "Answers are passages from the documents; nothing is generated."
    )

st.title(f"{BRAND} support")
st.caption("Product, shipping and returns questions. Not medical advice.")

for i, message in enumerate(state.messages):
    show(message)
    is_last = i == len(state.messages) - 1
    if is_last and message.get("offer") and st.button("Ask a person to follow up", key=f"offer{i}"):
        message["offer"] = None
        open_ticket(f"offered after: {message['route']}")
        st.rerun()

prompt = st.chat_input("Ask about a product, shipping or returns")
query = picked or prompt
if query:
    reply = respond(query, kb)
    state.messages.append({"role": "user", "content": query})
    state.messages.append(
        {
            "role": "assistant",
            "content": reply.text,
            "route": reply.decision.route.value,
            "offer": reply.offer_human,
            "sources": [
                {"heading": h.heading, "body": h.body, "score": h.score} for h in reply.sources
            ],
        }
    )
    if reply.open_ticket:
        open_ticket("customer asked for a person")
    st.rerun()
