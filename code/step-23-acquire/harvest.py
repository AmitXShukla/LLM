"""
harvest.py
==========
Find out what exists before you try to download any of it.

Every acquisition project starts in the wrong place: somebody finds a PDF and
saves it. Six months later there are 9,000 files, no idea which library they
came from, three copies of the same text under different names, and no way to
ask anyone for permission because nothing can be named.

The right first move is to harvest **metadata**, not content. Catalogues are
small, fast, usually openly licensed, and they tell you the two things that
decide everything downstream: **what this object is**, and **what the holder
says you may do with it**.

Two standards carry almost all of it, and both are plain text over HTTP:

  IIIF - the International Image Interoperability Framework. A *manifest* is a
  JSON document describing one object: its label, its pages ("canvases"), image
  service URLs, structured metadata, and - the field that matters most here -
  a `rights` statement. Libraries publish manifests precisely so that other
  people can build on their collections.

  OAI-PMH - Open Archives Initiative Protocol for Metadata Harvesting. An XML
  endpoint that hands you catalogue records in pages, with a resumption token
  to continue. Nearly every institutional repository speaks it.

This file reads both, normalises them into one row per source, and - the part
that makes it worth having - **flags every record that does not state its
rights**. A record with no rights field is not a record you may use; it is a
question you have not asked yet.

Run it
------
    python3 harvest.py --smoke
    python3 harvest.py --iiif https://example.org/iiif/ms-1234/manifest.json
    python3 harvest.py --oai https://repo.example.org/oai --set sanskrit-mss
    python3 harvest.py --iiif-file local_manifest.json --out sources.jsonl
"""

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

USER_AGENT = "corpus-harvester/1.0"          # polite, and says nothing personal


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def strip_ns(tag):
    """'{http://...}title' -> 'title'. XML namespaces carry no information we
    need here, and stripping them makes the parser work against every slightly
    different repository without a namespace table."""
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def flatten(value):
    """IIIF values arrive as strings, lists, or language maps. Make them text."""
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        parts = [flatten(v) for v in value]
        return "; ".join(p for p in parts if p)
    if isinstance(value, dict):
        if "@value" in value:                       # IIIF 2.x language string
            return str(value["@value"])
        # IIIF 3.0 language map: {"en": ["..."], "none": ["..."]}
        for key in ("en", "none"):
            if key in value:
                return flatten(value[key])
        return flatten(list(value.values()))
    return str(value)


# ---------------------------------------------------------------------------
# IIIF
# ---------------------------------------------------------------------------
# Version 2 and version 3 use different key names for the same things. Any
# real harvester meets both, usually in the same week, so handle both rather
# than discovering it later.

def parse_iiif_manifest(text):
    data = json.loads(text) if isinstance(text, str) else text

    version = 3 if "id" in data and "items" in data else 2
    if version == 3:
        identifier = data.get("id")
        label = flatten(data.get("label"))
        rights = data.get("rights")
        statement = flatten((data.get("requiredStatement") or {}).get("value"))
        canvases = [c for c in data.get("items", [])
                    if c.get("type") == "Canvas"] or data.get("items", [])
    else:
        identifier = data.get("@id")
        label = flatten(data.get("label"))
        rights = data.get("license")
        statement = flatten(data.get("attribution"))
        sequences = data.get("sequences") or []
        canvases = sequences[0].get("canvases", []) if sequences else []

    metadata = {}
    for pair in data.get("metadata", []) or []:
        key = flatten(pair.get("label"))
        if key:
            metadata[key] = flatten(pair.get("value"))

    return {
        "kind": "iiif",
        "iiif_version": version,
        "identifier": identifier,
        "title": label,
        "rights_statement_url": rights,
        "attribution": statement,
        "pages": len(canvases),
        "metadata": metadata,
    }


# ---------------------------------------------------------------------------
# OAI-PMH
# ---------------------------------------------------------------------------
# Dublin Core is a flat list of 15 element names, repeated as needed. It is
# thin, and it is universal, which is the trade.

