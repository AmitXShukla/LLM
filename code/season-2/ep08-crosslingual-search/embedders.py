"""
embedders.py — turn text in any language into a list of numbers
================================================================

An EMBEDDING is a list of numbers (a vector) that captures what a text MEANS.
Texts with similar meaning get vectors that point in similar directions, so
"karm karo, phal ki chinta mat karo" (Hinglish) and the Sanskrit verse
"कर्मण्येवाधिकारस्ते..." can land close together even though they share no
letters. That is cross-lingual search.

Three embedders, one interface: embed(texts, kind) -> unit-length vectors.

  hash                         letters only (character pieces), no model.
                               Our BASELINE: it can only match the same script.
  hf:<model>                   a multilingual embedding model on your machine,
                               e.g. hf:intfloat/multilingual-e5-small,
                               hf:BAAI/bge-m3, hf:sentence-transformers/LaBSE
  openai:<model>@<url>         any server with /v1/embeddings
                               (vLLM, Ollama, Text Embeddings Inference)

kind is "query" or "passage": some models (the E5 family) expect a different
prefix for questions and for documents.
"""

import hashlib
import json
import unicodedata
import urllib.request

import numpy as np


def normalize_rows(v):
    v = np.asarray(v, dtype=np.float32)
    return v / np.clip(np.linalg.norm(v, axis=1, keepdims=True), 1e-12, None)


class HashEmbedder:
    """Character n-grams hashed into a fixed number of buckets.

    No training, no download. It finds passages that share LETTER SEQUENCES
    with the query. Great for exact things (56767, BAL, 2.47), useless across
    scripts: Devanagari and Tamil share no letters at all.
    """

    def __init__(self, dim=4096, n_min=2, n_max=4):
        self.dim, self.n_min, self.n_max = dim, n_min, n_max
        self.spec = f"hash:{dim}:{n_min}-{n_max}"

    def _one(self, text):
        text = " " + unicodedata.normalize("NFC", text.lower()) + " "
        v = np.zeros(self.dim, dtype=np.float32)
        for n in range(self.n_min, self.n_max + 1):
            for i in range(len(text) - n + 1):
                h = int.from_bytes(hashlib.blake2b(text[i:i + n].encode("utf-8"), digest_size=8).digest(), "little")
                v[h % self.dim] += 1.0 if (h >> 63) else -1.0
        return v

    def embed(self, texts, kind="passage"):
        return normalize_rows([self._one(t) for t in texts])


class HFEmbedder:
    """A multilingual embedding model loaded with Hugging Face Transformers."""

    def __init__(self, model, pooling=None, batch_size=16, max_length=512):
        import torch
        from transformers import AutoModel, AutoTokenizer
        self.torch = torch
        self.spec = f"hf:{model}"
        name = model.lower()
        self.e5 = "e5" in name
        self.pooling = pooling or ("cls" if "bge" in name else "pooler" if "labse" in name else "mean")
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tok = AutoTokenizer.from_pretrained(model)
        self.model = AutoModel.from_pretrained(model).to(self.device).eval()
        self.batch_size, self.max_length = batch_size, max_length

    def embed(self, texts, kind="passage"):
        if self.e5:                                     # E5 was trained with these prefixes
            texts = [("query: " if kind == "query" else "passage: ") + t for t in texts]
        out = []
        with self.torch.no_grad():
            for i in range(0, len(texts), self.batch_size):
                batch = self.tok(texts[i:i + self.batch_size], padding=True, truncation=True,
                                 max_length=self.max_length, return_tensors="pt").to(self.device)
                h = self.model(**batch)
                if self.pooling == "cls":
                    v = h.last_hidden_state[:, 0]
                elif self.pooling == "pooler":
                    v = h.pooler_output
                else:                                   # mean of the token vectors, ignoring padding
                    mask = batch["attention_mask"].unsqueeze(-1).float()
                    v = (h.last_hidden_state * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
                out.append(v.float().cpu().numpy())
        return normalize_rows(np.concatenate(out))


class OpenAIEmbedder:
    """Any OpenAI-compatible /v1/embeddings server."""

    def __init__(self, model, base_url, query_prefix="", passage_prefix="", batch_size=32):
        self.model, self.url = model, base_url.rstrip("/") + "/embeddings"
        self.spec = f"openai:{model}@{base_url}"
        self.prefix = {"query": query_prefix, "passage": passage_prefix}
        if "e5" in model.lower() and not (query_prefix or passage_prefix):
            self.prefix = {"query": "query: ", "passage": "passage: "}
        self.batch_size = batch_size

    def embed(self, texts, kind="passage"):
        texts = [self.prefix[kind] + t for t in texts]
        vecs = []
        for i in range(0, len(texts), self.batch_size):
            body = json.dumps({"model": self.model, "input": texts[i:i + self.batch_size]}).encode("utf-8")
            req = urllib.request.Request(self.url, data=body, headers={"Content-Type": "application/json",
                                                                       "Authorization": "Bearer local"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read())["data"]
            vecs += [d["embedding"] for d in sorted(data, key=lambda d: d["index"])]
        return normalize_rows(vecs)


def make_embedder(spec):
    """'hash' | 'hf:<model>' | 'openai:<model>@<url>'"""
    if spec == "hash" or spec.startswith("hash:"):
        return HashEmbedder()
    if spec.startswith("hf:"):
        return HFEmbedder(spec[3:])
    if spec.startswith("openai:"):
        model, _, url = spec[7:].rpartition("@")
        if not model:
            raise SystemExit("use openai:<model>@<base-url>, e.g. openai:bge-m3@http://localhost:11434/v1")
        return OpenAIEmbedder(model, url)
    raise SystemExit(f"unknown embedder '{spec}'")
