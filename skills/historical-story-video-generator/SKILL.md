
---
name: historical-story-video-generator
description: Create and script vertical short-form historical and narrative documentary videos featuring dramatic storytelling, cinematic lighting, and atmospheric historical settings. Use when the user asks to generate narrative videos, historical stories, or documentary reels.
---

# Historical Story Video Generator

A specialized skill for conceptualizing, scripting, and generating vertical short-form historical documentary and narrative videos (similar to TikTok, Instagram Reels, and YouTube Shorts).

## Core Workflow

1.  **Concept & Narrative Selection**
    
      - Choose a compelling historical anecdote, mystery, or character arc.
      - Structure the narrative for a short-form vertical format (hook in the first 3 seconds, atmospheric middle, punchy conclusion).

2.  **Visual & Prompt Engineering**
    
      - Translate historical settings into cinematic generation prompts.
      - Include key elements: subject (e.g., mysterious traveler, ancient woodcutter, wise elder), atmospheric lighting (cinematic, dramatic shadows, warm torchlight), setting (historical camps, ancient caves, rugged landscapes), and high-definition quality cues.

3.  **Video Generation & Iteration**
    
      - Use the video generation tool to create the cinematic narrative scene based on the detailed prompt.
      - Follow up with style adjustments or scene extensions as needed.

## Production notes (this setup)

- Outline first: show the hook, the story beats and the closing line, then wait for approval before generating, unless the user says "do it all at once".
- With clips the user generated (Gemini/Veo, 8 s each, 9:16): give them one English prompt per scene, then join the clips with `python3 scripts/assemble_story.py story.json outdir --gsap <gsap.min.js>` and render with HyperFrames. It adds the title, Arabic captions with a gold highlighted word, the «مشهد تمثيلي» badge, crossfades, a slow push-in and an end card, and keeps each clip's own sound. See `examples/lighthouse/story.json`.
- Without a video model (or to try a story before generating clips): make one still per scene with any image tool, or locally with `scripts/gen_images.py stabilityai/sd-turbo jobs.json` (diffusers, about 40 s per 512x896 image on 4 CPUs once loaded). Upscale to 1080x1920 and use `image` scenes with `move` and `fx` (candle, fire, dust, sun, rain) and `"bed": true`. See `examples/library-cat/story_stills.json`. The result is clearly less lifelike than real clips: say so.
- If no AI video-generation tool is available, render the story locally as a vertical HyperFrames video. Reuse `../explainer-video-generator/scripts/build_short.py` (the `hook` and `figure` sections plus captions), or use the `history-drama-video` skill when drawn characters and voiced dialogue are wanted.
- Facts, dates and names must be verified. Mark drawn or AI-made scenes as illustrations ("رسم توضيحي" / "مشهد تمثيلي"), and never present them as real historical images.
- Platform setup for ChatGPT, Gemini and Qwen: see `../explainer-video-generator/platforms/README.md`, which applies the same way.
