"""
backends.py — one interface for "ask a model something"
=======================================================

The business question in Season 2 is always a comparison:

    frontier API   vs.   base open model   vs.   OUR fine-tuned small model

So the evaluator must not care where the model runs. Two backends cover
everything:

  HFBackend      a Hugging Face model on your own machine, optionally with a
                 LoRA adapter on top (the thing we train).
  OpenAIBackend  anything that speaks the OpenAI chat-completions protocol:
                 vLLM, SGLang, Ollama, llama.cpp server — and hosted APIs.
                 That is how a frontier model enters the comparison.

Both return the same Reply: text, token counts and latency. Token counts and
latency are what Episode 1's cost calculator needs.
"""

import json
import os
import time
import urllib.request
from dataclasses import dataclass


@dataclass
class Reply:
    text: str
    prompt_tokens: int
    completion_tokens: int
    seconds: float


class HFBackend:
    def __init__(self, model, adapter=None, fourbit=False, max_new_tokens=256):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.bfloat16 if self.device == "cuda" else torch.float32  # bf16, never fp16, on DGX Spark
        quant = None
        if fourbit:
            from transformers import BitsAndBytesConfig
            quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                       bnb_4bit_use_double_quant=True,
                                       bnb_4bit_compute_dtype=torch.bfloat16)
        # The tokenizer saved with the adapter wins if present: it carries the
        # exact chat template used in training.
        self.tok = AutoTokenizer.from_pretrained(adapter or model)
        if self.tok.pad_token is None:
            self.tok.pad_token = self.tok.eos_token
        self.model = AutoModelForCausalLM.from_pretrained(
            model, dtype=dtype, quantization_config=quant,
            device_map="auto" if self.device == "cuda" else None)
        if adapter:
            from peft import PeftModel
            self.model = PeftModel.from_pretrained(self.model, adapter)
        self.model.eval()
        self.max_new_tokens = max_new_tokens

    def generate(self, messages):
        prompt = self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.tok(prompt, return_tensors="pt", add_special_tokens=False).to(self.model.device)
        t0 = time.time()
        with self.torch.no_grad():
            out = self.model.generate(
                **inputs,
                max_new_tokens=self.max_new_tokens,
                do_sample=False,          # greedy: evaluation must be repeatable
                pad_token_id=self.tok.pad_token_id,
            )
        gen = out[0][inputs["input_ids"].shape[1]:]
        return Reply(
            text=self.tok.decode(gen, skip_special_tokens=True).strip(),
            prompt_tokens=int(inputs["input_ids"].shape[1]),
            completion_tokens=int(gen.shape[0]),
            seconds=time.time() - t0,
        )


class OpenAIBackend:
    """Minimal client for /v1/chat/completions using only the standard library.

    Examples
      vLLM:    --base-url http://localhost:8000/v1   --model sarvamai/sarvam-30b
      Ollama:  --base-url http://localhost:11434/v1  --model qwen3:8b
      Hosted:  --base-url https://<provider>/v1 --model <name>  (key in OPENAI_API_KEY)
    """

    def __init__(self, base_url, model, api_key_env="OPENAI_API_KEY", max_new_tokens=256, timeout=120):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model = model
        self.key = os.environ.get(api_key_env, "not-needed-for-local-servers")
        self.max_new_tokens = max_new_tokens
        self.timeout = timeout

    def generate(self, messages):
        body = json.dumps({
            "model": self.model,
            "messages": messages,
            "temperature": 0,
            "max_tokens": self.max_new_tokens,
        }).encode("utf-8")
        req = urllib.request.Request(self.url, data=body, headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.key}",
        })
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        usage = data.get("usage") or {}
        return Reply(
            text=(data["choices"][0]["message"].get("content") or "").strip(),
            prompt_tokens=int(usage.get("prompt_tokens", 0)),
            completion_tokens=int(usage.get("completion_tokens", 0)),
            seconds=time.time() - t0,
        )


def make_backend(args):
    """Build a backend from evaluate.py / expand_with_teacher.py arguments."""
    if args.backend == "hf":
        return HFBackend(args.model, adapter=getattr(args, "adapter", None),
                         fourbit=getattr(args, "fourbit", False),
                         max_new_tokens=args.max_new_tokens)
    if args.backend == "openai":
        if not args.base_url:
            raise SystemExit("--base-url is required for --backend openai")
        return OpenAIBackend(args.base_url, args.model, max_new_tokens=args.max_new_tokens)
    raise SystemExit(f"unknown backend {args.backend}")
