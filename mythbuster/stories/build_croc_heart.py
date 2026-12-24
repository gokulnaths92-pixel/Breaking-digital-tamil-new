"""Builds stories/croc_heart.json from the VoiceStudio line clips (one wav per line)."""
import json, os, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A = "assets/voice/croc"
L = json.load(open(os.path.join(ROOT, A, "lines.json"), encoding="utf-8"))
CAP = {  # caption text with {highlight}
 "01": "ஒரு ஆத்தங்கரை கிராமத்துல, எல்லாரும் ஒரு வயசான {முதலையைப்} பார்த்து பயந்தாங்க!",
 "02": "அதோட {பெரிய பல்லு}, கரடுமுரடான தோல்… யாருமே அது பக்கத்துல போக மாட்டாங்க.",
 "03": "குஞ்சே! அந்த முதலை பக்கம் போகாதே… அது {ரொம்ப கெட்டது!}",
 "04": "ஒரு நாள், திடீர்னு {பெரிய மழை!} ஆறு பொங்கி வந்துச்சு!",
 "05": "குட்டிக் குஞ்சு {தண்ணியில} அடிச்சுட்டு போச்சு!",
 "06": "என் குஞ்சு! யாராவது {காப்பாத்துங்க!}",
 "07": "எல்லாரும் பயந்து ஓடினாங்க. ஆனா அந்த {முதலை மட்டும்} தண்ணிக்குள்ள பாய்ஞ்சுது!",
 "08": "குஞ்சை மெதுவா தன் {முதுகுல} ஏத்தி, பத்திரமா கரைக்கு கொண்டு வந்துச்சு.",
 "09": "நான் உன்னை {தப்பா நினைச்சுட்டேன்}… என்னை மன்னிச்சிடு.",
 "10": "பரவாயில்லை. எல்லாரும் என் பல்லைத்தான் பார்க்குறாங்க… என் {மனசை} யாரும் பார்க்கல.",
 "11": "நம்ம வாழ்க்கையிலயும், சிலரை அவங்க {தோற்றத்தை} வச்சு எடை போடுறோம்.",
 "12": "ஆனா {கஷ்டம்} வரும்போது தான், யாரோட {மனசு} உண்மையானதுனு தெரியும்.",
 "13": "அதனால, தோற்றத்தை வச்சு யாரையும் {தீர்மானிக்காதீங்க!}",
 "14": "இந்த கதை பிடிச்சிருந்தா {ஷேர் பண்ணுங்க!} {பிரேக்கிங் டிஜிட்டல் தமிழை} ஃபாலோ பண்ணுங்க!",
}
files, idx = [], {}
for ln in L:
    raw = os.path.join(ROOT, A, "lines", ln["id"] + ".wav")
    p = os.path.join(A, "lines16", ln["id"] + ".wav")
    full = os.path.join(ROOT, p)
    if os.path.exists(raw) and not os.path.exists(full):  # float wav -> 16-bit 24 kHz mono
        os.makedirs(os.path.dirname(full), exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", full],
                       check=True)
    if os.path.exists(full):
        d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                           "-of", "csv=p=0", full]))
    else:  # placeholder until the clip exists
        p, d = "assets/voice/cobra/1.wav", len(ln["text"]) * 0.075
    idx[ln["id"]] = len(files)
    files.append((p, d))
uniq = sorted(set(f for f, _ in files))


def line(i):
    f, d = files[idx[i]]
    return {"text": CAP[i], "audio": [uniq.index(f), 0.0, round(d, 3)]}


