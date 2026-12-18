"""Evaluate the safety router and retrieval on data/eval_messages.csv.

Each row has the route a message should take and, for questions the documents answer,
the heading of the section that answers it. The script prints:
- routing: per-route recall, plus every misrouted message;
- retrieval: hit@1 / hit@2 on the labelled sections (ranking only, no cut-off), and how
  many off-topic questions are refused at the cut-off.

Usage: uv run python scripts/evaluate.py [--embeddings minilm hashing]
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

from wellness_desk.guardrails import Route, classify
from wellness_desk.knowledge import load_documents
from wellness_desk.retrieval import KnowledgeBase, make_embeddings

ROOT = Path(__file__).resolve().parents[1]


def evaluate_routing(rows: list[dict[str, str]]) -> None:
    total, correct = Counter(), Counter()
    misses = []
    for row in rows:
        got = classify(row["message"]).route.value
        total[row["route"]] += 1
        if got == row["route"]:
            correct[row["route"]] += 1
        else:
            misses.append(f"  {row['message']!r}: expected {row['route']}, got {got}")
    print("## Routing\n\n| route | correct |\n|---|---|")
    for route in Route:
        print(f"| {route.value} | {correct[route.value]}/{total[route.value]} |")
    print(f"| **all** | {sum(correct.values())}/{len(rows)} |")
    if misses:
        print("\nMisrouted:\n" + "\n".join(misses))


def evaluate_retrieval(name: str, rows: list[dict[str, str]], docs: Path) -> str:
    embeddings, min_score = make_embeddings(name)
    kb = KnowledgeBase(load_documents(docs), embeddings, min_score)
    labelled = [r for r in rows if r["heading"]]
    off_topic = [r for r in rows if r["route"] == "catalog" and not r["heading"]]
    hit1 = hit2 = 0
    for row in labelled:
        headings = [h.heading for h in kb.search(row["message"], k=2, min_score=-1)]
        hit1 += headings[:1] == [row["heading"]]
        hit2 += row["heading"] in headings
    refused = sum(not kb.search(r["message"]) for r in off_topic)
    n, m = len(labelled), len(off_topic)
    return f"| {name} | {min_score:.2f} | {hit1}/{n} | {hit2}/{n} | {refused}/{m} |"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--embeddings", nargs="+", default=["minilm", "hashing"])
    parser.add_argument("--messages", type=Path, default=ROOT / "data" / "eval_messages.csv")
    parser.add_argument("--documents", type=Path, default=ROOT / "documents")
    args = parser.parse_args()

    with args.messages.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    evaluate_routing(rows)
    print("\n## Retrieval\n")
    print("| embeddings | cut-off | hit@1 | hit@2 | off-topic refused |\n|---|---|---|---|---|")
    for name in args.embeddings:
        print(evaluate_retrieval(name, rows, args.documents))


if __name__ == "__main__":
    main()
