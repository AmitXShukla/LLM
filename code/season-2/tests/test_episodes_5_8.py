"""Tests for Episodes 5–8 (no GPU, no internet). Run from code/season-2:

    python -m pytest tests -q

The GGUF export test runs only when LLAMA_CPP points to a built llama.cpp.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for sub in ("", "ep01-small-models-win", "ep05-run-on-laptop", "ep06-serve-production",
            "ep07-small-devices", "ep08-crosslingual-search"):
    sys.path.insert(0, str(ROOT / sub))

from common.mock_server import start_in_thread  # noqa: E402


@pytest.fixture(scope="module")
def mock():
    gold = [ROOT / "ep03-urdu/data/eval_seed.jsonl", ROOT / "ep04-dravidian/data/eval_seed.jsonl"]
    server, url = start_in_thread(gold_files=gold, tokens_per_sec=2000, prefill_tokens_per_sec=100000,
                                  model_name="hamrah-q4")
    yield url
    server.shutdown()


# --- Episode 5 ------------------------------------------------------------------
def test_quantize_by_hand_math():
    import quantize_by_hand as qb
    w = qb.fake_llm_weight(256, 256)
    _, bpw = qb.quantize(w, 4, 32)
    assert bpw == pytest.approx(4.5)                           # 4 bits + one 16-bit scale per 32 weights
    err = {}
    for name, bits, group in [("int8_row", 8, -1), ("int4_tensor", 4, None), ("int4_g32", 4, 32)]:
        deq, _ = qb.quantize(w, bits, group)
        err[name] = ((deq - w).norm() / w.norm()).item()
    assert err["int8_row"] < err["int4_g32"] < err["int4_tensor"]


def test_merge_matches_adapter(tmp_path):
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM

    from common.tiny_model import build_tiny_model
    import merge_adapter as ma
    base = build_tiny_model(tmp_path / "base", [ROOT / "ep03-urdu/data/train_seed.jsonl"])
    m = get_peft_model(AutoModelForCausalLM.from_pretrained(base),
                       LoraConfig(r=4, target_modules="all-linear", init_lora_weights=False))  # non-zero B: merge matters
    adapter = tmp_path / "adapter"
    m.save_pretrained(adapter)
    shutil.copy(Path(base) / "tokenizer.json", adapter)
    for f in Path(base).glob("tokenizer_config.json"):
        shutil.copy(f, adapter)
    for f in Path(base).glob("chat_template.jinja"):
        shutil.copy(f, adapter)
    out = ma.merge(base, str(adapter), str(tmp_path / "merged"), torch.float32)
    diff, same = ma.verify(base, str(adapter), out)
    assert same and diff < 1e-4


def test_modelfile_and_calibration(tmp_path):
    import make_calibration
    import make_modelfile
    text = make_modelfile.modelfile_text("m-Q4_K_M.gguf", 'rules with """quotes"""')
    assert text.startswith("FROM ./m-Q4_K_M.gguf") and "PARAMETER temperature 0" in text
    assert text.count('"""') == 2                                # inner triple quotes were neutralised
    out = tmp_path / "calib.txt"
    make_calibration.main(["--episode", str(ROOT / "ep04-dravidian"), "--out", str(out)])
    calib = out.read_text(encoding="utf-8")
    assert "ஆர்டர்" in calib and '"intent"' not in calib          # Tamil text in, JSON keys out


def test_quant_table(tmp_path):
    import quant_table
    ep = tmp_path / "ep"
    for name, score in [("bf16", 90.0), ("q4", 86.0)]:
        d = ep / "results" / name
        d.mkdir(parents=True)
        d.joinpath("summary.json").write_text(json.dumps({
            "overall": {"field:intent": score}, "by_lang": {"ur": {"field:intent": score}},
            "n": 10, "avg_seconds": 0.5}))
    quant_table.main(["--episode", str(ep), "--run", "bf16", "--run", "q4"])
    assert "86.0 (-4.0)" in (ep / "results" / "QUANT_REPORT.md").read_text()


