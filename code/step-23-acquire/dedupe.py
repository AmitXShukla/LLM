"""
dedupe.py
=========
The same text, five times, under five names - and the one case where you must
*not* merge.

Classical texts are republished endlessly. One GRETIL file becomes a university
mirror, a devotional website, a PDF, somebody's GitHub repo, and an archive
snapshot. Train on all five and you have quietly weighted that passage five
times. Exact hashing will not catch it: one copy has Windows line endings, one
lost its diacritics, one added a header, one uses a different danda.

So: near-duplicate detection. Shingling, MinHash, and banding - the standard
three-step, written out in plain Python so you can see what it actually does.

The part that is specific to this book
--------------------------------------
A naive deduplicator is *dangerous* here, and this is worth stating plainly.

Two recensions of the same passage are often 90-95% identical. The 5% is the
entire object of study: it is how a claim changed as it was transmitted. A
deduplicator that merges them has not cleaned your corpus, it has destroyed the
evidence - silently, and in a way no later step can recover.

This file therefore refuses to merge documents whose declared `recension`,
`witness` or `layer` differ. It reports them as a **variant group: keep both**,
and that report is an input to the collation work in Step 24, not a problem to
be fixed. Deduplication is only ever allowed to remove *redundant copies of the
same witness*.

Run it
------
    python3 dedupe.py --smoke
    python3 dedupe.py --in sources.jsonl --text-field text --out clusters.json
"""

import argparse
import json
import re
import sys
import unicodedata
import zlib
from pathlib import Path

SHINGLE = 5          # characters per shingle. Character n-grams, not words:
                     # sandhi means Sanskrit word boundaries are a guess, and
                     # a wrong guess puts the whole signature off.
NUM_HASH = 128       # signature length
BANDS = 16           # 16 bands x 8 rows = 128. Candidate threshold ~0.71.
ROWS = NUM_HASH // BANDS
VERIFY_AT = 0.80     # exact Jaccard needed to call it a duplicate.
                     # Deliberately aggressive, and that is only safe because
                     # of the guard below: because recensions, witnesses and
                     # layers can never be merged whatever their similarity,
                     # the threshold only has to separate *copies* from
                     # *unrelated texts*. Without the guard you would have to
                     # set it timidly high - and still merge the wrong things.
                     # Short texts force the hand too: 13 characters of English
                     # boilerplate on a one-verse document costs 0.16 of
                     # Jaccard, so a verse-level corpus needs more slack than a
                     # chapter-level one.
MERSENNE = (1 << 61) - 1


# ---------------------------------------------------------------------------
# Normalising: aggressive for comparison, never written back
# ---------------------------------------------------------------------------
# Everything here is destructive. It exists only to decide "is this the same
# text?" The normalised form is thrown away; the original file is untouched.

DANDA = dict.fromkeys(map(ord, "।॥|"), " ")
PUNCT = dict.fromkeys(map(ord, ".,;:!?\"'()[]{}-–—*_`"), " ")


def normalise(text):
    text = unicodedata.normalize("NFC", text)
    text = text.translate(DANDA).translate(PUNCT)
    text = re.sub(r"\d+", " ", text)         # verse numbers differ by edition
    text = text.lower()                       # no-op for Devanagari, matters
    text = re.sub(r"\s+", " ", text)          # for romanised copies
    return text.strip()


def shingles(text, k=SHINGLE):
    """Set of stable 32-bit hashes of character k-grams.

    crc32, not the built-in hash(): hash() is salted per process, so the same
    document would get a different signature on every run and nothing would be
    reproducible."""
    text = normalise(text)
    if len(text) < k:
        return {zlib.crc32(text.encode("utf-8"))} if text else set()
    return {zlib.crc32(text[i:i + k].encode("utf-8"))
            for i in range(len(text) - k + 1)}


# ---------------------------------------------------------------------------
# MinHash
# ---------------------------------------------------------------------------
# For each of NUM_HASH random permutations, keep the smallest hashed shingle.
# The chance that two sets share that minimum equals their Jaccard similarity -
# that is the whole trick, and it means a few hundred integers stand in for a
# document of any length.

