#!/usr/bin/env python3
"""
Generate demo audio samples for TRACE paper demo page.
Generates English and Hindi samples for tagged + untagged speakers.
"""
import json
import subprocess
import time
from pathlib import Path

API_URL = "https://timbreapi.vachana.ai/timbre/v1/synthesize/stream"
API_KEY = "River-Sentence-Aloud-Require-These2"
MODEL   = "timbre-v3.0"

# ── Speaker UUIDs ─────────────────────────────────────────────────────────────
TAGGED_SPEAKERS = {
    "Avinash":    {"id": "1d77eb2e-95f8-4cb6-a2b5-2550cd3d2182", "gender": "male"},
    "Shivani":    {"id": "4b8d109d-49ef-4f10-8b82-557cc0c68ecf", "gender": "female"},
    "Lakshmi":    {"id": "455b6bc3-3a7d-4e5f-a37d-bd29f6e6d893", "gender": "female"},
    "Kalpana":    {"id": "9bf6fc86-8f89-40dc-9291-caae3190e0e0", "gender": "female"},
    "Shubham":    {"id": "4267dc8d-38ff-4a81-9182-730f44f3438d", "gender": "male"},
}

UNTAGGED_SPEAKERS = {
    "Sunaina":    {"id": "ecc2c55e-986d-4842-b114-3591cab5f7c4", "gender": "female"},
    "Mahendra":   {"id": "9fb932d4-f039-4722-96ff-82e389e3995a", "gender": "male"},
    "Lakshmidevi":{"id": "b35331ce-af2e-49dd-87e3-55b26210b784", "gender": "female"},
    "Anitasingh": {"id": "221c4e00-3f99-41ee-baf2-7f802dc5fd3d", "gender": "female"},
    "Rekha":      {"id": "14b062ae-88c8-4ad1-aee1-f220fd547512", "gender": "female"},
}

# ── Sample sentences ──────────────────────────────────────────────────────────
# English – 2 samples, one with <laugh>, one with <sigh>
EN_TAGGED_S1 = (
    "Today was absolutely wonderful! The entire team finished the project well ahead of schedule. "
    "<laugh> Can you believe they actually pulled it off? I am so incredibly proud of every single person. "
    "This achievement truly deserves a big celebration tonight."
)
EN_TAGGED_S2 = (
    "I have been working on this challenging quarterly report for three straight days without proper rest. "
    "<sigh> The deadline is tomorrow morning and there is still so much left to cover. "
    "I really hope things become a little easier after this difficult week is over."
)

EN_PLAIN_S1 = (
    "Today was absolutely wonderful! The entire team finished the project well ahead of schedule. "
    "Can you believe they actually pulled it off? I am so incredibly proud of every single person. "
    "This achievement truly deserves a big celebration tonight."
)
EN_PLAIN_S2 = (
    "I have been working on this challenging quarterly report for three straight days without proper rest. "
    "The deadline is tomorrow morning and there is still so much left to cover. "
    "I really hope things become a little easier after this difficult week is over."
)

# Hindi – 2 samples
HI_TAGGED_S1 = (
    "आज का दिन सच में बेहद खूबसूरत रहा, पूरी टीम ने प्रोजेक्ट समय से काफी पहले खत्म कर दिया। "
    "<laugh> क्या आप विश्वास कर सकते हैं कि उन्होंने यह कर दिखाया? "
    "मुझे अपने सभी साथियों पर बहुत गर्व है। आज रात तो जश्न जरूर बनता है।"
)
HI_TAGGED_S2 = (
    "मैं तीन दिनों से बिना आराम के इस मुश्किल तिमाही रिपोर्ट पर काम कर रहा हूँ। "
    "<sigh> कल सुबह डेडलाइन है और अभी भी बहुत काम बाकी है। "
    "उम्मीद है कि इस कठिन हफ्ते के बाद सब कुछ थोड़ा आसान हो जाएगा।"
)

HI_PLAIN_S1 = (
    "आज का दिन सच में बेहद खूबसूरत रहा, पूरी टीम ने प्रोजेक्ट समय से काफी पहले खत्म कर दिया। "
    "क्या आप विश्वास कर सकते हैं कि उन्होंने यह कर दिखाया? "
    "मुझे अपने सभी साथियों पर बहुत गर्व है। आज रात तो जश्न जरूर बनता है।"
)
HI_PLAIN_S2 = (
    "मैं तीन दिनों से बिना आराम के इस मुश्किल तिमाही रिपोर्ट पर काम कर रहा हूँ। "
    "कल सुबह डेडलाइन है और अभी भी बहुत काम बाकी है। "
    "उम्मीद है कि इस कठिन हफ्ते के बाद सब कुछ थोड़ा आसान हो जाएगा।"
)

# Reference sentence (neutral, for speaker similarity reference embedding)
REF_EN = (
    "Good morning. I hope you are doing well today. "
    "The weather outside is quite pleasant and it is a perfect day to get some work done. "
    "Let us make the most of this beautiful morning together."
)
REF_HI = (
    "नमस्ते। मुझे उम्मीद है कि आप आज अच्छे हैं। "
    "बाहर का मौसम काफी सुहावना है और आज काम करने का बिल्कुल सही दिन है। "
    "आइए इस खूबसूरत सुबह का पूरा फायदा उठाएँ।"
)

AUDIO_DIR = Path(__file__).parent / "audio"


