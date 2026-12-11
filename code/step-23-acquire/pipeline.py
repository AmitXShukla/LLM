"""
pipeline.py
===========
The acquisition agent: a think-act-observe loop with a gate it cannot talk its
way past.

"Agent" has come to mean a chat model that improvises. That is exactly the
wrong shape for this job. Acquisition runs for weeks, touches other people's
servers, and produces a corpus whose defensibility depends on every single
decision being recorded. What you want is boring: a state machine over a list
of sources, where each transition is a typed tool call, every result is written
to a journal before anything else happens, and one transition is a hard refusal
that no amount of model output can override.

The loop
--------
    DISCOVERED -> RIGHTS_CHECKED -> FETCHED -> VERIFIED -> RECORDED
                       |                |
                       v                v
                   REFUSED          QUARANTINED

Four properties make it worth writing this way:

1. **The gate.** `RIGHTS_CHECKED` is the only route to `FETCHED`. A source whose
   ledger row is not cleared is never fetched - not fetched and discarded,
   never fetched. This is the whole reason the pipeline exists. Checking
   permission after downloading is not checking permission.

2. **Resumable.** Every transition appends one line to a journal before the
   next step runs. Kill the process at any point and re-run: it replays the
   journal, sees what is already done, and does only what remains. A week-long
   harvest that cannot survive a reboot will not finish.

3. **Verified, not just downloaded.** HTTP 200 is not success. Servers return
   login walls, rate-limit pages and "temporarily unavailable" notices with a
   200 and a `text/html` body, and those land in corpora constantly. Content
   that does not look like what was promised is quarantined, not stored.

4. **Scored on completion.** An agent is judged on how many sources reached
   `RECORDED` and how many needed a human - never on whether its narration read
   nicely. That is the evaluation point from the old version of this chapter,
   and it is the only one that survives contact with a real pipeline.

Run it
------
    python3 pipeline.py --smoke
    python3 pipeline.py --sources sources.jsonl --ledger ledger.jsonl \\
                        --state out/ --limit 50
"""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

CLEARED_BASES = {
    # Mirrors the vocabulary in code/step-20-speech/rights_ledger.py. One
    # vocabulary across the whole corpus, or the gate means nothing.
    "public-domain", "cc0", "cc-by", "cc-by-sa", "owner-permission",
    "faithful-reproduction-pd", "institution-licence", "consent-recorded",
}
FETCH_BLOCKED = {"cite-and-link-only", "train-only", "unknown",
                 "not-collected", "all-rights-reserved"}

MAX_RETRIES = 2
POLITE_DELAY = 1.0          # seconds between requests to the same host
MIN_BYTES = 64              # anything shorter is not a text, it is an error


# ---------------------------------------------------------------------------
# The journal
# ---------------------------------------------------------------------------
# Append-only, one JSON object per line, flushed immediately. The journal is
# the source of truth about what happened; the files on disk are just its
# consequence. If the two disagree, believe the journal and re-verify.

class Journal:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.entries = []
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self.entries.append(json.loads(line))

    def append(self, source_id, state, **extra):
        entry = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                 "source": source_id, "state": state, **extra}
        self.entries.append(entry)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            f.flush()                      # before the next step, not after
        return entry

    def state_of(self, source_id):
        """Replay. The last recorded state wins."""
        for entry in reversed(self.entries):
            if entry["source"] == source_id:
                return entry["state"]
        return "DISCOVERED"

    def attempts(self, source_id):
        return sum(1 for e in self.entries
                   if e["source"] == source_id and e["state"] == "FETCH_FAILED")


# ---------------------------------------------------------------------------
# The typed tools
# ---------------------------------------------------------------------------
# Each tool takes a source and returns (ok, payload, note). No free text, no
# model deciding what a result means. This is what "function calling" looks
# like once the schema is doing real work.

def tool_check_rights(source, ledger):
    row = ledger.get(source["id"])
    if row is None:
        return False, None, "no ledger row at all"
    basis = row.get("rights_basis", "unknown")
    if basis in FETCH_BLOCKED:
        return False, None, f"rights_basis '{basis}' does not permit fetching"
    if basis not in CLEARED_BASES:
        return False, None, f"rights_basis '{basis}' is not in the vocabulary"
    if not row.get("cleared_by"):
        return False, None, (
            f"basis '{basis}' is plausible but no one signed it off "
            f"(cleared_by is empty)")
    return True, row, f"cleared: {basis}, by {row['cleared_by']}"


