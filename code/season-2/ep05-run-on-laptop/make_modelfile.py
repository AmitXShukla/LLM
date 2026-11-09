"""
make_modelfile.py — package a GGUF file + the client's rules for Ollama
=======================================================================

Ollama runs a model from a small recipe file called a Modelfile. We put three
things in it:

  FROM       the quantized GGUF file
  SYSTEM     the client's rules, straight from the episode's prompts.json,
             so anyone running the model gets the same behaviour we tested
  PARAMETER  temperature 0 (repeatable answers) and the context length

    python make_modelfile.py --gguf out/hamrah-4b/hamrah-4b-Q4_K_M.gguf \
        --episode ../ep03-urdu --task support --name hamrah-support-q4
    ollama create hamrah-support-q4 -f out/hamrah-4b/Modelfile.hamrah-support-q4
    ollama run hamrah-support-q4 "mera card gum ho gaya hai"

Chat template: Ollama reads the chat template stored inside the GGUF file.
If replies look strange (role names printed, never stopping), copy the
TEMPLATE block from `ollama show qwen3:4b --modelfile` into the Modelfile.
"""

import argparse
import json
from pathlib import Path


def modelfile_text(gguf_name, system_prompt, num_ctx=4096):
    safe = system_prompt.replace('"""', "'''")      # a triple quote would end the block early
    return (f"FROM ./{gguf_name}\n\n"
            f'SYSTEM """{safe}"""\n\n'
            "PARAMETER temperature 0\n"
            f"PARAMETER num_ctx {num_ctx}\n")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--gguf", required=True)
    p.add_argument("--episode", required=True)
    p.add_argument("--task", required=True, help="key in prompts.json, e.g. support, triage, shloka")
    p.add_argument("--name", required=True, help="the Ollama model name you will create")
    p.add_argument("--num-ctx", type=int, default=4096)
    args = p.parse_args(argv)

    gguf = Path(args.gguf)
    prompts = json.loads(Path(args.episode, "prompts.json").read_text(encoding="utf-8"))
    if args.task not in prompts:
        raise SystemExit(f"task '{args.task}' not in {args.episode}/prompts.json: {sorted(prompts)}")
    out = gguf.parent / f"Modelfile.{args.name}"
    out.write_text(modelfile_text(gguf.name, prompts[args.task], args.num_ctx), encoding="utf-8")
    print(f"wrote {out}\n\nnext:\n  cd {gguf.parent}\n  ollama create {args.name} -f {out.name}\n"
          f"  ollama run {args.name}")


if __name__ == "__main__":
    main()
