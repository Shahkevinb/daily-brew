"""BM25 knowledge base retrieval with English, Hinglish, and Arabic keyword normalization."""

from __future__ import annotations

import glob
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "am", "be", "been", "to", "of",
    "in", "on", "at", "for", "with", "by", "from", "and", "or", "it", "this",
    "that", "do", "does", "did", "can", "could", "would", "should", "will",
    "my", "your", "our", "me", "you", "i", "we", "they", "what", "which", "who",
    "kya", "hai", "hain", "ko", "ki", "ka", "ke", "mein", "me", "se", "par", "aur",
    "toh", "bhi", "please", "tell", "about",
}

# Lightweight Hinglish & Arabic -> English query expansion map so BM25 matches English KB entries
MULTILINGUAL_EXPANSIONS: dict[str, list[str]] = {
    "kitne": ["how", "many", "days", "price", "cost"],
    "kitna": ["how", "much", "price", "cost", "caffeine"],
    "din": ["days", "shelf", "life", "opened"],
    "chalega": ["last", "shelf", "life", "days", "expire", "opened"],
    "chalegi": ["last", "shelf", "life", "days", "expire", "opened"],
    "rakhe": ["store", "storage", "refrigerated", "fridge"],
    "rakhna": ["store", "storage", "refrigerated", "fridge"],
    "kaise": ["how", "make", "brew", "prepare"],
    "banaye": ["make", "brew", "prepare"],
    "banayein": ["make", "brew", "prepare"],
    "daam": ["price", "cost", "mrp"],
    "paise": ["price", "cost", "refund"],
    "paisa": ["refund", "money", "price"],
    "wapas": ["return", "refund"],
    "toota": ["damaged", "broken", "leaked"],
    "kahan": ["where", "order", "status", "track"],
    "kab": ["when", "delivery", "ship"],
    "aayega": ["arrive", "delivery", "order"],
    "aaya": ["arrived", "delivery", "order"],
    "nahi": ["not", "no", "never"],
    "mila": ["received", "delivered"],
    "peena": ["drink", "consume"],
    "piye": ["drink", "consume"],
    "garbh": ["pregnancy", "pregnant"],
    "dil": ["heart"],
    "dawai": ["medication", "medicine"],
    "khulne": ["opened", "opening"],
    "open": ["opened", "opening"],
    "baad": ["after"],
    "ghar": ["home"],
    "ismein": ["ingredients", "contains"],
    "cheeni": ["sugar"],
    "shakkar": ["sugar"],
    "doodh": ["milk", "dairy"],
    "choot": ["discount", "offer"],
    "sasta": ["discount", "offer", "price"],
    # Arabic keywords for UAE demo queries
    "سعر": ["price", "cost", "aed", "uae"],
    "توصيل": ["delivery", "shipping", "dubai", "uae"],
    "دبي": ["dubai", "uae"],
    "الإمارات": ["uae", "dubai"],
    "كافيين": ["caffeine"],
    "تخزين": ["storage", "store", "refrigerated"],
    "صلاحية": ["shelf", "life", "days", "opened"],
    "حامل": ["pregnancy", "pregnant"],
    "طلب": ["order", "orders", "status"],
    "طلبي": ["order", "status"],
}


@dataclass(frozen=True)
class KBEntry:
    id: str
    topic: str
    text: str
    keywords: tuple[str, ...]
    country: str = "all"


def tokenize(text: str, expand_multilingual: bool = False) -> list[str]:
    """Lowercase, extract alphanumeric/Unicode word tokens, drop stopwords, and optionally expand Hinglish/Arabic."""
    raw_tokens = re.findall(r"[\w\u0600-\u06FF]+", text.lower())
    tokens: list[str] = []
    for tok in raw_tokens:
        if tok in STOPWORDS or len(tok) <= 1:
            continue
        tokens.append(tok)
        if expand_multilingual and tok in MULTILINGUAL_EXPANSIONS:
            tokens.extend(MULTILINGUAL_EXPANSIONS[tok])
    return tokens


def load_kb_entries(kb_dir: Path | None = None) -> list[KBEntry]:
    """Load structured KB entries from JSON files in kb/."""
    target_dir = kb_dir or (BASE_DIR / "kb")
    entries: list[KBEntry] = []
    for path_str in sorted(glob.glob(str(target_dir / "*.json"))):
        with open(path_str, encoding="utf-8") as f:
            items: list[dict[str, Any]] = json.load(f)
        for item in items:
            entries.append(
                KBEntry(
                    id=item["id"],
                    topic=item["topic"],
                    text=item["text"],
                    keywords=tuple(item.get("keywords", [])),
                    country=item.get("country", "all"),
                )
            )
    return entries


class BM25Retriever:
    """Lightweight Okapi BM25 retriever over structured KB entries."""

    def __init__(
        self,
        entries: list[KBEntry] | None = None,
        k1: float = 1.5,
        b: float = 0.75,
        min_score: float = 2.0,
    ) -> None:
        self.entries = entries if entries is not None else load_kb_entries()
        self.k1 = k1
        self.b = b
        self.min_score = min_score

        self.doc_tokens: list[list[str]] = []
        self.doc_freqs: Counter[str] = Counter()
        self.term_freqs: list[Counter[str]] = []

        for entry in self.entries:
            # Weight topic and explicit keywords slightly by including them alongside text
            combined = f"{entry.topic.replace('-', ' ')} {' '.join(entry.keywords)} {entry.text}"
            tokens = tokenize(combined, expand_multilingual=False)
            self.doc_tokens.append(tokens)
            tf = Counter(tokens)
            self.term_freqs.append(tf)
            for term in tf:
                self.doc_freqs[term] += 1

        self.num_docs = len(self.entries)
        self.avg_dl = (
            sum(len(t) for t in self.doc_tokens) / self.num_docs
            if self.num_docs > 0
            else 1.0
        )

    def _idf(self, term: str) -> float:
        df = self.doc_freqs.get(term, 0)
        if df == 0:
            return 0.0
        return math.log(((self.num_docs - df + 0.5) / (df + 0.5)) + 1.0)

    def score_entry(self, query_tokens: list[str], doc_idx: int, country: str = "india") -> float:
        """Compute BM25 score for a single document index."""
        if not query_tokens or doc_idx >= self.num_docs:
            return 0.0
        tf_map = self.term_freqs[doc_idx]
        dl = len(self.doc_tokens[doc_idx])
        score = 0.0
        for term in query_tokens:
            tf = tf_map.get(term, 0)
            if tf == 0:
                continue
            idf = self._idf(term)
            denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / self.avg_dl))
            score += idf * ((tf * (self.k1 + 1.0)) / denom)

        # Light country affinity boost when UAE/Dubai is active and entry mentions UAE
        if score > 0 and country == "uae":
            text_lower = self.entries[doc_idx].text.lower()
            if "uae" in text_lower or "dubai" in text_lower or "aed" in text_lower:
                score *= 1.15
        return score

    def retrieve(
        self,
        question: str,
        top_k: int = 3,
        country: str = "india",
    ) -> list[tuple[KBEntry, float]]:
        """Return up to top_k KB entries scoring >= min_score, sorted descending."""
        query_tokens = tokenize(question, expand_multilingual=True)
        if not query_tokens:
            return []

        scored: list[tuple[KBEntry, float]] = []
        for idx, entry in enumerate(self.entries):
            s = self.score_entry(query_tokens, idx, country=country)
            if s >= self.min_score:
                scored.append((entry, round(s, 4)))

        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[: max(1, min(top_k, 3))]