@pytest.mark.skipif(not os.environ.get("LLAMA_CPP"), reason="set LLAMA_CPP to a built llama.cpp")
def test_export_gguf(tmp_path):
    import sentencepiece as spm
    from transformers import LlamaConfig, LlamaForCausalLM
    model = tmp_path / "tiny"
    model.mkdir()
    texts = [json.loads(x)["output"] for x in (ROOT / "ep02-hindi-sanskrit/data/train_seed.jsonl").read_text().splitlines()]
    spm.SentencePieceTrainer.train(sentence_iterator=iter(texts * 3), model_prefix=str(model / "tokenizer"),
                                   vocab_size=600, model_type="bpe", byte_fallback=True, minloglevel=2)
    LlamaForCausalLM(LlamaConfig(vocab_size=600, hidden_size=64, intermediate_size=128, num_hidden_layers=2,
                                 num_attention_heads=4, num_key_value_heads=4)).save_pretrained(model)
    env = dict(os.environ, QUANTS="Q8_0 Q4_K_M")
    subprocess.run(["bash", str(ROOT / "ep05-run-on-laptop/export_gguf.sh"), str(model), str(tmp_path / "out"),
                    str(ROOT / "ep02-hindi-sanskrit")], check=True, env=env, capture_output=True)
    sizes = {p.name: p.stat().st_size for p in (tmp_path / "out").glob("*.gguf")}
    assert sizes["out-Q4_K_M.gguf"] < sizes["out-Q8_0.gguf"] < sizes["out-bf16.gguf"]


# --- Episode 6 ------------------------------------------------------------------
def test_load_test_and_scenario(mock, tmp_path):
    import cost_calculator as cc
    import load_test
    from common.data import load_jsonl, load_prompts, messages_for
    ep = ROOT / "ep03-urdu"
    prompts = [messages_for(r, load_prompts(ep / "prompts.json")[r["task"]]) for r in load_jsonl(ep / "data/eval_seed.jsonl")]
    level = load_test.run_level(mock + "/v1", "hamrah-q4", prompts, concurrency=4, n_requests=12, max_tokens=64)
    assert level["ok"] == 12 and level["errors"] == 0
    assert level["latency_p95"] >= level["latency_p50"] >= level["ttft_p50"] > 0
    scen = tmp_path / "s.json"
    shutil.copy(ROOT / "ep01-small-models-win/scenario.example.json", scen)
    load_test.write_scenario(scen, dict(level, requests_per_sec=2.0), "test")
    assert cc.box_seconds_per_request(cc.load_scenario(scen)) == pytest.approx(0.5)


def test_gateway(mock):
    from gateway import Gateway, mask_pii
    cfg = json.loads((ROOT / "ep06-serve-production/gateway.example.json").read_text())
    cfg["model_url"] = mock + "/v1"
    cfg.pop("log_file")
    gw = Gateway(cfg, ROOT / "ep06-serve-production")
    r = gw.handle("hamrah", "kisi ne link bheja aur maine card details daal di")
    assert r["route"] == "urgent" and r["fields"]["intent"] == "fraud"
    r = gw.handle("bazaarkart", "Payment fail ayyindi kani dabbulu cut ayyayi")
    assert r["route"] == "urgent" and r["fields"]["priority"] == "high"
    assert gw.handle("hamrah", "BADJSON test one")["attempts"] == 2
    cfg["model_url"] = "http://127.0.0.1:9/v1"
    r = Gateway(cfg, ROOT / "ep06-serve-production").handle("hamrah", "hello")
    assert r["route"] == "human" and r["reply"] == cfg["clients"]["hamrah"]["fallback_reply"]
    masked = mask_pii("call +971 50 123 4567, card 4111 1111 1111 1111, Emirates ID 784-1990-1234567-1, "
                      "IBAN AE07 0331 2345 6789 0123 456, NI AB 12 34 56 C, Aadhaar 2345 6789 0123, a@b.com")
    for raw in ("123 4567", "4111", "784-1990", "AE07", "AB 12", "2345 6789", "a@b.com"):
        assert raw not in masked


# --- Episode 7 ------------------------------------------------------------------
def test_fit_calculator():
    import fit_calculator as fc
    # 2 x 36 layers x 8 KV heads x 128 x 4096 tokens x 2 bytes
    assert fc.kv_cache_gb(36, 8, 128, 4096) == pytest.approx(0.604, abs=0.001)
    pi = fc.DEVICES["raspberry-pi-5-8gb"]
    assert fc.estimate(fc.MODELS["qwen3-8b"], "Q4_K_M", pi)["verdict"] == "no"
    small = fc.estimate(fc.MODELS["qwen3-1.7b"], "Q4_K_M", pi)
    big = fc.estimate(fc.MODELS["qwen3-4b"], "Q4_K_M", pi)
    assert small["verdict"] == "fits" and small["tok_s"] > big["tok_s"]


