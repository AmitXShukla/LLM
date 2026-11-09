"""
tiny_model.py — a throwaway model for offline smoke tests
=========================================================

Real bases are gigabytes and need a GPU. To prove the *plumbing* works
(dataset -> chat template -> LoRA -> train -> save -> load -> evaluate) on any
laptop with no internet, we build a ~1M-parameter random Llama and a tokenizer
trained on the episode's own text. Its answers are gibberish. That is fine:
the smoke test checks that nothing crashes, not that the model is smart.
"""

import json
from pathlib import Path

CHAT_TEMPLATE = (
    "{% for m in messages %}<|{{ m['role'] }}|>\n{{ m['content'] }}<|end|>\n{% endfor %}"
    "{% if add_generation_prompt %}<|assistant|>\n{% endif %}"
)


def _texts(paths):
    for path in paths:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            for part in ("prompt", "completion"):
                for m in row.get(part, []):
                    yield m["content"]
            for key in ("input", "output"):
                if key in row:
                    yield row[key]


def build_tiny_model(out_dir, data_paths):
    out_dir = Path(out_dir)
    if (out_dir / "config.json").exists():
        return str(out_dir)
    from tokenizers import Tokenizer, models, pre_tokenizers, trainers
    from transformers import LlamaConfig, LlamaForCausalLM, PreTrainedTokenizerFast

    specials = ["<|pad|>", "<|end|>", "<|system|>", "<|user|>", "<|assistant|>"]
    tok = Tokenizer(models.BPE(unk_token="<|pad|>"))
    tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    from tokenizers import decoders
    tok.decoder = decoders.ByteLevel()
    tok.train_from_iterator(list(_texts(data_paths)),
                            trainers.BpeTrainer(vocab_size=800, special_tokens=specials,
                                                initial_alphabet=pre_tokenizers.ByteLevel.alphabet()))
    hf_tok = PreTrainedTokenizerFast(tokenizer_object=tok, pad_token="<|pad|>", eos_token="<|end|>")
    hf_tok.chat_template = CHAT_TEMPLATE

    cfg = LlamaConfig(vocab_size=hf_tok.vocab_size, hidden_size=64, intermediate_size=128,
                      num_hidden_layers=2, num_attention_heads=4, num_key_value_heads=4,
                      max_position_embeddings=4096,
                      pad_token_id=hf_tok.pad_token_id, eos_token_id=hf_tok.eos_token_id)
    model = LlamaForCausalLM(cfg)
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out_dir)
    hf_tok.save_pretrained(out_dir)
    return str(out_dir)