DC_FIELDS = ("title", "creator", "contributor", "subject", "description",
             "publisher", "date", "type", "format", "identifier", "source",
             "language", "relation", "coverage", "rights")


def parse_oai_listrecords(text):
    """Return (records, resumption_token). Follow the token or you get page 1
    of a 40,000-record catalogue and think that is all there is."""
    root = ET.fromstring(text)
    records, token = [], None

    for element in root.iter():
        name = strip_ns(element.tag)
        if name == "resumptionToken":
            token = (element.text or "").strip() or None
        if name != "record":
            continue

        row = {"kind": "oai", "deleted": False, "metadata": {}}
        for child in element.iter():
            child_name = strip_ns(child.tag)
            if child_name == "header" and child.get("status") == "deleted":
                row["deleted"] = True
            elif child_name == "identifier" and "identifier" not in row:
                row["identifier"] = (child.text or "").strip()
            elif child_name == "datestamp":
                row["datestamp"] = (child.text or "").strip()
            elif child_name in DC_FIELDS:
                value = (child.text or "").strip()
                if value:
                    row["metadata"].setdefault(child_name, []).append(value)

        meta = row["metadata"]
        row["title"] = "; ".join(meta.get("title", [])) or None
        row["language"] = "; ".join(meta.get("language", [])) or None
        row["date"] = "; ".join(meta.get("date", [])) or None
        rights = meta.get("rights", [])
        row["rights_statement_url"] = next(
            (r for r in rights if r.startswith("http")), None)
        row["rights_text"] = "; ".join(r for r in rights
                                       if not r.startswith("http")) or None
        records.append(row)
    return records, token


# ---------------------------------------------------------------------------
# One row per source, shaped for the rights ledger
# ---------------------------------------------------------------------------
# The ledger in code/step-20-speech/rights_ledger.py is the gate everything
# passes through. Harvesting produces *candidate* rows for it: never a cleared
# row, because clearing one is a decision a person makes.

KNOWN_OPEN = (
    "creativecommons.org/publicdomain/zero",
    "creativecommons.org/publicdomain/mark",
    "creativecommons.org/licenses/by/",
    "creativecommons.org/licenses/by-sa/",
    "rightsstatements.org/vocab/NoC-",     # No Copyright
    "rightsstatements.org/vocab/CNE",      # Copyright Not Evaluated - NOT open
)


def to_ledger_row(record, layer="manuscript-images", language=None):
    rights_url = record.get("rights_statement_url")
    problems = []

    if not rights_url and not record.get("rights_text"):
        problems.append("no rights statement in the catalogue record")
    if rights_url and "CNE" in rights_url:
        problems.append("rights statement is 'Copyright Not Evaluated': "
                        "the holder has not decided, so neither can you")

    # Everything starts as 'unknown'. The harvester's job is to collect the
    # evidence, not to award a clearance.
    row = {
        "id": (record.get("identifier") or "?").rstrip("/").rsplit("/", 1)[-1],
        "title": record.get("title") or "(untitled)",
        "layer": layer,
        "language": language or record.get("language") or "",
        "source": record.get("identifier"),
        "rights_basis": "unknown",
        "rights_statement_url": rights_url,
        "harvested_from": record["kind"],
    }
    if record.get("pages"):
        row["pages"] = record["pages"]
    if record.get("attribution"):
        row["attribution"] = record["attribution"]

    looks_open = bool(rights_url) and any(k in rights_url for k in KNOWN_OPEN[:5])
    row["_suggest"] = ("faithful-reproduction-pd" if looks_open
                       else "cite-and-link-only")
    row["_problems"] = problems
    return row


