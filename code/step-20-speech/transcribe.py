"""
transcribe.py
=============
Turn a folder of audio recordings into text, on your own machine, with the
provenance written down next to the text.

This is the first tool of the corpus-gathering season. It does four things, in
this order, and the order matters:

  1. READ the audio with the standard library, and refuse politely if the file
     is not 16 kHz mono 16-bit WAV. Every ASR model wants that shape. Converting
     is ffmpeg's job, not ours, and the script prints the exact command.

  2. SPLIT the recording at the silences. A two-hour recitation cannot be fed to
     a speech model in one piece: Whisper thinks in 30-second windows, and
     conformer models start to drift after about half a minute. Recitation is
     unusually kind here — it *pauses*, at the end of every line, because that
     is what the metre requires. We find those pauses with plain loudness.

  3. TRANSCRIBE each chunk through whichever local model you chose. The model is
     a plug-in (see the BACKENDS section). Nothing here calls a paid API.

  4. WRITE one JSON file per recording: the text, per-chunk timestamps, and a
     provenance block (file hash, duration, model name, decoding mode, when).
     A transcript without that block is not corpus data, it is a guess.

Run it
------
    python3 transcribe.py --smoke                 # no deps, no model, ~2 seconds
    python3 transcribe.py --audio ./audio --backend faster-whisper --lang hi
    python3 transcribe.py --audio ./audio --backend indicconformer --lang sa

The --smoke run needs nothing but Python. It builds a synthetic recording, runs
the real splitter over it, and transcribes with a mock model, so the plumbing is
testable on a laptop with no GPU and no download.
"""

import argparse
import array
import datetime
import hashlib
import json
import math
import random
import sys
import wave
from pathlib import Path

TOOL_VERSION = "1.0"
TARGET_RATE = 16_000          # every ASR model in this chapter wants 16 kHz
FFMPEG_HINT = "ffmpeg -i {src} -ac 1 -ar 16000 -sample_fmt s16 {dst}"


# ---------------------------------------------------------------------------
# 1. READING AUDIO
# ---------------------------------------------------------------------------
# `wave` is in the standard library, which is why this file has no imports you
# need to install. It only reads WAV, and that is on purpose: the moment you
# accept mp3/m4a/opus directly you start silently resampling, and a resampling
# bug is the kind of thing that quietly ruins a corpus six months later.

