"""Generate per-line Tamil voice clips with VoiceStudio's OmniVoice engine.

Emotion comes from the reference clip (one per mood), so each line names a mood.
Usage: PYTHONPATH=<voicestudio checkout> python voice_gen.py lines.json refs_dir out_dir
lines.json: [{"id": "01", "mood": "calm", "text": "..."}]
refs_dir has <mood>.wav and <mood>.txt (transcript of the reference).
"""
import json, os, sys
import torch
from omnivoice.models.omnivoice import OmniVoice
from omnivoice.utils.audio import save_audio

lines, refs, out = json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu", dtype=torch.float32, allow_tokenizer_fallback=True)
for ln in lines:
    dst = os.path.join(out, ln["id"] + ".wav")
    if os.path.exists(dst):
        continue
    mood = ln["mood"]
    rt = open(os.path.join(refs, mood + ".txt"), encoding="utf-8").read().strip()
    a = m.generate(text=ln["text"], language="ta", ref_audio=os.path.join(refs, mood + ".wav"), ref_text=rt,
                   num_step=32, guidance_scale=2.0, seed=ln.get("seed", 7))
    save_audio(dst, a[0], m.sampling_rate)
    print("done", ln["id"], flush=True)
