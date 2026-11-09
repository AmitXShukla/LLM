"""
kiosk.py — an assistant that keeps working when the internet doesn't
=====================================================================

The business case for small devices is usually not "cheaper". It's "it works
where the network doesn't": a farmer-advice tablet in a village, a help kiosk
in a bank branch, a nurse's tablet on a hospital ward.

This kiosk:
  * answers with the model on THIS device (Ollama), so it works offline
  * uses the same rules as the server version (the episode's prompts.json)
  * puts every case that needs a person ([ESCALATE], fraud, high priority)
    into a local OUTBOX file
  * --sync sends the outbox to head office when a connection is available,
    and keeps anything that fails, to try again later

    python kiosk.py --episode ../ep02-hindi-sanskrit --task support \
        --context ../ep06-serve-production/policies/insuranceplus.txt --model insuranceplus-q4
    python kiosk.py --episode ../ep03-urdu --task support --model hamrah-q4 --once "mera card chori ho gaya"
    python kiosk.py --sync https://head-office.example/api/cases

Keep the device's storage encrypted: the outbox holds customers' messages.
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from common.metrics import extract_json  # noqa: E402

URGENT_INTENTS = {"fraud"}
URGENT_PRIORITIES = {"high"}


def ask(base_url, model, messages, timeout=300):
    body = json.dumps({"model": model, "messages": messages, "temperature": 0, "max_tokens": 300}).encode()
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"] or ""


def needs_person(answer):
    """Return (customer-facing reply, reason a person must follow up or None)."""
    data = extract_json(answer)
    if isinstance(data, dict) and "reply" in data:
        reply = str(data["reply"])
        if data.get("intent") in URGENT_INTENTS:
            return reply, f"intent {data['intent']}"
        if data.get("priority") in URGENT_PRIORITIES:
            return reply, f"priority {data['priority']}"
        return reply, None
    if "[ESCALATE]" in answer:
        return answer.replace("[ESCALATE]", "").strip(), "escalated"
    return answer.strip(), None


class Kiosk:
    def __init__(self, episode, task, model, base_url, outbox, context=None, device_id=None):
        prompts = json.loads(Path(episode, "prompts.json").read_text(encoding="utf-8"))
        self.system = prompts[task]
        self.context = Path(context).read_text(encoding="utf-8").strip() if context else None
        self.model, self.base_url = model, base_url
        self.outbox = Path(outbox)
        self.device_id = device_id or "kiosk-1"

    def answer(self, message):
        user = f"POLICY: {self.context}\nCUSTOMER: {message}" if self.context else message
        raw = ask(self.base_url, self.model, [{"role": "system", "content": self.system},
                                               {"role": "user", "content": user}])
        reply, reason = needs_person(raw)
        if reason:
            self.outbox.parent.mkdir(parents=True, exist_ok=True)
            case = {"case_id": str(uuid.uuid4()), "device": self.device_id,
                    "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "message": message,
                    "reply": reply, "reason": reason}
            with open(self.outbox, "a", encoding="utf-8") as f:
                f.write(json.dumps(case, ensure_ascii=False) + "\n")
        return reply, reason


def sync(outbox, url, timeout=15):
    """Send queued cases; keep the ones that fail. Returns (sent, kept)."""
    outbox = Path(outbox)
    if not outbox.exists():
        return 0, 0
    cases = [json.loads(line) for line in outbox.read_text(encoding="utf-8").splitlines() if line.strip()]
    kept = []
    for case in cases:
        req = urllib.request.Request(url, data=json.dumps(case, ensure_ascii=False).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status >= 300:
                    kept.append(case)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            kept.append(case)                      # still offline: try again next time
    outbox.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in kept), encoding="utf-8")
    return len(cases) - len(kept), len(kept)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--episode")
    p.add_argument("--task")
    p.add_argument("--model")
    p.add_argument("--context", help="policy text file to attach (like the gateway)")
    p.add_argument("--base-url", default="http://localhost:11434/v1", help="Ollama on this device")
    p.add_argument("--outbox", default=str(HERE / "outbox.jsonl"))
    p.add_argument("--device-id", default=None)
    p.add_argument("--once", help="answer one message and exit")
    p.add_argument("--sync", metavar="URL", help="send the outbox to head office and exit")
    args = p.parse_args(argv)

    if args.sync:
        sent, kept = sync(args.outbox, args.sync)
        print(f"sent {sent} case(s); {kept} still waiting")
        return
    if not (args.episode and args.task and args.model):
        p.error("--episode, --task and --model are required (or use --sync)")

    k = Kiosk(args.episode, args.task, args.model, args.base_url, args.outbox, args.context, args.device_id)
    messages = [args.once] if args.once else None
    if messages is None:
        print("Kiosk ready (offline). Type a message, or 'quit'.")
    while True:
        msg = messages.pop(0) if messages is not None else input("\ncustomer> ").strip()
        if not msg or msg.lower() in {"quit", "exit"}:
            break
        reply, reason = k.answer(msg)
        print(f"assistant> {reply}")
        if reason:
            print(f"           (saved for a colleague: {reason})")
        if messages is not None and not messages:
            break


if __name__ == "__main__":
    main()
