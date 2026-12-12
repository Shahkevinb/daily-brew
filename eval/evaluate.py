"""Benchmark runner comparing baseline.py and optimized.py fairly on the 15-question eval set."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import baseline
import optimized
from services.cache_service import AnswerCache
from services.llm_service import (
    calculate_cost_inr,
    calculate_cost_usd,
    get_provider_name,
    is_api_configured,
    load_pricing_config,
)


def load_questions() -> list[str]:
    q_path = BASE_DIR / "eval" / "questions.txt"
    return [line.strip() for line in q_path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_manual_scores() -> dict[str, int | None]:
    csv_path = BASE_DIR / "eval" / "manual_scores.csv"
    if not csv_path.exists():
        return {"baseline": None, "optimized": None}
    base_good = 0
    opt_good = 0
    base_scored = 0
    opt_scored = 0
    with csv_path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            bv = (row.get("baseline_verdict") or "").strip().lower()
            ov = (row.get("optimized_verdict") or "").strip().lower()
            if bv in {"good", "bad"}:
                base_scored += 1
                if bv == "good":
                    base_good += 1
            if ov in {"good", "bad"}:
                opt_scored += 1
                if ov == "good":
                    opt_good += 1
    return {
        "baseline": base_good if base_scored > 0 else None,
        "optimized": opt_good if opt_scored > 0 else None,
    }


def summarize_results(results: list[dict[str, Any]], label: str) -> dict[str, Any]:
    """Compute exact metrics from actual API run results without fabricating missing fields."""
    total_q = len(results)
    successful = [r for r in results if not r.get("error")]
    failed = [r for r in results if r.get("error")]

    total_in = sum(int(r.get("input_tokens", 0)) for r in results)
    total_out = sum(int(r.get("output_tokens", 0)) for r in results)
    avg_in = round(total_in / total_q, 2) if total_q else 0.0
    avg_out = round(total_out / total_q, 2) if total_q else 0.0
    avg_lat = round(sum(float(r.get("latency_s", 0.0)) for r in results) / total_q, 2) if total_q else 0.0

    total_usd = 0.0
    total_inr = 0.0
    model_counts: Counter[str] = Counter()
    api_calls_made = 0
    api_calls_avoided = 0
    cache_hits = 0

    for r in results:
        model = str(r.get("model", "unknown"))
        model_counts[model] += 1
        skipped = bool(r.get("skipped_llm", False))
        hit = bool(r.get("cache_hit", False))
        if hit:
            cache_hits += 1
        if skipped:
            api_calls_avoided += 1
        elif not r.get("error"):
            api_calls_made += 1

        in_t = int(r.get("input_tokens", 0))
        out_t = int(r.get("output_tokens", 0))
        total_usd += calculate_cost_usd(model, in_t, out_t)
        total_inr += calculate_cost_inr(model, in_t, out_t)

    est_per_1000_inr = round((total_inr / total_q) * 1000.0, 2) if total_q else 0.0

    return {
        "version": label,
        "total_questions": total_q,
        "successful_responses": len(successful),
        "failed_calls": len(failed),
        "failures": [{"question": f.get("question"), "error": f.get("error")} for f in failed],
        "total_input_tokens": total_in,
        "total_output_tokens": total_out,
        "avg_input_tokens": avg_in,
        "avg_output_tokens": avg_out,
        "total_cost_usd": round(total_usd, 6),
        "total_cost_inr": round(total_inr, 4),
        "est_cost_per_1000_inr": est_per_1000_inr,
        "avg_latency_s": avg_lat,
        "api_calls_made": api_calls_made,
        "api_calls_avoided": api_calls_avoided,
        "cache_hits": cache_hits,
        "model_usage": dict(model_counts),
    }


def compute_comparison(
    base_summary: dict[str, Any],
    opt_summary: dict[str, Any],
    cache_experiment: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Combine baseline and optimized summaries into benchmark_summary.json schema."""
    base_tokens = base_summary["total_input_tokens"] + base_summary["total_output_tokens"]
    opt_tokens = opt_summary["total_input_tokens"] + opt_summary["total_output_tokens"]
    token_reduction_pct = (
        round(((base_tokens - opt_tokens) / base_tokens) * 100.0, 2)
        if base_tokens > 0
        else 0.0
    )

    base_cost = base_summary["total_cost_inr"]
    opt_cost = opt_summary["total_cost_inr"]
    cost_reduction_pct = (
        round(((base_cost - opt_cost) / base_cost) * 100.0, 2)
        if base_cost > 0
        else 0.0
    )

    manual = load_manual_scores()
    base_summary["good_answers"] = manual["baseline"]
    opt_summary["good_answers"] = manual["optimized"]
    base_summary["accuracy_pct"] = (
        round((manual["baseline"] / base_summary["total_questions"]) * 100.0, 1)
        if manual["baseline"] is not None and base_summary["total_questions"] > 0
        else None
    )
    opt_summary["accuracy_pct"] = (
        round((manual["optimized"] / opt_summary["total_questions"]) * 100.0, 1)
        if manual["optimized"] is not None and opt_summary["total_questions"] > 0
        else None
    )

    pricing = load_pricing_config()
    return {
        "status": "completed",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "provider": get_provider_name(),
        "pricing_date": pricing.get("pricing_date"),
        "usd_to_inr": pricing.get("usd_to_inr"),
        "baseline": base_summary,
        "optimized": opt_summary,
        "token_reduction_pct": token_reduction_pct,
        "cost_reduction_pct": cost_reduction_pct,
        "cache_experiment": cache_experiment,
    }