def report(rows):
    print(f"{'id':<24} {'pages':>5} {'from':<5}  rights")
    print("-" * 84)
    for row in rows:
        rights = row["rights_statement_url"] or "(none stated)"
        print(f"{row['id'][:24]:<24} {row.get('pages', 0) or 0:>5} "
              f"{row['harvested_from']:<5}  {rights[:44]}")
        for problem in row["_problems"]:
            print(f"{'':<24} {'':>5} {'':<5}  ! {problem}")
        print(f"{'':<24} {'':>5} {'':<5}  -> suggest rights_basis: "
              f"{row['_suggest']}")

    print("-" * 84)
    clean = [r for r in rows if not r["_problems"]]
    print(f"{len(rows)} record(s) harvested, {len(clean)} with a usable rights "
          f"statement, {len(rows) - len(clean)} needing a human")
    print("Nothing here is cleared. These are candidate ledger rows: put them "
          "through\nrights_ledger.py and decide each one by hand.")


# ---------------------------------------------------------------------------
# Fetching, when you point it at a real server
# ---------------------------------------------------------------------------

def fetch(url, delay=1.0):
    """One request, politely. Rate limiting is not optional: a harvester that
    hammers a university library gets the whole institution blocked, and you
    will deserve it."""
    import time
    import urllib.request

    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        body = response.read().decode("utf-8", "replace")
    time.sleep(delay)
    return body


def harvest_oai(base_url, set_spec=None, prefix="oai_dc", max_pages=20):
    """Follow the resumption token, and stop politely."""
    from urllib.parse import urlencode

    params = {"verb": "ListRecords", "metadataPrefix": prefix}
    if set_spec:
        params["set"] = set_spec
    url = f"{base_url}?{urlencode(params)}"

    all_records, pages = [], 0
    while url and pages < max_pages:
        records, token = parse_oai_listrecords(fetch(url))
        all_records += records
        pages += 1
        print(f"  page {pages}: {len(records)} record(s)"
              + (f", token {token[:24]}..." if token else ", last page"))
        url = (f"{base_url}?{urlencode({'verb': 'ListRecords', 'resumptionToken': token})}"
               if token else None)
    if url:
        print(f"  ! stopped at {max_pages} pages. Re-run with --max-pages, and "
              f"record the last token so the harvest is resumable.")
    return all_records


# ---------------------------------------------------------------------------
# Smoke: both formats, parsed from strings, with one deliberately bad record
# ---------------------------------------------------------------------------
IIIF3 = """
{"@context": "http://iiif.io/api/presentation/3/context.json",
 "id": "https://example-library.org/iiif/ms-1234/manifest.json",
 "type": "Manifest",
 "label": {"en": ["Ramayana, palm-leaf folios"]},
 "rights": "https://creativecommons.org/publicdomain/mark/1.0/",
 "requiredStatement": {"label": {"en": ["Attribution"]},
                       "value": {"en": ["Example Library, Public Domain Mark"]}},
 "metadata": [{"label": {"en": ["Shelfmark"]}, "value": {"en": ["MS Sansk. 1234"]}},
              {"label": {"en": ["Script"]}, "value": {"en": ["Grantha"]}},
              {"label": {"en": ["Date"]}, "value": {"en": ["17th century"]}}],
 "items": [{"id": "c1", "type": "Canvas"}, {"id": "c2", "type": "Canvas"},
           {"id": "c3", "type": "Canvas"}]}
"""

IIIF2 = """
{"@context": "http://iiif.io/api/presentation/2/context.json",
 "@id": "https://example-museum.org/iiif/ms-9/manifest",
 "@type": "sc:Manifest",
 "label": "Devimahatmya manuscript",
 "license": "https://rightsstatements.org/vocab/CNE/1.0/",
 "attribution": "Example Museum",
 "sequences": [{"canvases": [{"@id": "c1"}, {"@id": "c2"}]}]}
"""

