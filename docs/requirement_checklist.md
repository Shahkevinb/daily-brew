# Daily Brew Assignment — Requirement Traceability Checklist

Audited in `E:\kevin\daily-brew` on 2026-12-12.

## 1. Repository & Process Deliverables (Mandatory)
- [x] `AGENTS.md` at project root (`PASS`)
- [x] `.env.example` and `.gitignore` protecting secrets (`PASS`)
- [ ] `/ai-logs` genuine session transcript (`BLOCKED` — folder & export guide ready; export transcript at session end)
- [ ] `AI_NOTES.md` (`PARTIAL` — 3 genuine AI bugs documented; 1 candidate decision pending your input)
- [x] `README.md` (`PASS` — setup, cost formula, scalability, deployment, and live Section 16 benchmark table complete)
- [x] Git milestone commit history (`PASS`)
- [x] 5-minute walkthrough script `docs/demo_script.md` (`PASS`; video recording pending candidate capture)

## 2. Part B — Brew Buddy AI Assistant (Mandatory + Bonuses)
- [x] `/kb` preserving all 5 original entries (`kb-001`..`kb-005`) + 15 realistic entries = 20 total (`PASS`)
- [x] `baseline.py` preserving starter code & full KB prompt (`PASS`)
- [x] `optimized.py` + `services/` implementing all 4 bonus optimizations (`PASS`):
  - [x] BM25 RAG with top 2–3 entries, `min_score=2.0`, Hinglish & Arabic expansion
  - [x] Model routing (`small` vs `large`, env-configurable)
  - [x] Order-status LLM skip (`0` tokens, avoids policy/multi-intent/angry false skips)
  - [x] SQLite answer cache with TTL, versioning, and medical/personal exclusions
- [x] Brew Buddy web UI (`templates/chatbot.html`) with bubbles, history, spinner, suggested questions, clear button, EN/Hinglish/AR (`PASS`)
- [x] `eval/questions.txt` (15 questions) & `eval/expected.md` (`PASS`)
- [x] Live benchmark `python eval/evaluate.py` (`PASS` — `81.37%` token reduction, `77.58%` cost reduction, `0` errors)
- [x] Manual scoring `eval/manual_scores.csv` (`PASS` — Baseline `14/15` vs. Optimized `15/15`)
- [x] LLM-as-a-judge bonus `eval/judge.py` (`PASS` — Baseline `14/15` vs. Optimized `15/15`, separate cost `₹0.5323`)
- [x] Dubai expansion bonus (`config/india.json`, `config/uae.json`, AED, delivery SLAs, Arabic RTL) (`PASS`)

## 3. Part A — Product Website & Dynamic Offer Banner
- [x] Classic Cold Brew (`₹540` / MRP `₹600`) & Hazelnut Cold Brew (`₹599` / MRP `₹660`) JSON-driven via single `templates/product.html` (`PASS`)
- [x] 3 benefits, ingredients, how to serve, 4 FAQs, reviews block, local SVGs, product switcher (`PASS`)
- [x] Dynamic offer banner `config/offers.json` (active, expired, upcoming, disabled, country-aware) (`PASS`)
- [x] Verified mobile `375×812`, tablet `768×1024`, desktop `1280×800` with `0` overflow (`PASS`)
- [x] Safe deployment & rollback bonus `docs/deployment.md` (`PASS`)

## 4. Part C — Customer Support & Order Tracking Dashboard
- [x] `data/orders.csv` (1,000 rows preserving `DB10231`–`DB10234`) & `data/tickets.csv` (40 rows preserving `T501`–`T502`) (`PASS`)
- [x] SQLite database bonus with verified `EXPLAIN QUERY PLAN` index usage & idempotent import (`PASS`)
- [x] Phone / Order ID / AWB search returning newest-first customer order history (`PASS`)
- [x] Editable deterministic suggested replies for packed, shipped, delayed, delivered, returned, and missing (`PASS`)
- [x] `> 7 days` delayed shipment & `> 1 open ticket` warning flags + 7-day boundary tests (`PASS`)
- [x] Support dashboard UI (`templates/support.html`) with KPI cards, pagination, local-demo banner (`PASS`)
- [x] 100,000-order scalability explanation + measured `scripts/benchmark_100k.py` (`PASS`)

## 5. Additional Enhancements & Verification
- [x] AI Performance Evaluation Dashboard `templates/analytics.html` (`PASS`)
- [x] Security audit (parameterized SQL, XSS escaping, `/api/chat` rate limit, secret scan) (`PASS`)
- [x] `pytest -v -W error::ResourceWarning --cov=.` (`40 passed`, `0 warnings`, `82%` coverage) (`PASS`)
- [x] Technical interview prep `docs/interview_prep.md` & `FINAL_AUDIT_REPORT.md` (`PASS`)
