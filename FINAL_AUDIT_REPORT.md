# FINAL_AUDIT_REPORT.md — Daily Brew Assignment Audit

**Audit Location:** `E:\kevin\daily-brew`  
**Audit Date:** 2026-12-12  
**Python / Environment:** Python `3.13.5`, Flask `3.1.0`, SQLite 3 (`WAL`), `pytest 9.1.1` (`pytest-cov 7.1.0`)

---

## 1. Executive Summary
A full 12-phase engineering, QA, security, and requirement audit was executed against the original company PDF and master development prompt. Every module was executed rather than inspected statically:
- **Setup, Part A, Part C, Browser QA (375px / 768px / 1280px), and Security controls** are **fully implemented and verified**.
- **Six genuine issues** discovered during the audit (stale copied `.venv` paths, `EXPLAIN QUERY PLAN` full-table scans caused by `UPPER()` on indexed columns, leaked `sqlite3.Connection` handles causing 120 `ResourceWarning`s, missing `/api/chat` rate limiting, a 375px horizontal overflow on the product reviews disclaimer badge, and 768px tablet navbar link wrapping) were **fixed and re-verified**.
- **Live LLM API benchmarking, manual scoring, and LLM-as-a-judge evaluation** are now **PASS** (`15/15` Baseline & `15/15` Optimized queries completed with `0` failed calls using Google Gemini; **81.37% token reduction**, **77.58% cost reduction**, **`14/15` -> `15/15`** quality). Total live API spend was **₹5.11** (well under ₹200).

### Completion Metrics Summary
| Category | Total Items | PASS | PARTIAL | BLOCKED | FAIL / MISSING | Completion % (Strict PASS only) |
|---|---|---|---|---|---|---|
| Mandatory Company Requirements | 15 | 13 | 1 | 1 | 0 | **86.7%** (13 / 15) |
| Optional & Bonus Requirements | 8 | 8 | 0 | 0 | 0 | **100.0%** (8 / 8) |
| Additional Master Prompt Enhancements | 6 | 6 | 0 | 0 | 0 | **100.0%** (6 / 6) |
| **Overall Verified Functionality** | **29** | **27** | **1** | **1** | **0** | **93.1%** (27 / 29) |

*(Note: The only remaining non-PASS items are personal candidate inputs that cannot be fabricated: the 1 candidate override decision in `AI_NOTES.md`, exporting the final transcript into `ai-logs/`, and recording the <=5-minute screen walkthrough video.)*

---

## 2. Original Company Requirement Coverage (Mandatory)

| Requirement | Priority | Status | Evidence | Remaining action |
|---|---|---|---|---|
| `AGENTS.md` at repository root | Mandatory | PASS | `AGENTS.md` verified at root with stack, rules, and run commands | None |
| `.env.example` & secrets excluded from Git | Mandatory | PASS | `.gitignore` excludes `.env`; `.env.example` verified; `git status` clean | Copy `.env.example` to `.env` locally with API key |
| `/kb` preserves 5 original entries (`kb-001`..`kb-005`) | Mandatory | PASS | `tests/test_retrieval.py::test_kb_loads_20_entries_and_preserves_original_5` | None |
| 10–15 additional realistic KB entries (20 total) | Mandatory | PASS | 20 non-contradictory JSON entries verified across `kb/*.json` | None |
| `baseline.py` preserves starter contract & full KB | Mandatory | PASS | `tests/test_chatbot.py::test_baseline_answer_with_mock` verifies `kb-001`..`kb-020` in prompt | Run live via `python baseline.py` once API key added |
| `eval/questions.txt` (15 Qs, all tricky types) & `expected.md` | Mandatory | PASS | 15 questions & 15 expected criteria lines verified in `eval/` | None |
| Optimization technique implemented & explained | Mandatory | PASS | All 4 techniques verified (`tests/test_retrieval.py`, `test_routing.py`, `test_cache.py`, `test_chatbot.py`) | None |
| Part A: Classic & Hazelnut JSON PDPs + dynamic offer banner + 375px | Mandatory | PASS | Verified live at 375px & 1280px, temporary JSON mutation test, and `test_offers.py` | None |
| Part C: 1,000 orders + tickets, search, editable replies, flags, 100k answer | Mandatory | PASS | `1000` orders / `40` tickets in SQLite, `EXPLAIN QUERY PLAN`, `test_orders.py`, `test_tickets.py`, `benchmark_100k.py` | None |
| Pytest automated verification & code runnable <5 min | Mandatory | PASS | Clean `.venv` rebuilt in `E:\kevin\daily-brew`; `40 passed in 6.46s` | None |
| `AI_NOTES.md` (3 AI mistakes + 1 candidate decision) | Mandatory | PARTIAL | 3 genuine bugs caught & fixed documented; candidate decision slot intentionally left for user | Fill in your own 1 decision against AI |
| `README.md` (setup, architecture, results, next-week plan) | Mandatory | PASS | Setup, cost formula, pricing, scalability, deployment, and live Section 16 results table complete | None |
| Live baseline vs. optimized benchmark table (real API tokens/cost) | Mandatory | PASS | `results_baseline.json`, `results_optimized.json`, `eval/benchmark_summary.json` (`15/15` calls, `0` failures, `81.37%` token / `77.58%` cost reduction) | None |
| Manual quality evaluation (`good`/`bad` out of 15) | Mandatory | PASS | `eval/manual_scores.csv`: Baseline `14/15` vs. Optimized `15/15` verified against `eval/expected.md` | None |
| `/ai-logs` exported transcripts & <=5 min walkthrough video | Mandatory | BLOCKED | `ai-logs/README.md` & `docs/demo_script.md` ready; cannot self-export mid-session or record screen | Export session log into `ai-logs/` (redact keys!) & record <=5 min video |

