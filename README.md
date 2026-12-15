<<<<<<< HEAD
# Daily Brew — AI Customer Assistant & Support Management System

A complete, modular monolithic Flask application built for the **Daily Brew** D2C coffee brand take-home assignment, covering **Part B (Mandatory)**, **Part A**, **Part C**, all bonus requirements, and an **AI Performance Evaluation Dashboard**.

---

## 1. Project Overview
Daily Brew sells ready-to-drink cold brew packs, roasted Arabica beans, and freeze-dried instant coffee online. This repository unifies four modules:
1. **Product Website & Dynamic Offers (`/`, `/products/<slug>`)** — Mobile-first, JSON-driven storefront with date- and country-aware promotional banners.
2. **Brew Buddy AI Customer Assistant (`/chat`, `baseline.py`, `optimized.py`)** — Baseline vs. optimized LLM assistant using BM25 RAG, model routing, rule-based order-status skipping, and SQLite caching.
3. **Internal Customer Support & Order Tracking Tool (`/support`)** — Indexed SQLite dashboard over 1,000 synthetic orders & 40 tickets with customer history lookup, editable deterministic replies, and automated warning flags.
4. **AI Performance Evaluation Dashboard (`/analytics`)** — Chart.js dashboard visualizing real JSON benchmark outputs (displays an explicit `Evaluation Pending` state until a live API benchmark is executed).

---

## 2. Business Problem
- **AI Cost & Latency:** Sending the entire knowledge base to a large LLM on every customer query inflates input tokens, increases latency, and wastes spend on simple FAQs or order-status lookups.
- **Storefront Agility:** Hard-coding product pages and promotional banners in HTML slows down new product launches and risks showing expired offers.
- **Support Triage:** Support agents lose time jumping between spreadsheets to piece together a customer's order history, identify >7-day delayed shipments, and spot repeat-ticket customers.

---

## 3. Assignment Requirement Coverage
Full line-by-line tracking is maintained in [`docs/requirement_checklist.md`](docs/requirement_checklist.md):
- **Part B (Mandatory):** 20-entry `/kb` (preserving all 5 original entries verbatim + 15 realistic entries), `baseline.py` preserving starter contract, `optimized.py` with all 4 optimization techniques, Brew Buddy UI, 15-question `eval/` suite, manual & LLM-as-a-judge evaluation scripts, and India/UAE Dubai bonus config.
- **Part A:** Single reusable `templates/product.html` rendering `classic-cold-brew.json` (₹540 / MRP ₹600) and `hazelnut-cold-brew.json`, `config/offers.json` banner with automatic date/country visibility, 375px mobile responsiveness, and safe deployment documentation.
- **Part C:** 1,000-order `orders.csv` & 40-ticket `tickets.csv` preserving original sample rows, SQLite database with B-tree & composite indexes, phone/Order ID/AWB search returning newest-first history, editable suggested replies, 7-day delayed & multi-ticket flags, and 100k-order scalability analysis.

---

## 4. Features
- **BM25 Retrieval + Multilingual Normalization:** Expands common Hinglish (`kitne din chalega`, `price kitna hai`) and Arabic (`دبي`, `سعر`, `توصيل`) queries to English KB terms and retrieves top 2–3 entries above a `2.0` relevance threshold.
- **Model Routing:** Uses configured small model (`gemini-3.5-flash-lite` or `llama-3.1-8b-instant`) for simple single-intent queries and large model (`gemini-3.5-flash`, `gemini-3-flash-preview`, or `llama-3.3-70b-versatile`) for medical safety, angry customers, multi-intent reasoning, and no-KB fallbacks.
- **Order-Status LLM Skip:** Detects straightforward `"Where is my order?"` queries and returns a safe support-handoff reply with **0 LLM tokens**, while avoiding false skips on general delivery policy, multi-intent, or angry queries.
- **Persistent SQLite Answer Cache:** Normalizes questions, scopes keys by `(question, country, language, kb_version, model)`, enforces TTL expiration, and excludes medical, customer-specific, angry, and error responses.
- **Dubai (UAE) Expansion Bonus:** Supports `INR (₹)` and `AED`, regional delivery SLAs, regional offers (`BREW15` / `DUBAI20`), and right-to-left Arabic (`?country=uae&lang=ar`) without duplicating templates or KB files.

---

