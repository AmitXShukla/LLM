"""
data.py — the one data format used by every Season 2 episode
============================================================

Business data rarely arrives clean. A client hands you an FAQ spreadsheet, a
dump of support tickets, or a folder of books. We turn all of it into ONE simple
"seed" format, one JSON object per line:

    {
      "id":     "hi-claim-003",          # unique, so results can be traced back
      "task":   "support",               # which system prompt to use (see prompts.json)
      "lang":   "hi",                    # language code, for per-language scores
      "input":  "<what the customer wrote>",
      "output": "<the answer we want>",
      "meta":   {"checks": ["chrf", "script:devanagari"], ...}   # how to score it
    }

Why our own format instead of the trainer's? Because the seed file is what you
review with the client and a native speaker. It must be readable by humans. The
trainer's format (chat messages) is generated from it by `to_chat()`.
"""

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

REQUIRED = ("id", "task", "lang", "input", "output")


# ---------------------------------------------------------------------------
# Reading and writing JSONL
# ---------------------------------------------------------------------------
def load_jsonl(path):
    """Read a JSONL file. Errors name the line number, because a broken line in
    a 2,000-line client file is otherwise painful to find."""
    records = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, start=1):
            line = line.strip()
            if not line or line.startswith("//"):
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"{path}:{n}: not valid JSON ({e})") from None
    return records


def write_jsonl(records, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            # ensure_ascii=False keeps Devanagari / Urdu / Tamil readable in the file
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def validate(records, prompts=None):
    """Return a list of human-readable problems. Empty list = good to train."""
    problems, seen = [], set()
    for i, r in enumerate(records):
        where = r.get("id", f"record #{i}")
        for k in REQUIRED:
            if not str(r.get(k, "")).strip():
                problems.append(f"{where}: missing '{k}'")
        if r.get("id") in seen:
            problems.append(f"{where}: duplicate id")
        seen.add(r.get("id"))
        if prompts is not None and r.get("task") not in prompts:
            problems.append(f"{where}: task '{r.get('task')}' has no system prompt")
        # Structured tasks must have a parseable gold answer, or scoring is meaningless.
        checks = r.get("meta", {}).get("checks", [])
        if any(c.startswith("json:") for c in checks):
            try:
                json.loads(r["output"])
            except (json.JSONDecodeError, KeyError):
                problems.append(f"{where}: output must be valid JSON for json: checks")
    return problems


# ---------------------------------------------------------------------------
# Converting to the trainer's format
# ---------------------------------------------------------------------------
def to_chat(record, system_prompt):
    """Seed record -> TRL 'conversational prompt-completion' example.

    The prompt (system + user) and the completion (assistant) are kept apart so
    the trainer computes loss on the ANSWER only. Same idea as Step 11 of the
    book, now with a system prompt that carries the business rules.
    """
    return {
        "prompt": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": record["input"]},
        ],
        "completion": [{"role": "assistant", "content": record["output"]}],
    }


def messages_for(record, system_prompt):
    """The messages we send at evaluation / inference time (no answer)."""
    return to_chat(record, system_prompt)["prompt"]


def load_prompts(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Splitting
# ---------------------------------------------------------------------------
def split(records, eval_frac=0.2, seed=13):
    """Stratified split by (task, lang), so every language shows up in eval.

    A random split on a small multilingual set can easily put all Kannada
    examples in training and none in eval — and you would never notice.
    """
    groups = defaultdict(list)
    for r in records:
        groups[(r["task"], r["lang"])].append(r)
    rng = random.Random(seed)
    train, held = [], []
    for key in sorted(groups):
        items = groups[key][:]
        rng.shuffle(items)
        k = max(1, round(len(items) * eval_frac)) if len(items) > 1 else 0
        held += items[:k]
        train += items[k:]
    return train, held


def stats(records):
    """Counts you should look at before every training run."""
    by = Counter((r["task"], r["lang"]) for r in records)
    lines = [f"{len(records)} records"]
    for (task, lang), n in sorted(by.items()):
        lines.append(f"  {task:<12} {lang:<6} {n}")
    return "\n".join(lines)