def tool_fetch(source, fetcher):
    try:
        status, body = fetcher(source["url"])
    except Exception as exc:                       # network, DNS, timeout
        return False, None, f"fetch raised {type(exc).__name__}: {exc}"
    if status != 200:
        return False, None, f"HTTP {status}"
    return True, body, f"{len(body.encode('utf-8'))} bytes"


HTML_SMELL = ("<html", "<!doctype html", "<body", "sign in", "log in",
              "rate limit", "temporarily unavailable", "access denied",
              "captcha", "403 forbidden", "404 not found")


def tool_verify(source, body):
    """HTTP 200 is not success."""
    if body is None or len(body.encode("utf-8")) < MIN_BYTES:
        return False, None, f"only {len(body or '')} characters: not a text"

    lowered = body[:2000].lower()
    for smell in HTML_SMELL:
        if smell in lowered:
            return False, None, (f"body looks like a web page, not a text "
                                 f"(found {smell!r}) - a 200 with a login "
                                 f"wall is the commonest silent corruption")

    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    expected = source.get("sha256")
    if expected and digest != expected:
        return False, None, (f"sha256 mismatch: expected {expected[:12]}..., "
                             f"got {digest[:12]}...")

    script = source.get("expect_script")
    if script == "devanagari":
        hits = sum(1 for ch in body if "ऀ" <= ch <= "ॿ")
        letters = sum(1 for ch in body if ch.isalpha())
        if letters and hits / letters < 0.5:
            return False, None, (f"expected Devanagari, got "
                                 f"{hits / letters:.0%} of letters in it")
    return True, digest, f"sha256 {digest[:12]}..."


