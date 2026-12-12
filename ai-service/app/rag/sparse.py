import hashlib
import math
import re
from collections import Counter
from qdrant_client import models

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "as", "is", "was", "are", "were", "be",
    "been", "being", "have", "has", "had", "do", "does", "did", "will",
    "would", "could", "should", "may", "might", "that", "this", "it", "its",
}

SPARSE_DIM = 65536  # 2^16 deterministic vocabulary buckets


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-zA-Z0-9+#.\-]+", text.lower())
    return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]


def _token_to_index(token: str) -> int:
    digest = hashlib.blake2b(token.encode("utf-8"), digest_size=4).digest()
    return int.from_bytes(digest, "big") % SPARSE_DIM


def text_to_sparse_vector(text: str, k1: float = 1.5) -> models.SparseVector:
    """
    Computes BM25-style sublinear term-frequency weights mapped into a sparse vector.
    Paired with Qdrant's IDF modifier on the sparse index, this yields full BM25 scoring.
    """
    tokens = tokenize(text)
    if not tokens:
        return models.SparseVector(indices=[], values=[])

    counts = Counter(tokens)
    avg_len = 60.0
    doc_len = len(tokens)

    index_weights: dict[int, float] = {}
    for token, tf in counts.items():
        idx = _token_to_index(token)
        # BM25 TF saturation component (Qdrant applies IDF automatically via Modifier.IDF)
        bm25_tf = (tf * (k1 + 1.0)) / (tf + k1 * (1.0 - 0.75 + 0.75 * (doc_len / avg_len)))
        index_weights[idx] = index_weights.get(idx, 0.0) + round(bm25_tf, 4)

    sorted_items = sorted(index_weights.items())
    return models.SparseVector(
        indices=[i for i, _ in sorted_items],
        values=[v for _, v in sorted_items],
    )