OAI = """<?xml version="1.0" encoding="UTF-8"?>
<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">
 <ListRecords>
  <record><header>
     <identifier>oai:repo.example.org:sa-0012</identifier>
     <datestamp>2026-04-11</datestamp></header>
   <metadata><oai_dc:dc xmlns:oai_dc="http://www.openarchives.org/OAI/2.0/oai_dc/"
                        xmlns:dc="http://purl.org/dc/elements/1.1/">
     <dc:title>Rigveda samhita, Shakala recension</dc:title>
     <dc:language>san</dc:language>
     <dc:date>1890</dc:date>
     <dc:rights>https://creativecommons.org/publicdomain/zero/1.0/</dc:rights>
   </oai_dc:dc></metadata></record>
  <record><header>
     <identifier>oai:repo.example.org:sa-0013</identifier>
     <datestamp>2026-04-11</datestamp></header>
   <metadata><oai_dc:dc xmlns:oai_dc="http://www.openarchives.org/OAI/2.0/oai_dc/"
                        xmlns:dc="http://purl.org/dc/elements/1.1/">
     <dc:title>Commentary on the Gita, unknown terms</dc:title>
     <dc:language>san</dc:language>
   </oai_dc:dc></metadata></record>
  <resumptionToken>abc123</resumptionToken>
 </ListRecords>
</OAI-PMH>
"""


def smoke():
    rows = []

    for name, text in (("IIIF 3.0", IIIF3), ("IIIF 2.x", IIIF2)):
        record = parse_iiif_manifest(text)
        print(f"{name}: {record['title']!r}, {record['pages']} page(s), "
              f"{len(record['metadata'])} metadata field(s)")
        for key, value in record["metadata"].items():
            print(f"    {key}: {value}")
        rows.append(to_ledger_row(record, language="sa"))

    records, token = parse_oai_listrecords(OAI)
    print(f"\nOAI-PMH: {len(records)} record(s), resumption token {token!r}")
    print("  (a token means there are more pages - follow it or you harvest "
          "only page 1)")
    for record in records:
        rows.append(to_ledger_row(record, layer="primary-text"))

    print()
    report(rows)

    # Explicit checks, so a silent change in any parser fails here.
    checks = {
        "four rows": len(rows) == 4,
        "iiif3 pages": rows[0].get("pages") == 3,
        "iiif3 open rights": rows[0]["_suggest"] == "faithful-reproduction-pd",
        "iiif2 CNE flagged": any("Copyright Not Evaluated" in p
                                 for p in rows[1]["_problems"]),
        "oai cc0 recognised": rows[2]["_suggest"] == "faithful-reproduction-pd",
        "oai missing rights flagged": bool(rows[3]["_problems"]),
        "resumption token read": token == "abc123",
    }
    print()
    for name, passed in checks.items():
        print(f"  {'ok ' if passed else 'FAIL'}  {name}")
    ok = all(checks.values())
    print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Harvest catalogue metadata first.")
    p.add_argument("--iiif", help="a IIIF manifest URL")
    p.add_argument("--iiif-file", type=Path, help="a local manifest")
    p.add_argument("--oai", help="an OAI-PMH base URL")
    p.add_argument("--set", dest="set_spec", help="OAI set to restrict to")
    p.add_argument("--max-pages", type=int, default=20)
    p.add_argument("--layer", default="manuscript-images")
    p.add_argument("--lang", default=None)
    p.add_argument("--out", type=Path, help="write candidate ledger rows here")
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke()

    rows = []
    if args.iiif_file:
        rows.append(to_ledger_row(
            parse_iiif_manifest(args.iiif_file.read_text(encoding="utf-8")),
            args.layer, args.lang))
    if args.iiif:
        rows.append(to_ledger_row(parse_iiif_manifest(fetch(args.iiif)),
                                  args.layer, args.lang))
    if args.oai:
        for record in harvest_oai(args.oai, args.set_spec,
                                  max_pages=args.max_pages):
            if not record["deleted"]:
                rows.append(to_ledger_row(record, args.layer, args.lang))
    if not rows:
        p.error("give --iiif, --iiif-file or --oai, or --smoke")

    report(rows)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"\ncandidate rows -> {args.out}")
        print("Next: edit each rights_basis by hand, then "
              "rights_ledger.py --ledger <file> --strict")
    return 0


if __name__ == "__main__":
    sys.exit(main())
