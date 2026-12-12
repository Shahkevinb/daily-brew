# optimized.py: Brew Buddy optimized pipeline (BM25 RAG + Routing + Order-Status Skip + SQLite Cache)
"""Standalone CLI runner and entry point for the optimized Brew Buddy chatbot."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from services.chatbot_service import BrewBuddyOptimized

BASE_DIR = Path(__file__).resolve().parent
_BOT: BrewBuddyOptimized | None = None


def get_bot() -> BrewBuddyOptimized:
    global _BOT
    if _BOT is None:
        _BOT = BrewBuddyOptimized()
    return _BOT


def answer(question: str, use_cache: bool = True, country: str = "india", language: str = "en") -> dict:
    """Answer a single customer question using the optimized pipeline."""
    return get_bot().answer(question, use_cache=use_cache, country=country, language=language)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run optimized Brew Buddy over eval/questions.txt")
    parser.add_argument("--use-cache", action="store_true", help="Enable cache reads/writes (default: cold cache for fair benchmarking)")
    parser.add_argument("--country", default="india", choices=["india", "uae"])
    parser.add_argument("--out", default="results_optimized.json")
    args = parser.parse_args()

    questions_path = BASE_DIR / "eval" / "questions.txt"
    questions = [q.strip() for q in open(questions_path, encoding="utf-8") if q.strip()]
    results = [answer(q, use_cache=args.use_cache, country=args.country) for q in questions]
    out_path = BASE_DIR / args.out
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions ->", out_path.name)
