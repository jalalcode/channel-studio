---
name: whiteboard-video-generator
description: Create and script educational whiteboard animation videos featuring hand-drawn sketches, marker illustrations, step-by-step diagrams, and clear voiceover narration. Use when the user asks to create, script, or generate whiteboard videos, doodle explainers, or hand-drawn educational lessons.
---

# Whiteboard Video Generator

A specialized skill for structuring, scripting, and generating educational whiteboard animation videos (doodle explainers) that break down complex concepts using hand-drawn illustrations on a clean white background.

## When to Use

- Creating educational lessons, concept breakdowns, scientific explanations, or business summaries in whiteboard animation style.
- Generating video prompts featuring hand-drawn sketches, marker strokes, arrows, diagrams, and clean studio whiteboard aesthetics.

## Video Structure Framework

1. **Hook (المقدمة الجاذبة):** Open with a relatable problem or core question illustrated by a simple hand-drawn character or symbol.
2. **Core Concept Breakdown (تفكيك الفكرة):** Divide the explanation into 3 to 4 visual chapters, where each point builds on the previous sketch.
3. **Visual Metaphors & Diagrams (الرسوم التوضيحية):** Use flowcharts, balance scales, lightbulbs, gears, and connecting arrows to make abstract ideas concrete.
4. **Summary & Takeaway (الخلاصة):** Zoom out to show the complete whiteboard canvas with all connected elements and a final actionable takeaway.

## Prompt Engineering Guidelines for Video Generation

When generating videos using the video generation tool:

- **Visual Style:** Clean pure white background, realistic hand holding a black marker drawing fast smooth sketches, colorful marker highlights (blue, red, yellow) for emphasis, crisp line art.
- **Camera & Motion:** Top-down or straight-on flat camera view, smooth pan across the whiteboard canvas as new drawings appear, dynamic stop-motion doodle animation feel.
- **Aspect Ratio:** Specify 16:9 for YouTube tutorials or 9:16 for Shorts/Reels based on user request (default to 16:9 for educational lessons unless vertical is requested).
- **Language:** Ensure any written labels or narration match the requested language (e.g., Arabic).

## Drawing style (required)

- Illustrations are **colourful and detailed**, like a professional whiteboard explainer: black ink outlines with marker colouring and light shading (for example a shopping cart full of bread, milk, apples and bananas; a money stack with wings; a balance scale with banknotes and bread). Plain stick figures and bare line diagrams are not enough.
- Each chapter has one or two main illustrations; arrows, price tags, charts and Arabic labels are drawn on top as marker strokes and text items.
- Illustrations appear the way a hand draws them: a pencil sketch first, traced by the hand, then the colour fills in (the `image` item in the spec does this automatically).

## Getting the illustrations

1. Generate one PNG per illustration with an image tool (Gemini, ChatGPT, or any image model available in the session), square or 4:3, using this prompt template:
   `hand-drawn whiteboard marker illustration of <subject>, black ink outlines, colored with markers, light shading, detailed, isolated on a plain white background, no text, no letters`
   Ask for no text: image models garble Arabic. All Arabic labels are added as `text` items.
2. If the user supplies their own drawings or an AI video they made, ask before reusing them, then crop the illustrations from them.
3. Fallback with no image tool: run an open model locally (for example `stabilityai/sd-turbo` with diffusers). This is slow without a GPU, so say so before starting.
4. Save the PNGs next to `spec.json` and add them as `image` items (`x`, `y`, `w` in board units). The white background is removed automatically.

## Production notes (this setup)

- Outline first: show the hook, the 3-4 chapters with the illustration planned for each (and its image prompt), and the takeaway, then wait for approval before rendering, unless the user says "do it all at once".
- Local renderer: `python3 scripts/build_whiteboard.py spec.json outdir --gsap <node_modules/gsap/dist>`, then `npx hyperframes check`, `snapshot` and `render` in outdir. The spec format is documented at the top of the script, and `examples/inflation/spec.json` is a complete 30 s example (board of four chapters, camera moves, a final zoom-out).
- If no AI video-generation tool is available, render locally with HyperFrames: draw each sketch as SVG line art (black strokes, with blue, red and yellow marker highlights) on a white board. Reveal every path with a `stroke-dashoffset` tween on the paused GSAP timeline, and move a hand-with-marker image along the stroke being drawn. Pan or zoom the camera to each new chapter, then zoom out to the full board for the summary.
- The hand is a photographed hand with a black marker (`assets/hand.png`, cut out of the user's own reference video), moved so the marker tip follows each stroke. To use another hand, give `hand_image` (transparent PNG, entering from the bottom right) and `hand_tip` in the spec.
- 16:9 (1920x1080) by default; 9:16 only when asked. For vertical output, keep text inside the safe zones listed in `../explainer-video-generator/SKILL.md`.
- Arabic labels: set `direction="rtl"` on SVG text and use a font with Arabic glyphs (Tajawal, Cairo, Noto). Keep labels to 1-3 words; the narration carries the rest.
- Voice: use the narration TTS available in the session (check credit first and never buy it for the user), or the user's own recording, or render silent with captions and say so.
- Platform setup for ChatGPT, Gemini and Qwen: see `../explainer-video-generator/platforms/README.md`, which applies the same way.
