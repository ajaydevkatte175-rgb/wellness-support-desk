import numpy as np

from wellness_desk.retrieval import HashingEmbeddings, tokenize


def test_tokenize():
    assert tokenize("What are the Ingredients?") == ["ingredient"]


def test_hashing_embeddings_are_unit_length_and_stable():
    a = np.array(HashingEmbeddings().embed_query("return policy"))
    b = np.array(HashingEmbeddings().embed_query("return policy"))
    assert np.allclose(a, b)
    assert np.isclose(np.linalg.norm(a), 1.0)


def test_search_finds_the_section(kb):
    hits = kb.search("What is your return policy?", k=1)
    assert hits[0].heading == "Shipping & Return Policies › Return Policy"


def test_scores_are_cosine(kb):
    hits = kb.search("return policy store credit", k=5, min_score=-1)
    scores = [h.score for h in hits]
    assert scores == sorted(scores, reverse=True)
    assert all(-1.0 <= s <= 1.0 for s in scores)


def test_off_topic_and_blank_questions_get_nothing(kb):
    assert kb.search("capital of France") == []
    assert kb.search("   ") == []


def test_find_by_heading(kb):
    hit = kb.find("Safety & Human Escalation Policy › Adverse Reaction Guidance")
    assert hit is not None
    assert "Difficulty breathing" in hit.body
    assert kb.find("No such heading") is None


def test_looked_up_sections_have_no_score(kb):
    hit = kb.find("Safety & Human Escalation Policy › Adverse Reaction Guidance")
    assert hit.score is None
