"""
mock_server.py — a fake model server, so you can try Episodes 5–8 without a GPU
===============================================================================

Real model servers (vLLM, SGLang, Ollama, llama.cpp, hosted APIs) all speak
the same "OpenAI-compatible" protocol. This file pretends to be one. It is
for learning and for tests: the answers are canned, but the PLUMBING is real,
so load_test.py, gateway.py, bench_device.py, kiosk.py and rag.py behave
exactly as they would against a real server.

    python common/mock_server.py --port 8000                       # canned answers
    python common/mock_server.py --port 8000 --gold ep03-urdu/data/eval_seed.jsonl
    python common/mock_server.py --port 8000 --tokens-per-sec 40   # slow, like a small device

Endpoints
  POST /v1/chat/completions   normal and streaming (stream: true)
  POST /v1/embeddings         deterministic hashed vectors
  GET  /v1/models
  POST /api/generate          Ollama's native API (exact timing fields)
  GET  /api/ps                Ollama's "what is loaded" API

Test hooks (only in this mock)
  a user message containing BADJSON gets prose instead of JSON the first time,
  so you can watch gateway.py retry.
"""

import argparse
import hashlib
import json
import math
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CITE = re.compile(r"\[([A-Za-z0-9][A-Za-z0-9.\-_]*)\]")


def approx_tokens(text):
    """Rough token count (about 4 characters per token). Good enough for a mock."""
    return max(1, len(text) // 4)


def hashed_vector(text, dim=64):
    vec = [0.0] * dim
    for i in range(len(text) - 2):
        h = int(hashlib.md5(text[i:i + 3].encode("utf-8")).hexdigest(), 16)
        vec[h % dim] += 1.0 if (h >> 8) % 2 else -1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class MockModel:
    def __init__(self, gold_files=(), tokens_per_sec=200.0, prefill_tokens_per_sec=4000.0, model_name="mock-model"):
        self.gold = {}
        for path in gold_files:
            for line in Path(path).read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    self.gold[r["input"].strip()] = r["output"]
        self.tps = tokens_per_sec
        self.prefill_tps = prefill_tokens_per_sec
        self.model_name = model_name
        self.seen_badjson = set()
        self.lock = threading.Lock()

    def answer(self, messages):
        user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        system = next((m["content"] for m in messages if m["role"] == "system"), "")
        if user.strip() in self.gold:
            return self.gold[user.strip()]
        if "badjson" in user.lower():
            with self.lock:
                first = user not in self.seen_badjson
                self.seen_badjson.add(user)
            if first:
                return "Sure! Here is my answer: the customer wants help."
        if "JSON" in system:
            return json.dumps({"intent": "other", "reply": "Main aap ko hamari team se jod raha hoon."})
        ids = CITE.findall(user)
        if ids and "PASSAGES" in user:
            return f"According to the passages, here is the answer. [{ids[0]}]"
        return "Thank you for your message. A colleague will help you shortly."

    def prefill_delay(self, prompt_tokens):
        return prompt_tokens / self.prefill_tps if self.prefill_tps else 0.0

    def token_delay(self):
        return 1.0 / self.tps if self.tps else 0.0


def make_handler(model):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def _json(self, code, payload):
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _body(self):
            n = int(self.headers.get("Content-Length", 0))
            return json.loads(self.rfile.read(n) or b"{}")

        def do_GET(self):
            if self.path == "/v1/models":
                return self._json(200, {"data": [{"id": model.model_name, "object": "model"}]})
            if self.path == "/api/ps":
                return self._json(200, {"models": [{"name": model.model_name, "size": 2_700_000_000,
                                                    "size_vram": 2_700_000_000}]})
            return self._json(404, {"error": "not found"})

        def do_POST(self):
            body = self._body()
            if self.path == "/v1/chat/completions":
                return self.chat(body)
            if self.path == "/v1/embeddings":
                inputs = body.get("input", [])
                inputs = [inputs] if isinstance(inputs, str) else inputs
                return self._json(200, {"data": [{"index": i, "embedding": hashed_vector(t)}
                                                 for i, t in enumerate(inputs)],
                                        "usage": {"prompt_tokens": sum(map(approx_tokens, inputs))}})
            if self.path == "/api/generate":
                return self.ollama_generate(body)
            return self._json(404, {"error": "not found"})

        def chat(self, body):
            messages = body.get("messages", [])
            text = model.answer(messages)
            p_tok = sum(approx_tokens(m.get("content", "")) for m in messages)
            pieces = re.findall(r"\S+\s*", text) or [text]
            time.sleep(model.prefill_delay(p_tok))
            if not body.get("stream"):
                time.sleep(model.token_delay() * len(pieces))
                return self._json(200, {
                    "id": "mock", "object": "chat.completion", "model": body.get("model", model.model_name),
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": text},
                                 "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": p_tok, "completion_tokens": len(pieces),
                              "total_tokens": p_tok + len(pieces)}})
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            for piece in pieces:
                time.sleep(model.token_delay())
                chunk = {"choices": [{"index": 0, "delta": {"content": piece}}]}
                self.wfile.write(f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n".encode("utf-8"))
                self.wfile.flush()
            usage = {"choices": [], "usage": {"prompt_tokens": p_tok, "completion_tokens": len(pieces)}}
            self.wfile.write(f"data: {json.dumps(usage)}\n\ndata: [DONE]\n\n".encode("utf-8"))
            self.wfile.flush()
            self.close_connection = True

        def ollama_generate(self, body):
            prompt = body.get("prompt", "")
            msgs = ([{"role": "system", "content": body["system"]}] if body.get("system") else []) + \
                   [{"role": "user", "content": prompt}]
            text = model.answer(msgs)
            p_tok = sum(approx_tokens(m["content"]) for m in msgs)
            n = len(re.findall(r"\S+\s*", text)) or 1
            t_prefill = model.prefill_delay(p_tok)
            t_decode = model.token_delay() * n
            time.sleep(t_prefill + t_decode)
            ns = 1_000_000_000
            return self._json(200, {
                "model": body.get("model", model.model_name), "response": text, "done": True,
                "prompt_eval_count": p_tok, "prompt_eval_duration": int(t_prefill * ns),
                "eval_count": n, "eval_duration": int(t_decode * ns),
                "total_duration": int((t_prefill + t_decode) * ns) + 5_000_000,
                "load_duration": 1_000_000})

    return Handler


def start_in_thread(port=0, **kwargs):
    """For tests and notebooks: start a mock server, return (server, base_url)."""
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(MockModel(**kwargs)))
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--gold", nargs="*", default=[], help="eval_seed.jsonl files: answer those inputs with gold outputs")
    p.add_argument("--tokens-per-sec", type=float, default=200.0, help="simulated writing speed")
    p.add_argument("--prefill-tokens-per-sec", type=float, default=4000.0, help="simulated reading speed")
    p.add_argument("--model-name", default="mock-model")
    args = p.parse_args(argv)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(MockModel(
        args.gold, args.tokens_per_sec, args.prefill_tokens_per_sec, args.model_name)))
    server.daemon_threads = True
    print(f"mock model server on http://127.0.0.1:{args.port}  (OpenAI: /v1, Ollama: /api)", file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
