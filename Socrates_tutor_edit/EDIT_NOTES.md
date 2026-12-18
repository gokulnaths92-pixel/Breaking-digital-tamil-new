# Socratic Tutor reel: edit notes

Output: `Socrates_tutor_reel.mp4` (1080×1920, 25 fps), `Socrates_tutor_reel_mobile.mp4` (720×1280), `Socrates_tutor_captions.srt`.
Build: `python socrates.py all` (overwrites). Preview: `python socrates.py preview`. Cue times: `python socrates.py times`.

## Hook A-rolls (downloaded from Tenor, in `memes/`, not committed to git)

All play full screen over your voice with the clip muted, except a5, a half split with your live face below. No sentence or pause is trimmed: the reel is the full 47.2 s take.

| File | Scene | Plays over (time) |
|---|---|---|
| `a1_chitti_instant_answer.mp4` | Enthiran: Chitti speed-reading a book (kulfy watermark cropped off) | "udane answer koduthu" (1.7–2.9 s) |
| `a2_lazy.mp4` | Vadivelu dozing | "brain-a romba lazy aakkiruthu" (2.9–4.1 s) |
| `a3_trading_floor.mp4` | The Wolf of Wall Street: trading floor | "top trading firm Jane Street" (6.4–7.3 s) |
| `a4_free.mp4` | *empty*: nothing on Tenor clearly meant "free", so the FREE SKILL card shows | "free skill launch" (7.6–8.8 s) |
| `a5_classroom.mp4` | Nanban: Vijay at the blackboard (half split) | "students-kku answer direct-a kodukkama" (13.1–15.4 s) |
| `a6_kelvi.mp4` | Thiruvilaiyadal: Nagesh as Dharumi, baffled (cropped: side bars and "Golden View" watermark) | "thirumba thirumba questions kettu" (15.4–16.7 s) |

## Socrates images (Wikimedia Commons, `images/dl/`)

| Where | Image |
|---|---|
| Title card "Athoda peru thaan Socratic Tutor" (9.9 s) | Socrates bust, Vatican Pio-Clementino museum (round portrait) |
| "Socrates-oda teaching style different-a irukkum" (11.0–12.6 s) | Half split: Jacques-Louis David, *The Death of Socrates* (1787, public domain), slow push-in on Socrates, captioned "teach by asking, not by telling" |
| "Ithe thaan intha skill-ume pannum" (19.7 s) | Socrates bust, Louvre: "Socrates = [ Socratic Tutor ]" |
| "Enakku etha maari puriya vechuchu" (31 s) | Louvre bust as the tutor's chat avatar |

The David painting is public domain. The two bust photos are Commons uploads under free licences. I couldn't read their exact licence lines (the Commons API rate-limited this connection), so check the file pages before posting and add a credit in the caption if the licence asks for one:
- commons.wikimedia.org/wiki/File:Socrates_Louvre.jpg
- commons.wikimedia.org/wiki/File:Socrates_Pio-Clementino_Inv314.jpg

## Beat table (output time)

| Time | Line | On screen |
|---|---|---|
| 0.0 | Ippo ellam AI kitta questions ketta | half-strength flash, one zoom-in 1.00→1.15; AI chat card, question bubble |
| 1.7 | udane answer koduthu | answer types out instantly, "answered in 0.3s" · **A-roll a1** |
| 2.9 | brain-a romba lazy aakkiruthu | red "BRAIN: LAZY MODE" tag · **A-roll a2** |
| 4.2 | (sentence end) | light-leak + whoosh, framing returns to 1.00 |
| 4.4 | …top trading firm Jane Street | [ Jane Street ] card, "one of the world's top trading firms" · **A-roll a3** |
| 7.6 | free skill launch pannirukkanga | lime FREE SKILL tag, "launched on GitHub" · **A-roll a4** |
| 9.9 | Athoda peru thaan Socratic Tutor | [ Socratic Tutor ] title card, "an AI skill by Jane Street" |
| 11.1 | Socrates-oda teaching style… | "Socrates' way: teach by asking, not by telling" |
| 12.6–18.9 | answer direct-a kodukkama… questions kettu… yosikka vechu | ANSWER crossed out → ? ? ? pop → lightbulb "you find the answer" · **a5 split, a6 A-roll** |
| 19.3 | (sentence end) | light-leak |
| 19.2 | Ithe thaan intha skill-ume pannum | [ Socratic Tutor ] "does exactly this, inside your AI" |
| 21.4 | Claude-la skill call pannittu, "Teach me about LLM" | Claude input: /socratic-tutor chip, typed prompt, cursor clicks send |
| 24.2 | (sentence end) | light-leak in the pause |
| 23.7 | periya topic → sub-topics, questions, level | LLM → Tokens / Training / Attention / Prompting, Q1–Q4, "your level: 1 / 5" |
| 29.9 | enakku etha maari puriya vechuchu | tailored explanation bubble, "explained at YOUR level" |
| 33.1 | scorecard… improve | skill-map scorecard (levels 0–5, like the real skill), bars climb, LEVEL UP |
| 37.8 | comment-la "skill"-nu podunga | Instagram comment types "skill", cursor posts; **the one riser** peaks on "skill"; "GitHub repo → your DM" |
| 42.5 | page-a follow panni vechukkonga | profile card, cursor clicks Follow → Following |

## Punchy VO pass (for a re-record or the caption copy)

> Ippo AI kitta enna kettaalum, udane answer. Namma brain? Full lazy.
> Itha fix panna, world-oda top trading firm **Jane Street** oru **free skill** launch pannirukkanga: **Socratic Tutor**.
> Socrates answer-a direct-a solla maattaru. Questions mela questions kettu, neenga-ve yosichu answer-ku vara vaippaaru.
> Intha skill-um athe thaan pannum. Claude-la call panni "Teach me about LLM"-nu ketten.
> Periya topic-a sub-topics-a pirichu, questions kettu, en level-a purinjukkuchu. Apram enakku etha maari explain pannuchu.
> Ovvoru level-layum scorecard. Step by step improve aagitte irupeenga.
> GitHub repo venumna comment-la **"skill"**-nu podunga, DM panren. Ithu maari AI tricks-ku follow pannunga.

Changes from the spoken take: "or free skill-la" → "oru free skill", most "Ippo" openers dropped, the CTA shortened.

## Fact check (18 Dec 2026)

- Jane Street publishes `github.com/janestreet/agent_skills`. Its README lists **socratic-tutor**: "turns an LLM into a strict personal tutor that teaches a topic of your choice using the Socratic method: a diagnostic, a skill map with levels 0-5, one question at a time, spaced review, and a final assessment." It is free and public. Community copies describe it as MIT-licensed; that was not checked on Jane Street's own licence file.
- "Scorecard" in the VO = the skill map with levels 0–5, which the scorecard graphic copies.
- "One of the world's top trading firms" is an opinion. It's fine in the VO; in a written caption, "global trading firm" is safer.
