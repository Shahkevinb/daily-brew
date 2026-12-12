"""Routes for the AI Performance Evaluation Dashboard."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from flask import Blueprint, current_app, jsonify, render_template

from services.cache_service import AnswerCache

analytics_bp = Blueprint("analytics", __name__)
BASE_DIR = Path(__file__).resolve().parent.parent


def _read_json_if_exists(path: Path) -> Any:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def load_analytics_payload(db_path: Path | str | None = None) -> dict[str, Any]:
    summary = _read_json_if_exists(BASE_DIR / "eval" / "benchmark_summary.json")
    baseline_rows = _read_json_if_exists(BASE_DIR / "results_baseline.json") or []
    optimized_rows = _read_json_if_exists(BASE_DIR / "results_optimized.json") or []
    judge = _read_json_if_exists(BASE_DIR / "eval" / "judge_results.json")
    cache_stats = AnswerCache(db_path=db_path).stats()

    is_completed = bool(summary and summary.get("status") == "completed")
    return {
        "status": "completed" if is_completed else "pending",
        "summary": summary or {"status": "pending", "reason": "Benchmark has not been executed yet."},
        "baseline_rows": baseline_rows if isinstance(baseline_rows, list) else [],
        "optimized_rows": optimized_rows if isinstance(optimized_rows, list) else [],
        "judge": judge,
        "cache_stats": cache_stats,
    }


@analytics_bp.route("/analytics")
def analytics_dashboard():
    db_path = current_app.config.get("DATABASE_PATH")
    data = load_analytics_payload(db_path=db_path)
    return render_template("analytics.html", data=data)


@analytics_bp.route("/api/analytics/summary")
def api_analytics_summary():
    db_path = current_app.config.get("DATABASE_PATH")
    return jsonify(load_analytics_payload(db_path=db_path))
