import pytest

from wellness_desk.knowledge import CHUNK_SIZE, clean_heading, load_documents, split_markdown

SAMPLE = """# Brand: Catalog

Intro text that is skipped.

---

## SECTION 2: Product Catalog

### 2.1 Product 1: Night Serum

- Price: $10

**Usage Instructions**
- Apply at night.
"""


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        ("SECTION 2: Product Catalog", "Product Catalog"),
        ("2.1 Product 1: Night Serum", "Night Serum"),
        ("3.2 Return Policy", "Return Policy"),
        ("Return Policy", "Return Policy"),
    ],
)
def test_clean_heading(raw, clean):
    assert clean_heading(raw) == clean


def test_chunks_carry_their_heading():
    [chunk] = split_markdown(SAMPLE, "sample.md")
    assert chunk.metadata["heading"] == "Product Catalog › Night Serum"
    assert chunk.page_content.startswith("Product Catalog › Night Serum\n")
    assert "Apply at night." in chunk.metadata["body"]


def test_title_block_and_rules_are_dropped():
    [chunk] = split_markdown(SAMPLE, "sample.md")
    assert "Intro text" not in chunk.page_content
    assert "---" not in chunk.page_content


def test_long_sections_are_split_and_keep_the_product_name():
    body = "\n".join(f"- Step {i}: do something careful with the product." for i in range(60))
    chunks = split_markdown(f"## Catalog\n### Night Serum\n{body}\n", "long.md")
    assert len(chunks) > 1
    assert all(len(c.metadata["body"]) <= CHUNK_SIZE for c in chunks)
    assert all("Night Serum" in c.page_content for c in chunks)


def test_folder_without_sections_is_rejected(tmp_path):
    (tmp_path / "notes.md").write_text("no headings here")
    with pytest.raises(ValueError):
        load_documents(tmp_path)


def test_real_documents(chunks):
    headings = {c.metadata["heading"] for c in chunks}
    assert "Safety & Human Escalation Policy › Adverse Reaction Guidance" in headings
    assert all(len(c.metadata["body"]) <= CHUNK_SIZE for c in chunks)
