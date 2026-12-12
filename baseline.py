# baseline.py: the naive version. Sends the WHOLE knowledge base every time.
"""Baseline Brew Buddy implementation preserving the company starter code."""

import glob
import json
import time
from pathlib import Path

from services.llm_service import LLMProviderError, call_llm_with_provider, get_model_for_tier

BASE_DIR = Path(__file__).resolve().parent


def load_kb() -> str:
    """Load the entire knowledge base folder as raw text."""
    text = ""
    kb_pattern = str(BASE_DIR / "kb" / "*")
    for path in sorted(glob.glob(kb_pattern)):
        if Path(path).is_file():
            with open(path, encoding="utf-8") as f:
                text += f.read() + "\n"
    return text


SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""


def call_llm(system: str, user: str) -> tuple[str, int, int]:
    """Call the configured large LLM and return (answer_text, input_tokens, output_tokens)."""
    text, tok_in, tok_out, _model = call_llm_with_provider(
        system=system,
        user=user,
        model_tier="large",
    )
    return text, tok_in, tok_out


def answer(question: str) -> dict:
    """Answer a customer question using the full knowledge base and large model."""
    kb = load_kb()
    model_name = get_model_for_tier("large")
    start = time.time()
    try:
        text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
        return {
            "question": question,
            "answer": text,
            "input_tokens": tok_in,
            "output_tokens": tok_out,
            "latency_s": round(time.time() - start, 2),
            "model": model_name,
            "error": None,
        }
    except LLMProviderError as exc:
        return {
            "question": question,
            "answer": "",
            "input_tokens": 0,
            "output_tokens": 0,
            "latency_s": round(time.time() - start, 2),
            "model": model_name,
            "error": str(exc),
        }


if __name__ == "__main__":
    questions_path = BASE_DIR / "eval" / "questions.txt"
    questions = [
        q.strip()
        for q in open(questions_path, encoding="utf-8")
        if q.strip()
    ]
    results = [answer(q) for q in questions]
    out_path = BASE_DIR / "results_baseline.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
