"""
build_index.py — embed every passage once and save the vectors
===============================================================

    python build_index.py --embedder hash                                   # letters only, offline
    python build_index.py --embedder hf:intfloat/multilingual-e5-small      # meaning, multilingual
    python build_index.py --embedder hf:BAAI/bge-m3
    python build_index.py --embedder openai:bge-m3@http://localhost:11434/v1

Saves index/<name>/ with vectors.npy (one row per passage), meta.jsonl (the
passages themselves) and info.json (which embedder, when). Build an index once;
search it many times. Rebuild whenever the passages or the embedder change:
vectors from two different embedders can never be compared.
"""

import argparse
import json
import time
from pathlib import Path

from embedders import make_embedder
from vector_index import ROOT, Index, safe_name


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--embedder", required=True)
    p.add_argument("--corpus", default=str(ROOT / "data" / "corpus.jsonl"))
    p.add_argument("--name", default=None, help="index name (default: from the embedder)")
    args = p.parse_args(argv)

    passages = [json.loads(line) for line in Path(args.corpus).read_text(encoding="utf-8").splitlines() if line]
    t0 = time.time()
    index = Index.build(passages, make_embedder(args.embedder))
    name = args.name or safe_name(args.embedder)
    index.save(ROOT / "index" / name)
    print(f"{index.info['n']} passages -> {index.info['dim']}-number vectors in {time.time() - t0:.1f}s "
          f"-> index/{name}/")


if __name__ == "__main__":
    main()
