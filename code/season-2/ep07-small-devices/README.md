# Episode 7 — Run your model on small devices: Raspberry Pi, Jetson, phone 📱

**Business twist:** small devices are rarely about saving money. They are
about working **where the network doesn't**: a farmer-advice tablet in a
village, a help kiosk in a bank branch, a nurse's tablet on a hospital ward,
a field officer's laptop on a road with no signal. The assistant answers
offline and queues anything that needs a person until a connection returns.

## The three questions, and the tool for each

| Question | Tool |
|---|---|
| Will it fit, and roughly how fast? (before buying anything) | `fit_calculator.py` |
| How small can the model be and still do the job? | `run_sizes.sh` (on the DGX Spark) |
| How fast is it really, on this device? | `bench_device.py` (on the device) |

Then `kiosk.py` is the offline assistant itself.

## What's here

| File | What it does |
|---|---|
| `fit_calculator.py` | memory = weights + KV cache + workspace; speed ≈ memory bandwidth ÷ model size; for 7 devices and 6 models |
| `run_sizes.sh` | runs the Episode 2–4 loop for 0.6B, 1.7B and 4B students; one report with every size |
| `bench_device.py` | on the device: reading and writing tokens/sec, reply time and memory from Ollama's own counters; appends to `results/devices.csv` |
| `kiosk.py` | offline assistant: local model, same rules as the server, urgent cases to an outbox, `--sync` when online |

## Run it

```bash
cd code/season-2/ep07-small-devices

python fit_calculator.py --device raspberry-pi-5-8gb
python fit_calculator.py --model qwen3-1.7b --quant Q4_K_M

# on the DGX Spark: find the smallest model that is good enough
bash run_sizes.sh ep03-urdu

# then quantize it (Episode 5), copy the GGUF + Modelfile to the device, and on the device:
ollama create hamrah-q4 -f Modelfile.hamrah-q4
python bench_device.py --device raspberry-pi-5-8gb --model hamrah-q4 --episode ../ep03-urdu
python kiosk.py --episode ../ep03-urdu --task support --model hamrah-q4
python kiosk.py --sync https://head-office.example/api/cases
```

## The two rules worth remembering

1. **Memory:** a 4-billion-parameter model at about 4.85 bits per weight is
   about 2.4 GB, plus the KV cache (it grows with conversation length), plus
   about half a gigabyte of working space. Phones keep most of their memory for
   themselves, so an "8 GB phone" may give you only 3–4 GB.
2. **Speed:** to write each token, the device reads every weight once. Writing
   speed is roughly memory bandwidth ÷ model size, times about one half. That is
   why a Raspberry Pi 5 writes a 4B model at only a few tokens a second, and why
   a 1.7B model often makes a better product there.

## Accuracy note

Device figures in `fit_calculator.py` are rough public numbers and every speed
is an estimate. Only `bench_device.py` on the real device gives numbers you
can promise a client.

## Tested here

`fit_calculator.py` runs anywhere. `bench_device.py` and `kiosk.py` (answer,
outbox, sync failure, sync success) were tested against the mock server, which
also speaks Ollama's native API.
