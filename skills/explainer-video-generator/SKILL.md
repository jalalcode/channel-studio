---
name: explainer-video-generator
description: Create vertical explainer and infographic videos (9:16 Shorts/Reels/TikTok) with maps or diagrams, animated icons, statistics dials, timelines and dynamic word-highlighted captions, rendered locally to MP4 with HyperFrames. Use when the user asks to create, script, or generate an explanatory short video, a reel from a lesson, a historical timeline, a strategic roadmap, or a data explainer - "فيديو شرح عمودي"، "ريلز"، "شورت"، "explainer short".
---

# Explainer Video Generator

Design and render professional vertical explainer videos (Shorts/Reels style): maps or diagrams, infographics, data dials, before/after figures and dynamic captions.

## When to Use
- Educational, geopolitical, economic, strategic or tutorial explainers in vertical format (9:16).
- Turning a lesson, article or script into a 30–60 s short.

## Video Structure Framework (5 sections = 5 section types)
1. **Hook (الخطاف)** `hook`: a striking question over a strong visual, plus an optional ✗/! stamp ("شكون هو؟"، "أين الخطأ؟").
2. **Context & Timeline (السياق والزمن)** `timeline`: 2–4 dated or ordered milestones on a rail that fills progressively.
3. **Data & Infographics (البيانات)** `stats`: up to 3 progress dials (value, label, pct), with an optional map or diagram that can carry pins.
4. **Key Figures & Entities (الشخصيات)** `figure`: a name, a role, two framed images (before/after, then/now) and a stamped note.
5. **Conclusion & Impact (الخلاصة)** `conclusion`: 2–3 takeaway lines, a target (for example 2035) and a call to action.

## Workflow (outline first, then stage by stage)
1. **Outline:** from the user's topic or lesson, write the 5 sections. For each, give a title, the on-screen text, 2–3 caption lines and a duration (total 30–60 s). Show the outline and wait for approval, unless the user says "do it all at once".
2. **Spec:** write `spec.json` (format documented at the top of `scripts/build_short.py`; worked examples: `examples/makeup-lesson-1.1.json` and `examples/noor/spec.json` and `examples/tanger-med/spec.json` (Moroccan Darija, map pins); each has a `draw_images.py` for its illustrations).
   - Only use facts the user gave or that you verified; numbers in dials must be true.
   - Images: use the user's own assets or drawn diagrams. If an image is a drawing, mark it with `"label": "رسم توضيحي"`.
   - **Illustrations are phone-size:** draw them portrait at 1080×1920, and they fill the whole screen behind the text (cover plus a slow push-in). Keep the main subject in y 700–1100. Put no drawn text in the title column (x 130–880, y 290–1260). Put labels at x > 900 or use `pins`. Landscape or cropped images fall back to large cards.
3. **Build:** `python3 scripts/build_short.py spec.json out --gsap node_modules/gsap/dist/gsap.min.js`
4. **Verify:** `cd out && npx hyperframes check`, which must show 0 errors and no `outside_safe_zone`. Then run `npx hyperframes snapshot --at ...` and look at the stills.
5. **Render:** `npx hyperframes render -o short.mp4 -w 4` produces 1080×1920 at 30 fps.
6. **Voice (optional):** put `"audio": "voice.wav"` in the spec. HyperFrames' own `tts` (Kokoro) has no Arabic, so use ElevenLabs or another Arabic TTS and time the captions to the audio.

Setup: Node ≥ 22, FFmpeg, then `npm i hyperframes gsap@3`. Run `npx hyperframes telemetry disable` if you prefer.

## Design rules
- **Safe zone** (all platforms): keep text in y 360–1248 px and x 130–780 px in the lower half. Captions sit just above y 1248, and the bottom ~670 px stays clear for platform UI.
- **Readability:** text ≥ 28 px; one idea per section, with each caption line under 8 words. Keep hook questions ≤ 18 characters, timeline titles and dial values short (dial labels ≤ 3 words), and conclusion lines ≤ 30 characters, or they wrap and collide with captions. Always check the snapshots.
- **Language:** captions and on-screen text in the requested language and dialect (Moroccan Darija, MSA…), with `dir` set to rtl for Arabic.
- **Brand:** set `accent`, `bg` and `ink` in the spec. The font is Readex Pro (OFL), bundled in `assets/fonts`.

## Prompt guidelines for AI video-generation tools (when one is available instead of HyperFrames)
- **Style:** 3D minimalist map aesthetic, clean studio lighting, smooth cinematic camera pans.
- **Elements:** borders highlighted in soft red, 3D icons (planes, factories, chips), timeline banners, percentage dials.
- **Format:** vertical 9:16, with narration and captions in the requested language.