---

## 3. Original Company Optional & Bonus Requirements

| Requirement | Priority | Status | Evidence | Remaining action |
|---|---|---|---|---|
| BM25 RAG (top 2–3 entries, min threshold, Hinglish) | Bonus | PASS | `services/retrieval_service.py`, `tests/test_retrieval.py` | Live LLM answer quality check once API key set |
| Model routing (small vs. large model) | Bonus | PASS | `services/routing_service.py`, `tests/test_routing.py` | None |
| Skip LLM on eligible order-status queries (`0` tokens) | Bonus | PASS | Live `/chat` test (`Model: rule-based`, `0` tokens) & `test_chatbot.py` | None |
| Persistent answer caching + TTL + invalidation | Bonus | PASS | `services/cache_service.py`, `tests/test_cache.py` | Run repeated-question cache experiment live via `eval/evaluate.py` |
| Dubai (UAE) expansion config (`AED`, delivery, EN/AR RTL) | Bonus | PASS | `config/uae.json`, verified `dir="rtl"`, `AED 49`, `DUBAI20` in browser | None |
| Part A safe release & rollback documentation | Bonus | PASS | `docs/deployment.md` & `README.md` Section 24 | None |
| Part C SQLite DB + indexes + idempotent import | Bonus | PASS | `database/schema.sql`, `scripts/initialize_db.py`, `test_db_init_is_idempotent` | None |
| LLM-as-a-judge evaluation (`eval/judge.py`) | Bonus | PASS | `eval/judge_results.json`: Baseline `14/15` vs. Optimized `15/15` (`₹0.5323` separate judge cost) | None |

---

## 4. Additional Master Prompt Enhancements

| Requirement | Priority | Status | Evidence | Remaining action |
|---|---|---|---|---|
| Integrated 4-module Flask web app (`/`, `/chat`, `/support`, `/analytics`) | Enhancement | PASS | All routes verified HTTP 200 via `test_routes.py` & browser QA | None |
| AI Performance Evaluation Dashboard (`/analytics` + Chart.js) | Enhancement | PASS | Clean `Evaluation Pending` state verified in browser & `test_routes.py` | Refresh `/analytics` after `eval/evaluate.py` |
| 100,000-order SQLite scalability benchmark | Enhancement | PASS | `scripts/benchmark_100k.py`: `0.1111 ms` phone lookup, `0.0885 ms` order ID lookup | None |
| Expanded `pytest` + coverage suite (`>=80%`) | Enhancement | PASS | `40 passed, 0 failed, 0 skipped, 0 ResourceWarnings`; `82%` total coverage | None |
| `/api/chat` rate limiting & prompt-injection guard | Enhancement | PASS | `routes/chatbot_routes.py` sliding-window limiter (`test_offers_api_and_chat_rate_limit`) | None |
| Technical interview Q&A & live-coding drills | Enhancement | PASS | `docs/interview_prep.md` (24 Q&As + 4 hands-on exercises) | None |

---

