# Episode 6 — Serve it in production: one GPU, many clients 🏭

**Business twist:** one DGX Spark serves **three clients at once**: the
insurer (Episode 2), the bank (Episode 3) and the online store (Episode 4).
One base model sits in memory; each client's small LoRA adapter is chosen per
request. Then we measure how many customers that box can really handle, and
put a gateway in front that a bank's security team would accept.

## What's here

| File | What it does |
|---|---|
| `serve_vllm.sh` | vLLM with `--enable-lora`: base model + three adapters named `insuranceplus`, `hamrah`, `bazaarkart` |
| `serve_sglang.sh` | the same with SGLang |
| `load_test.py` | replays an episode's test messages at 1, 4, 16… concurrent users; time to first token, p50/p95 latency, requests/sec, tokens/sec; can write the measured capacity into an Episode 1 scenario |
| `gateway.py` | the layer customers actually talk to: clean → prompt → ask → check JSON (retry once) → route to a human → masked log |
| `gateway.example.json` | which client uses which adapter, rules, normalizer, policy text and fallback reply |
| `policies/insuranceplus.txt` | the insurer's policy text the gateway attaches to every question |
| `../common/mock_server.py` | a fake OpenAI-compatible server, so you can try all of this without a GPU |

## Run it

```bash
cd code/season-2

# on the DGX Spark (after Episodes 2–4 trained their adapters)
bash ep06-serve-production/serve_vllm.sh

# each client is just a model name on the same server
python common/evaluate.py --episode ep03-urdu --name served-hamrah \
    --backend openai --base-url http://localhost:8000/v1 --model hamrah

# how many customers can it take?
python ep06-serve-production/load_test.py --base-url http://localhost:8000/v1 \
    --model hamrah --episode ep03-urdu --concurrency 1 4 16 32 \
    --write-scenario ep01-small-models-win/scenarios/02-bank-roman-urdu-chat.json --at 16

# the gateway customers talk to
python ep06-serve-production/gateway.py --port 9000
curl -s localhost:9000/chat -d '{"client": "hamrah", "message": "kisi ne link bheja aur maine card details daal di"}'
```

No GPU yet? Start `python common/mock_server.py --port 8000 --gold ep03-urdu/data/eval_seed.jsonl ep04-dravidian/data/eval_seed.jsonl`
and run the same commands against it.

## The numbers that matter

| Number | Plain meaning | Why a client cares |
|---|---|---|
| TTFT (time to first token) | how long before the reply starts appearing | feels like "is it working?" |
| latency p50 | the typical full reply time | everyday experience |
| latency p95 | 1 reply in 20 is slower than this | what complaints are about |
| requests/sec | finished replies per second, all users | how many boxes you need (Episode 1) |
| tokens/sec per user | how fast each person sees text appear | below ~10 it feels slow |

Pick your operating point: the highest concurrency whose **p95** latency you
would still promise a customer. `--write-scenario … --at <that level>` puts the
measured requests/sec into Episode 1's calculator, replacing the estimate.

## What the gateway adds, and why

| Step | Without it |
|---|---|
| clean with the training normalizer | the model sees text unlike its training data |
| attach the client's rules and policy | answers drift from the policy |
| check JSON, retry once, then fallback | one malformed reply breaks the bank's routing |
| route `[ESCALATE]`, fraud and high priority to people | urgent cases wait in the bot queue |
| mask phone, card, IBAN, Emirates ID, UK National Insurance, Aadhaar and email in logs | every log reader sees customer data |

`gateway.py` is standard-library Python so every line can be read on camera.
Put authentication, HTTPS and rate limiting in front of it before real traffic.

## Hardware and time

Serving needs the DGX Spark (or any GPU vLLM supports). The load test and the
gateway run anywhere; against the mock server everything finishes in seconds.