def write_pending_summary() -> dict[str, Any]:
    """Write an explicit pending summary when live API credentials are unavailable."""
    pricing = load_pricing_config()
    pending = {
        "status": "pending",
        "reason": "No live LLM API key configured in .env (GEMINI_API_KEY or GROQ_API_KEY).",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "provider": get_provider_name(),
        "pricing_date": pricing.get("pricing_date"),
        "usd_to_inr": pricing.get("usd_to_inr"),
        "baseline": None,
        "optimized": None,
        "token_reduction_pct": None,
        "cost_reduction_pct": None,
        "cache_experiment": None,
    }
    out_path = BASE_DIR / "eval" / "benchmark_summary.json"
    out_path.write_text(json.dumps(pending, indent=2), encoding="utf-8")
    return pending


def run_cache_experiment(questions: list[str]) -> dict[str, Any]:
    """Run a separate 2-pass repeated-question experiment (5 cacheable questions x 2 passes = 10 calls)."""
    cache = AnswerCache()
    cache.invalidate()
    sample_qs = questions[7:12]  # 5 standard product/brewing/storage/caffeine questions
    pass_1 = [optimized.answer(q, use_cache=True) for q in sample_qs]
    pass_2 = [optimized.answer(q, use_cache=True) for q in sample_qs]
    combined = pass_1 + pass_2
    summary = summarize_results(combined, "Repeated-Question Cache Experiment (10 queries: 5 cold + 5 warm)")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Daily Brew baseline vs. optimized benchmark.")
    parser.add_argument("--dry-run", action="store_true", help="Write pending benchmark status without API calls.")
    parser.add_argument("--skip-cache-experiment", action="store_true", help="Skip the separate repeated-question cache test.")
    args = parser.parse_args()

    if args.dry_run or not is_api_configured():
        summary = write_pending_summary()
        print("Benchmark status: PENDING ->", summary["reason"])
        print("Configure GEMINI_API_KEY or GROQ_API_KEY in .env and re-run `python eval/evaluate.py`.")
        return

    questions = load_questions()
    print(f"Running Baseline on {len(questions)} questions using provider={get_provider_name()}...")
    base_results = [baseline.answer(q) for q in questions]
    (BASE_DIR / "results_baseline.json").write_text(
        json.dumps(base_results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Running Optimized (cold cache) on {len(questions)} questions...")
    opt_results = [optimized.answer(q, use_cache=False) for q in questions]
    (BASE_DIR / "results_optimized.json").write_text(
        json.dumps(opt_results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    cache_exp = None if args.skip_cache_experiment else run_cache_experiment(questions)
    base_summary = summarize_results(base_results, "Baseline")
    opt_summary = summarize_results(opt_results, "Optimized (Cold Cache)")
    comparison = compute_comparison(base_summary, opt_summary, cache_exp)

    out_path = BASE_DIR / "eval" / "benchmark_summary.json"
    out_path.write_text(json.dumps(comparison, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers out of 15 |")
    print("|---|---|---|---|---|---|")
    for key in ("baseline", "optimized"):
        s = comparison[key]
        good = s["good_answers"] if s["good_answers"] is not None else "Pending manual review"
        print(
            f"| {s['version']} | {s['avg_input_tokens']} | {s['avg_output_tokens']} | "
            f"₹{s['est_cost_per_1000_inr']} | {s['avg_latency_s']} | {good} |"
        )
    print(f"\nToken reduction: {comparison['token_reduction_pct']}% | Cost reduction: {comparison['cost_reduction_pct']}%")


if __name__ == "__main__":
    main()