## 5. Technology Stack
- **Backend:** Python 3.13 (3.11+ compatible), Flask 3.1.0, `sqlite3`, `pandas`, `requests`, `python-dotenv`
- **Frontend:** HTML5, CSS3, ES6+ JavaScript, Bootstrap 5.3, Bootstrap Icons, Chart.js 4.4, Jinja2
- **AI Providers:** Google Gemini API (`gemini-3.5-flash` / `gemini-3-flash-preview`, `gemini-3.5-flash-lite`) or Groq API (`llama-3.3-70b-versatile`, `llama-3.1-8b-instant`)
- **Testing:** `pytest` + Flask test client + mocked LLM calls

---

## 6. System Architecture
See [`docs/architecture.md`](docs/architecture.md) for the full diagram and module boundaries:
- `routes/` handles HTTP validation & template rendering.
- `services/` encapsulates retrieval, routing, caching, LLM calls, offers, products, orders, and tickets.
- `database/` manages SQLite connections (`WAL` mode) and indexed `schema.sql`.
- `baseline.py` and `optimized.py` can be run independently from the CLI for benchmarking.

---

## 7. Folder Structure
```text
daily-brew/
├── app.py                     # Flask app factory & locale context
├── baseline.py                # Starter-compatible full-KB baseline
├── optimized.py               # CLI entry point for optimized Brew Buddy
├── requirements.txt
├── .env.example
├── .gitignore
├── AGENTS.md                  # AI instructions, constraints, conventions
├── AI_NOTES.md                # Genuine AI bugs caught & human decision log
├── README.md
├── ai-logs/                   # Session log export instructions & exports
├── kb/                        # 20 structured KB entries across 7 JSON files
├── config/                    # india.json, uae.json, offers.json, model_pricing.json
├── data/                      # orders.csv, tickets.csv, data/products/*.json
├── database/                  # db.py, schema.sql
├── routes/                    # product, chatbot, support, analytics blueprints
├── services/                  # llm, retrieval, routing, cache, chatbot, order, ticket, offer, product
├── scripts/                   # generate_data.py, initialize_db.py, benchmark_100k.py
├── eval/                      # questions.txt, expected.md, evaluate.py, judge.py, manual_scores.csv
├── templates/                 # base, index, product, chatbot, support, analytics, error
├── static/                    # css/styles.css, js/app.js, local SVG product images
├── tests/                     # 8 pytest modules (40 automated tests)
└── docs/                      # architecture.md, deployment.md, requirement_checklist.md, demo_script.md, interview_prep.md
```

---