def _coefficients(n=NUM_HASH, seed=0x5EED):
    pairs, state = [], seed
    for _ in range(n):
        state = (state * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
        a = (state >> 17) | 1                      # must be odd / non-zero
        state = (state * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
        b = state >> 17
        pairs.append((a % MERSENNE, b % MERSENNE))
    return pairs


COEFFS = _coefficients()


def signature(shingle_set):
    if not shingle_set:
        return [0] * NUM_HASH
    return [min((a * s + b) % MERSENNE for s in shingle_set) for a, b in COEFFS]


def jaccard(set_a, set_b):
    if not set_a and not set_b:
        return 1.0
    union = len(set_a | set_b)
    return len(set_a & set_b) / union if union else 0.0


def estimated_jaccard(sig_a, sig_b):
    return sum(x == y for x, y in zip(sig_a, sig_b)) / len(sig_a)


# ---------------------------------------------------------------------------
# Banding: find candidates without comparing every pair to every other
# ---------------------------------------------------------------------------
# 10,000 documents is 50 million pairs. Banding turns that into a dictionary
# lookup: split each signature into BANDS strips, and two documents become
# candidates if any one strip matches exactly.

def candidate_pairs(signatures):
    pairs = set()
    for band in range(BANDS):
        buckets = {}
        start = band * ROWS
        for index, sig in enumerate(signatures):
            key = tuple(sig[start:start + ROWS])
            buckets.setdefault(key, []).append(index)
        for members in buckets.values():
            for i in range(len(members)):
                for j in range(i + 1, len(members)):
                    pairs.add((members[i], members[j]))
    return pairs


class Union:
    """Union-find, so a chain of near-duplicates becomes one cluster."""

    def __init__(self, n):
        self.parent = list(range(n))

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def join(self, x, y):
        rx, ry = self.find(x), self.find(y)
        if rx != ry:
            self.parent[ry] = rx


# ---------------------------------------------------------------------------
# The guard: what may never be merged
# ---------------------------------------------------------------------------

SEPARATING_FIELDS = ("recension", "witness", "layer", "language")


def separation(doc_a, doc_b):
    """Return the field that forbids merging these two, or None."""
    for field in SEPARATING_FIELDS:
        va, vb = doc_a.get(field), doc_b.get(field)
        if va and vb and va != vb:
            return field
    return None


# ---------------------------------------------------------------------------
# Which copy to keep
# ---------------------------------------------------------------------------
# Not the longest, and not the first one you happened to download. The copy
# with the best *provenance*, because that is the one you can defend later.

def provenance_score(doc):
    score, why = 0, []
    if doc.get("rights_statement_url"):
        score += 3
        why.append("+3 rights statement")
    if doc.get("source", "").startswith("http"):
        score += 2
        why.append("+2 resolvable source")
    if doc.get("recension"):
        score += 2
        why.append("+2 recension declared")
    if doc.get("edition") or doc.get("date"):
        score += 1
        why.append("+1 edition/date")
    if doc.get("encoding_checked"):
        score += 1
        why.append("+1 encoding checked")
    if doc.get("retrieved"):
        score += 1
        why.append("+1 retrieval date")
    return score, why


def cluster(docs, text_field="text", verify_at=VERIFY_AT):
    shingle_sets = [shingles(d.get(text_field, "")) for d in docs]
    signatures = [signature(s) for s in shingle_sets]

    duplicates, variants = [], []
    union = Union(len(docs))

    for i, j in sorted(candidate_pairs(signatures)):
        exact = jaccard(shingle_sets[i], shingle_sets[j])
        if exact < verify_at:
            continue                      # banding over-generates; this filters
        field = separation(docs[i], docs[j])
        if field:
            variants.append({"a": i, "b": j, "similarity": exact,
                             "separated_by": field,
                             "a_value": docs[i].get(field),
                             "b_value": docs[j].get(field)})
        else:
            duplicates.append({"a": i, "b": j, "similarity": exact,
                               "estimated": estimated_jaccard(signatures[i],
                                                              signatures[j])})
            union.join(i, j)

    groups = {}
    for index in range(len(docs)):
        groups.setdefault(union.find(index), []).append(index)

    clusters = []
    for members in groups.values():
        scored = sorted(((provenance_score(docs[m])[0], m) for m in members),
                        reverse=True)
        clusters.append({"keep": scored[0][1],
                         "drop": [m for _, m in scored[1:]],
                         "members": members})
    clusters.sort(key=lambda c: c["keep"])
    return clusters, duplicates, variants


def report(docs, clusters, duplicates, variants):
    keeper = {m: entry["keep"] for entry in clusters for m in entry["members"]}
    print("Near-duplicate clusters")
    print("-" * 78)
    removed = 0
    for entry in clusters:
        if len(entry["members"]) == 1:
            continue
        keep = docs[entry["keep"]]
        score, why = provenance_score(keep)
        print(f"  keep  [{entry['keep']}] {keep.get('id', '?')}   "
              f"provenance {score}: {', '.join(why) or 'nothing declared'}")
        for index in entry["drop"]:
            other = docs[index]
            sim = next((p["similarity"] for p in duplicates
                        if index in (p["a"], p["b"])), 0.0)
            print(f"  drop  [{index}] {other.get('id', '?')}   "
                  f"jaccard {sim:.3f}, provenance {provenance_score(other)[0]}")
            removed += 1
        print()

    # One line per pair of *clusters*. Five redundant copies of one witness
    # would otherwise raise the same warning five times.
    seen, grouped = set(), []
    for v in variants:
        key = (keeper.get(v["a"], v["a"]), keeper.get(v["b"], v["b"]),
               v["separated_by"])
        if key in seen:
            continue
        seen.add(key)
        grouped.append({**v, "a": key[0], "b": key[1]})

    if grouped:
        print("Variant groups - KEEP BOTH")
        print("-" * 78)
        for v in grouped:
            print(f"  [{v['a']}] {docs[v['a']].get('id', '?')}  vs  "
                  f"[{v['b']}] {docs[v['b']].get('id', '?')}")
            print(f"      jaccard {v['similarity']:.3f} - near-identical, but "
                  f"{v['separated_by']} differs: "
                  f"{v['a_value']!r} vs {v['b_value']!r}")
            print(f"      -> not a duplicate. This is transmission evidence. "
                  f"Send it to Step 24.")
        print()

    singles = sum(1 for c in clusters if len(c["members"]) == 1)
    print("-" * 78)
    print(f"{len(docs)} document(s) in: {singles} unique, "
          f"{removed} redundant copy/copies to drop, "
          f"{len(grouped)} variant pair(s) preserved")
    if grouped:
        print("A deduplicator that merged those variant pairs would have "
              "deleted\nthe only record that the text changed. That is why the "
              "guard exists.")


# ---------------------------------------------------------------------------
# Smoke
# ---------------------------------------------------------------------------
VERSE = ("धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः । "
         "मामकाः पाण्डवाश्चैव किमकुर्वत सञ्जय ॥")

# Same witness, five sloppy copies: whitespace, verse numbers, a stray header,
# different danda, trailing junk. All of these should collapse to one.
COPIES = [
    VERSE,
    "  " + VERSE.replace(" । ", "।  ").replace("॥", "॥ 1.1") + "\n",
    "Chapter 1\n\n" + VERSE.replace("।", "|").replace("॥", "||"),
    VERSE + "   \n\n(end of verse)",
    VERSE.replace(" ", "  "),
]

DOCS = [
    {"id": "gretil/bhagavadgita", "recension": "critical-1945",
     "witness": "BORI", "layer": "primary-text", "language": "sa",
     "source": "https://gretil.example.org/bhg.htm",
     "rights_statement_url": "https://creativecommons.org/publicdomain/zero/1.0/",
     "edition": "BORI critical", "encoding_checked": True,
     "retrieved": "2026-11-02", "text": COPIES[0]},
    {"id": "mirror-university/bhg.txt", "recension": "critical-1945",
     "witness": "BORI", "layer": "primary-text", "language": "sa",
     "source": "https://mirror.example.edu/bhg.txt", "text": COPIES[1]},
    {"id": "devotional-site/gita-ch1", "recension": "critical-1945",
     "witness": "BORI", "layer": "primary-text", "language": "sa",
     "text": COPIES[2]},
    {"id": "random-github/gita.md", "recension": "critical-1945",
     "witness": "BORI", "layer": "primary-text", "language": "sa",
     "text": COPIES[3]},
    {"id": "archive-snapshot/bhg", "recension": "critical-1945",
     "witness": "BORI", "layer": "primary-text", "language": "sa",
     "source": "https://web.example.org/snap/bhg", "text": COPIES[4]},

    # A different witness of the *same* verse: one word differs. A naive
    # deduplicator eats this. It is the single most valuable row here.
    {"id": "kashmir-recension/bhg-1.1", "recension": "kashmiri",
     "witness": "Sarada-MS-7", "layer": "primary-text", "language": "sa",
     "source": "https://example.org/kashmir/bhg",
     "rights_statement_url": "https://creativecommons.org/publicdomain/mark/1.0/",
     "text": VERSE.replace("समवेता", "समुपेता")},

    # The same words, but it is a commentary layer, not the text.
    {"id": "shankara-bhashya/1.1-lemma", "recension": "critical-1945",
     "witness": "BORI", "layer": "commentary", "language": "sa",
     "source": "https://example.org/bhashya", "text": VERSE + " इति"},

    # Genuinely unrelated.
    {"id": "gretil/meghaduta", "recension": "vallabhadeva",
     "witness": "V", "layer": "primary-text", "language": "sa",
     "source": "https://gretil.example.org/megh.htm",
     "text": "कश्चित्कान्ताविरहगुरुणा स्वाधिकारात्प्रमत्तः "
             "शापेनास्तंगमितमहिमा वर्षभोग्येण भर्तुः ॥"},
]


def smoke():
    clusters, duplicates, variants = cluster(DOCS)
    report(DOCS, clusters, duplicates, variants)

    big = max(clusters, key=lambda c: len(c["members"]))
    kept_ids = {DOCS[c["keep"]]["id"] for c in clusters}

    checks = {
        "five sloppy copies collapsed to one":
            len(big["members"]) == 5,
        "the best-provenance copy is the keeper":
            DOCS[big["keep"]]["id"] == "gretil/bhagavadgita",
        "kashmiri recension NOT merged":
            "kashmir-recension/bhg-1.1" in kept_ids,
        "commentary layer NOT merged":
            "shankara-bhashya/1.1-lemma" in kept_ids,
        "unrelated text untouched":
            "gretil/meghaduta" in kept_ids,
        "both near-identical non-duplicates reported as variants":
            len({(v["separated_by"]) for v in variants}) == 2,
        "variant separation named":
            {v["separated_by"] for v in variants} == {"recension", "layer"},
        "minhash estimate tracks exact jaccard":
            all(abs(p["estimated"] - p["similarity"]) < 0.25
                for p in duplicates),
    }
    print()
    for name, passed in checks.items():
        print(f"  {'ok  ' if passed else 'FAIL'}  {name}")
    ok = all(checks.values())
    print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Near-duplicate detection that "
                                            "refuses to merge recensions.")
    p.add_argument("--in", dest="infile", type=Path, help="JSONL of documents")
    p.add_argument("--text-field", default="text")
    p.add_argument("--verify-at", type=float, default=VERIFY_AT)
    p.add_argument("--out", type=Path)
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    if not args.infile:
        p.error("give --in or --smoke")

    docs = [json.loads(line) for line in
            args.infile.read_text(encoding="utf-8").splitlines() if line.strip()]
    clusters, duplicates, variants = cluster(docs, args.text_field,
                                             args.verify_at)
    report(docs, clusters, duplicates, variants)
    if args.out:
        args.out.write_text(json.dumps(
            {"clusters": clusters, "duplicates": duplicates,
             "variants": variants}, indent=2, ensure_ascii=False),
            encoding="utf-8")
        print(f"\n-> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
