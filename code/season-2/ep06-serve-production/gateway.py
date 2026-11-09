"""
gateway.py — the layer between customers and the model
======================================================

A model server answers prompts. A business needs more than that. Every chat
message passes through this gateway first:

  1. CLEAN       same normalizer as training (Episode 3's Urdu cleaner)
  2. PROMPT      the client's rules (prompts.json) + optional policy text
  3. ASK         the model server (vLLM / SGLang / Ollama), choosing the
                 client's LoRA adapter by name
  4. CHECK       JSON tasks must return valid JSON: if not, ask once more
                 with a stricter reminder; if still broken, send a safe
                 fallback reply and hand the chat to a human
  5. ROUTE       [ESCALATE], urgent intents (fraud) or high priority -> a human
                 queue; the tag itself is removed before the customer sees it
  6. LOG         one line per chat, with phone, card, ID and bank-account numbers masked

    python gateway.py --config gateway.example.json --port 9000
    curl -s localhost:9000/chat -d '{"client": "hamrah", "message": "mera card chori ho gaya"}'

It uses only Python's standard library, so you can read all of it. It is
production-SHAPED, not production-ready: put authentication, HTTPS and rate
limiting in front of it (any API gateway or reverse proxy does that).
"""

import argparse
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "ep03-urdu"))

from common.metrics import extract_json  # noqa: E402

# ---------------------------------------------------------------------------
# PII masking: logs are read by many people; customers' numbers must not be.
# Patterns are deliberately broad. Add your client's ID formats.
# ---------------------------------------------------------------------------
PII_PATTERNS = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("EMIRATES_ID", re.compile(r"\b784-?\d{4}-?\d{7}-?\d\b")),             # UAE national ID
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,4})?\b")),  # Gulf and European bank accounts
    ("UK_NINO", re.compile(r"\b[A-CEGHJ-PR-TW-Z]{2} ?\d{2} ?\d{2} ?\d{2} ?[A-D]\b")),  # UK National Insurance number
    ("CARD", re.compile(r"\b(?:\d[ -]?){13,19}\b")),                       # payment card numbers
    ("AADHAAR", re.compile(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}\b")),             # India national ID
    ("PHONE", re.compile(r"(?<!\w)\+?\d[\d -]{8,}\d\b")),                  # phone numbers
]


def mask_pii(text):
    for label, pattern in PII_PATTERNS:
        text = pattern.sub(f"<{label}>", text)
    return text


STRICT_JSON_REMINDER = ("Your previous answer was not valid JSON. Reply again with ONLY the JSON object "
                        "described in the instructions. No other text, no code fences.")


