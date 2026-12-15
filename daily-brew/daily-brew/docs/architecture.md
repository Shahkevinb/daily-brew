# System Architecture — Daily Brew

Daily Brew uses a **modular monolithic Flask architecture** integrating all four user-facing and internal modules under one local server (`app.py`), while keeping `baseline.py` and `optimized.py` independently runnable for fair CLI benchmarking.

```text
+-------------------------------------------------------------------+
|                        Flask App (app.py)                         |
|  Context Processor: Country (IN / UAE), Language (EN/Hinglish/AR) |
+---------------+------------------+----------------+---------------+
| Product Site  | Brew Buddy AI    | Support Tool   | AI Analytics  |
| /             | /chat            | /support       | /analytics    |
| /products/..  | POST /api/chat   | /api/support/* | /api/analytics|
+-------+-------+--------+---------+--------+-------+-------+-------+
        |                |                  |               |
        v                v                  v               v
  product_service  chatbot_service    order_service   eval JSONs
  offer_service    retrieval_service  ticket_service  cache.stats()
                   routing_service
                   cache_service
                   llm_service
        |                |                  |
        v                v                  v
  data/products/   kb/*.json +         SQLite DB (database/daily_brew.db)
  config/*.json    Gemini/Groq API     orders | tickets | answer_cache
```

## Key Design Principles
1. **Clean Separation of Concerns:** HTTP handlers in `routes/` validate inputs and render templates; business logic lives in `services/`; database schema and connections live in `database/`.
2. **Baseline Isolation:** `baseline.py` preserves the exact starter contract (`load_kb()`, `SYSTEM_PROMPT`, `call_llm(system, user)`, `answer(question)`) so baseline vs. optimized comparisons remain apples-to-apples.
3. **Country & Language Decoupling:** Shared KB entries (`kb/*.json`) and shared product files (`data/products/*.json`) are never duplicated for Dubai; country-specific pricing, currency (`INR`/`AED`), delivery SLAs, and Arabic RTL strings live in `config/india.json`, `config/uae.json`, and `config/offers.json`.
4. **Safety by Construction:** Medical safety rules and prompt-injection guards sit inside the system prompt and deterministic routing layer; parameterized SQL (`?` placeholders) protects all SQLite queries.
