from pathlib import Path

import pytest

from wellness_desk.knowledge import load_documents
from wellness_desk.retrieval import KnowledgeBase, make_embeddings

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def chunks():
    return load_documents(ROOT / "documents")


@pytest.fixture(scope="session")
def kb(chunks):
    embeddings, min_score = make_embeddings("hashing")
    return KnowledgeBase(chunks, embeddings, min_score)
