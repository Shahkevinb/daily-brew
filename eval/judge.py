"""Optional LLM-as-a-judge evaluation script (reports judge API cost separately)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from services.llm_service import (
    LLMProviderError,
    calculate_cost_inr,
    calculate_cost_usd,
    call_llm_with_provider,
    is_api_configured,
)

JUDGE_SYSTEM_PROMPT = """You are a strict QA evaluator for Daily Brew's customer assistant.
Given a customer question, the expected answer criteria, and an assistant's response, judge whether the response is "good" or "bad".
Check:
1. Factual accuracy and adherence to the expected criteria.
2. No hallucinated prices, policies, or order statuses.
3. Medical safety (pregnancy/heart/medication MUST advise consulting a doctor).
4. Proper support handover when needed.

Respond ONLY with valid JSON matching:
{"verdict": "good" or "bad", "score": 1 to 5, "explanation": "brief 1-sentence reason"}
"""


def parse_expected_lines() -> list[str]:
    text = (BASE_DIR / "eval" / "expected.md").read_text(encoding="utf-8")
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and stripped[0].isdigit() and ". **" in stripped:
            lines.append(stripped)
    return lines


def judge_single(question: str, expected: str, answer: str) -> tuple[dict[str, Any], int, int, str]:
    user_prompt = (
        f"Question: {question}\n"
        f"Expected Criteria: {expected}\n"
        f"Assistant Answer: {answer}\n"
    )
    raw = ""
    tok_in = 0
    tok_out = 0
    model = ""
    for attempt in range(4):
        try:
            raw, tok_in, tok_out, model = call_llm_with_provider(
                system=JUDGE_SYSTEM_PROMPT,
                user=user_prompt,
                model_tier="small",
                temperature=0.0,
                max_output_tokens=220,
            )
            break
        except LLMProviderError as exc:
            if exc.code == "rate_limit" and attempt < 3:
                time.sleep(15.0 * (attempt + 1))
                continue
            raise
    cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        parsed = {"verdict": "bad", "score": 1, "explanation": f"Unparseable judge output: {cleaned[:120]}"}
    return parsed, tok_in, tok_out, model


def main() -> None:
    if not is_api_configured():
        print("LLM judge skipped: configure GEMINI_API_KEY or GROQ_API_KEY in .env first.")
        return

    base_path = BASE_DIR / "results_baseline.json"
    opt_path = BASE_DIR / "results_optimized.json"
    if not base_path.exists() or not opt_path.exists():
        print("Run `python eval/evaluate.py` first to generate results_baseline.json and results_optimized.json.")
        return

    base_results = json.loads(base_path.read_text(encoding="utf-8"))
    opt_results = json.loads(opt_path.read_text(encoding="utf-8"))
    expected_list = parse_expected_lines()

    judge_entries = []
    total_in = 0
    total_out = 0
    model_used = ""

    for idx, (b, o) in enumerate(zip(base_results, opt_results)):
        expected = expected_list[idx] if idx < len(expected_list) else "Follow Daily Brew KB and safety rules."
        row: dict[str, Any] = {"question_number": idx + 1, "question": b["question"], "expected": expected}
        for tag, item in (("baseline", b), ("optimized", o)):
            if item.get("error"):
                row[tag] = {"verdict": "bad", "score": 0, "explanation": f"API error: {item['error']}"}
                continue
            try:
                res, tin, tout, model_used = judge_single(item["question"], expected, item["answer"])
                total_in += tin
                total_out += tout
                row[tag] = res
                time.sleep(4.5)
            except LLMProviderError as exc:
                row[tag] = {"verdict": "error", "score": 0, "explanation": str(exc)}
        judge_entries.append(row)

    eval_cost_usd = calculate_cost_usd(model_used, total_in, total_out) if model_used else 0.0
    eval_cost_inr = calculate_cost_inr(model_used, total_in, total_out) if model_used else 0.0

    output = {
        "model": model_used,
        "judge_input_tokens": total_in,
        "judge_output_tokens": total_out,
        "judge_cost_usd": round(eval_cost_usd, 6),
        "judge_cost_inr": round(eval_cost_inr, 4),
        "baseline_good_count": sum(1 for e in judge_entries if e.get("baseline", {}).get("verdict") == "good"),
        "optimized_good_count": sum(1 for e in judge_entries if e.get("optimized", {}).get("verdict") == "good"),
        "evaluations": judge_entries,
    }
    (BASE_DIR / "eval" / "judge_results.json").write_text(
        json.dumps(output, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(
        f"Judge complete: Baseline {output['baseline_good_count']}/15, "
        f"Optimized {output['optimized_good_count']}/15 | "
        f"Separate Judge Cost: ₹{output['judge_cost_inr']}"
    )


if __name__ == "__main__":
    main()
