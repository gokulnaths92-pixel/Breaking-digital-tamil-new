# Breaking-digital-tamil-new
Edit videos

## Illustrated "why did elders say this?" reels (story_reel.py)

Vertical 1080×1920 Tamil explainer reels in the Breaking Digital Tamil style: flat illustrated
scenes (பாட்டி, தாத்தா, kid), topic pill, numbered reasons, big captions with yellow keywords,
and a Sarvam AI Tamil voiceover.

```bash
pip install numpy pillow        # ffmpeg must be installed too
python3 mythbuster/story_reel.py mythbuster/stories/nail_cutting_night.json   # → output/nail_cutting_night.mp4
python3 mythbuster/story_reel.py mythbuster/stories/nail_cutting_night.json --stills   # quick preview PNGs
```

### Writing a new story
Copy `mythbuster/stories/nail_cutting_night.json`. Each scene has:
- `bg`: `home`, `home_night`, `dark`, `kitchen`, `floor`, `outro`
- `topic`: pill text at the top; `reason`: 1/2/3 shows the "காரணம் N" stamp and badge
- `chars`: `patti`, `thatha`, `boy` with `x` (and `pose: "point"`, `holding: "clipper"`)
- `props`: `clipper`, `cross`, `question`, `bubble`, `chip` (icons: shield, clean, baby, bulb_x,
  clip_x, knife, eye_x, plate, hand), `knife`, `warning`, `plate`, `baby`, `nail_bits`, `lamp`;
  `at` = line index when it pops in (fractions allowed, e.g. 1.5), optional `until`
- `lines`: narration; wrap words in `{ }` to highlight them yellow in the captions

### Using your own voiceover (e.g. Google AI Studio / Gemini TTS)
List the audio files in the story's `audio_files`, and give each line
`"audio": [file_index, start_seconds, end_seconds]`. Those clips are used instead of Sarvam.
Example: `mythbuster/stories/nail_cutting_night_gemini.json` (audio in `assets/voice/nail_cutting_night/`).

## Card-style myth vs fact reel (make_video.py)

```bash
python3 mythbuster/make_video.py        # uses mythbuster/myths.json → output/mythbuster.mp4
```

### Notes
- The Sarvam key is read from `SARVAM_API_KEY`. Voice clips are cached in `output/tts_cache/`,
  so re-rendering after a design change costs no API credits.
- Voice: any Sarvam `bulbul:v3` speaker (kavya, priya, ritu, rahul, aditya, …) in the story's `voice`.
- Fonts: Noto Sans Tamil and Poppins (SIL Open Font License, see `assets/fonts/`).