def test_bench_and_kiosk(mock, tmp_path):
    import bench_device
    import kiosk
    bench_device.main(["--device", "test-box", "--model", "hamrah-q4", "--episode", str(ROOT / "ep03-urdu"),
                       "--ollama", mock, "--limit", "2", "--results", str(tmp_path)])
    row = (tmp_path / "devices.csv").read_text().splitlines()
    assert len(row) == 2 and "test-box" in row[1]
    k = kiosk.Kiosk(ROOT / "ep03-urdu", "support", "hamrah-q4", mock + "/v1", tmp_path / "outbox.jsonl")
    _, reason = k.answer("kisi ne link bheja aur maine card details daal di")
    assert reason == "intent fraud"
    _, reason = k.answer("Please mera balance batayein, SMS ka number kya hai?")
    assert reason is None
    assert kiosk.sync(tmp_path / "outbox.jsonl", "http://127.0.0.1:9/x") == (0, 1)   # offline: kept
    assert kiosk.needs_person("Theek hai. [ESCALATE]") == ("Theek hai.", "escalated")


# --- Episode 8 ------------------------------------------------------------------
def test_corpus_and_queries_consistent():
    ep = ROOT / "ep08-crosslingual-search/data"
    ids = [json.loads(x)["id"] for x in (ep / "corpus.jsonl").read_text().splitlines()]
    assert len(ids) == len(set(ids)) == 36
    for q in map(json.loads, (ep / "queries.jsonl").read_text().splitlines()):
        assert set(q["gold"]) <= set(ids) and q["answerable"] == bool(q["gold"])


def test_retrieval_and_rag(mock, tmp_path):
    import eval_retrieval as er
    import rag
    from embedders import HashEmbedder
    from search import ranked
    from vector_index import Index, reciprocal_rank_fusion
    passages = [json.loads(x) for x in (ROOT / "ep08-crosslingual-search/data/corpus.jsonl").read_text().splitlines()]
    idx = Index.build(passages, HashEmbedder())
    idx.save(tmp_path / "hash")
    idx = Index.load(tmp_path / "hash")
    queries = [json.loads(x) for x in (ROOT / "ep08-crosslingual-search/data/queries.jsonl").read_text().splitlines()]
    rows = er.evaluate(lambda q, k: ranked(idx, q, k), queries)
    same = er.agg([r for r in rows if not r["cross_script"]])["recall@5"]
    cross = er.agg([r for r in rows if r["cross_script"]])["recall@5"]
    assert same > 80 > 20 > cross                    # letters match letters, not meanings across scripts
    a = [({"id": "x"}, 0.9), ({"id": "y"}, 0.8)]
    b = [({"id": "y"}, 0.7), ({"id": "z"}, 0.6)]
    assert reciprocal_rank_fusion([a, b])[0][0]["id"] == "y"         # in both lists -> first
    r = rag.RAG(str(tmp_path / "hash"), mock + "/v1", "mock", k=3)
    reply, shown = r.answer("BAL 8080 kya hai")
    g = rag.grade({"gold": ["hamrah-balance"]}, reply, shown)
    assert g == {"cites_valid": True, "not_found": True, "retrieved": True, "cited_right": True}
    assert rag.grade({"gold": []}, "Answer [made-up-id]", shown)["cites_valid"] is False


def test_hf_embedder_pooling(tmp_path):
    from transformers import BertConfig, BertModel
    from common.tiny_model import build_tiny_model
    from embedders import HFEmbedder
    tok_dir = build_tiny_model(tmp_path / "tok", [ROOT / "ep03-urdu/data/train_seed.jsonl"])
    folder = tmp_path / "tiny-e5"
    BertModel(BertConfig(vocab_size=1000, hidden_size=32, num_hidden_layers=1, num_attention_heads=2,
                         intermediate_size=64)).save_pretrained(folder)
    for f in Path(tok_dir).glob("tokenizer*"):
        shutil.copy(f, folder)
    for pooling in ("mean", "cls", "pooler"):
        e = HFEmbedder(str(folder), pooling=pooling)
        v = e.embed(["mera card", "آپ کا شکریہ", "என் ஆர்டர்"], kind="query")
        assert v.shape == (3, 32)
        assert abs(float((v ** 2).sum(1).mean()) - 1.0) < 1e-4
    assert HFEmbedder(str(folder)).e5                  # folder name contains 'e5' -> uses query/passage prefixes
