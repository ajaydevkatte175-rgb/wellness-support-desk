from wellness_desk.tickets import TicketStore


def test_tickets_are_numbered_and_keep_the_transcript(tmp_path):
    store = TicketStore(tmp_path / "db" / "tickets.db")
    transcript = [
        {"role": "user", "content": "I got a rash", "sources": [{"heading": "x"}]},
        {"role": "assistant", "content": "Please stop using the product."},
    ]
    first = store.open("offered after: adverse_reaction", "I got a rash", transcript)
    second = store.open("customer asked for a person", "human", transcript[:1])
    assert (first, second) == (1, 2)

    saved = store.all()
    assert saved[0]["reason"] == "offered after: adverse_reaction"
    # only role and content are stored, not the UI's extra fields
    assert saved[0]["transcript"][0] == {"role": "user", "content": "I got a rash"}
    assert len(saved[1]["transcript"]) == 1
