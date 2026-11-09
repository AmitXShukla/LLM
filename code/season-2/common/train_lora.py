"""
train_lora.py — LoRA / QLoRA fine-tuning for every Season 2 episode
===================================================================

Same ideas as Step 11 of the book (frozen base + small adapters, loss on the
answer only), packaged as one script that every episode calls with its own data.

    # 1. check everything without downloading anything
    python common/train_lora.py --data ep02-hindi-sanskrit/build/train.jsonl --dry-run

    # 2. real run on the DGX Spark
    python common/train_lora.py --data ep02-hindi-sanskrit/build/train.jsonl \
        --model Qwen/Qwen3-8B --out ep02-hindi-sanskrit/adapters/qwen3-8b --4bit

    # 3. laptop smoke test: a tiny random model, CPU, a few steps (proves the plumbing)
    python common/train_lora.py --data ep02-hindi-sanskrit/build/train.jsonl --smoke

Input: the trainer-format JSONL made by each episode's make_dataset.py
(conversational prompt/completion, see common/data.py).
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", required=True, help="build/train.jsonl from make_dataset.py")
    p.add_argument("--eval-data", default=None, help="optional build/eval_chat.jsonl for eval loss")
    p.add_argument("--model", default="Qwen/Qwen3-4B-Instruct-2507",
                   help="base model; see the episode README for recommended bases")
    p.add_argument("--out", default="adapters/run")
    p.add_argument("--4bit", dest="fourbit", action="store_true", help="QLoRA: 4-bit frozen base")
    p.add_argument("--epochs", type=float, default=3)
    p.add_argument("--lr", type=float, default=2e-4)
    p.add_argument("--rank", type=int, default=16)
    p.add_argument("--max-length", type=int, default=1024)
    p.add_argument("--batch", type=int, default=2)
    p.add_argument("--grad-accum", type=int, default=8)
    p.add_argument("--dry-run", action="store_true", help="build configs + load data; no download, no training")
    p.add_argument("--smoke", action="store_true", help="tiny local model, CPU, a few steps")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    import torch
    from datasets import load_dataset
    from peft import LoraConfig
    from trl import SFTConfig

    use_cuda = torch.cuda.is_available()
    ds = load_dataset("json", data_files=args.data, split="train")
    eval_ds = load_dataset("json", data_files=args.eval_data, split="train") if args.eval_data else None
    print(f"[data] {len(ds)} training examples" + (f", {len(eval_ds)} eval" if eval_ds else ""))

    lora = LoraConfig(
        r=args.rank,
        lora_alpha=args.rank * 2,       # alpha = 2r is a sane default
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules="all-linear",    # works across Qwen / Gemma / Llama / Sarvam
    )

    smoke = args.smoke
    sft = SFTConfig(
        output_dir=args.out,
        num_train_epochs=1 if smoke else args.epochs,
        max_steps=3 if smoke else -1,
        per_device_train_batch_size=1 if smoke else args.batch,
        gradient_accumulation_steps=1 if smoke else args.grad_accum,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_steps=0.03,              # a float < 1 = fraction of steps (Transformers 5 removed warmup_ratio)
        logging_steps=1 if smoke else 5,
        max_length=2048 if smoke else args.max_length,
        completion_only_loss=True,      # score the answer, not the question
        gradient_checkpointing=use_cuda,
        bf16=use_cuda,                  # bf16 on DGX Spark; never fp16
        eval_strategy="epoch" if eval_ds is not None else "no",
        save_strategy="no" if smoke else "epoch",
        report_to="none",
        use_cpu=not use_cuda,
    )

    quant = None
    if args.fourbit and not smoke:
        from transformers import BitsAndBytesConfig
        quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                   bnb_4bit_use_double_quant=True,
                                   bnb_4bit_compute_dtype=torch.bfloat16)

    if args.dry_run:
        print("[dry-run] LoraConfig + SFTConfig" + (" + 4-bit config" if quant else "") + " built OK")
        print(f"[dry-run] would fine-tune {args.model} "
              f"({'QLoRA 4-bit' if quant else 'LoRA bf16'}) for {args.epochs} epochs -> {args.out}")
        return

    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import SFTTrainer

    model_name = args.model
    if smoke:
        from common.tiny_model import build_tiny_model
        model_name = build_tiny_model(Path(args.out).parent / "_tiny_model", [args.data])
        print(f"[smoke] using tiny local model at {model_name}")

    tok = AutoTokenizer.from_pretrained(model_name)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        quantization_config=quant,
        dtype=torch.bfloat16 if use_cuda else torch.float32,
        device_map="auto" if use_cuda else None,
    )

    # Token-tax check. Indic text can need several times more tokens than English;
    # examples longer than max_length get their ANSWER cut off, and the model learns
    # to stop mid-sentence. Count before training, not after a bad run.
    lengths = [len(tok(tok.apply_chat_template(r["prompt"] + r["completion"], tokenize=False),
                       add_special_tokens=False)["input_ids"]) for r in ds]
    too_long = sum(n > sft.max_length for n in lengths)
    print(f"[tokens] per example: median {sorted(lengths)[len(lengths) // 2]}, max {max(lengths)}, "
          f"limit {sft.max_length}")
    if too_long:
        print(f"[tokens] WARNING: {too_long}/{len(lengths)} examples exceed --max-length and will be "
              f"truncated. Raise --max-length or shorten the system prompt.")

    trainer = SFTTrainer(model=model, args=sft, train_dataset=ds, eval_dataset=eval_ds,
                         peft_config=lora, processing_class=tok)
    trainer.model.print_trainable_parameters()
    result = trainer.train()

    trainer.save_model(args.out)        # only the adapter: tens of MB, not GB
    tok.save_pretrained(args.out)
    Path(args.out, "run_info.json").write_text(json.dumps({
        "base_model": model_name, "data": args.data, "epochs": sft.num_train_epochs,
        "rank": args.rank, "lr": args.lr, "qlora": bool(quant),
        "train_loss": round(result.training_loss, 4),
    }, indent=2))
    print(f"\nDone. Adapter saved to {args.out} (train loss {result.training_loss:.3f})")


if __name__ == "__main__":
    main()
