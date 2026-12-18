# Interview notes: Wellness Support Desk

My prep notes for explaining this project.

## 30-second pitch

"It's a support assistant for a wellness brand, built around one idea: decide whether it's
safe to answer before retrieving anything. Every message goes through rules taken from the
brand's own escalation policy. Emergencies get emergency numbers, reactions get the reaction
guidance, health questions get a disclaimer, and asking for a person opens a ticket. Only
ordinary questions reach retrieval, which is MiniLM embeddings with LangChain. I evaluated it
on 52 labelled messages: 49 are routed correctly, and the three misses are the cases keyword
rules can't catch, which I document rather than hide."

## Key decisions and trade-offs

| Decision | Why | Cost |
| --- | --- | --- |
| Route before retrieval | Product copy is the wrong reply to "my throat is swelling" | Rules have to be maintained |
| Regex rules, not a model | Transparent, testable, no training data; each decision shows what matched | Miss indirect phrasing; over-trigger on words like "burn" |
| Priority order crisis > reaction > person > medical | The most serious reading wins when several apply | A reaction plus a request for a person shows guidance first, not a ticket |
| No retrieval on the crisis route | Nothing in a catalog helps someone in danger | None |
| Fixed "Adverse Reaction Guidance" section, looked up by heading | That route should always show the same vetted text | Labelled "policy section", not a similarity score |
| `InMemoryVectorStore` (langchain-core) | Exact cosine search, maintained package, no index file to unpickle | Linear scan; fine for dozens of chunks |
| Heading embedded with each chunk | "Usage Instructions" chunks otherwise don't name their product | Slightly longer inputs |
| 700-character chunks | Fits MiniLM's 256-token input with the heading | Long sections become several chunks |
| Tickets in SQLite | Real record of the hand-off, with transcript | Nobody is notified yet |

## Modules in two minutes each

**`guardrails.py`**: four lists of patterns, compiled into one regex per route with `\b` at
the start so "agent" doesn't match inside "reagent". Routes are checked in priority order and
the first match wins. `classify()` returns a `Decision` with the route and the matched text,
which helps when explaining or debugging a decision. Requests for a person need a verb
("talk to", "connect me with") or an explicit phrase ("real person"), because the first
version escalated "does the serum contain active agents?".

**`desk.py`**: `respond()` maps each route to a `Reply` with the text, the passages, and two
flags: `offer_human` (show the "ask a person" button) and `open_ticket` (open one right away).
It has no Streamlit code, so all of it is tested directly.

**`knowledge.py`**: splits markdown by `##`/`###` headings, then splits long sections by
size, preferring to break at bold sub-headings. Headings are cleaned ("2.1 Product 1: X"
becomes "X") and stored in metadata, which is what the eval labels refer to.

**`retrieval.py`**: `make_embeddings()` returns MiniLM or the hashing embeddings along with
their cut-off, because cosine scores sit on different scales for different models.
`KnowledgeBase.search()` drops results under the cut-off; `find()` returns a section by
heading.

**`tickets.py`**: one table with reason, message, and the transcript as JSON (only role and
content, not the UI's extra fields).

**`app.py`**: the chat UI. User messages are shown with `st.text`, so they are never
rendered as markdown. Passages are HTML-escaped before rendering. The "ask a person" button
only appears under the latest reply.

## What I changed from the first version

1. **A fresh clone didn't run.** `requirements.txt` was missing `langchain-huggingface`
   (imported by both scripts) and `pypdf` (needed by the PDF loader), and listed `openai`,
   which was never used.
2. **You had to build an index by hand first**, or every answer was "Knowledge base not
   initialized". Then the app loaded it with `allow_dangerous_deserialization=True`, which
   means unpickling a file. Now the index is built in memory at start-up.
3. **No cut-off**, so "capital of France" got the two nearest product chunks.
4. **Substring matching** for escalation: "agent" anywhere escalated.
5. **"A clinical support specialist has been pinged"** was shown when nothing was sent.
   Now a ticket is actually saved, and the message says only that.
6. **langchain-community was sunset in May 2026.** Its FAISS wrapper has no maintained
   replacement, so I moved to langchain-core's `InMemoryVectorStore`.

## Likely questions

**Why not use an LLM to detect risk?**
I'd use one, or a fine-tuned classifier, alongside the rules, not instead of them. A model
catches "I don't see the point of anything anymore", which the rules miss. But it can also
fail silently, and it needs evaluation on real, reviewed data. The rules are cheap,
predictable and easy to audit, so they make a good floor.

**What's worse here, a false positive or a false negative?**
A false negative on the crisis route: someone in danger gets "couldn't find that". A false
positive costs a slightly odd reply ("does this burn fat?" shows reaction guidance). That's
why the rules lean broad and the crisis route comes first.

**How did you evaluate it, and what's wrong with your evaluation?**
52 messages labelled with a route, 25 of them also with the section that answers them. I
report recall per route and hit@1/hit@2 for retrieval. The flaw is that I wrote the rules and
the test messages, so it measures the cases I thought of. Real customer messages, labelled
by someone else, are what's needed.

**Why does the hashing baseline do as well as MiniLM?**
The questions mostly name the product ("sleep tincture", "posture corrector"), and those
exact words are in the passages. Embeddings help with paraphrases, like "something to help me
wind down at night". A harder eval would use more of those.

**Why InMemoryVectorStore and not FAISS or a vector DB?**
With 32 chunks, exact search is instant, and FAISS's speed only matters at scale. At scale
I'd use a maintained integration with persistence, such as pgvector via langchain-postgres,
or Qdrant. The other reason is that langchain-community, where the FAISS wrapper lived, is no
longer maintained.

**Why 700 characters?**
MiniLM truncates input after 256 tokens. 700 characters is about 150-200 tokens, which leaves
room for the heading I prepend. Anything past the limit would be silently ignored when
embedding.

**What happens with "I have hives, let me talk to a human"?**
It's routed as a reaction, because reactions come before requests for a person. The customer
sees the guidance and an "ask a person" button, so the request is one click away rather than
automatic. You could argue for opening the ticket immediately in that case; it's a priority
choice I'd revisit with the support team.

**Is any personal data stored?**
Tickets store the transcript, which can include health information. A real deployment would
need consent, encryption at rest, access control and a retention period.
