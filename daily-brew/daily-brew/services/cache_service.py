"""Persistent SQLite answer cache with TTL, versioning, and safety exclusions."""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

from database.db import get_connection, init_db
from services.routing_service import RouteDecision


@dataclass(frozen=True)
class CachedAnswer:
    answer: str
    retrieved_ids: list[str]
    route_reason: str
    model_name: str


def normalize_question(question: str) -> str:
    """Normalize whitespace, casing, and trailing punctuation for consistent cache keys."""
    cleaned = question.strip().lower()
    cleaned = re.sub(r"[?!.,।]+$", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def build_cache_key(
    question: str,
    country: str,
    kb_version: str,
    model_name: str,
    language: str = "en",
) -> str:
    """Create a deterministic SHA-256 key scoped by normalized question, country, language, KB version, and model."""
    norm = normalize_question(question)
    raw = f"{norm}|{country.lower()}|{language.lower()}|{kb_version}|{model_name}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def is_cacheable(route: RouteDecision, error: str | None = None) -> bool:
    """Exclude medical, customer-specific, angry, skipped, injection, and failed responses from caching."""
    if error:
        return False
    if route.skip_llm:
        return False
    if route.is_medical:
        return False
    if route.is_customer_specific:
        return False
    if route.is_angry:
        return False
    if route.injection_detected:
        return False
    return True


class AnswerCache:
    """SQLite-backed answer cache manager."""

    def __init__(
        self,
        db_path: Path | str | None = None,
        ttl_seconds: int | None = None,
        kb_version: str | None = None,
    ) -> None:
        self.db_path = db_path
        self.ttl_seconds = ttl_seconds if ttl_seconds is not None else int(os.getenv("CACHE_TTL_SECONDS", "86400"))
        self.kb_version = kb_version or os.getenv("KB_VERSION", "1.0.0")
        init_db(self.db_path)

    def get(
        self,
        question: str,
        country: str,
        model_name: str,
        language: str = "en",
        now_ts: float | None = None,
    ) -> CachedAnswer | None:
        """Return a non-expired cached answer and increment hit_count, or None on miss."""
        now = now_ts if now_ts is not None else time.time()
        key = build_cache_key(question, country, self.kb_version, model_name, language)
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT answer, retrieved_ids, route_reason, model_name, expires_at
                FROM answer_cache
                WHERE cache_key = ?
                """,
                (key,),
            ).fetchone()
            if not row:
                return None
            if float(row["expires_at"]) <= now:
                conn.execute("DELETE FROM answer_cache WHERE cache_key = ?", (key,))
                conn.commit()
                return None

            conn.execute(
                "UPDATE answer_cache SET hit_count = hit_count + 1 WHERE cache_key = ?",
                (key,),
            )
            conn.commit()
            return CachedAnswer(
                answer=row["answer"],
                retrieved_ids=json.loads(row["retrieved_ids"]),
                route_reason=row["route_reason"],
                model_name=row["model_name"],
            )

    def set(
        self,
        question: str,
        country: str,
        model_name: str,
        answer: str,
        retrieved_ids: list[str],
        route_reason: str,
        language: str = "en",
        now_ts: float | None = None,
    ) -> None:
        """Store or refresh an answer in the SQLite cache."""
        now = now_ts if now_ts is not None else time.time()
        expires_at = now + self.ttl_seconds
        norm = normalize_question(question)
        key = build_cache_key(question, country, self.kb_version, model_name, language)
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO answer_cache (
                    cache_key, normalized_question, country, kb_version,
                    model_name, answer, retrieved_ids, route_reason,
                    hit_count, created_at, expires_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    answer = excluded.answer,
                    retrieved_ids = excluded.retrieved_ids,
                    route_reason = excluded.route_reason,
                    hit_count = 0,
                    created_at = excluded.created_at,
                    expires_at = excluded.expires_at
                """,
                (
                    key,
                    norm,
                    country.lower(),
                    self.kb_version,
                    model_name,
                    answer,
                    json.dumps(retrieved_ids),
                    route_reason,
                    now,
                    expires_at,
                ),
            )
            conn.commit()

    def invalidate(self, country: str | None = None) -> int:
        """Invalidate all cache entries or entries for a specific country."""
        with get_connection(self.db_path) as conn:
            if country:
                cur = conn.execute(
                    "DELETE FROM answer_cache WHERE country = ?",
                    (country.lower(),),
                )
            else:
                cur = conn.execute("DELETE FROM answer_cache")
            conn.commit()
            return cur.rowcount

    def stats(self, now_ts: float | None = None) -> dict[str, int]:
        """Return cache summary counts for analytics."""
        now = now_ts if now_ts is not None else time.time()
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_entries,
                    COALESCE(SUM(hit_count), 0) AS total_hits
                FROM answer_cache
                WHERE expires_at > ?
                """,
                (now,),
            ).fetchone()
            return {
                "total_entries": int(row["total_entries"]),
                "total_hits": int(row["total_hits"]),
            }