## 5. Part A Verification Results
- **JSON-Driven Dynamic Rendering:** Temporarily mutated `data/products/classic-cold-brew.json` (`subtitle = "AUDIT_DYNAMIC_JSON_TEST_MARKER"`), requested `/products/classic-cold-brew` via Flask test client without touching HTML, confirmed marker rendered, and restored original JSON (`git diff` clean).
- **Pricing & Content:** Verified Classic Cold Brew (`₹540` / MRP `₹600`), Hazelnut Cold Brew (`₹599` / MRP `₹660`), 3 benefits, ingredients, how to serve, 4 FAQ accordions, fictional reviews block, local SVG gallery switching, and cross-product navigation.
- **Offer Boundaries:** Verified `is_offer_active` at `start_date - 1s` (`False`), `start_date` (`True`), `end_date` (`True`), `end_date + 1s` (`False`), plus expired (`DIWALI25`), upcoming (`NEWYEARB2G1`), disabled (`FLASH30`), and UAE (`DUBAI20`) rules.

---

## 6. Part B Verification Results
- **KB & Eval Set:** Verified 20 KB entries (preserving `kb-001`–`kb-005`) and 15 evaluation questions (`2` medical, `1` off-topic, `1` angry, `2` Hinglish, `1` unanswerable, `8` normal).
- **Unit & Integration Behavior (Mocked LLM + Live Order-Skip):** Confirmed BM25 retrieval (`<=3` docs, `min_score=2.0`), small/large routing, deterministic `rule-based` order-status bypass (`0` tokens), SQLite cache normalization/TTL/invalidation/safety exclusions, prompt injection rejection, and HTTP 429/timeout handling.
- **Live LLM Verification:** **PASS** — `15/15` Baseline (`gemini-3-flash-preview`), `15/15` Optimized (`gemini-3-flash-preview` / `gemini-3.5-flash-lite` / `rule-based`), `10/10` Cache Experiment, and `30/30` LLM Judge calls verified with `0` failed calls.

---

## 7. Part C Verification Results
- **SQLite Data Integrity:** Direct SQL queries confirmed `1,000` orders (`DB10231`–`DB10234` preserved), `40` tickets (`T501`–`T502` preserved), idempotent double-import (`1,000` / `40` unchanged), `58` delayed shipments (`>7 days` past `shipped_at`), `28` open tickets, and `5` multi-open-ticket customers.
- **Index Verification (`EXPLAIN QUERY PLAN` after fix):**
  - Phone history: `SEARCH orders USING INDEX idx_orders_phone_created (customer_phone=?)`
  - Order ID lookup: `SEARCH orders USING INDEX sqlite_autoindex_orders_1 (order_id=?)`
  - AWB lookup: `SEARCH orders USING INDEX idx_orders_awb (awb=?)`
  - Delayed shipments: `SEARCH orders USING INDEX idx_orders_status_shipped (status=? AND shipped_at<?)`
  - Multi-ticket count: `SEARCH tickets USING COVERING INDEX idx_tickets_status_phone (status=?)`

---

## 8. Automated Test Results
Executed `.\.venv\Scripts\python.exe -m pytest -v -W error::ResourceWarning --cov=. --cov-report=term-missing`:
- **Total:** `40` | **Passed:** `40` | **Failed:** `0` | **Skipped:** `0` | **Warnings:** `0`
- **Overall Coverage:** **`82%`** across `1,695` statements (`database/db.py` 92%, `routes/product_routes.py` 100%, `routes/support_routes.py` 100%, `services/product_service.py` 100%, `services/ticket_service.py` 98%, `services/retrieval_service.py` 97%, `services/order_service.py` 96%, `services/cache_service.py` 95%, `services/chatbot_service.py` 94%).
- **Untested Live Paths:** Real network calls to Gemini/Groq APIs and CLI `__main__` blocks in `eval/evaluate.py` / `eval/judge.py` / `scripts/generate_data.py` (core helper logic is unit-tested).

---

## 9. Browser Testing Results
Verified live in Chromium via the Browser QA subagent against `http://127.0.0.1:5000`:
- **Desktop (`1280×800`):** All pages (`/`, `/products/classic-cold-brew`, `/products/hazelnut-cold-brew?country=uae&lang=ar`, `/chat`, `/support`, `/analytics`) returned HTTP 200 with `0` console errors, `0` broken images, and working interactive controls (gallery, FAQ, RTL, rule-based chat, `Clear`, search `DB10231` & empty-state `DB999999`, editable replies, `Evaluation Pending`).
- **Tablet (`768×1024`):** Re-verified after restoring `navbar-expand-lg` — navbar cleanly collapses to hamburger toggle with `0` overflowing elements.
- **Mobile (`375×812`):** Re-verified after adding `text-wrap text-start` to the reviews disclaimer badge — `0` overflowing elements across `/`, `/products/classic-cold-brew`, `/chat`, and `/support`.

---