def read_wav_mono16(path: Path):
    """Return (samples, sample_rate). samples is a signed-16-bit array."""
    with wave.open(str(path), "rb") as w:
        channels, width, rate, frames = (
            w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        )
        raw = w.readframes(frames)

    if width != 2:
        raise ValueError(
            f"{path.name}: {width * 8}-bit audio. Convert it first:\n  "
            + FFMPEG_HINT.format(src=path.name, dst=path.stem + "_16k.wav")
        )

    samples = array.array("h")
    samples.frombytes(raw)

    if channels > 1:
        # Average the channels down to mono. Two microphones on one recitation
        # is common; the model wants one.
        mono = array.array("h", [0]) * (len(samples) // channels)
        for i in range(len(mono)):
            total = sum(samples[i * channels + c] for c in range(channels))
            mono[i] = int(total / channels)
        samples = mono

    if rate != TARGET_RATE:
        print(
            f"  ! {path.name} is {rate} Hz, not {TARGET_RATE}. Transcribing anyway,"
            f" but accuracy will suffer. Convert with:\n    "
            + FFMPEG_HINT.format(src=path.name, dst=path.stem + "_16k.wav")
        )
    return samples, rate


def sha256_of(path: Path) -> str:
    """Content hash. This is the id that survives renaming and re-downloading."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# 2. SPLITTING AT THE SILENCES
# ---------------------------------------------------------------------------
# This is a voice activity detector (VAD) built from one idea: speech is louder
# than silence. We measure loudness in 30 ms frames, estimate the room's noise
# floor from the quietest frames, and call anything well above it "speech".
#
# Why not a neural VAD (Silero and friends)? For clean recitation this is enough
# and it has no dependencies. For a lecture recorded next to a road, use Silero.
# The interface below is the same shape, so swapping it is a small change.

FRAME_MS = 30


def frame_energies(samples, rate, frame_ms=FRAME_MS):
    """Root-mean-square loudness per frame."""
    n = max(1, int(rate * frame_ms / 1000))
    out = []
    for start in range(0, len(samples) - n + 1, n):
        total = 0
        for i in range(start, start + n):
            total += samples[i] * samples[i]
        out.append(math.sqrt(total / n))
    return out, n


def find_speech_segments(
    samples,
    rate,
    max_chunk_s=25.0,
    min_chunk_s=0.4,
    min_silence_s=0.30,
    pad_s=0.15,
):
    """Return a list of (start_seconds, end_seconds) covering the speech.

    max_chunk_s is the one you will actually tune. 25 s sits just inside
    Whisper's 30-second window and inside the range conformer models were
    trained on. Longer chunks are where repetition hallucinations begin.
    """
    energies, n = frame_energies(samples, rate)
    if not energies:
        return []
    frame_s = n / rate

    # Noise floor: the 10th percentile of frame loudness. Robust to a cough,
    # and it adapts per recording, which matters when half your corpus is a
    # temple hall and half is a phone.
    ordered = sorted(energies)
    floor = ordered[max(0, int(0.10 * len(ordered)))]
    peak = ordered[int(0.95 * len(ordered))]
    threshold = max(floor * 3.0, floor + 0.15 * (peak - floor), 1.0)

    voiced = [e > threshold for e in energies]

    # Collapse short gaps: a breath between two words is not a line break.
    min_silence_frames = max(1, int(min_silence_s / frame_s))
    runs = []           # (is_voiced, start_frame, end_frame)
    i = 0
    while i < len(voiced):
        j = i
        while j < len(voiced) and voiced[j] == voiced[i]:
            j += 1
        runs.append([voiced[i], i, j])
        i = j
    for r in runs:
        if not r[0] and (r[2] - r[1]) < min_silence_frames:
            r[0] = True
    merged = []
    for r in runs:
        if merged and merged[-1][0] == r[0]:
            merged[-1][2] = r[2]
        else:
            merged.append(r)

    segments = []
    for is_voiced, a, b in merged:
        if not is_voiced:
            continue
        start, end = a * frame_s, b * frame_s
        if end - start < min_chunk_s:
            continue
        # Pad outwards: ASR models clip the first phoneme if you cut too tight.
        start = max(0.0, start - pad_s)
        end = min(len(samples) / rate, end + pad_s)

        # Hard-split anything still too long. A sixteen-minute unbroken chant
        # exists, and the model must not see it whole.
        span = end - start
        if span <= max_chunk_s:
            segments.append((start, end))
        else:
            pieces = math.ceil(span / max_chunk_s)
            step = span / pieces
            for k in range(pieces):
                segments.append((start + k * step, start + (k + 1) * step))
    return segments


def slice_samples(samples, rate, start_s, end_s):
    a = max(0, int(start_s * rate))
    b = min(len(samples), int(end_s * rate))
    return samples[a:b]


# ---------------------------------------------------------------------------
# 3. BACKENDS
# ---------------------------------------------------------------------------
# A backend takes (samples, rate, language) and returns text. That is the whole
# contract, so adding next year's model is a 10-line class.
#
# Everything here runs on your own hardware. No key, no quota, no terms of
# service that change under you.

class MockBackend:
    """Deterministic fake transcriber, for --smoke and tests."""

    name = "mock"
    model_id = "mock-v1"

    def transcribe(self, samples, rate, language):
        loud = sum(abs(s) for s in samples) / max(1, len(samples))
        return f"[mock {language} {len(samples) / rate:.1f}s level={loud:.0f}]"


class FasterWhisperBackend:
    """Whisper through CTranslate2: the fastest easy local path.

        pip install faster-whisper

    Good: 99 languages, one pip install, runs on CPU, word timestamps, strong on
    modern spoken Hindi/Urdu lecture audio.
    Bad: on several Indian languages it writes the right words in the *wrong
    script* (see audit_asr.py --script). Always audit before you trust it.
    """

    name = "faster-whisper"

    def __init__(self, model_id="large-v3", device="auto", compute_type="auto"):
        from faster_whisper import WhisperModel

        self.model_id = model_id
        self._m = WhisperModel(model_id, device=device, compute_type=compute_type)

    def transcribe(self, samples, rate, language):
        # faster-whisper wants float32 in [-1, 1].
        audio = [s / 32768.0 for s in samples]
        segs, _info = self._m.transcribe(
            audio,
            language=language,
            task="transcribe",          # never "translate": we want the words said
            condition_on_previous_text=False,   # the single best anti-loop setting
            vad_filter=False,           # we already split; don't split twice
        )
        return " ".join(s.text.strip() for s in segs).strip()


class IndicConformerBackend:
    """AI4Bharat's IndicConformer 600M: the accuracy leader on Indian languages.

        pip install transformers torch torchaudio
        huggingface-cli login     # the repo is gated: accept the terms once

    One model, 22 scheduled languages, Sanskrit included, and it never leaves
    the script you asked for - which is exactly the failure mode Whisper has
    here. Call shape and language codes come from the model card; check it,
    because it is theirs and it can change.
    """

    name = "indicconformer"

    def __init__(self, model_id="ai4bharat/indic-conformer-600m-multilingual",
                 decoding="ctc"):
        import torch
        from transformers import AutoModel

        self.model_id = model_id
        self.decoding = decoding      # "ctc" is faster; "rnnt" is usually better
        self._torch = torch
        self._m = AutoModel.from_pretrained(model_id, trust_remote_code=True)

    def transcribe(self, samples, rate, language):
        torch = self._torch
        wav = torch.tensor([[s / 32768.0 for s in samples]], dtype=torch.float32)
        out = self._m(wav, language, self.decoding)
        return (out[0] if isinstance(out, (list, tuple)) else str(out)).strip()


def build_backend(args):
    if args.backend == "mock":
        return MockBackend()
    if args.backend == "faster-whisper":
        return FasterWhisperBackend(args.model or "large-v3")
    if args.backend == "indicconformer":
        return IndicConformerBackend(
            args.model or "ai4bharat/indic-conformer-600m-multilingual",
            decoding=args.decoding,
        )
    raise SystemExit(f"unknown backend: {args.backend}")


# ---------------------------------------------------------------------------
# 4. WRITING IT DOWN
# ---------------------------------------------------------------------------

def transcribe_file(path: Path, backend, language, max_chunk_s):
    samples, rate = read_wav_mono16(path)
    duration = len(samples) / rate
    segments = find_speech_segments(samples, rate, max_chunk_s=max_chunk_s)

    rows, speech = [], 0.0
    for idx, (a, b) in enumerate(segments):
        text = backend.transcribe(slice_samples(samples, rate, a, b), rate, language)
        speech += b - a
        rows.append({"i": idx, "start": round(a, 2), "end": round(b, 2), "text": text})

    return {
        # --- provenance: the half of this file that makes it corpus data ------
        "provenance": {
            "audio_file": path.name,
            "sha256": sha256_of(path),
            "duration_s": round(duration, 2),
            "sample_rate": rate,
            "speech_s": round(speech, 2),
            "silence_ratio": round(1 - speech / duration, 3) if duration else None,
            "asr_backend": backend.name,
            "asr_model": backend.model_id,
            "language_asked": language,
            "transcribed_utc": datetime.datetime.now(datetime.timezone.utc)
            .isoformat(timespec="seconds"),
            "tool": f"transcribe.py/{TOOL_VERSION}",
            "machine_generated": True,
            "human_checked": False,       # flip this by hand, never in code
            "rights_id": None,            # fill from rights_ledger.py before use
        },
        "segments": rows,
        "text": "\n".join(r["text"] for r in rows),
    }


# ---------------------------------------------------------------------------
# Smoke test: synthetic audio, real splitter, mock model.
# ---------------------------------------------------------------------------

def write_synthetic_wav(path: Path, lines=3, line_s=2.0, gap_s=0.6, rate=TARGET_RATE):
    """Three 'spoken lines' separated by pauses - the shape of recited verse."""
    rng = random.Random(20)
    samples = array.array("h")

    def silence(sec):
        samples.extend([rng.randint(-60, 60) for _ in range(int(sec * rate))])

    silence(0.5)
    for _ in range(lines):
        n = int(line_s * rate)
        for i in range(n):
            # A buzzy 130 Hz tone with an envelope: not speech, but loud in the
            # same places speech is, which is all the splitter looks at.
            env = math.sin(math.pi * i / n) ** 0.5
            samples.append(int(7000 * env * math.sin(2 * math.pi * 130 * i / rate)))
        silence(gap_s)

    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(samples.tobytes())
    return len(samples) / rate


def smoke(out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    wav = out_dir / "synthetic_recitation.wav"
    expected_lines = 3
    duration = write_synthetic_wav(wav, lines=expected_lines)
    print(f"made {wav.name}: {duration:.1f}s, {expected_lines} 'lines'")

    result = transcribe_file(wav, MockBackend(), "sa", max_chunk_s=25.0)
    found = len(result["segments"])
    print(f"splitter found {found} segments (expected {expected_lines})")
    for r in result["segments"]:
        print(f"  {r['start']:6.2f} - {r['end']:6.2f}  {r['text']}")

    (out_dir / "synthetic_recitation.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    ok = found == expected_lines
    print(f"\nwrote {out_dir / 'synthetic_recitation.json'}")
    print("SMOKE PASS" if ok else "SMOKE FAIL - splitter did not find the lines")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Local ASR with provenance.")
    p.add_argument("--audio", type=Path, help="folder of 16 kHz mono WAV files")
    p.add_argument("--out", type=Path, default=Path("out"))
    p.add_argument("--backend", default="mock",
                   choices=["mock", "faster-whisper", "indicconformer"])
    p.add_argument("--model", default=None, help="model id for the backend")
    p.add_argument("--decoding", default="ctc", choices=["ctc", "rnnt"],
                   help="IndicConformer only")
    p.add_argument("--lang", default="sa", help="language code the model expects")
    p.add_argument("--max-chunk", type=float, default=25.0,
                   help="seconds; keep under 30 for Whisper")
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args(argv)

    if args.smoke:
        return smoke(args.out)
    if not args.audio:
        p.error("give --audio FOLDER, or --smoke")

    files = sorted(args.audio.glob("*.wav"))
    if not files:
        raise SystemExit(f"no .wav files in {args.audio}. Convert with:\n  "
                         + FFMPEG_HINT.format(src="input.m4a", dst="output.wav"))

    backend = build_backend(args)
    args.out.mkdir(parents=True, exist_ok=True)
    for path in files:
        print(f"\n{path.name}")
        try:
            result = transcribe_file(path, backend, args.lang, args.max_chunk)
        except ValueError as e:
            print(f"  skipped: {e}")
            continue
        dest = args.out / (path.stem + ".json")
        dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        prov = result["provenance"]
        print(f"  {prov['duration_s']}s, {len(result['segments'])} segments, "
              f"{prov['silence_ratio']:.0%} silence -> {dest}")
    print("\nNext: audit_asr.py against a hand-checked reference, before you "
          "believe any of this.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
