# Technical Interview Preparation & Live Coding Guide

Prepared specifically for the **60-minute live technical round** following the Daily Brew assignment.

---

## 1. Plain-Language Codebase Walkthrough
- **`app.py`**: Boots Flask, initializes SQLite, sets active country (`india`/`uae`) and language (`en`/`hinglish`/`ar`) on every request, and registers 4 blueprints (`product`, `chatbot`, `support`, `analytics`).
- **`baseline.py`**: Reads all files in `kb/`, pastes all 20 entries into `SYSTEM_PROMPT`, calls the large LLM, and logs token usage + latency to `results_baseline.json`.
- **`services/retrieval_service.py`**: Builds an in-memory BM25 index over `kb/*.json` at startup, expands Hinglish/Arabic words into English equivalents, and returns at most 3 entries scoring `>= 2.0`.
- **`services/routing_service.py`**: Inspects the question with regex/heuristics—skips the LLM on simple `"Where is my order?"` queries, forces the large model on medical/angry/multi-intent/no-KB queries, and routes simple factual queries to the small model.
- **`services/cache_service.py`**: Normalizes questions, hashes `(normalized_question, country, language, kb_version, model)` with SHA-256, and caches safe, non-medical, non-personal replies in SQLite with TTL expiration.
- **`services/order_service.py` & `ticket_service.py`**: Parameterized SQLite queries using B-tree & composite indexes to search orders in `< 1 ms`, flag shipments `> 7 days` past `shipped_at`, flag customers with `> 1` open ticket, and build editable deterministic reply templates.

---

## 2. Core Technical Q&A (24 Topics)

1. **Python Fundamentals:** *Why dataclasses & type hints?* Frozen dataclasses (`KBEntry`, `RouteDecision`) make objects immutable and self-documenting without boilerplate; type hints clarify function contracts.
2. **Flask:** *Why use an app factory (`create_app`)?* It lets tests create isolated Flask instances wired to temporary SQLite databases (`tmp_path`) without mutating production data.
3. **REST APIs:** *How are errors returned?* `/api/chat` returns `400` for bad/empty JSON, `503` for upstream LLM failures (without leaking API keys), and `200` on success.
4. **JSON:** *Why drive product pages from JSON?* Adding a 3rd product requires dropping `data/products/new-item.json`—zero HTML or route edits needed.
5. **SQLite:** *Why SQLite with WAL mode?* Zero external DB setup (<5 min local run), single-file persistence, and WAL allows concurrent reads during writes.
6. **SQL Queries:** *Why `ON CONFLICT(order_id) DO UPDATE`?* Makes `initialize_db.py` idempotent—running it twice updates rows instead of crashing or creating duplicates.
7. **Database Indexes:** *Which indexes did you add and why?* Single indexes on `customer_phone` and `awb` for O(log N) lookup; composite `(customer_phone, created_at DESC)` to fetch newest-first order history without an extra sort; `(status, shipped_at)` for fast delayed-shipment scans.
8. **Data Structures:** *What data structures power BM25?* `Counter` (hash map) for term frequencies per document and document frequencies across the corpus, giving O(1) average term lookup.
9. **Time Complexity:** *What is the complexity of BM25 vs. SQLite index lookup?* BM25 scores $N=20$ documents in $O(|Q| \cdot N)$ (<1 ms). SQLite B-tree search over $N=100{,}000$ orders is $O(\log N)$ vs $O(N)$ full table scan.
10. **BM25:** *Why BM25 instead of TF-IDF or embeddings?* BM25 saturates repeated term frequency ($k_1=1.5$) and normalizes for document length ($b=0.75$), and needs no external embedding API or vector DB for 20 short docs.
11. **RAG:** *What does RAG fix here?* Instead of sending ~2,300 tokens of full KB on every prompt, RAG sends only the top 2–3 relevant entries (~250–350 tokens), cutting input cost and noise.
12. **LLMs:** *Why track `thoughtsTokenCount` / `totalTokenCount - promptTokenCount` on Gemini?* Thinking models bill reasoning tokens at the output token rate; ignoring them under-reports real cost.
13. **Token Usage:** *How do you compute INR cost?* `(in_tokens * in_rate + out_tokens * out_rate) / 1_000_000 * usd_to_inr`.
14. **Model Routing:** *Why not route EVERYTHING to the small model?* Medical safety, angry de-escalation, and multi-intent compound queries benefit from stronger reasoning; simple single-fact lookups don't.
15. **Caching:** *Why exclude medical and order-specific queries from cache?* Medical advice must never risk stale context reuse, and personal order answers shouldn't leak or repeat across users.
16. **Prompt Engineering:** *How do you prevent prompt injection?* Instruction hierarchy in system prompt + pre-LLM regex guard (`PROMPT_INJECTION_PATTERNS`) + strict grounding ("Answer ONLY using retrieved KB").
17. **API Integration:** *How do you handle timeouts and 429 rate limits?* Explicit `timeout=30`, status code checks (`429`, `401/403`, `>=400`), typed `LLMProviderError`, and sanitized error messages.
18. **Software Testing:** *Why mock LLM calls in `pytest`?* Deterministic CI-friendly tests that run in ~2 seconds with ₹0 API cost, reserving real calls for `eval/evaluate.py`.
19. **Debugging:** *Walk through debugging a real bug.* Explain the `Q04` BM25 noise bug or `AnswerCache.stats()` `now_ts` bug—reproduce, inspect exact scores/state, fix root cause, add regression test.
20. **Security:** *What security controls are implemented?* `.env` gitignored, parameterized SQL (`?`), Jinja2 autoescape + `textContent` in JS against XSS, input length limits, and local-demo disclaimer on `/support`.
21. **Git & GitHub:** *Why milestone commits?* Small atomic commits make regressions easy to bisect and show clean engineering progression.
22. **Architecture:** *When would you split this monolith?* Only if Brew Buddy traffic or Support DB load scales independently enough to justify separate services/PostgreSQL.
23. **Scalability:** *What changes at 100k+ orders?* SQLite B-tree indexes already keep single-customer lookups sub-millisecond; at high concurrent write volume or multi-server deployment, migrate to PostgreSQL with connection pooling and keyset pagination.
24. **Cost Optimization:** *Which optimization saved the most?* BM25 RAG slashes baseline input tokens on every call, while model routing + rule-based skipping + caching compound savings further.

---

## 3. Practice Live-Coding Exercises (60-Min Round Prep)

Try extending the app yourself (or with your AI tool) before the interview:
1. **Add a 3rd Product (5 mins):** Create `data/products/arabica-beans.json` (250g, ₹399, MRP ₹450) and verify `/products/arabica-beans` works with zero HTML changes!
2. **Add a `"mark ticket resolved"` button (15 mins):** Add a `POST /api/support/tickets/<ticket_id>/close` route in `routes/support_routes.py` that runs `UPDATE tickets SET status = 'closed' WHERE ticket_id = ?`, wire a button in `support.html`, and add a pytest test.
3. **Add a new KB entry + Hinglish synonym (10 mins):** Add `kb-021` (subscription boxes) in `kb/policies.json`, add `"mahine"` -> `["monthly", "subscription"]` in `services/retrieval_service.py`, and test retrieval!
4. **Filter Delayed Shipments in `/support` (10 mins):** Add `?delayed=1` filter support in `list_orders_paginated` and a toggle button on `support.html`.
