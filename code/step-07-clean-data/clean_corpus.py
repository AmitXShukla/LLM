"""
clean_corpus.py
===============
Turns a pile of collected documents into a corpus you can defend.

Run it:

    pip install regex
    python clean_corpus.py                      # runs on the built-in sample docs
    python clean_corpus.py --data ./data --out ./corpus

The pipeline, in the order it must run:

    load -> normalize -> quality filter -> exact dedup -> near dedup
         -> contamination check -> split by source -> write

Order is not decorative. Normalize before deduplicating, or two identical
documents with different Unicode spellings survive as "different". Deduplicate
before splitting, or the same verse lands on both sides of your train/test
line and your Step 10 numbers become fiction.

The near-duplicate stage is the one people skip, and for Sanskrit it is the one
that matters most. The same verse appears across dozens of sources with small
differences in punctuation, transliteration, or attached commentary. Exact
hashing catches none of that. Skip this stage and your model memorises instead
of learning — you saw exactly what that looks like in Step 2.

MinHash is implemented here in ~30 lines of stdlib rather than pulled from
`datasketch`, for the same reason BPE was in Step 3: it is short enough to
read, and once you have read it you can reason about the threshold instead of
guessing at it.
"""

import argparse
import hashlib
import json
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import regex

DEV = regex.compile(r"[\u0900-\u097F]")
DANDA, DOUBLE_DANDA = "\u0964", "\u0965"


# ---------------------------------------------------------------------------
# 1. Normalize. Same NFC rule as everywhere else in this book.
# ---------------------------------------------------------------------------
def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = regex.sub(r"[ \t]+", " ", text)
    return "\n".join(ln.strip() for ln in text.splitlines()).strip()


# ---------------------------------------------------------------------------
# 2. Quality filters. Start crude. Crude filters catch most of the damage.
# ---------------------------------------------------------------------------
def devanagari_ratio(text: str) -> float:
    meaningful = [c for c in text if not c.isspace()]
    if not meaningful:
        return 0.0
    return len(DEV.findall("".join(meaningful))) / len(meaningful)