G = 1250
CROC_KIND = {"jaw": 0, "eyes": "kind"}
scenes = [
 {"bg": "river", "lines": [line("01"), line("02")], "zoom": [1.0, 1.12], "zoom_c": [640, 1050], "props": [
   {"type": "crocodile", "x": 640, "y": 1105, "size": 560, "opts": CROC_KIND, "at": 0.15, "move": [0, -40, 0.8], "breathe": True,
    "sfx": [["splash", 0, 0.5]], "until": 1},
   {"type": "crocodile", "x": 640, "y": 1065, "size": 560, "opts": {"jaw": 16, "eyes": "kind"}, "at": 1, "pop": False},
   {"type": "ripple", "x": 640, "y": 1170, "size": 640, "at": 0.15},
   {"type": "hen", "x": 330, "y": G - 60, "size": 300, "opts": {"eye": "sad", "brow": "worried"}, "at": 0.45,
    "move": [-40, 0, 0.6], "shake": 3},
 ]},
 {"bg": "river", "lines": [line("03")], "props": [
   {"type": "crocodile", "x": 800, "y": 1085, "size": 460, "opts": CROC_KIND},
   {"type": "ripple", "x": 800, "y": 1170, "size": 520},
   {"type": "hen", "x": 260, "y": G - 70, "size": 340, "opts": {"eye": "sad", "brow": "worried", "beak_open": True}, "shake": 3,
    "sfx": [["cluck", 0, 0.8]]},
   {"type": "chick", "x": 470, "y": G + 10, "size": 170, "at": 0, "bob": 6},
 ]},
 {"bg": "river_storm", "lines": [line("04"), line("05")], "props": [
   {"type": "wave_roll", "x": 300, "y": 1080, "size": 900, "fps": 8, "move": [500, 0, 3.5], "ease": False},
   {"type": "chick_float", "x": 260, "y": 1090, "size": 150, "at": 1, "fps": 6, "move": [520, 20, 2.6], "ease": False},
   {"type": "burst", "kind": "drop", "x": 260, "y": 1100, "at": 1, "n": 26, "floor": 1210},
   {"type": "wave_roll", "x": 540, "y": 1200, "size": 1200, "fps": 7, "at": 0.4},
 ]},
 {"bg": "river_storm", "lines": [line("06")], "zoom": [1.0, 1.08], "zoom_c": [400, 1100], "props": [
   {"type": "chick_float", "x": 820, "y": 1060, "size": 130, "fps": 6, "drift": [12, 0]},
   {"type": "hen", "x": 260, "y": G + 10, "size": 340, "opts": {"eye": "sad", "brow": "worried", "beak_open": True, "tear": True},
    "shake": 5, "shake_t": 3, "sfx": [["wing_flap", 0.2, 0.7]]},
 ]},
 {"bg": "river_storm", "lines": [line("07")], "props": [
   {"type": "chick_float", "x": 760, "y": 1060, "size": 130, "fps": 6},
   {"type": "croc_swim", "x": 1200, "y": 1110, "size": 520, "fps": 6, "at": 0.45, "move": [-420, -10, 1.6]},
   {"type": "splash_fx", "x": 1000, "y": 1080, "size": 360, "at": 0.45, "until": 0.75, "sfx": [["splash", 0, 1]]},
   {"type": "burst", "kind": "drop", "x": 980, "y": 1080, "at": 0.45, "n": 30, "floor": 1210},
   {"type": "hen", "x": 180, "y": G + 20, "size": 280, "opts": {"eye": "sad", "brow": "worried"}, "shake": 3},
 ]},
 {"bg": "river", "lines": [line("08")], "props": [
   {"type": "croc_swim", "x": 860, "y": 1090, "size": 520, "fps": 6, "opts": {"chick_on": True}, "move": [-300, 20, 3.0],
    "sfx": [["water_lap", 0, 0.4, 3]]},
   {"type": "ripple", "x": 700, "y": 1170, "size": 600},
   {"type": "hen", "x": 170, "y": G - 60, "size": 300, "opts": {"eye": "sad", "brow": "worried"}, "at": 0.5},
 ]},
 {"bg": "river", "lines": [line("09")], "props": [
   {"type": "crocodile", "x": 740, "y": 1090, "size": 500, "opts": CROC_KIND, "breathe": True},
   {"type": "ripple", "x": 740, "y": 1170, "size": 560},
   {"type": "hen", "x": 260, "y": G - 70, "size": 340, "opts": {"eye": "sad", "tear": True}, "breathe": True},
   {"type": "chick", "x": 440, "y": G + 10, "size": 160, "opts": {"eye": "happy"}, "bob": 5},
 ]},
 {"bg": "river", "lines": [line("10")], "zoom": [1.05, 1.18], "zoom_c": [700, 1060], "props": [
   {"type": "crocodile", "x": 740, "y": 1090, "size": 500, "opts": CROC_KIND, "until": 0.5},
   {"type": "crocodile", "x": 740, "y": 1090, "size": 500, "opts": {"jaw": 0, "eyes": "sad"}, "at": 0.5, "pop": False},
   {"type": "ripple", "x": 740, "y": 1170, "size": 560},
   {"type": "hen", "x": 260, "y": G - 70, "size": 340, "opts": {"eye": "sad"}},
   {"type": "chick", "x": 440, "y": G + 10, "size": 160, "opts": {"eye": "happy"}},
   {"type": "chip", "icon": "heart", "label": "மனசு", "x": 740, "y": 860, "at": 0.62},
 ]},
 {"bg": "doorstep", "chars": [{"who": "anna", "x": 300}, {"who": "boy", "x": 460}, {"who": "stranger", "x": 820}],
  "lines": [line("11")], "props": [
   {"type": "dots", "x": 300, "y": 560, "size": 180, "at": 0.4},
 ]},
 {"bg": "doorstep_rain", "chars": [{"who": "boy", "x": 560}, {"who": "stranger_kind", "x": 790}],
  "lines": [line("12")], "props": [
   {"type": "umbrella", "x": 665, "y": 815, "size": 420, "opts": {"stick": 590}, "at": 0.35, "move": [0, 20, 0.5]},
 ]},
 {"bg": "doorstep", "chars": [{"who": "anna", "x": 260}, {"who": "boy", "x": 520}, {"who": "stranger_kind", "x": 800}],
  "lines": [line("13")], "props": [
   {"type": "chip", "icon": "heart", "label": "மனசு", "x": 520, "y": 560, "at": 0.3},
 ]},
 {"outro": True, "bg": "outro", "lines": [line("14")]},
]
story = {"title": "முதலையின் மனசு", "music": "story", "film": True, "audio_files": uniq, "scenes": scenes}
for f, _ in files:
    pass
json.dump(story, open(os.path.join(ROOT, "mythbuster/stories/croc_heart.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("scenes", len(scenes), "lines", len(files))
