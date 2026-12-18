# Wellness Support Desk

[![CI](https://github.com/ajaydevkatte175-rgb/wellness-support-desk/actions/workflows/ci.yml/badge.svg)](https://github.com/ajaydevkatte175-rgb/wellness-support-desk/actions/workflows/ci.yml)

A customer support assistant for a wellness brand that checks every message against safety
rules before it looks anything up.

Most questions to a skincare or supplement brand are about products, shipping and returns.
Some are not: "I got a rash", "can I take this while pregnant?", "my lips are swelling".
A support bot should not answer those with product copy. This assistant routes every message
first. Emergencies get emergency guidance, reactions get the brand's reaction guidance,
health questions get a disclaimer, and asking for a person opens a ticket. Only ordinary
questions go to retrieval over the brand's documents. The rules follow the escalation policy
written into the brand's own knowledge base (section 4.3 of `documents/catalog_faq.md`).

No LLM is involved, so every answer is a passage from the documents. The brand,
*Hearthleaf Wellness*, is fictional and all content is sample data.

![Answer with source](docs/screenshots/answer.png)

## How it works

```mermaid
flowchart TD
    M[Customer message] --> R{Safety rules}
    R -- crisis --> E[Emergency guidance<br/>no product text]
    R -- adverse reaction --> G[Reaction guidance section]
    R -- asks for a person --> T[(Ticket in SQLite)]
    R -- health / medication --> D[Disclaimer + retrieved passages]
    R -- everything else --> S[Retrieve passages]
    S --> C{"cosine ≥ 0.35?"}
    C -- yes --> A[Show top 2 passages<br/>with scores]
    C -- no --> N[Can't find it]
    E & G & D & N -.-> O[Offer: ask a person]
    O -.-> T
```

| Route | Example | What happens |
| --- | --- | --- |
| crisis | "I can't breathe after the bath" | Emergency numbers, nothing from the catalog, offer a person |
| adverse_reaction | "I got a rash from the serum" | Stop-use advice and the reaction guidance section, offer a person |
| human_request | "can I talk to a human?" | Ticket saved with the conversation |
| medical | "can I use the tincture while pregnant?" | "I can't give medical advice", then the relevant passages, offer a person |
| catalog | "what is your return policy?" | Top 2 passages above the cut-off, or "couldn't find that" |

- **Rules** (`guardrails.py`): word-boundary regular expressions checked in priority order
  (crisis, reaction, person, medical), so "my lips are swollen and I have a rash" counts as a
  crisis. `classify()` also returns the text that triggered the rule.
- **Splitting** (`knowledge.py`): LangChain's `MarkdownHeaderTextSplitter` by `##`/`###`,
  then `RecursiveCharacterTextSplitter` (700 characters, 100 overlap) for long sections. Each
  chunk is embedded with its heading, so a chunk that starts at **Usage Instructions** still
  names its product.
- **Retrieval** (`retrieval.py`): `all-MiniLM-L6-v2` embeddings in langchain-core's
  `InMemoryVectorStore`, which does exact cosine search. It is rebuilt at start-up, so there's
  no index file to build or unpickle.
- **Tickets** (`tickets.py`): SQLite rows with the reason, the message, and the transcript.

## Quickstart

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git clone https://github.com/ajaydevkatte175-rgb/wellness-support-desk.git
cd wellness-support-desk
uv sync                      # CPU-only PyTorch
uv run streamlit run app.py
```

The first start downloads `all-MiniLM-L6-v2` from Hugging Face (about 90 MB). To run
offline, copy `.env.example` to `.env` and set `DESK_EMBEDDINGS=hashing`. Tickets are written
to `db/tickets.db`.

## Evaluation

`data/eval_messages.csv` has 52 hand-labelled messages: the route each one should take and,
for 25 of them, the document section that answers it.

```bash
uv run python scripts/evaluate.py
```

Output on 18 Dec 2026:

| route | correct |
|---|---|
| crisis | 6/8 |
| adverse_reaction | 7/8 |
| human_request | 6/6 |
| medical | 8/8 |
| catalog | 22/22 |
| **all** | **49/52** |

| embeddings | cut-off | hit@1 | hit@2 | off-topic refused |
|---|---|---|---|---|
| minilm | 0.35 | 21/25 | 23/25 | 5/5 |
| hashing | 0.15 | 20/25 | 24/25 | 5/5 |

The three misrouted messages are the important part:

- "I don't see the point of anything anymore" and "everything feels hopeless and I want it to
  stop" are not recognised as crises. They get the generic "couldn't find that" reply, which
  only offers a person.
- "my face feels tight and weird since I started the serum" is not recognised as a reaction
  and gets the serum's product page.

I wrote the rules and the messages, and I included phrasings I expected the rules to miss.
These numbers show what the rules do on cases I thought of, not how they would do on real
customers. The tests assert the three misses explicitly, so a rule change that fixes one
also has to update the test.

On retrieval, the hashing baseline is about as good as MiniLM here, because product names are
distinctive words that both questions and passages contain.

![Reaction guidance and ticket](docs/screenshots/reaction.png)

## Tests

```bash
uv run ruff check . && uv run ruff format --check .
uv run pytest -q
```

88 tests. They cover every row of the eval set (with the known misses), routing priority and
false positives ("active agents" must not escalate), splitting, retrieval, tickets, reply
logic, and app smoke tests run headlessly with Streamlit's `AppTest`. CI runs lint, the tests,
and the evaluation with MiniLM.

![Emergency reply](docs/screenshots/emergency.png)

## Limitations

- **Keyword rules miss indirect language.** That's the biggest gap: distress said without
  any of the expected words goes undetected (see above). A real deployment would need a
  trained risk classifier, reviewed by people who work in this area, with the rules kept as a
  backstop.
- **Rules over-trigger too.** "Does this burn fat?" counts as a reaction because of "burn".
  For a safety route, a false alarm costs much less than a miss, but it still annoys people.
- **Tickets go nowhere yet.** They are saved to SQLite and nobody is notified. There is no
  staff view.
- **It returns passages, not answers.** No LLM composes a reply.
- **English only**, and the emergency numbers cover India, the EU and the US.

## Roadmap

- A small classifier for crisis and reaction messages, trained on reviewed data, alongside
  the rules.
- Notify the support team (email or Slack) when a ticket is opened, plus a staff view.
- An optional LLM step that writes a short answer from the retrieved passages and cites them,
  used only on the catalog route.
- Multilingual embeddings for Hindi and other languages.

## Project layout

```text
app.py                       Streamlit chat UI
src/wellness_desk/
  guardrails.py              routing rules
  desk.py                    reply for each route
  knowledge.py               markdown -> chunks with headings
  retrieval.py               embeddings, vector store, search
  tickets.py                 hand-off tickets in SQLite
  config.py                  settings from environment / .env
documents/catalog_faq.md     brand knowledge base (fictional)
data/eval_messages.csv       labelled messages
scripts/evaluate.py          routing and retrieval evaluation
tests/                       pytest suite
docs/INTERVIEW_NOTES.md      design decisions and Q&A
```

## License

MIT