def repetition_ratio(text: str) -> float:
    """Fraction of lines that are duplicates of another line in the same doc.
    High values mean page headers, running footers, or a scraper that looped."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) < 2:
        return 0.0
    return 1 - (len(set(lines)) / len(lines))


def quality_report(text: str, min_chars: int = 100) -> tuple[bool, str]:
    """Return (keep?, reason). Always return the reason — a filter you cannot
    audit is a filter you will not trust in three months."""
    if len(text) < min_chars:
        return False, "too short"
    if devanagari_ratio(text) < 0.60:
        return False, f"devanagari only {devanagari_ratio(text):.0%} (OCR failure or wrong language?)"
    if repetition_ratio(text) > 0.30:
        return False, f"{repetition_ratio(text):.0%} repeated lines (headers/footers?)"
    return True, "ok"


# ---------------------------------------------------------------------------
# 3. Exact dedup. Cheap, fast, do it first.
# ---------------------------------------------------------------------------
def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# 4. Near-duplicate detection: MinHash + LSH banding, from scratch.
# ---------------------------------------------------------------------------
def shingles(text: str, k: int = 5) -> set[str]:
    """Character k-grams. Character shingles, not word shingles, because
    Sanskrit word boundaries move around under sandhi — the same passage can
    have completely different 'words' and nearly identical characters."""
    s = regex.sub(r"\s+", " ", text)
    return {s[i:i + k] for i in range(max(len(s) - k + 1, 1))}


def minhash(text: str, num_perm: int = 64, k: int = 5) -> list[int]:
    """A signature of `num_perm` numbers. Two documents with similar shingle
    sets get similar signatures — that is the whole trick. We fake the
    permutations with salted hashes, which is what the real libraries do too."""
    sh = shingles(text, k)
    sig = []
    for i in range(num_perm):
        salt = str(i).encode()
        sig.append(min(int(hashlib.blake2b(salt + g.encode(), digest_size=8).hexdigest(), 16)
                       for g in sh))
    return sig


def jaccard_estimate(a: list[int], b: list[int]) -> float:
    """Fraction of matching signature slots ~= Jaccard similarity of the
    original shingle sets. This is why MinHash exists: an O(num_perm)
    comparison instead of comparing two full sets."""
    return sum(1 for x, y in zip(a, b) if x == y) / len(a)


def near_dedup(docs: list[dict], threshold: float = 0.7,
               bands: int = 16, num_perm: int = 64) -> tuple[list[dict], list[tuple]]:
    """LSH banding: split each signature into bands, and only compare documents
    that share an identical band. This turns an all-pairs comparison into
    something that runs on a real corpus."""
    rows = num_perm // bands
    for d in docs:
        d["_sig"] = minhash(d["text"], num_perm)

    buckets = defaultdict(list)
    for idx, d in enumerate(docs):
        for b in range(bands):
            band = tuple(d["_sig"][b * rows:(b + 1) * rows])
            buckets[(b, band)].append(idx)

    candidates = set()
    for members in buckets.values():
        if len(members) > 1:
            for i, x in enumerate(members):
                for y in members[i + 1:]:
                    candidates.add((min(x, y), max(x, y)))

    dropped, pairs = set(), []
    for i, j in sorted(candidates):
        if i in dropped or j in dropped:
            continue
        sim = jaccard_estimate(docs[i]["_sig"], docs[j]["_sig"])
        if sim >= threshold:
            # Keep the longer document — it usually has the commentary attached.
            keep, drop = (i, j) if len(docs[i]["text"]) >= len(docs[j]["text"]) else (j, i)
            dropped.add(drop)
            pairs.append((docs[keep]["id"], docs[drop]["id"], sim))

    kept = [d for idx, d in enumerate(docs) if idx not in dropped]
    for d in kept:
        d.pop("_sig", None)
    return kept, pairs


# ---------------------------------------------------------------------------
# 5. Contamination check. Do this BEFORE training, not after.
# ---------------------------------------------------------------------------
def contamination(docs: list[dict], eval_texts: list[str],
                  threshold: float = 0.8) -> list[tuple]:
    """Any training document that contains your evaluation set is a lie you
    will tell yourself in Step 10, and you will not know you told it.

    Note the metric change. Deduplication asks "are these two documents the
    same?" and Jaccard is right for that. Contamination asks a *one-sided*
    question: "is my test item hiding inside this training document?" A test
    verse buried in a 500-page anthology has a Jaccard score near zero and a
    containment score of 1.0. Use Jaccard here and you will find nothing and
    conclude you are clean.
    """
    hits = []
    for n, ev in enumerate(eval_texts):
        ev_sh = shingles(ev)
        for d in docs:
            overlap = len(ev_sh & shingles(d["text"])) / len(ev_sh)
            if overlap >= threshold:
                hits.append((d["id"], n, overlap))
    return hits


# ---------------------------------------------------------------------------
# 6. Split by SOURCE, never by line.
# ---------------------------------------------------------------------------
def split_by_source(docs: list[dict], ratios=(0.9, 0.05, 0.05)) -> dict:
    """Group by source, then assign whole sources to splits.

    Split by line and the same verse appears on both sides — your validation
    loss then measures memorisation and calls it generalisation. Assign by
    source hash so the split is deterministic and reproducible.
    """
    by_source = defaultdict(list)
    for d in docs:
        by_source[d["source"]].append(d)

    out = {"train": [], "val": [], "test": []}
    for source, group in sorted(by_source.items()):
        r = int(hashlib.sha256(source.encode()).hexdigest(), 16) % 1000 / 1000
        name = "train" if r < ratios[0] else ("val" if r < ratios[0] + ratios[1] else "test")
        out[name].extend(group)
    return out


# ---------------------------------------------------------------------------
# Built-in sample: real-looking mess, so the file runs with zero setup.
# ---------------------------------------------------------------------------
VERSE = ("धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः ।\n"
         "मामकाः पाण्डवाश्चैव किमकुर्वत सञ्जय ॥\n"
         "दृष्ट्वा तु पाण्डवानीकं व्यूढं दुर्योधनस्तदा ।\n"
         "आचार्यमुपसङ्गम्य राजा वचनमब्रवीत् ॥\n")

SAMPLE_DOCS = [
    # a clean text
    {"id": "gita-1", "source": "gretil", "text": VERSE},
    # byte-identical copy from another site -> exact dedup catches it
    {"id": "gita-2", "source": "wikisource", "text": VERSE},
    # same verse, different punctuation + a commentary line -> only near dedup catches it
    {"id": "gita-3", "source": "sacred-texts",
     "text": VERSE.replace("।", "।।").replace("॥", "॥ ") + "इति प्रथमोऽध्यायः ।\n"},
    # a genuinely different text
    {"id": "subhashita-1", "source": "gretil",
     "text": ("विद्या ददाति विनयं विनयाद्याति पात्रताम् ।\n"
              "पात्रत्वाद्धनमाप्नोति धनाद्धर्मं ततः सुखम् ॥\n"
              "सर्वे भवन्तु सुखिनः सर्वे सन्तु निरामयाः ।\n"
              "सर्वे भद्राणि पश्यन्तु मा कश्चिद्दुःखभाग्भवेत् ॥\n")},
    # OCR failure: extracted as legacy-font garbage -> quality filter catches it
    {"id": "manuscript-ocr", "source": "scan-batch-7",
     "text": "Ÿ‚Ÿàd Ê ŸÊ⁄UÊÿáÊ Ÿ◊— Ÿ‚Ÿàd Ê ŸÊ⁄UÊÿáÊ " * 6},
    # a scraper that looped -> repetition filter catches it
    {"id": "loop-scrape", "source": "blog-crawl",
     "text": "ॐ नमः शिवाय ।\n" * 20},
    # too short to be useful
    {"id": "fragment", "source": "blog-crawl", "text": "ॐ ।\n"},
]

# The verse you plan to evaluate on. It is sitting in your training data.
EVAL_SET = ["विद्या ददाति विनयं विनयाद्याति पात्रताम् ।\n"
            "पात्रत्वाद्धनमाप्नोति धनाद्धर्मं ततः सुखम् ॥\n"]


def load_docs(data_dir: Path | None) -> list[dict]:
    if data_dir is None:
        return [dict(d) for d in SAMPLE_DOCS]
    docs = []
    for p in sorted(data_dir.rglob("*.txt")):
        docs.append({"id": p.stem, "source": p.parent.name, "text": p.read_text("utf-8")})
    return docs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=None, help="folder of .txt files, grouped in per-source subfolders")
    ap.add_argument("--out", default="corpus")
    ap.add_argument("--near-threshold", type=float, default=0.7)
    args = ap.parse_args()

    docs = load_docs(Path(args.data) if args.data else None)
    print(f"loaded {len(docs)} documents\n")

    # --- normalize ---------------------------------------------------------
    for d in docs:
        d["text"] = normalize(d["text"])

    # --- quality -----------------------------------------------------------
    print("=== quality filter ===")
    kept = []
    for d in docs:
        ok, reason = quality_report(d["text"])
        print(f"  {'KEEP' if ok else 'DROP'}  {d['id']:<16} {reason}")
        if ok:
            kept.append(d)
    print(f"  -> {len(kept)}/{len(docs)} survive\n")

    # --- exact dedup -------------------------------------------------------
    print("=== exact dedup ===")
    seen, exact = {}, []
    for d in kept:
        h = content_hash(d["text"])
        if h in seen:
            print(f"  DROP  {d['id']:<16} byte-identical to {seen[h]}")
            exact.append(d["id"])
        else:
            seen[h] = d["id"]
    kept = [d for d in kept if d["id"] not in exact]
    print(f"  -> {len(kept)} remain\n")

    # --- near dedup --------------------------------------------------------
    print(f"=== near dedup (MinHash, threshold {args.near_threshold}) ===")
    kept, pairs = near_dedup(kept, threshold=args.near_threshold)
    for keep_id, drop_id, sim in pairs:
        print(f"  DROP  {drop_id:<16} ~{sim:.0%} similar to {keep_id}")
    if not pairs:
        print("  (nothing found — check your threshold before believing this)")
    print(f"  -> {len(kept)} remain\n")

    # --- contamination -----------------------------------------------------
    print("=== contamination check against the eval set ===")
    hits = contamination(kept, EVAL_SET)
    for doc_id, n, sim in hits:
        print(f"  LEAK  {doc_id:<16} ~{sim:.0%} similar to eval item {n}")
    kept = [d for d in kept if d["id"] not in {h[0] for h in hits}]
    print(f"  -> {len(kept)} remain after removing leaks\n")

    # --- split -------------------------------------------------------------
    splits = split_by_source(kept)
    print("=== split by source ===")
    for name, group in splits.items():
        srcs = sorted({d["source"] for d in group})
        print(f"  {name:<6} {len(group):>2} docs  sources={srcs}")

    # --- write, with provenance -------------------------------------------
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, group in splits.items():
        (out / f"{name}.txt").write_text("\n".join(d["text"] for d in group), "utf-8")
    manifest = {name: [{"id": d["id"], "source": d["source"], "chars": len(d["text"])}
                       for d in group] for name, group in splits.items()}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), "utf-8")

    total = sum(len(d["text"]) for d in kept)
    print(f"\nwrote {out}/train.txt, val.txt, test.txt and manifest.json  ({total:,} chars kept)")
    print("The manifest is not optional. Without it you cannot legally release anything,")
    print("and you cannot answer 'where did this line come from?' six months from now.")


if __name__ == "__main__":
    main()
