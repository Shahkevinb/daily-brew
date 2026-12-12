# 5-Minute Video Walkthrough Script (Daily Brew)

Target duration: **4:30 – 5:00 minutes**. Keep your terminal, browser (`http://127.0.0.1:5000`), and code editor open side by side.

---

### 0:00 – 0:20 | Project Introduction
- **Show:** Browser landing page (`/`) and folder overview in editor.
- **Say:** "Hi! I'm presenting my Daily Brew take-home assignment. Although only Part B plus A or C was required, I built a unified modular Flask app covering all three parts plus the bonuses: the JSON-driven storefront, the optimized Brew Buddy AI assistant, the SQLite customer support dashboard, and an AI performance evaluation dashboard."

### 0:20 – 1:00 | Part A — Product Website & Dynamic Offers
- **Show:** `/products/classic-cold-brew`, click thumbnail images, toggle FAQ accordion, switch to `/products/hazelnut-cold-brew`, resize browser to 375px mobile width, and switch to `دبي (AR)` (`?country=uae&lang=ar`).
- **Say:** "Both product pages render from a single Jinja2 template (`product.html`) populated by JSON files in `data/products/`. The top offer banner (`BREW15` in India, `DUBAI20` in UAE) is driven by `config/offers.json` and automatically hides outside its start/end dates or when disabled. Switching to Dubai updates currency to AED, delivery SLAs, and supports full Arabic RTL layout without duplicating templates."

### 1:00 – 2:10 | Part B — Brew Buddy & Four Optimization Techniques
- **Show:** `/chat` in browser + open `services/retrieval_service.py`, `services/routing_service.py`, and `services/cache_service.py`.
- **Say:** "The baseline (`baseline.py`) pasted all 20 knowledge base entries into every prompt using the large model. My optimized pipeline (`optimized.py`) cuts cost and latency with four techniques:
  1. **BM25 Retrieval** with Hinglish/Arabic query expansion sends only the top 2–3 relevant KB entries above a minimum score threshold.
  2. **Model Routing** sends simple queries to the small model and reserves the large model for medical safety, angry customers, and multi-intent queries.
  3. **Rule-Based LLM Skip** catches straightforward order-status requests like 'Where is my order?' with 0 LLM tokens while handing off safely to support.
  4. **SQLite Answer Cache** normalizes repeated queries with TTL and KB-version keys, while explicitly excluding medical and personal order queries."

### 2:10 – 3:00 | Actual Benchmark Results
- **Show:** `/analytics` dashboard + `README.md` results table.
- **Say:** *(Read directly from your actual `eval/evaluate.py` run)* "On the same 15 evaluation questions—including pregnancy/heart medical checks, Hinglish, an angry customer, and an off-topic query—baseline averaged `[X]` input tokens vs `[Y]` in the optimized cold-cache run, cutting estimated cost per 1,000 queries from `₹[A]` to `₹[B]` (`[C]%` reduction) while matching or improving answer quality out of 15." *(Note: run `python eval/evaluate.py` with your API key before recording so you show live numbers!)*

### 3:00 – 4:00 | Part C — Support Dashboard & Order Search
- **Show:** `/support`, search `DB10231` and `9876500011`, scroll to open tickets and delayed shipments.
- **Say:** "For Part C, I generated 1,000 synthetic orders and 40 tickets in SQLite with B-tree and composite indexes. Searching by phone, Order ID, or AWB returns the customer's full order history newest-first. Each open ticket gets an editable, deterministic suggested reply tailored to its latest order status, alongside automatic warning badges for orders shipped over 7 days ago and customers with multiple open tickets."

### 4:00 – 4:40 | One Genuine AI Mistake I Caught & Fixed
- **Show:** `AI_NOTES.md` and `services/retrieval_service.py` / `kb/orders.json`.
- **Say:** "During evaluation testing, I caught a real retrieval bug: on the angry customer query ('My coffee still hasn't arrived and nobody is replying'), BM25 initially matched instant coffee and beans at weak scores (~1.05) instead of the `orders` and `customer-support` entries because 'coffee' dominated and 'arrived'/'replying' were missing from keywords. Testing the 15-question diagnostics caught this immediately, so I added those keywords and raised the relevance threshold to `2.0`."

### 4:40 – 5:00 | Conclusion & Next Steps
- **Show:** `pytest -v` passing all 33 tests in terminal.
- **Say:** "All 33 automated tests pass locally. With one more week, I'd add authentication for `/support`, courier webhook integration, and automated CI evaluation on KB edits. Thank you!"
