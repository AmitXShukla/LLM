"""
eval_retrieval.py — does search find the right passage, in every language?
==========================================================================

Same habit as every Season 2 episode: decide how to grade, then compare
contenders on the same test set. Each test question in data/queries.jsonl
lists the passage(s) that answer it.

  recall@1   the right passage is the TOP result
  recall@5   the right passage is somewhere in the top 5 (what RAG sees)
  MRR        mean reciprocal rank: 1 if first, 1/2 if second, 1/3 if third...

Reported overall, per query language, and split into SAME-SCRIPT questions
(question and passage share an alphabet) and CROSS-SCRIPT questions (e.g. a
Tamil question whose answer is in Devanagari). Cross-script is where
letter-based search fails and multilingual embeddings earn their keep.

    python eval_retrieval.py --index hash
    python eval_retrieval.py --index hash --index hf_BAAI_bge-m3 --hybrid hf_BAAI_bge-m3+hash
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from search import ranked
from vector_index import ROOT, Index, reciprocal_rank_fusion

PASSAGE_SCRIPT = {"gita": "devanagari"}          # everything else in the corpus is English (latin)


def passage_script(pid):
    return PASSAGE_SCRIPT.get(pid.split("-")[0], "latin")


def evaluate(get_ranking, queries, k=5):
    rows = []
    for q in queries:
        if not q["gold"]:
            continue
        ids = [p["id"] for p, _ in get_ranking(q["text"], k)]
        rank = next((i for i, pid in enumerate(ids, 1) if pid in q["gold"]), None)
        cross = q["script"] != passage_script(q["gold"][0])
        rows.append({"id": q["id"], "lang": q["lang"], "cross_script": cross, "rank": rank,
                     "r1": rank == 1, "r5": rank is not None and rank <= k, "rr": 1.0 / rank if rank else 0.0})
    return rows


def agg(rows):
    n = len(rows)
    if not n:
        return {"n": 0, "recall@1": 0.0, "recall@5": 0.0, "MRR": 0.0}
    return {"n": n, "recall@1": 100 * sum(r["r1"] for r in rows) / n,
            "recall@5": 100 * sum(r["r5"] for r in rows) / n, "MRR": sum(r["rr"] for r in rows) / n}


def table(results, groups):
    head = ["index", "n"] + [f"{g} R@1" for g in groups] + [f"{g} R@5" for g in groups] + ["MRR (all)"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for name, rows in results.items():
        a = {g: agg([r for r in rows if g == "all" or (g == "cross-script") == r["cross_script"]]) for g in groups}
        cells = [name, str(a["all"]["n"])] + [f"{a[g]['recall@1']:.0f}" for g in groups] + \
                [f"{a[g]['recall@5']:.0f}" for g in groups] + [f"{a['all']['MRR']:.2f}"]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def by_lang_table(results):
    langs = sorted({r["lang"] for rows in results.values() for r in rows})
    head = ["index"] + langs
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for name, rows in results.items():
        cells = [name] + [f"{agg([r for r in rows if r['lang'] == lang])['recall@5']:.0f}" for lang in langs]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--index", action="append", default=[], help="index name; repeat to compare")
    p.add_argument("--hybrid", action="append", default=[], help="A+B: fuse two indexes")
    p.add_argument("--queries", default=str(ROOT / "data" / "queries.jsonl"))
    p.add_argument("-k", type=int, default=5)
    args = p.parse_args(argv)

    queries = [json.loads(line) for line in Path(args.queries).read_text(encoding="utf-8").splitlines() if line]
    results = {}
    for name in args.index:
        idx = Index.load(name)
        results[name] = evaluate(lambda q, k, idx=idx: ranked(idx, q, k), queries, args.k)
    for spec in args.hybrid:
        a, b = (Index.load(x) for x in spec.split("+"))
        results[spec] = evaluate(lambda q, k, a=a, b=b: reciprocal_rank_fusion(
            [ranked(a, q, 2 * k), ranked(b, q, 2 * k)], top=k), queries, args.k)
    if not results:
        p.error("give at least one --index or --hybrid")

    groups = ["all", "same-script", "cross-script"]
    text = "\n".join([
        "# Retrieval results", "",
        "R@1 / R@5 = % of questions whose right passage is ranked 1st / in the top 5. Higher is better.", "",
        table(results, groups), "", "## recall@5 per question language", "", by_lang_table(results), ""])
    out = ROOT / "results" / "RETRIEVAL.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    misses = defaultdict(list)
    for name, rows in results.items():
        misses[name] = [r["id"] for r in rows if not r["r5"]]
    (ROOT / "results" / "misses.json").write_text(json.dumps(misses, indent=2))
    print(text)
    print(f"saved -> {out}  (questions missed in the top 5: results/misses.json)")


if __name__ == "__main__":
    main()
