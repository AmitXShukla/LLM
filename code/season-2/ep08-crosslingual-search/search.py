"""
search.py — ask in any language, see what comes back
====================================================

    python search.py --index hash "karm karo, phal ki chinta mat karo"
    python search.py --index hf_intfloat_multilingual-e5-small "பலனை எதிர்பார்க்காமல் கடமையைச் செய்"
    python search.py --index hf_BAAI_bge-m3 --hybrid hash "BAL 8080 kya hai"

--hybrid adds a second index (usually the letter-based 'hash' one) and fuses
the two rankings: meaning finds paraphrases and other languages, letters find
exact codes and numbers.
"""

import argparse

from embedders import make_embedder
from vector_index import Index, reciprocal_rank_fusion


def ranked(index, query, k):
    vec = make_embedder(index.info["embedder"]).embed([query], kind="query")[0]
    return index.search(vec, k)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("query")
    p.add_argument("--index", required=True, help="index name under index/, or a folder")
    p.add_argument("--hybrid", default=None, help="second index to fuse with")
    p.add_argument("-k", type=int, default=5)
    args = p.parse_args(argv)

    main_index = Index.load(args.index)
    results = ranked(main_index, args.query, args.k * 2)
    label = main_index.info["embedder"]
    if args.hybrid:
        results = reciprocal_rank_fusion([results, ranked(Index.load(args.hybrid), args.query, args.k * 2)], top=args.k)
        label += " + " + args.hybrid + " (fused)"
    print(f"\nquery: {args.query}\nindex: {label}\n")
    for rank, (passage, score) in enumerate(results[: args.k], 1):
        first_line = passage["text"].splitlines()[0][:90]
        print(f"{rank}. [{passage['id']}]  score {score:.3f}\n   {first_line}")


if __name__ == "__main__":
    main()
