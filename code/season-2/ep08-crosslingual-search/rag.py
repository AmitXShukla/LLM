"""
rag.py — answer from the client's own documents, with citations, in any language
================================================================================

RAG = Retrieval-Augmented Generation:
  1. RETRIEVE  the few passages most related to the question (our index)
  2. AUGMENT   paste them into the prompt, each labelled with its id
  3. GENERATE  ask the model to answer ONLY from those passages, cite the id
               in [square brackets], and say [NOT_FOUND] if they don't answer it

Why a business wants this: the model doesn't need re-training when the policy
changes (update the passages, rebuild the index), and every answer points to
the paragraph it came from, so an agent or auditor can check it.

    python rag.py --index hf_BAAI_bge-m3 --base-url http://localhost:8000/v1 --model Qwen/Qwen3-4B-Instruct-2507 \
        --question "premium late ho gaya, kitne din tak bhar sakte hain"
    python rag.py --index hf_BAAI_bge-m3 --base-url http://localhost:8000/v1 --model Qwen/Qwen3-4B-Instruct-2507 --eval

--eval runs every question in data/queries.jsonl and checks:
  retrieved     the right passage was among those we pasted in
  cited_right   the answer cites a right passage
  cites_valid   every cited id was really in the prompt (no invented sources)
  not_found     [NOT_FOUND] appears exactly when no passage answers the question
"""

import argparse
import json
import re
import urllib.request
from pathlib import Path

from search import ranked
from vector_index import ROOT, Index, reciprocal_rank_fusion

SYSTEM = ("You answer customer and student questions using ONLY the PASSAGES provided. "
          "Cite the id of every passage you use in square brackets, for example [insuranceplus-grace]. "
          "Reply in the same language and script as the QUESTION, in at most three sentences. "
          "If the passages do not contain the answer, reply with [NOT_FOUND] followed by one short sentence "
          "saying you don't have that information. Never use outside knowledge.")

CITATION = re.compile(r"\[([a-z0-9][a-z0-9.\-]*)\]")


def build_prompt(question, passages):
    blocks = "\n\n".join(f"[{p['id']}] {p['text']}" for p in passages)
    return f"PASSAGES:\n{blocks}\n\nQUESTION: {question}"


def chat(base_url, model, messages, timeout=120):
    body = json.dumps({"model": model, "messages": messages, "temperature": 0, "max_tokens": 300}).encode()
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer local"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"] or ""


class RAG:
    def __init__(self, index, base_url, model, k=3, hybrid=None, min_score=None):
        self.index = Index.load(index)
        self.hybrid = Index.load(hybrid) if hybrid else None
        self.base_url, self.model, self.k, self.min_score = base_url, model, k, min_score

    def retrieve(self, question):
        results = ranked(self.index, question, self.k * 2)
        if self.min_score is not None and (not results or results[0][1] < self.min_score):
            return []                                    # nothing similar enough: don't even ask
        if self.hybrid:
            results = reciprocal_rank_fusion([results, ranked(self.hybrid, question, self.k * 2)], top=self.k)
        return [p for p, _ in results[: self.k]]

    def answer(self, question):
        passages = self.retrieve(question)
        if not passages:
            return "[NOT_FOUND] I don't have that information.", []
        reply = chat(self.base_url, self.model, [{"role": "system", "content": SYSTEM},
                                                 {"role": "user", "content": build_prompt(question, passages)}])
        return reply, passages


def grade(q, reply, passages):
    shown = {p["id"] for p in passages}
    cited = set(CITATION.findall(reply)) - {"not_found"}
    nf = "[NOT_FOUND]" in reply
    row = {"cites_valid": cited <= shown, "not_found": nf == (not q["gold"])}
    if q["gold"]:
        row["retrieved"] = bool(shown & set(q["gold"]))
        row["cited_right"] = bool(cited & set(q["gold"]))
    return row


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--index", required=True)
    p.add_argument("--hybrid", default=None, help="second index to fuse with (e.g. hash)")
    p.add_argument("--base-url", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("-k", type=int, default=3, help="passages pasted into the prompt")
    p.add_argument("--min-score", type=float, default=None,
                   help="if the best match scores below this, answer [NOT_FOUND] without asking the model")
    p.add_argument("--question")
    p.add_argument("--eval", action="store_true")
    p.add_argument("--queries", default=str(ROOT / "data" / "queries.jsonl"))
    args = p.parse_args(argv)

    rag = RAG(args.index, args.base_url, args.model, args.k, args.hybrid, args.min_score)
    if args.question:
        reply, passages = rag.answer(args.question)
        print("retrieved:", ", ".join(p["id"] for p in passages) or "(none)")
        print("\n" + reply)
        return
    if not args.eval:
        p.error("give --question or --eval")

    queries = [json.loads(line) for line in Path(args.queries).read_text(encoding="utf-8").splitlines() if line]
    rows = []
    out_dir = ROOT / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "rag_answers.jsonl", "w", encoding="utf-8") as f:
        for q in queries:
            reply, passages = rag.answer(q["text"])
            row = {"id": q["id"], "lang": q["lang"], "question": q["text"], "gold": q["gold"],
                   "retrieved": [p["id"] for p in passages], "answer": reply, "scores": grade(q, reply, passages)}
            rows.append(row)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{q['id']} {q['lang']:<8} {row['scores']}")

    def pct(key, subset):
        vals = [r["scores"][key] for r in subset if key in r["scores"]]
        return f"{100 * sum(vals) / len(vals):.0f}% (n={len(vals)})" if vals else "–"

    answerable = [r for r in rows if r["gold"]]
    print(f"\nretrieved    {pct('retrieved', answerable)}\ncited_right  {pct('cited_right', answerable)}\n"
          f"cites_valid  {pct('cites_valid', rows)}\nnot_found    {pct('not_found', rows)}\n"
          f"saved -> {out_dir / 'rag_answers.jsonl'}")


if __name__ == "__main__":
    main()