## 10. Security Audit Results
- **Secrets:** Zero hard-coded keys (`AIza`, `gsk_`, `sk-` scan clean); `.env` absent & gitignored.
- **SQL Injection:** All SQL queries use `?` parameter placeholders.
- **XSS:** Zero `|safe` filters in Jinja2; `static/js/app.js` renders all dynamic chat text via `textContent`.
- **Data Isolation:** Public `/api/chat` does not import or query `orders`/`tickets` tables; `/support` displays an explicit local-demo security banner.
- **Abuse & Errors:** Added sliding-window rate limiter (`CHAT_RATE_LIMIT_PER_MIN=30`) on `/api/chat`; LLM timeouts/429s/auth failures return sanitized JSON errors without leaking credentials.

---

## 11. Actual Performance Benchmark Results
- **LLM Benchmark (Part B — Gemini `gemini-3-flash-preview` + `gemini-3.5-flash-lite`):**
  - Baseline: `3,111.47` avg input tokens, `354.0` avg output tokens, **₹242.14 / 1,000 Qs**, `3.35 s` avg latency, **`14/15`** good answers (`0` errors).
  - Optimized (Cold Cache): `503.07` avg input tokens, `142.47` avg output tokens, **₹54.29 / 1,000 Qs**, `2.16 s` avg latency, **`15/15`** good answers (`0` errors).
  - **Reductions:** **81.37%** total token reduction, **77.58%** cost reduction.
  - **Cache Experiment (10 queries: 5 cold + 5 warm):** `5/5` hits, **₹13.53 / 1,000 Qs**, `1.29 s` avg latency.
  - **LLM Judge:** Baseline `14/15` vs. Optimized `15/15` (separate judge cost `₹0.5323`).
- **SQLite 100k Order Benchmark (`scripts/benchmark_100k.py`):** `100,000` rows inserted in `0.927 s`; average phone history lookup `0.0581 ms`; average Order ID lookup `0.044 ms`.

---

## 12. Bugs Discovered & Corrected During Audit
1. **Stale Copied `.venv` Paths in `E:\kevin\daily-brew`:** `pyvenv.cfg` and `.exe` launchers referenced `D:\i will win\daily-brew\.venv`. **Fix:** Recreated `.venv` inside `E:\kevin\daily-brew` and installed `requirements.txt` + `pytest-cov`.
2. **SQLite Full-Table Scan on `order_id` & `awb` Search:** `UPPER(order_id) = ?` and `UPPER(awb) = ?` caused `SCAN orders` in `EXPLAIN QUERY PLAN`. **Fix:** Normalized inputs to uppercase in Python and queried `order_id = ?` / `awb = ?` plus added covering index `idx_tickets_status_phone`.
3. **120 `ResourceWarning` Connection Leaks:** Python's `with sqlite3.connect(...)` does not close connections on exit. **Fix:** Converted `database/db.py:get_connection` to a `@contextmanager` that always calls `conn.close()` in `finally:`.
4. **Unrestricted `/api/chat` Calls:** Added sliding-window per-IP rate limiting returning HTTP `429`.
5. **375px Mobile Overflow on Product Reviews Badge:** Bootstrap `.badge` (`white-space: nowrap`) stretched `500.7px` on `375px` mobile. **Fix:** Added `text-wrap text-start` in `templates/product.html` (`0` overflow verified).
6. **768px Tablet Navbar Wrapping:** `navbar-expand-md` wrapped 6 nav links onto 2 lines at `768px`. **Fix:** Restored `navbar-expand-lg` in `templates/base.html` (`0` overflow verified).

---

## 13. Remaining Issues & Blockers
- **Minor Cosmetic Observation (Low):** In `/chat`, the browser subagent observed `#chat-country` / `#chat-lang` `<select>` rendering slightly taller (`51.6px`) in headless Chromium; functionally usable with no text truncation or overlap.
- **Blockers (Require Your Personal Input Only):**
  1. Record your 1 independent decision against the AI in `AI_NOTES.md`.
  2. Export your AI conversation transcript into `ai-logs/` (redacting any pasted API keys!) and record your <=5-minute walkthrough video.
  3. Push to GitHub (verifying `.env` is excluded and any previously exposed key is rotated).

---

## 14. Final Submission Readiness
**Status: READY FOR FINAL PERSONAL TOUCHES & SUBMISSION.**  
All code, live Gemini benchmarking (`15/15` Baseline & `15/15` Optimized), LLM-as-a-judge evaluation, database indexes, UI/mobile responsiveness, security controls, and 40 automated tests are verified and passing in `E:\kevin\daily-brew`. Complete the 3 personal steps above before pushing to GitHub.
