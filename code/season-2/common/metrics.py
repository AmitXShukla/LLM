"""
metrics.py — how we decide whether the fine-tune was worth it
=============================================================

A client does not pay for "the model feels better." They pay for numbers:
"intent accuracy went from 52% to 91%", "replies in the right script went from
60% to 99%." Every eval record lists the checks that matter for it in
`meta.checks`. This file implements those checks with no extra dependencies, so
the scoring is transparent and you can explain every number on camera.

Available checks
----------------
chrf                 character n-gram F-score vs. the reference answer (0-100).
                     Robust for Indic languages, where word-level metrics break
                     on sandhi, agglutination and spelling variation.
chrf:<field>         chrF on one field of a JSON answer, e.g. chrf:reply
script:<name>        the answer is mostly in this script (devanagari, arabic,
                     tamil, telugu, kannada, latin). "script:auto" uses meta.script.
json:<f1>,<f2>       answer is valid JSON and these fields match the reference.
citation             the verse reference (e.g. 2.47) in the reference appears.
escalate             answer contains [ESCALATE] exactly when the reference does.
not_found            answer contains [NOT_FOUND] exactly when the reference does.
"""

import json
import re
import unicodedata
from collections import Counter

# ---------------------------------------------------------------------------
# Scripts. Unicode blocks are the simplest reliable way to tell scripts apart.
# ---------------------------------------------------------------------------
SCRIPTS = {
    "devanagari": [(0x0900, 0x097F), (0xA8E0, 0xA8FF)],
    "arabic": [(0x0600, 0x06FF), (0x0750, 0x077F), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)],
    "tamil": [(0x0B80, 0x0BFF)],
    "telugu": [(0x0C00, 0x0C7F)],
    "kannada": [(0x0C80, 0x0CFF)],
    "latin": [(0x0041, 0x005A), (0x0061, 0x007A), (0x00C0, 0x024F)],
}


def script_of(ch):
    cp = ord(ch)
    for name, ranges in SCRIPTS.items():
        if any(lo <= cp <= hi for lo, hi in ranges):
            return name
    return None


def script_shares(text):
    """Fraction of letters belonging to each script (digits/punctuation ignored)."""
    counts = Counter(s for s in map(script_of, text) if s)
    total = sum(counts.values())
    return {k: v / total for k, v in counts.items()} if total else {}


def dominant_script(text):
    shares = script_shares(text)
    return max(shares, key=shares.get) if shares else None


def script_ok(text, expected, threshold=0.7):
    """True if at least `threshold` of the letters are in the expected script.

    Why 0.7 and not 1.0? Real replies legitimately contain brand names, OTP,
    'UPI', 'KYC' in Latin letters. We care that the customer gets their language.
    """
    return script_shares(text).get(expected, 0.0) >= threshold


# ---------------------------------------------------------------------------
# chrF (Popović 2015). Character n-grams, whitespace removed, beta=2 weights
# recall twice as much as precision — the standard setting.
# ---------------------------------------------------------------------------
def _ngrams(text, n):
    text = re.sub(r"\s+", "", unicodedata.normalize("NFC", text))
    return Counter(text[i:i + n] for i in range(len(text) - n + 1))


def chrf(hyp, ref, max_n=6, beta=2.0):
    if not hyp.strip() or not ref.strip():
        return 0.0
    precisions, recalls = [], []
    for n in range(1, max_n + 1):
        h, r = _ngrams(hyp, n), _ngrams(ref, n)
        if not h or not r:
            continue
        overlap = sum((h & r).values())
        precisions.append(overlap / sum(h.values()))
        recalls.append(overlap / sum(r.values()))
    if not precisions:
        return 0.0
    p = sum(precisions) / len(precisions)
    rc = sum(recalls) / len(recalls)
    if p == 0 and rc == 0:
        return 0.0
    b2 = beta * beta
    return 100.0 * (1 + b2) * p * rc / (b2 * p + rc)


# ---------------------------------------------------------------------------
# JSON answers. Small models often wrap JSON in prose or ```json fences; we
# extract the first {...} object, because that is what production code does too.
# ---------------------------------------------------------------------------
def extract_json(text):
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    m = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            return None
    return None


def _norm(v):
    return str(v).strip().lower()


# ---------------------------------------------------------------------------
# Citations and control tags
# ---------------------------------------------------------------------------
VERSE_REF = re.compile(r"(\d{1,2})\s*[.:।]\s*(\d{1,3})")
DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def verse_refs(text):
    return set(VERSE_REF.findall(text.translate(DEVANAGARI_DIGITS)))


def has_tag(text, tag):
    return tag in text


# ---------------------------------------------------------------------------
# The dispatcher: run every check listed on a record
# ---------------------------------------------------------------------------
def score(record, hyp):
    """Return {check_name: value}. Booleans are pass/fail; chrF is 0-100."""
    meta = record.get("meta", {})
    ref = record["output"]
    out = {}
    checks = meta.get("checks", [])
    structured = any(c.startswith(("json:", "chrf:")) for c in checks) or meta.get("script_field")
    # Parse once: None means "the model did not produce usable JSON".
    hyp_json = extract_json(hyp) if structured else None
    ref_json = json.loads(ref) if structured else None
    for check in checks:
        if check == "chrf":
            out["chrf"] = chrf(hyp, ref)
        elif check.startswith("chrf:"):
            field = check.split(":", 1)[1]
            got = (hyp_json or {}).get(field, "")
            out[check] = chrf(str(got), str(ref_json.get(field, "")))
        elif check.startswith("script:"):
            name = check.split(":", 1)[1]
            if name == "auto":
                name = meta["script"]
            # For JSON answers, check the human-facing reply, not the keys.
            target = hyp
            if meta.get("script_field"):
                target = str((hyp_json or {}).get(meta["script_field"], ""))
            # One column for every language, so the summary reads "right script: 97%".
            out["right_script"] = script_ok(target, name)
        elif check.startswith("json:"):
            fields = check.split(":", 1)[1].split(",")
            out["json_valid"] = hyp_json is not None
            for f in fields:
                out[f"field:{f}"] = bool(hyp_json) and _norm(hyp_json.get(f)) == _norm(ref_json.get(f))
        elif check == "citation":
            want = verse_refs(ref)
            out["citation"] = bool(want) and want <= verse_refs(hyp)
        elif check == "escalate":
            out["escalate"] = has_tag(hyp, "[ESCALATE]") == has_tag(ref, "[ESCALATE]")
        elif check == "not_found":
            out["not_found"] = has_tag(hyp, "[NOT_FOUND]") == has_tag(ref, "[NOT_FOUND]")
        else:
            raise ValueError(f"{record['id']}: unknown check '{check}'")
    return out


def summarize(rows):
    """Average every check over all rows; also per language.

    rows: list of {"lang": ..., "scores": {...}}
    Booleans become percentages, so everything reads on a 0-100 scale.
    n and n_by_lang are always included: a score without its sample size misleads.
    """
    def agg(subset):
        sums, counts = Counter(), Counter()
        for r in subset:
            for k, v in r["scores"].items():
                sums[k] += float(v) * (100.0 if isinstance(v, bool) else 1.0)
                counts[k] += 1
        return {k: round(sums[k] / counts[k], 1) for k in sorted(sums)}

    langs = sorted({r["lang"] for r in rows})
    return {
        "overall": agg(rows),
        "by_lang": {lang: agg([r for r in rows if r["lang"] == lang]) for lang in langs},
        "n": len(rows),
        "n_by_lang": {lang: sum(r["lang"] == lang for r in rows) for lang in langs},
    }
