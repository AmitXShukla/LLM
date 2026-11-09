"""Fast tests for Season 2 (no GPU, no internet). Run from code/season-2:

    python -m pytest tests -q
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from common.data import load_jsonl, load_prompts, split, to_chat, validate  # noqa: E402
from common.metrics import chrf, dominant_script, extract_json, score, script_ok, summarize, verse_refs  # noqa: E402

EPISODES = ["ep02-hindi-sanskrit", "ep03-urdu", "ep04-dravidian"]


# --- metrics -------------------------------------------------------------------
def test_chrf_identity_and_range():
    assert chrf("नमस्ते दुनिया", "नमस्ते दुनिया") == pytest.approx(100.0)
    assert chrf("abc", "xyz") == 0.0
    assert 0 < chrf("मेरा कार्ड गुम हो गया", "मेरा कार्ड खो गया") < 100


def test_scripts():
    assert dominant_script("میرا کارڈ گم ہو گیا ہے") == "arabic"
    assert dominant_script("என் ஆர்டர் வரவில்லை") == "tamil"
    assert dominant_script("నా ఆర్డర్ రాలేదు") == "telugu"
    assert dominant_script("ನನ್ನ ಆರ್ಡರ್ ಬಂದಿಲ್ಲ") == "kannada"
    assert dominant_script("mera card gum ho gaya") == "latin"
    # a few Latin brand words inside a Hindi reply must not fail the script check
    assert script_ok("आप ऐप के 'My Claims' सेक्शन में स्टेटस देख सकते हैं", "devanagari")


def test_extract_json_from_chatty_output():
    assert extract_json('Sure! ```json\n{"intent": "fraud"}\n```') == {"intent": "fraud"}
    assert extract_json("no json here") is None


def test_verse_refs_handle_devanagari_digits():
    assert ("2", "47") in verse_refs("स्रोत: भगवद्गीता २.४७")


def test_wrong_answers_are_penalised():
    rec = {"id": "x", "lang": "ta", "output": json.dumps({"language": "ta", "intent": "refund",
                                                          "priority": "medium", "reply": "பணம் திரும்ப வரும்."}),
           "meta": {"checks": ["json:language,intent,priority", "chrf:reply", "script:auto"],
                    "script": "tamil", "script_field": "reply"}}
    s = score(rec, '{"language": "ta", "intent": "other", "priority": "low", "reply": "money will come back"}')
    assert s["json_valid"] and s["field:language"]
    assert not s["field:intent"] and not s["field:priority"] and not s["right_script"]
    s = score(rec, "I think this is a refund")
    assert not s["json_valid"] and s["chrf:reply"] == 0.0


def test_escalation_and_not_found_tags():
    rec = {"id": "x", "lang": "hi", "output": "मैं आपको टीम से जोड़ रहा हूँ। [ESCALATE]",
           "meta": {"checks": ["escalate"]}}
    assert score(rec, "ठीक है [ESCALATE]")["escalate"]
    assert not score(rec, "ठीक है")["escalate"]
    rec = {"id": "y", "lang": "sa", "output": "[NOT_FOUND] not in catalogue", "meta": {"checks": ["not_found"]}}
    assert not score(rec, "Source: Bhagavad Gita 2.47")["not_found"]   # a hallucinated citation fails


def test_summarize_scales_booleans_to_percent():
    rows = [{"lang": "hi", "scores": {"escalate": True}}, {"lang": "hi", "scores": {"escalate": False}}]
    assert summarize(rows)["overall"]["escalate"] == 50.0


# --- data ----------------------------------------------------------------------
@pytest.mark.parametrize("ep", EPISODES)
def test_episode_data_is_valid_and_gold_passes(ep):
    prompts = load_prompts(ROOT / ep / "prompts.json")
    train = load_jsonl(ROOT / ep / "data" / "train_seed.jsonl")
    evals = load_jsonl(ROOT / ep / "data" / "eval_seed.jsonl")
    assert validate(train, prompts) == [] and validate(evals, prompts) == []
    assert not {r["input"] for r in train} & {r["input"] for r in evals}, "eval leaked into train"
    for r in train + evals:
        for k, v in score(r, r["output"]).items():
            assert v is True or (isinstance(v, float) and v > 99.9), (r["id"], k, v)


@pytest.mark.parametrize("ep", EPISODES)
def test_every_language_appears_in_eval(ep):
    train_langs = {r["lang"] for r in load_jsonl(ROOT / ep / "data" / "train_seed.jsonl")}
    eval_langs = {r["lang"] for r in load_jsonl(ROOT / ep / "data" / "eval_seed.jsonl")}
    assert train_langs == eval_langs


def test_to_chat_and_split():
    r = {"id": "a", "task": "t", "lang": "hi", "input": "q", "output": "a"}
    c = to_chat(r, "sys")
    assert [m["role"] for m in c["prompt"]] == ["system", "user"] and c["completion"][0]["content"] == "a"
    rows = [dict(r, id=str(i), lang=lang) for i in range(10) for lang in ("hi", "ta")]
    tr, ev = split(rows, 0.2)
    assert {x["lang"] for x in ev} == {"hi", "ta"} and len(tr) + len(ev) == 20


# --- Episode 1 ------------------------------------------------------------------
def test_cost_calculator_logic():
    sys.path.insert(0, str(ROOT / "ep01-small-models-win"))
    import cost_calculator as cc
    s = json.loads((ROOT / "ep01-small-models-win" / "scenario.example.json").read_text())
    # more volume never makes the API cheaper per month
    assert cc.api_cost(s, 2_000)[0] < cc.api_cost(s, 200_000)[0]
    # at tiny volume the API wins; at huge volume self-hosting wins (with these example inputs)
    assert cc.api_cost(s, 1_000)[0] < cc.self_host_cost(s, 1_000)[0]
    assert cc.self_host_cost(s, 5_000_000)[0] < cc.api_cost(s, 5_000_000)[0]
    be = cc.break_even(s)
    assert be and cc.self_host_cost(s, be)[0] <= cc.api_cost(s, be)[0]
    # capacity: enough traffic needs more than one box
    assert cc.boxes_needed(s, 50_000_000)[0] > 1


def test_business_scenarios():
    sys.path.insert(0, str(ROOT / "ep01-small-models-win"))
    import cost_calculator as cc
    import compare_scenarios as cs
    data = cs.rows()
    assert len(data) == 10
    # the library must show BOTH outcomes, or the episode isn't honest
    assert any(r["own"] < r["api"] for r in data) and any(r["own"] > r["api"] for r in data)
    # reading long transcripts must cost capacity: same request, longer input -> more box time
    s = cc.load_scenario(ROOT / "ep01-small-models-win" / "scenarios" / "01-insurance-hindi-support.json")
    longer = cc.deep_merge(s, {"avg_input_words": 5000})
    assert cc.box_seconds_per_request(longer) > cc.box_seconds_per_request(s)


def test_urdu_normalizer():
    sys.path.insert(0, str(ROOT / "ep03-urdu"))
    import normalize as nz
    assert nz.normalize("ميرا كارڈ") == "میرا کارڈ"          # Arabic yeh/kaf -> Urdu
    assert nz.normalize("bht pareshan hun plzzz") == "bohat pareshan hoon please"
    assert nz.normalize("مَیں") == "میں"                        # diacritics stripped


def test_csv_checks_keep_json_fields_together():
    from common.csv_to_seed import parse_checks
    assert parse_checks("json:language,intent,priority,chrf:reply,script:auto") == [
        "json:language,intent,priority", "chrf:reply", "script:auto"]
    assert parse_checks("chrf,script:auto,escalate") == ["chrf", "script:auto", "escalate"]


def test_csv_to_seed_round_trip(tmp_path):
    from common.csv_to_seed import main as csv_main
    gold = '{""language"": ""ta"", ""intent"": ""refund"", ""priority"": ""medium"", ""reply"": ""பணம் திரும்ப வரும்.""}'
    rows = ["input,output,lang,script"] + [f'டிக்கெட் {i},"{gold}",ta,tamil' for i in range(5)]
    (tmp_path / "t.csv").write_text("\n".join(rows), encoding="utf-8")
    csv_main(["--csv", str(tmp_path / "t.csv"), "--episode", str(tmp_path / "ep"), "--task", "triage",
              "--checks", "json:language,intent,priority,chrf:reply,script:auto"])
    recs = load_jsonl(tmp_path / "ep" / "data" / "train_seed.jsonl") + load_jsonl(tmp_path / "ep" / "data" / "eval_seed.jsonl")
    assert len(recs) == 5
    for r in recs:   # gold answers must pass their own checks
        assert all(v is True or v > 99.9 for v in score(r, r["output"]).values())
