# Daily Brew Assignment — Requirement Checklist

Audit of every mandatory, optional, and bonus requirement from the original PDF and Master Prompt.

## 1. Repository & Process Deliverables
- [x] `AGENTS.md` at project root
- [x] `/ai-logs` directory with genuine session export instructions (ready for final conversation export)
- [x] `AI_NOTES.md` with 3 genuine AI bugs/suboptimalities caught & fixed + decision log slot for candidate review
- [x] `README.md` (5-min setup, results table, cost formula, scalability, Dubai expansion, deployment, improvements)
- [x] `.env.example` and `.gitignore` (no API keys committed)
- [x] Git repository with clean milestone commits
- [x] 5-minute video walkthrough script (`docs/demo_script.md`)
- [x] Technical interview prep & live-coding exercises (`docs/interview_prep.md`)

## 2. Part B — Brew Buddy AI Assistant (Mandatory)
- [x] `/kb` directory preserving original 5 entries (`kb-001` to `kb-005`) verbatim
- [x] 15 additional realistic fictional KB entries (total = 20 entries) covering all requested topics
- [x] `baseline.py` preserving starter code, full-KB prompt, large model, real token/latency tracking, `results_baseline.json`
- [x] `optimized.py` + `services/` implementing all 4 optimizations:
  - [x] A. BM25 RAG (top 2-3 entries, min relevance threshold `2.0`, Hinglish/Arabic support, persistent safety prompt)
  - [x] B. Model Routing (small model for simple queries, large model for complex/medical/angry queries, env-configurable)
  - [x] C. Skip LLM Calls (deterministic rule-based response for eligible order-status queries; avoids multi-intent / policy / angry false positives)
  - [x] D. Answer Caching (persistent SQLite cache, normalized key + country + language + KB version + model, TTL, excludes medical & customer-specific queries)
- [x] Brew Buddy UI (`templates/chatbot.html`) with bubbles, history, loading indicator, suggested questions, clear button, mobile responsiveness, English/Hinglish/Arabic (RTL), country selector (India/UAE)
- [x] `eval/questions.txt` (exactly 15 questions: 2 medical, 1 off-topic, 1 angry, 2 Hinglish, 1 unanswerable, 8 normal)
- [x] `eval/expected.md` (1-line expected answer criteria for all 15 questions)
- [x] `eval/evaluate.py` (cold-cache baseline vs. optimized benchmark, repeated-question cache experiment, real token/cost/latency metrics, failure tracking)
- [x] Manual evaluation template (`eval/manual_scores.csv`) + LLM-as-a-judge bonus (`eval/judge.py`)
- [x] Dubai Expansion Bonus (`config/india.json`, `config/uae.json` with INR/AED, pricing, delivery, offers, support, EN/Hinglish/AR + RTL)
- [ ] Live API benchmark run (blocked only by missing local `GEMINI_API_KEY` / `GROQ_API_KEY`; runner implemented and tested with mocks)

## 3. Part A — Product Website & Dynamic Offer Banner
- [x] Product 1: Daily Brew Classic Cold Brew (200 ml x 6 pack, ₹540, MRP ₹600, 3 benefits, ingredients, how to serve, 4 FAQs, reviews block)
- [x] Product 2: Daily Brew Hazelnut Cold Brew (fictional pricing/details)
- [x] JSON-driven reusable template (`templates/product.html` rendering both `data/products/classic-cold-brew.json` and `data/products/hazelnut-cold-brew.json`)
- [x] Dynamic offer banner (`config/offers.json`) auto-showing/hiding by date range, enabled flag, and selected country
- [x] Coffee-inspired responsive UI verified at 375px mobile and 1280px desktop widths with local SVG product artwork
- [x] Safe Deployment Bonus (`docs/deployment.md`)

## 4. Part C — Customer Support & Order Tracking Dashboard
- [x] `data/orders.csv` preserving original 4 sample rows + 996 seeded synthetic orders (`scripts/generate_data.py`), including `shipped_at`
- [x] `data/tickets.csv` preserving original 2 sample rows + 38 synthetic tickets including 5 multi-open-ticket customers
- [x] SQLite database (`database/schema.sql`, `database/db.py`, `scripts/initialize_db.py`) with B-tree and composite indexes & idempotent CSV import
- [x] Search by customer phone, order ID, or AWB returning all orders for that customer newest-first
- [x] Editable deterministic suggested replies per open ticket based on latest order status (packed, shipped, delivered, returned, delayed, missing) + copy button
- [x] Warning flags: shipped > 7 days ago and not delivered (using `shipped_at`), and customers with > 1 open ticket
- [x] Support dashboard UI (`templates/support.html`) with KPI cards, search, flags, pagination, empty states, local-demo disclaimer
- [x] 100,000-order scalability explanation + measured `scripts/benchmark_100k.py` timings & `EXPLAIN QUERY PLAN`

## 5. Additional Module & Testing
- [x] AI Performance Dashboard (`templates/analytics.html`) with Chart.js reading real JSON benchmark outputs or showing "Evaluation pending"
- [x] Comprehensive `pytest` suite (`tests/`) — 33/33 automated tests passing
- [x] Mobile (375px) and desktop (1280px) browser verification completed
- [x] Final audit against PDF & README completion