def tool_record(source, body, digest, out_dir, ledger_row):
    """Write the content *and* its provenance, together, atomically-ish."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = source["id"].replace("/", "_")

    (out_dir / f"{stem}.txt").write_text(body, encoding="utf-8")
    (out_dir / f"{stem}.json").write_text(json.dumps({
        "id": source["id"],
        "url": source["url"],
        "layer": source.get("layer"),
        "recension": source.get("recension"),
        "language": source.get("language"),
        "sha256": digest,
        "retrieved": time.strftime("%Y-%m-%d"),
        "rights_basis": ledger_row.get("rights_basis"),
        "cleared_by": ledger_row.get("cleared_by"),
        "rights_statement_url": ledger_row.get("rights_statement_url"),
        "machine_generated": False,
        "human_checked": False,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    return True, stem, f"{stem}.txt + {stem}.json"


# ---------------------------------------------------------------------------
# The loop
# ---------------------------------------------------------------------------

TERMINAL = {"RECORDED", "REFUSED", "QUARANTINED"}


def run(sources, ledger, journal, fetcher, out_dir, limit=None, delay=0.0):
    counts = {"RECORDED": 0, "REFUSED": 0, "QUARANTINED": 0, "SKIPPED": 0}
    fetches = 0
    done = 0

    for source in sources:
        sid = source["id"]
        state = journal.state_of(sid)

        # Idempotence. This is the line that makes a week-long run restartable.
        if state in TERMINAL:
            counts["SKIPPED"] += 1
            print(f"  skip      {sid}  (already {state})")
            continue
        if limit is not None and done >= limit:
            print(f"  stopping at --limit {limit}; re-run to continue")
            break
        done += 1

        # --- the gate -----------------------------------------------------
        ok, row, note = tool_check_rights(source, ledger)
        if not ok:
            journal.append(sid, "REFUSED", reason=note)
            counts["REFUSED"] += 1
            print(f"  REFUSED   {sid}  {note}")
            print(f"            not fetched. Nothing was downloaded.")
            continue
        journal.append(sid, "RIGHTS_CHECKED", note=note)

        # --- fetch, with bounded retries ----------------------------------
        body = None
        for attempt in range(1, MAX_RETRIES + 1):
            ok, body, note = tool_fetch(source, fetcher)
            fetches += 1
            if delay:
                time.sleep(delay)
            if ok:
                journal.append(sid, "FETCHED", note=note, attempt=attempt)
                break
            journal.append(sid, "FETCH_FAILED", reason=note, attempt=attempt)
            print(f"  retry {attempt}/{MAX_RETRIES} {sid}  {note}")
        else:
            journal.append(sid, "QUARANTINED", reason=f"fetch: {note}")
            counts["QUARANTINED"] += 1
            print(f"  QUARANTINE {sid}  gave up after {MAX_RETRIES}: {note}")
            continue

        # --- verify -------------------------------------------------------
        ok, digest, note = tool_verify(source, body)
        if not ok:
            journal.append(sid, "QUARANTINED", reason=f"verify: {note}")
            counts["QUARANTINED"] += 1
            print(f"  QUARANTINE {sid}  {note}")
            continue
        journal.append(sid, "VERIFIED", note=note)

        # --- record -------------------------------------------------------
        ok, stem, note = tool_record(source, body, digest, out_dir, row)
        journal.append(sid, "RECORDED", files=note, sha256=digest)
        counts["RECORDED"] += 1
        print(f"  RECORDED  {sid}  {note}")

    return counts, fetches


def scoreboard(counts, fetches, total):
    print()
    print("-" * 70)
    print(f"{total} source(s):  "
          f"{counts['RECORDED']} recorded, "
          f"{counts['REFUSED']} refused, "
          f"{counts['QUARANTINED']} quarantined, "
          f"{counts['SKIPPED']} already done")
    print(f"{fetches} network request(s) made")
    needs_human = counts["REFUSED"] + counts["QUARANTINED"]
    if needs_human:
        print(f"{needs_human} source(s) need a person. That number is the "
              f"output that matters:\nan agent's score is how much of the work "
              f"it finished, not how it narrated it.")


# ---------------------------------------------------------------------------
# Smoke: six sources, each failing in a way that really happens
# ---------------------------------------------------------------------------
VERSE = ("धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः । "
         "मामकाः पाण्डवाश्चैव किमकुर्वत सञ्जय ॥ "
         "दृष्ट्वा तु पाण्डवानीकं व्यूढं दुर्योधनस्तदा । "
         "आचार्यमुपसङ्गम्य राजा वचनमब्रवीत् ॥")

SOURCES = [
    {"id": "lib-a/bhg-1", "url": "https://lib-a.example.org/bhg1.txt",
     "layer": "primary-text", "recension": "critical-1945", "language": "sa",
     "expect_script": "devanagari"},
    {"id": "lib-b/mystery", "url": "https://lib-b.example.org/unknown.txt",
     "layer": "primary-text", "language": "sa"},
    {"id": "lib-c/loginwall", "url": "https://lib-c.example.org/ms.txt",
     "layer": "primary-text", "language": "sa"},
    {"id": "lib-d/flaky", "url": "https://lib-d.example.org/verse.txt",
     "layer": "primary-text", "language": "sa",
     "expect_script": "devanagari"},
    {"id": "lib-e/tampered", "url": "https://lib-e.example.org/verse.txt",
     "layer": "primary-text", "language": "sa",
     "sha256": "0" * 64},
    {"id": "lib-f/already", "url": "https://lib-f.example.org/done.txt",
     "layer": "primary-text", "language": "sa"},
]

LEDGER = {
    "lib-a/bhg-1": {"rights_basis": "public-domain", "cleared_by": "A. Shukla",
                    "rights_statement_url": "https://example.org/pd"},
    # No row for lib-b at all - the commonest real case.
    "lib-c/loginwall": {"rights_basis": "cc0", "cleared_by": "A. Shukla"},
    "lib-d/flaky": {"rights_basis": "cc-by", "cleared_by": "A. Shukla"},
    "lib-e/tampered": {"rights_basis": "cc0", "cleared_by": "A. Shukla"},
    "lib-f/already": {"rights_basis": "cc0", "cleared_by": "A. Shukla"},
}


class MockServer:
    """Every failure here is one that happens weekly in a real harvest."""

    def __init__(self):
        self.calls = []
        self.flaky_seen = 0

    def __call__(self, url):
        self.calls.append(url)
        if "lib-a" in url:
            return 200, VERSE
        if "lib-c" in url:
            # 200, and a login wall. The silent killer.
            return 200, ("<!DOCTYPE html><html><body><h1>Sign in</h1>"
                         "<p>This collection requires an institutional "
                         "login.</p></body></html>")
        if "lib-d" in url:
            self.flaky_seen += 1
            if self.flaky_seen == 1:
                raise TimeoutError("read timed out")
            return 200, VERSE
        if "lib-e" in url:
            return 200, VERSE                      # fine, but sha256 declared
        if "lib-f" in url:
            return 200, VERSE
        return 404, ""


def smoke():
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        journal = Journal(tmp / "journal.jsonl")
        # Pretend a previous run already finished lib-f.
        journal.append("lib-f/already", "RECORDED", files="(previous run)")

        server = MockServer()
        print("=== run 1 ===")
        counts, fetches = run(SOURCES, LEDGER, journal, server, tmp / "corpus")
        scoreboard(counts, fetches, len(SOURCES))

        refused_urls = [u for u in server.calls if "lib-b" in u]

        print("\n=== run 2: same inputs, nothing should happen ===")
        server2 = MockServer()
        journal2 = Journal(tmp / "journal.jsonl")
        counts2, fetches2 = run(SOURCES, LEDGER, journal2, server2,
                                tmp / "corpus")
        scoreboard(counts2, fetches2, len(SOURCES))

        recorded = sorted(p.name for p in (tmp / "corpus").glob("*.json"))
        sidecar = json.loads((tmp / "corpus" / "lib-a_bhg-1.json")
                             .read_text(encoding="utf-8"))

        checks = {
            "clean source recorded":
                counts["RECORDED"] == 2,                    # lib-a, lib-d
            "source with no ledger row refused":
                counts["REFUSED"] == 1,
            "refused source was NEVER fetched":
                refused_urls == [],
            "login wall caught despite HTTP 200":
                counts["QUARANTINED"] == 2,                 # lib-c, lib-e
            "transient failure retried then succeeded":
                server.flaky_seen == 2,
            "previous run's work skipped":
                counts["SKIPPED"] == 1,
            "run 2 made zero network requests":
                fetches2 == 0,
            "run 2 recorded nothing new":
                counts2["RECORDED"] == 0,
            "every source now terminal":
                counts2["SKIPPED"] == len(SOURCES),
            "content and provenance written together":
                recorded == ["lib-a_bhg-1.json", "lib-d_flaky.json"],
            "provenance carries the clearance":
                sidecar["cleared_by"] == "A. Shukla"
                and sidecar["rights_basis"] == "public-domain",
            "provenance starts unchecked by a human":
                sidecar["human_checked"] is False,
        }
        print()
        for name, passed in checks.items():
            print(f"  {'ok  ' if passed else 'FAIL'}  {name}")
        ok = all(checks.values())
        print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
        return 0 if ok else 1


def real_fetcher(url):
    import urllib.request
    request = urllib.request.Request(
        url, headers={"User-Agent": "corpus-harvester/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.status, response.read().decode("utf-8", "replace")


def main(argv=None):
    p = argparse.ArgumentParser(description="Resumable acquisition pipeline.")
    p.add_argument("--sources", type=Path, help="JSONL: id, url, layer, ...")
    p.add_argument("--ledger", type=Path, help="JSONL of cleared rights rows")
    p.add_argument("--state", type=Path, default=Path("out"))
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--delay", type=float, default=POLITE_DELAY)
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()
    if not (args.sources and args.ledger):
        p.error("give --sources and --ledger, or --smoke")

    def read_jsonl(path):
        return [json.loads(line) for line
                in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    sources = read_jsonl(args.sources)
    ledger = {row["id"]: row for row in read_jsonl(args.ledger)}
    journal = Journal(args.state / "journal.jsonl")

    counts, fetches = run(sources, ledger, journal, real_fetcher,
                          args.state / "corpus", args.limit, args.delay)
    scoreboard(counts, fetches, len(sources))
    return 0


if __name__ == "__main__":
    sys.exit(main())