def synth(text: str, voice_id: str, out_path: Path, retries: int = 3) -> bool:
    """Call the Timbre synthesis API and save WAV to out_path."""
    if out_path.exists() and out_path.stat().st_size > 1000:
        print(f"  [skip] {out_path.name} already exists")
        return True

    payload = json.dumps({
        "text": text,
        "model": MODEL,
        "speed": 1.0,
        "voice": {"mode": "id", "id": voice_id},
        "output_format": {"container": "wav", "encoding": "pcm_s16le", "sample_rate": 48000},
    })

    for attempt in range(1, retries + 1):
        cmd = [
            "curl", "-sS", "-X", "POST", API_URL,
            "--header", "accept: audio/wav",
            "--header", "Content-Type: application/json",
            "--header", f"X-API-KEY: {API_KEY}",
            "--data", payload,
            "--output", str(out_path),
            "-w", "%{http_code}",
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        http_code = result.stdout.strip()
        if http_code == "200" and out_path.exists() and out_path.stat().st_size > 1000:
            print(f"  [OK] {out_path.name}")
            return True
        print(f"  [attempt {attempt}] HTTP {http_code} – retrying…")
        time.sleep(2)

    print(f"  [FAIL] {out_path.name}")
    return False


def generate_all():
    results = {}

    # ── 1. Tagged speakers (have tags in training data) ───────────────────────
    print("\n=== TAGGED SPEAKERS ===")
    for name, info in TAGGED_SPEAKERS.items():
        vid = info["id"]
        slug = name.lower()
        print(f"\n{name}")
        for lang, s1_text, s2_text in [
            ("en", EN_TAGGED_S1, EN_TAGGED_S2),
            ("hi", HI_TAGGED_S1, HI_TAGGED_S2),
        ]:
            synth(s1_text, vid, AUDIO_DIR / "tagged_speakers" / f"{slug}_{lang}_s1.wav")
            synth(s2_text, vid, AUDIO_DIR / "tagged_speakers" / f"{slug}_{lang}_s2.wav")
            results[f"tagged_{slug}_{lang}_s1"] = str(AUDIO_DIR / "tagged_speakers" / f"{slug}_{lang}_s1.wav")
            results[f"tagged_{slug}_{lang}_s2"] = str(AUDIO_DIR / "tagged_speakers" / f"{slug}_{lang}_s2.wav")

    # ── 2. Untagged speakers – WITHOUT tags ───────────────────────────────────
    print("\n=== UNTAGGED SPEAKERS – WITHOUT TAGS ===")
    for name, info in UNTAGGED_SPEAKERS.items():
        vid = info["id"]
        slug = name.lower()
        print(f"\n{name}")
        for lang, s1_text, s2_text in [
            ("en", EN_PLAIN_S1, EN_PLAIN_S2),
            ("hi", HI_PLAIN_S1, HI_PLAIN_S2),
        ]:
            synth(s1_text, vid, AUDIO_DIR / "untagged_without" / f"{slug}_{lang}_s1.wav")
            synth(s2_text, vid, AUDIO_DIR / "untagged_without" / f"{slug}_{lang}_s2.wav")
            results[f"notag_{slug}_{lang}_s1"] = str(AUDIO_DIR / "untagged_without" / f"{slug}_{lang}_s1.wav")
            results[f"notag_{slug}_{lang}_s2"] = str(AUDIO_DIR / "untagged_without" / f"{slug}_{lang}_s2.wav")

    # ── 3. Untagged speakers – WITH tags (TRACE method) ───────────────────────
    print("\n=== UNTAGGED SPEAKERS – WITH TAGS (TRACE) ===")
    for name, info in UNTAGGED_SPEAKERS.items():
        vid = info["id"]
        slug = name.lower()
        print(f"\n{name}")
        for lang, s1_text, s2_text in [
            ("en", EN_TAGGED_S1, EN_TAGGED_S2),
            ("hi", HI_TAGGED_S1, HI_TAGGED_S2),
        ]:
            synth(s1_text, vid, AUDIO_DIR / "untagged_with" / f"{slug}_{lang}_s1.wav")
            synth(s2_text, vid, AUDIO_DIR / "untagged_with" / f"{slug}_{lang}_s2.wav")
            results[f"withtag_{slug}_{lang}_s1"] = str(AUDIO_DIR / "untagged_with" / f"{slug}_{lang}_s1.wav")
            results[f"withtag_{slug}_{lang}_s2"] = str(AUDIO_DIR / "untagged_with" / f"{slug}_{lang}_s2.wav")

    # ── 4. Reference audio for speaker similarity ─────────────────────────────
    print("\n=== REFERENCE AUDIO (speaker similarity baseline) ===")
    for name, info in {**TAGGED_SPEAKERS, **UNTAGGED_SPEAKERS}.items():
        vid = info["id"]
        slug = name.lower()
        print(f"\n{name}")
        for lang, text in [("en", REF_EN), ("hi", REF_HI)]:
            synth(text, vid, AUDIO_DIR / "reference" / f"{slug}_{lang}_ref.wav")
            results[f"ref_{slug}_{lang}"] = str(AUDIO_DIR / "reference" / f"{slug}_{lang}_ref.wav")

    # Save manifest
    manifest_path = Path(__file__).parent / "audio_manifest.json"
    manifest_path.write_text(json.dumps(results, indent=2))
    print(f"\n✓ Manifest saved → {manifest_path}")
    return results


if __name__ == "__main__":
    generate_all()
