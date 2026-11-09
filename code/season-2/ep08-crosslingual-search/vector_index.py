"""
vector_index.py — store vectors, find the nearest ones, combine rankings
========================================================================

For a few thousand passages, a "vector database" is just a matrix: one row per
passage. Searching is one matrix multiplication (cosine similarity, because
every vector has length 1), then sort. That is all this file does.

Past roughly a million passages, use FAISS, pgvector, Qdrant or similar; the
idea is identical, they just avoid comparing against every row.
"""

import json
import re
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent


def safe_name(spec):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", spec).strip("_")[:80]


class Index:
    def __init__(self, vectors, meta, info):
        self.vectors, self.meta, self.info = vectors, meta, info

    @classmethod
    def build(cls, passages, embedder):
        texts = [p["text"] for p in passages]
        vecs = embedder.embed(texts, kind="passage")
        info = {"embedder": embedder.spec, "dim": int(vecs.shape[1]), "n": len(passages),
                "built": time.strftime("%Y-%m-%dT%H:%M:%S")}
        return cls(vecs, passages, info)

    def save(self, folder):
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        np.save(folder / "vectors.npy", self.vectors)
        (folder / "meta.jsonl").write_text("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in self.meta),
                                           encoding="utf-8")
        (folder / "info.json").write_text(json.dumps(self.info, indent=2))

    @classmethod
    def load(cls, folder):
        folder = Path(folder)
        if not (folder / "vectors.npy").exists():
            folder = ROOT / "index" / folder.name          # allow just the index name
        meta = [json.loads(line) for line in (folder / "meta.jsonl").read_text(encoding="utf-8").splitlines() if line]
        return cls(np.load(folder / "vectors.npy"), meta, json.loads((folder / "info.json").read_text()))

    def search(self, query_vec, k=5):
        """Return [(passage, score)] best first. Score = cosine similarity (-1..1)."""
        scores = self.vectors @ np.asarray(query_vec, dtype=np.float32).reshape(-1)
        top = np.argsort(-scores)[:k]
        return [(self.meta[i], float(scores[i])) for i in top]


def reciprocal_rank_fusion(rankings, k=60, top=5):
    """Combine several ranked lists (e.g. meaning-based + letter-based).

    Each passage gets sum(1 / (k + rank)) over the lists it appears in. It needs
    no score calibration, which is why it is the usual first choice for
    "hybrid search". k=60 is the value from the original paper.
    """
    fused, by_id = {}, {}
    for ranking in rankings:
        for rank, (passage, _) in enumerate(ranking, start=1):
            fused[passage["id"]] = fused.get(passage["id"], 0.0) + 1.0 / (k + rank)
            by_id[passage["id"]] = passage
    order = sorted(fused, key=fused.get, reverse=True)[:top]
    return [(by_id[i], fused[i]) for i in order]
