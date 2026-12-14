# AI_NOTES.md — Honest AI Usage & Verification Log

Per the assignment guidelines, this log records **3 genuine instances** where AI-generated code had a real bug or suboptimality, how it was identified and fixed, plus **1 engineering decision** made against the AI's initial suggestion.

---

## 3 Genuine Instances Where AI Output Was Incorrect or Suboptimal

### 1. BM25 Retrieved Product Entries Instead of Orders/Support on Angry Query (`Q04`)
- **What the AI originally suggested:** Set `BM25Retriever(min_score=0.8)` and rely on basic keywords in `kb/orders.json` (`"order"`, `"arrive"`, `"track"`) and `kb/policies.json` (`"support"`, `"contact"`).
- **How it was identified:** Running the 15-question retrieval diagnostic against `eval/questions.txt` showed that `Q04` (*"This is ridiculous! My coffee still hasn't arrived and nobody is replying. Fix this right now!"*) retrieved `['kb-008', 'kb-007', 'kb-012']` (instant coffee/beans at weak scores `1.02–1.14`) instead of `kb-004` (`orders`) and `kb-020` (`customer-support`). The generic word `"coffee"` matched product docs while `"arrived"` and `"replying"` missed `"arrive"` / `"reply"` without stemming.
- **How it was fixed:** Added inflected keywords (`"arrived"`, `"delayed"`, `"replying"`, `"reply"`) to `kb/orders.json` and `kb/policies.json`, and raised `min_score` from `0.8` to `2.0` in `services/retrieval_service.py`. Re-running diagnostics confirmed `Q04` retrieved `['kb-004', 'kb-020']`.
- **What I learned:** Always inspect per-query retrieval IDs and scores on realistic phrasing rather than assuming keyword/BM25 matching handles inflections or low-signal generic words automatically.

### 2. Synthetic Data Script Created Only 1 Multi-Ticket Customer Instead of 5
- **What the AI originally suggested:** In `scripts/generate_data.py`, selected `multi_ticket_phones = ["9876500011"] + shipped_or_returned_phones[:4]` and appended **1** open ticket per phone, assuming all 5 would have `> 1` open ticket.
- **How it was identified:** Querying `get_order_metrics()` after importing the generated CSVs into SQLite reported `multi_ticket_customers: 1` instead of `5`. Only `9876500011` (Asha R) already had `T501` in `ORIGINAL_TICKETS`; the other 4 customers started with 0 tickets, so adding 1 gave them only 1 open ticket.
- **How it was fixed:** Updated `scripts/generate_data.py` to generate 1 extra open ticket for `9876500011` and **2** open tickets for each of the other 4 customers, then re-ran `initialize_db.py` and verified `multi_ticket_customers: 5`.
- **What I learned:** Verify generated datasets by querying actual SQL aggregates, not merely checking that the generator script exited with code 0.

### 3. Jinja2 `o.items` Rendered Python's `<built-in method items of dict>` on Support Dashboard
- **What the AI originally suggested:** Rendered order items in `templates/support.html` using `{{ o.items }}` on Python `dict` rows returned from SQLite.
- **How it was identified:** During live browser verification on `/support?q=DB10231`, the **Items** column displayed `<built-in method items of dict object at 0x...>` instead of `"Cold Brew 6-pack x1"`, widening the table and causing horizontal overflow inside the card. Because Jinja2 resolves attributes (`getattr`) before dictionary keys (`__getitem__`), `.items` hit Python's built-in `dict.items()` method.
- **How it was fixed:** Replaced `{{ o.items }}` with explicit subscripting `{{ o['items'] }}` in both the search results table and paginated order history table in `templates/support.html`, and added a regression assertion (`b"built-in method items" not in page.data`) in `tests/test_routes.py`.
- **What I learned:** Never access dictionary keys named after built-in dict methods (`items`, `keys`, `values`, `get`) using dot notation in Jinja2 templates; also, automated HTTP 200 status checks alone miss rendering bugs that browser QA catches immediately.

*(Additional deterministic test fix noted during QA: `AnswerCache.stats()` also needed an optional `now_ts` parameter so TTL unit tests with synthetic timestamps wouldn't compare against wall-clock `time.time()`.)*

---

## 1 Genuine Decision Made Against the AI's Recommendation

- **Decision:** Chose **Google Gemini** (`gemini-3-flash-preview` / `gemini-3.5-flash` / `gemini-3.5-flash-lite`) as the primary default LLM provider instead of switching the live benchmark default to **Groq** (`llama-3.3-70b-versatile` / `llama-3.1-8b-instant`).
- **Why I Chose Differently From the AI:** Although Groq offered slightly lower per-token list pricing on its 8B tier, I prioritized **Google Gemini** for reliable free-tier availability during evaluation, strong multilingual/Hinglish/Arabic instruction-following quality (`15/15` on the optimized eval suite, with total live spend of only `₹5.11` across all benchmark and judge runs), and native structured JSON/multimodal readiness for future catalog or receipt-image support—while keeping Groq implemented behind `LLM_PROVIDER=groq` as a configurable fallback.