class Gateway:
    def __init__(self, config, config_dir=HERE):
        self.cfg = config
        self.dir = Path(config_dir)
        self.clients = {}
        for name, c in config["clients"].items():
            ep = (self.dir / c["episode"]).resolve()
            prompts = json.loads((ep / "prompts.json").read_text(encoding="utf-8"))
            context = (self.dir / c["context_file"]).read_text(encoding="utf-8").strip() if c.get("context_file") else None
            self.clients[name] = dict(c, system=prompts[c["task"]], context=context)
        self.normalizers = {}
        if any(c.get("normalize") == "urdu" for c in self.clients.values()):
            from normalize import normalize as urdu_normalize
            self.normalizers["urdu"] = urdu_normalize
        log = config.get("log_file")
        self.log_path = (self.dir / log) if log else None
        if self.log_path:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log_lock = threading.Lock()

    # -- talking to the model server ----------------------------------------
    def ask_model(self, model, messages):
        body = json.dumps({"model": model, "messages": messages, "temperature": 0, "max_tokens": 300}).encode()
        req = urllib.request.Request(self.cfg["model_url"].rstrip("/") + "/chat/completions", data=body,
                                     headers={"Content-Type": "application/json", "Authorization": "Bearer local"})
        last = None
        for attempt in range(2):                     # one retry on network trouble
            try:
                with urllib.request.urlopen(req, timeout=self.cfg.get("timeout_seconds", 30)) as resp:
                    return json.loads(resp.read())["choices"][0]["message"]["content"] or ""
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                last = e
                time.sleep(0.5 * (attempt + 1))
        raise RuntimeError(f"model server unreachable: {last}")

    # -- the six steps ------------------------------------------------------
    def handle(self, client_name, message, customer_id=None):
        t0 = time.perf_counter()
        if client_name not in self.clients:
            raise KeyError(f"unknown client '{client_name}'")
        c = self.clients[client_name]

        # 1. CLEAN
        clean = self.normalizers[c["normalize"]](message) if c.get("normalize") else message.strip()

        # 2. PROMPT
        user = f"{c.get('context_label', 'POLICY')}: {c['context']}\nCUSTOMER: {clean}" if c.get("context") else clean
        messages = [{"role": "system", "content": c["system"]}, {"role": "user", "content": user}]

        # 3. ASK and 4. CHECK
        attempts, parsed, error = 0, None, None
        try:
            raw = self.ask_model(c["model"], messages)
            attempts = 1
            if c.get("json"):
                parsed = extract_json(raw)
                if parsed is None or "reply" not in parsed:
                    retry = messages + [{"role": "assistant", "content": raw},
                                        {"role": "user", "content": STRICT_JSON_REMINDER}]
                    raw = self.ask_model(c["model"], retry)
                    attempts = 2
                    parsed = extract_json(raw)
                    if parsed is not None and "reply" not in parsed:
                        parsed = None
        except RuntimeError as e:
            raw, error = "", str(e)

        # 5. ROUTE
        fallback = (c.get("json") and parsed is None) or (not c.get("json") and not raw.strip())
        if fallback:
            reply, route, reason = c["fallback_reply"], "human", error or "invalid model output"
            fields = {}
        else:
            text = parsed["reply"] if c.get("json") else raw
            fields = {k: v for k, v in (parsed or {}).items() if k != "reply"}
            reason = None
            route = "bot"
            if "[ESCALATE]" in text:
                route, reason = "human", "model escalated"
            if fields.get("intent") in c.get("urgent_intents", []):
                route, reason = "urgent", f"intent {fields['intent']}"
            if fields.get("priority") in c.get("urgent_priorities", []):
                route, reason = "urgent", f"priority {fields['priority']}"
            reply = text.replace("[ESCALATE]", "").strip()

        result = {"client": client_name, "reply": reply, "route": route, "reason": reason,
                  "fields": fields, "attempts": attempts,
                  "latency_ms": round((time.perf_counter() - t0) * 1000)}

        # 6. LOG (masked)
        if self.log_path:
            entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "client": client_name,
                     "customer": mask_pii(customer_id or ""), "message": mask_pii(message),
                     "reply": mask_pii(reply), "route": route, "reason": reason, "fields": fields,
                     "attempts": attempts, "latency_ms": result["latency_ms"]}
            with self.log_lock, open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return result


def make_handler(gw):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code, payload):
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/health":
                return self._send(200, {"ok": True, "clients": sorted(gw.clients)})
            self._send(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/chat":
                return self._send(404, {"error": "not found"})
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                result = gw.handle(body["client"], body["message"], body.get("customer_id"))
                self._send(200, result)
            except KeyError as e:
                self._send(400, {"error": f"missing or unknown field: {e}"})
            except json.JSONDecodeError:
                self._send(400, {"error": "body must be JSON"})

    return Handler


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", default=str(HERE / "gateway.example.json"))
    p.add_argument("--port", type=int, default=9000)
    p.add_argument("--model-url", default=None, help="override model_url from the config")
    args = p.parse_args(argv)
    cfg_path = Path(args.config)
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    if args.model_url:
        cfg["model_url"] = args.model_url
    gw = Gateway(cfg, cfg_path.resolve().parent)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(gw))
    print(f"gateway on http://127.0.0.1:{args.port}  clients: {', '.join(sorted(gw.clients))}  "
          f"model server: {cfg['model_url']}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
