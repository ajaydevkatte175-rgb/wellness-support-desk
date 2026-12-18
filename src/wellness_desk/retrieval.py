"""Embed the chunks and search them by cosine similarity."""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass

import numpy as np
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore

MINILM = "sentence-transformers/all-MiniLM-L6-v2"

_STOPWORD_TEXT = """
a an and are as at be by can do does for from how i in is it its me my of on or our
the their this to we what when where which who will with you your
"""
_STOPWORDS = frozenset(_STOPWORD_TEXT.split())


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t[:-1] if len(t) > 3 and t.endswith("s") else t for t in tokens if t not in _STOPWORDS]


class HashingEmbeddings(Embeddings):
    """Bag of words hashed into fixed buckets: no model download, used by tests and CI.

    Only matches words shared by question and chunk, so it is far weaker than MiniLM.
    """

    def __init__(self, dim: int = 2048) -> None:
        self.dim = dim

    def _embed(self, text: str) -> list[float]:
        vec = np.zeros(self.dim, dtype=np.float32)
        for token in tokenize(text):
            # crc32, not hash(): Python randomises str hashes per process.
            vec[zlib.crc32(token.encode()) % self.dim] += 1.0
        norm = np.linalg.norm(vec)
        return (vec / norm if norm else vec).tolist()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


def make_embeddings(name: str) -> tuple[Embeddings, float]:
    """Return the embedding model and its score cut-off (cosine scales differ per model)."""
    if name == "minilm":
        from langchain_huggingface import HuggingFaceEmbeddings

        return HuggingFaceEmbeddings(model_name=MINILM), 0.35
    if name == "hashing":
        return HashingEmbeddings(), 0.15
    raise ValueError(f"Unknown embeddings {name!r}; use 'minilm' or 'hashing'")


@dataclass(frozen=True)
class Hit:
    heading: str
    body: str
    score: float | None  # None when the section was looked up by heading, not searched


class KnowledgeBase:
    def __init__(self, chunks: list[Document], embeddings: Embeddings, min_score: float) -> None:
        # Exact cosine search over every chunk, rebuilt in memory at start-up. That is plenty
        # for a few dozen chunks, and it replaces a pickled FAISS index the old version
        # loaded with allow_dangerous_deserialization=True.
        self.store = InMemoryVectorStore.from_documents(chunks, embeddings)
        self.chunks = list(chunks)
        self.size = len(chunks)
        self.min_score = min_score

    def search(self, query: str, k: int = 2, min_score: float | None = None) -> list[Hit]:
        if not query.strip():
            return []
        threshold = self.min_score if min_score is None else min_score
        results = self.store.similarity_search_with_score(query, k=min(k, self.size))
        return [
            Hit(doc.metadata["heading"], doc.metadata["body"], round(float(score), 3))
            for doc, score in results
            if score >= threshold
        ]

    def find(self, heading: str) -> Hit | None:
        """Look a chunk up by exact heading (used to show fixed policy sections)."""
        for doc in self.chunks:
            if doc.metadata["heading"] == heading:
                return Hit(heading, doc.metadata["body"], None)
        return None
