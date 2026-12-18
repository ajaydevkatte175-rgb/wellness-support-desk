"""Load the brand's markdown documents and split them into chunks that keep their headings."""

from __future__ import annotations

import re
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

HEADERS = [("##", "section"), ("###", "topic")]
# all-MiniLM-L6-v2 truncates input after 256 tokens. 700 characters is roughly 150-200
# tokens, which leaves room for the heading that gets prepended to every chunk.
CHUNK_SIZE = 700
CHUNK_OVERLAP = 100

_RULE = re.compile(r"^\s*-{3,}\s*$", re.MULTILINE)
_NUMBERING = re.compile(r"^(SECTION \d+:\s*|\d+(\.\d+)*\s+(Product \d+:\s*)?)", re.IGNORECASE)


def clean_heading(heading: str) -> str:
    """'SECTION 2: Product Catalog' -> 'Product Catalog'; '2.1 Product 1: X' -> 'X'."""
    return _NUMBERING.sub("", heading.strip())


def split_markdown(text: str, source: str) -> list[Document]:
    sections = MarkdownHeaderTextSplitter(HEADERS, strip_headers=True).split_text(
        _RULE.sub("", text)
    )
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        # Prefer breaking at bold sub-headings such as **Usage Instructions**.
        separators=["\n**", "\n\n", "\n", " ", ""],
    )
    chunks = []
    for doc in splitter.split_documents(sections):
        parts = [clean_heading(doc.metadata[k]) for k in ("section", "topic") if k in doc.metadata]
        if not parts:
            continue  # the title block before the first "##"
        heading = " › ".join(parts)
        body = doc.page_content.strip()
        # A chunk that starts at "**Usage Instructions**" doesn't name its product; the
        # heading does, so it is embedded together with the body.
        chunks.append(
            Document(
                page_content=f"{heading}\n{body}",
                metadata={"source": source, "heading": heading, "body": body},
            )
        )
    return chunks


def load_documents(folder: Path) -> list[Document]:
    """Split every .md file in `folder` (sorted by name, so chunk order is stable)."""
    chunks = []
    for path in sorted(folder.glob("*.md")):
        chunks.extend(split_markdown(path.read_text(encoding="utf-8"), path.name))
    if not chunks:
        raise ValueError(f"No markdown sections found in {folder}")
    return chunks
