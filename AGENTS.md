# AGENTS.md — Daily Brew AI Coding Guidelines & Context

This document captures the instructions, architecture, coding standards, and strict constraints given to the AI coding assistant for the **Daily Brew — AI Customer Assistant & Support Management System** take-home assignment.

---

## 1. Project Overview

**Daily Brew** is a fictional D2C specialty coffee brand selling cold brew bottles, roasted coffee beans, and instant coffee online.

This project implements **all three parts** of the take-home assignment plus **every bonus requirement** and an integrated **AI Performance Dashboard**:

1. **Part B (Mandatory):** Brew Buddy AI Customer Assistant — Baseline vs. Optimized pipeline (BM25 RAG + Model Routing + Order-Status LLM Skipping + Persistent SQLite Answer Caching), evaluation suite, manual & LLM-as-a-judge scoring, and Dubai (UAE) multi-country expansion config.
2. **Part A:** Responsive, mobile-first (375px+) Product Website driven by JSON product files (`data/products/*.json`) and a date-aware dynamic offer banner (`config/offers.json`), plus safe deployment documentation.
3. **Part C:** Internal Customer Support & Order Tracking Dashboard backed by SQLite + indexed queries over ~1,000 synthetic orders (`data/orders.csv`) and support tickets (`data/tickets.csv`), featuring phone/order/AWB search, editable deterministic suggested replies, 7-day delayed-shipment & multi-open-ticket warning flags, and 100k-order scalability analysis.
4. **Bonus Module:** AI Performance Evaluation Dashboard (`/analytics`) reading real benchmark JSON outputs (`results_baseline.json`, `results_optimized.json`) with Chart.js visualizations.

---

## 2. Technology Stack

- **Backend:** Python 3.11+ (tested on Python 3.13), Flask, REST APIs, `sqlite3`, `pandas`, `requests`, `python-dotenv`
- **Frontend:** HTML5, CSS3, ES6+ JavaScript, Bootstrap 5, Jinja2, Chart.js, Bootstrap Icons
- **AI / Retrieval:** Gemini API (`gemini-2.5-flash`, `gemini-2.5-flash-lite`) and Groq API (`llama-3.3-70b-versatile`, `llama-3.1-8b-instant`), pure-Python BM25 retrieval with Hinglish synonym normalization, deterministic routing, rule-based order-status bypass, SQLite answer cache
- **Testing:** `pytest` with Flask test client and mocked LLM calls (live API calls reserved strictly for real benchmark runs)

---

## 3. Coding Conventions

- Write **simple, readable, modular Python** that a junior/associate software engineer can understand and explain in a 60-minute live technical interview.
- Separate concerns cleanly:
  - `routes/`: Flask blueprints (HTTP request parsing, validation, response formatting)
  - `services/`: Business logic (retrieval, routing, caching, LLM calls, orders, tickets, offers)
  - `database/`: SQLite connection management and schema (`schema.sql`)
  - `config/` & `data/` & `kb/`: Configuration, product JSONs, CSVs, and knowledge base JSONs
  - `eval/`: Evaluation questions, expected answers, benchmark runner, and LLM judge
- Use type hints on public functions and concise docstrings explaining *what* and *why*.
- Never duplicate logic across modules; share helpers cleanly.
- Use **parameterized SQL queries** (`?` placeholders) for every database operation.
- Escape all user-provided HTML/template variables (Jinja2 autoescaping + explicit DOM escaping in JS).

---

## 4. How to Run & Test

```bash
# 1. Create and activate virtual environment
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env
# Add your GEMINI_API_KEY or GROQ_API_KEY in .env

# 4. Initialize SQLite database (with synthetic 1,000 orders + tickets)
python scripts/initialize_db.py

# 5. Run web application
python app.py
# Visit http://127.0.0.1:5000

# 6. Run automated test suite (uses mocked LLM calls; zero API spend)
pytest -v

# 7. Run real LLM benchmarks (requires API key in .env)
python baseline.py
python optimized.py
python eval/evaluate.py
```

---

## 5. Strict Rules — What the AI Must NOT Do

1. **NEVER hard-code API keys or commit `.env` or secrets.** Keep `.env` in `.gitignore`.
2. **NEVER fabricate benchmark numbers, token counts, latencies, or test results.** If no API key is configured, implement the benchmark runner completely and mark live results as `pending` until executed against a real API.
3. **NEVER throw away or alter the baseline behavior.** Preserve the company's starter code contract in `baseline.py` (`load_kb()`, `SYSTEM_PROMPT`, `call_llm(system, user)`, `answer(question)`, writing `results_baseline.json`).
4. **NEVER contradict or alter the 5 original KB entries (`kb-001` to `kb-005`)** or the 4 original sample orders (`DB10231`–`DB10234`) and 2 sample tickets (`T501`–`T502`).
5. **NEVER spend excessively on LLM calls.** Total API budget must stay well under ₹200; unit tests must mock LLM API calls.
6. **NEVER let Brew Buddy give medical advice or invent order statuses.** Pregnancy, heart condition, and medication questions must always direct the customer to consult a qualified doctor. Order-status questions in the public chatbot must ask for the order number and hand off to support without leaking private database records.
7. **NEVER claim a file, command, or test works without actually running and verifying it.**
8. **Maintain an honest engineering log** for `AI_NOTES.md` whenever suboptimal AI behavior or human architectural decisions occur.