## 8. Prerequisites
- Python 3.11+ (verified on Python 3.13.5)
- Git
- Free-tier or low-cost API key from [Google AI Studio (Gemini)](https://aistudio.google.com/apikey) or [Groq](https://console.groq.com/keys) *(only required for live LLM chat and running `eval/evaluate.py`)*

---

## 9. Installation Instructions (< 5 Minutes)
```powershell
cd daily-brew
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

---

## 10. Environment Variable Configuration
```powershell
copy .env.example .env             # macOS/Linux: cp .env.example .env
```
Edit `.env` locally (never commit `.env`) and set either:
- `LLM_PROVIDER=gemini` and `GEMINI_API_KEY=...` (default models: `gemini-3.5-flash` / `gemini-3.5-flash-lite`), **or**
- `LLM_PROVIDER=groq` and `GROQ_API_KEY=...` (default models: `llama-3.3-70b-versatile` / `llama-3.1-8b-instant`).

---

## 11. Database Initialization
```powershell
python scripts/initialize_db.py
```
Creates `database/daily_brew.db`, applies all indexes in `database/schema.sql`, and imports `data/orders.csv` (1,000 rows) and `data/tickets.csv` (40 rows) idempotently via `ON CONFLICT DO UPDATE`.

---

## 12. Application Execution Commands
```powershell
python app.py
```
Open:
- Storefront: `http://127.0.0.1:5000/`
- Product 1: `http://127.0.0.1:5000/products/classic-cold-brew`
- Product 2: `http://127.0.0.1:5000/products/hazelnut-cold-brew`
- Dubai Arabic RTL Demo: `http://127.0.0.1:5000/products/classic-cold-brew?country=uae&lang=ar`
- Brew Buddy Chat: `http://127.0.0.1:5000/chat`
- Support Dashboard: `http://127.0.0.1:5000/support`
- AI Performance Dashboard: `http://127.0.0.1:5000/analytics`

---

## 13. Baseline Execution Instructions
```powershell
python baseline.py
```
Runs all 15 questions in `eval/questions.txt` with the full KB included in every prompt and saves actual token counts, latency, and answers to `results_baseline.json`.

---

## 14. Optimized Chatbot Execution Instructions
```powershell
python optimized.py
```
Runs the 15 questions with a **cold cache** by default and writes `results_optimized.json`. Pass `--use-cache` to enable SQLite caching or `--country uae` to test Dubai configuration.

---

## 15. Benchmark Execution Instructions
```powershell
python eval/evaluate.py
```
Runs `baseline.py` and cold-cache `optimized.py` on the exact same 15 questions, plus a separate 10-query repeated-question caching experiment, and updates `eval/benchmark_summary.json`. (Run `python eval/evaluate.py --dry-run` to reset to pending without API calls.)

---

## 16. Actual Performance Comparison Table
Measured on **2026-12-12** across all 15 questions in `eval/questions.txt` using **Google Gemini** (`gemini-3-flash-preview` for Baseline & Optimized large tier; `gemini-3.5-flash-lite` for Optimized small tier; `1 USD = ₹92.50`; `0` failed API calls):

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers out of 15 |
|---|---|---|---|---|---|
| Baseline | 3111.47 | 354.0 | ₹242.14 | 3.35 | 14 |
| Optimized | 503.07 | 142.47 | ₹54.29 | 2.16 | 15 |

- **Total Token Reduction (Cold Cache):** **81.37%** (`51,982` baseline total tokens vs. `9,683` optimized total tokens)
- **Total Cost Reduction (Cold Cache):** **77.58%** (`₹242.14` vs. `₹54.29` per 1,000 questions)
- **Model Usage (Optimized Cold Run):** `gemini-3.5-flash-lite` (`10`), `gemini-3-flash-preview` (`4`), `rule-based` (`1` skipped LLM call with `0` tokens)
- **Separate Repeated-Question Cache Experiment (10 queries: 5 cold + 5 warm):** `5/5` repeat cache hits, `284.1` avg input tokens, `24.4` avg output tokens, **₹13.53** per 1,000 queries, `1.29 s` avg latency.
- **Total Live Spend:** `₹3.63` (Baseline) + `₹0.81` (Optimized) + `₹0.14` (Cache Experiment) + `₹0.53` (Judge) = **₹5.11** (well under the ₹200 budget).

---

## 17. Cost Calculation Formula
$$\text{Cost (USD)} = \frac{\text{Input Tokens} \times \text{Input Price per 1M} + \text{Output Tokens} \times \text{Output Price per 1M}}{1{,}000{,}000}$$

$$\text{Est. Cost per 1,000 Qs (₹)} = \frac{\sum \text{Cost (USD)}}{N_{\text{questions}}} \times 1{,}000 \times \text{USD\_TO\_INR}$$

$$\text{Cost Reduction (\%)} = \frac{\text{Baseline Cost} - \text{Optimized Cost}}{\text{Baseline Cost}} \times 100$$

---

## 18. Model Pricing Sources (Verified 2026-12-12)
Stored in `config/model_pricing.json` using exchange rate **1 USD = ₹92.50** (2026-12-12):
- **Gemini 3 Flash Preview (Large):** \$0.50 / 1M input tokens, \$3.00 / 1M output tokens ([ai.google.dev/gemini-api/docs/pricing](https://ai.google.dev/gemini-api/docs/pricing))
- **Gemini 3.5 Flash-Lite (Small):** \$0.30 / 1M input tokens, \$2.50 / 1M output tokens ([ai.google.dev/gemini-api/docs/pricing](https://ai.google.dev/gemini-api/docs/pricing))
- **Gemini 3.5 Flash / 2.5 Flash (Alternate Configs):** Documented in `config/model_pricing.json`
- **Groq Llama 3.3 70B Versatile (Large):** \$0.59 / 1M input tokens, \$0.79 / 1M output tokens ([groq.com/pricing](https://groq.com/pricing))
- **Groq Llama 3.1 8B Instant (Small):** \$0.05 / 1M input tokens, \$0.08 / 1M output tokens ([groq.com/pricing](https://groq.com/pricing))

---

## 19. Answer-Quality Evaluation
- **Manual Evaluation (Primary — [`eval/manual_scores.csv`](eval/manual_scores.csv)):** **Baseline `14/15` (`93.3%`) vs. Optimized `15/15` (`100.0%`)**. Baseline missed Q3 (*"Who won the IPL last season?"*) by offering coffee support handover for an unrelated sports query, whereas Optimized politely declined and stated its Daily Brew scope.
- **LLM-as-a-Judge (Bonus — `python eval/judge.py` -> [`eval/judge_results.json`](eval/judge_results.json)):** **Baseline `14/15` vs. Optimized `15/15`**, confirming exact agreement with manual scoring. **Separate Judge Cost:** `8,164` input + `1,322` output tokens on `gemini-3.5-flash-lite` = **₹0.5323**.

---

## 20. Optimization Techniques & Rationale
1. **BM25 RAG (`services/retrieval_service.py`):** Avoids vector DB overhead for a 20-entry KB while cutting prompt context from 20 entries (~9,541 chars) to top <= 3 entries above `min_score=2.0`.
2. **Model Routing (`services/routing_service.py`):** Uses cheaper small models for simple single-intent FAQs while reserving the large model for medical, angry, multi-intent, and fallback queries.
3. **Skip LLM Calls:** Straightforward order-status questions (`"Where is my order?"`) bypass the LLM completely (`0` tokens, deterministic support handoff).
4. **SQLite Answer Cache (`services/cache_service.py`):** Persists normalized, non-medical, non-personal responses across restarts with TTL and KB-version invalidation.

---

## 21. SQLite Database Design
Schema defined in [`database/schema.sql`](database/schema.sql):
- `orders` (`order_id` PK, `customer_phone`, `customer_name`, `created_at`, `shipped_at`, `status`, `courier`, `awb`, `pincode`, `items`, `total`)
- `tickets` (`ticket_id` PK, `customer_phone`, `created_at`, `channel`, `message`, `status`)
- `answer_cache` (`cache_key` PK, `normalized_question`, `country`, `kb_version`, `model_name`, `answer`, `retrieved_ids`, `route_reason`, `hit_count`, `created_at`, `expires_at`)

Indexes created:
- `idx_orders_customer_phone`, `idx_orders_awb`, `idx_orders_created_at`
- Composite `idx_orders_phone_created (customer_phone, created_at DESC)` — serves newest-first customer history in one B-tree range scan without sorting.
- Composite `idx_orders_status_shipped (status, shipped_at)` — accelerates `> 7 days` delayed shipment queries.
- `idx_tickets_customer_phone`, `idx_tickets_status`, composite `idx_tickets_phone_status (customer_phone, status)`.

---

## 22. Search Scalability for 100,000 Orders (1 Lakh)
Yes, search remains sub-millisecond at 100,000 orders because SQLite uses **B-tree indexes** ($O(\log N)$ lookups vs. $O(N)$ full table scans), and the composite index `(customer_phone, created_at DESC)` eliminates runtime sorting.
Measured locally via `python scripts/benchmark_100k.py`:
- **100,000 synthetic orders inserted:** `1.952 s`
- **Avg phone lookup + newest-first history (200 queries):** `0.1111 ms`
- **Avg Order ID lookup (200 queries):** `0.0885 ms`
- **`EXPLAIN QUERY PLAN` (customer history):** `SEARCH orders USING INDEX idx_orders_phone_created (customer_phone=?)`
- **`EXPLAIN QUERY PLAN` (delayed shipments):** `SEARCH orders USING INDEX idx_orders_status_shipped (status=? AND shipped_at<?)`

**When to migrate to PostgreSQL:** When concurrent multi-worker writes increase (SQLite allows one writer at a time), when multi-instance horizontal web scaling is required, or when orders exceed several million rows requiring partitioned tables and keyset pagination.

---

## 23. Dubai Expansion Strategy
Rather than duplicating templates or KB files:
- Country-specific pricing, currency (`INR`/`AED`), delivery timelines, support hours, and UI translations (`en`, `hinglish`, `ar` with `dir="rtl"`) live in `config/india.json` and `config/uae.json`.
- `services/product_service.py` overlays regional prices onto shared product JSONs in `data/products/`.
- `services/offer_service.py` filters `config/offers.json` by active country and timezone-aware dates.
- `services/retrieval_service.py` applies a 1.15x boost to UAE-relevant KB entries when `country="uae"` while keeping core brewing/storage/safety entries shared.

---

## 24. Safe Deployment & Rollback Strategy
Detailed in [`docs/deployment.md`](docs/deployment.md): feature-branch Git workflow, JSON schema & offer date validation, staging preview across 375px/768px/1280px viewports, gradual rollout via `enabled` flags in `config/offers.json`, post-release error monitoring, and <10-second offer kill-switch / Git tag rollback.

---

## 25. Testing Instructions & Actual Results
```powershell
pytest -v
```
**Actual Observed Result:**
- **`40 passed in 1.32s`** (`0` failed, `0` skipped, `0` `ResourceWarning`s, **`82%`** total coverage across 8 test modules using mocked LLM responses for unit tests).
- **Live Gemini API Verification:** `15/15` Baseline + `15/15` Optimized + `10/10` Cache Experiment + `30/30` LLM Judge calls completed with `0` errors.
- **Browser QA (Desktop 1280×800, Tablet 768×1024 & Mobile 375×812):** Verified `/`, `/products/classic-cold-brew`, `/products/hazelnut-cold-brew?country=uae&lang=ar` (RTL + AED + `DUBAI20`), `/chat`, `/support?q=DB10231`, and `/analytics`, with `0` horizontal overflow at `375px` and `768px`.

---

## 26. Screenshots & Demo Material
- Live verification screenshots captured during browser QA are stored in the conversation evidence folder; before final submission, run the app locally and save clean screenshots of `/`, `/chat`, `/support`, and `/analytics` (after running `eval/evaluate.py`) into `docs/screenshots/` if desired.
- See [`docs/demo_script.md`](docs/demo_script.md) for the 5-minute video walkthrough script and [`docs/interview_prep.md`](docs/interview_prep.md) for interview Q&A and live-coding drills.

---

## 27. Known Limitations
- **Support Dashboard Authentication:** `/support` is intentionally unprotected for local demonstration and explicitly displays a warning banner; production deployment requires SSO/auth middleware.
- **Free-Tier Gemini RPM / RPD Quotas:** Google AI Studio free-tier flash models enforce per-minute (~5 RPM) and per-day (20 RPD on some models) limits; `eval/evaluate.py` includes `--delay 13` pacing and 429 retry logic.
- **Arabic Localization Scope:** UI chrome, product title/subtitle, offer banner, and chatbot prompts translate to Arabic RTL; deep product paragraphs/FAQs currently fall back to English until translated fields are added to `data/products/*.json`.

---

## 28. What I Would Improve With Another Week
1. Run cross-provider benchmarks against Groq tiers (`llama-3.3-70b-versatile` & `llama-3.1-8b-instant`) and expand the evaluation set from 15 to 50+ multi-turn queries including Arabic RTL.
2. Add Flask-Login / RBAC authentication and an endpoint to mark tickets `resolved` or log sent replies in SQLite.
3. Add live courier webhook/status sync and automated CI checks (`pytest` + JSON schema validation + `ruff`) on GitHub Actions.
4. Expand Arabic translations for product ingredients/FAQs and add unit tests using Playwright in CI for automated 375px layout regression checks.

---

## 29. AI Usage Documentation
- [`AGENTS.md`](AGENTS.md) — Rules, constraints, stack, and run instructions provided to the AI coding assistant.
- [`AI_NOTES.md`](AI_NOTES.md) — 3 genuine AI mistakes caught & fixed during implementation plus 1 override decision against the AI's suggestion.
- [`ai-logs/`](ai-logs/README.md) — Folder and instructions for exporting the genuine AI session transcript before submission.

---

## 30. Submission Checklist
1. Export your AI conversation transcript(s) into `ai-logs/` (ensuring zero secrets are included).
2. Verify `.env` is excluded (never commit `.env` or share API keys) and push to GitHub (`git remote add origin ... && git push -u origin main`).
3. Share the GitHub repository link alongside your ≤5-minute screen recording.
=======
# daily-brew
AI-Powered Daily Brew – Smart Coffee Ordering and Customer Support Application
>>>>>>> 05949d6118e5ff41521f8636633ad544b9ee5673
