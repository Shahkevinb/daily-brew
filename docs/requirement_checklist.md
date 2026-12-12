# Daily Brew Assignment — Requirement Checklist

Audit of every mandatory, optional, and bonus requirement from the original PDF and Master Prompt.

## 1. Repository & Process Deliverables
- [ ] `AGENTS.md` at project root
- [ ] `/ai-logs` directory with genuine session export / instructions
- [ ] `AI_NOTES.md` with 3 genuine AI mistakes/suboptimalities + 1 human decision against AI recommendation
- [ ] `README.md` (5-min setup, results table, cost formula, scalability, Dubai expansion, deployment, screenshots, improvements)
- [ ] `.env.example` and `.gitignore` (no API keys committed)
- [ ] Git repository with clean milestone commits
- [ ] 5-minute video walkthrough script (`docs/demo_script.md`)
- [ ] Technical interview prep & live-coding exercises (`docs/interview_prep.md`)

## 2. Part B — Brew Buddy AI Assistant (Mandatory)
- [ ] `/kb` directory preserving original 5 entries (`kb-001` to `kb-005`) verbatim
- [ ] 15 additional realistic fictional KB entries (total = 20 entries) covering all requested topics
- [ ] `baseline.py` preserving starter code, full-KB prompt, large model, real token/latency tracking, `results_baseline.json`
- [ ] `optimized.py` + `services/` implementing all 4 optimizations:
  - [ ] A. BM25 RAG (top 2-3 entries, min relevance threshold, Hinglish support, persistent safety prompt)
  - [ ] B. Model Routing (small model for simple queries, large model for complex/multi-entry queries, env-configurable)
  - [ ] C. Skip LLM Calls (deterministic rule-based response for eligible order-status queries; avoids multi-intent / policy false positives)
  - [ ] D. Answer Caching (persistent SQLite cache, normalized key + country + KB version + model, TTL, excludes medical & customer-specific queries)
- [ ] Brew Buddy UI (`templates/chatbot.html`) with bubbles, history, loading indicator, suggested questions, clear button, mobile responsiveness, English/Hinglish/Arabic (RTL), country selector (India/UAE)
- [ ] `eval/questions.txt` (exactly 15 questions: 2 medical, 1 off-topic, 1 angry, 2 Hinglish, 1 unanswerable, 8 normal)
- [ ] `eval/expected.md` (1-line expected answer criteria for all 15 questions)
- [ ] `eval/evaluate.py` (cold-cache baseline vs. optimized benchmark, repeated-question cache experiment, real token/cost/latency metrics, failure tracking)
- [ ] Manual evaluation template (`eval/manual_scores.csv`) + LLM-as-a-judge bonus (`eval/judge.py`)
- [ ] Dubai Expansion Bonus (`config/india.json`, `config/uae.json` with INR/AED, pricing, delivery, offers, support, EN/Hinglish/AR + RTL)

## 3. Part A — Product Website & Dynamic Offer Banner
- [ ] Product 1: Daily Brew Classic Cold Brew (200 ml x 6 pack, ₹540, MRP ₹600, 3 benefits, ingredients, how to serve, 4 FAQs, reviews block)
- [ ] Product 2: Daily Brew Hazelnut Cold Brew (fictional pricing/details)
- [ ] JSON-driven reusable template (`templates/product.html` rendering both `data/products/classic-cold-brew.json` and `data/products/hazelnut-cold-brew.json`)
- [ ] Dynamic offer banner (`config/offers.json`) auto-showing/hiding by date range, enabled flag, and selected country
- [ ] Coffee-inspired responsive UI working at 375px mobile, tablet, and desktop widths with local product artwork
- [ ] Safe Deployment Bonus (`docs/deployment.md`)

## 4. Part C — Customer Support & Order Tracking Dashboard
- [ ] `data/orders.csv` preserving original 4 sample rows + ~1,000 seeded synthetic orders (`scripts/generate_data.py`), including `shipped_at`
- [ ] `data/tickets.csv` preserving original 2 sample rows + synthetic tickets including multi-open-ticket customers
- [ ] SQLite database (`database/schema.sql`, `database/db.py`, `scripts/initialize_db.py`) with B-tree and composite indexes & idempotent CSV import
- [ ] Search by customer phone, order ID, or AWB returning all orders for that customer newest-first
- [ ] Editable deterministic suggested replies per open ticket based on latest order status (packed, shipped, delivered, returned, delayed, missing) + copy button
- [ ] Warning flags: shipped > 7 days ago and not delivered (using `shipped_at`), and customers with > 1 open ticket
- [ ] Support dashboard UI (`templates/support.html`) with KPI cards, search, flags, pagination, empty states, local-demo disclaimer
- [ ] 100,000-order scalability explanation (plus optional benchmark script)

## 5. Additional Module & Testing
- [ ] AI Performance Dashboard (`templates/analytics.html`) with Chart.js reading real JSON benchmark outputs or showing "Evaluation pending"
- [ ] Comprehensive `pytest` suite (`tests/`) covering all units, edge cases, boundaries, and Flask routes
- [ ] Mobile (375px) and desktop browser verification
- [ ] Final audit against PDF & README completion
