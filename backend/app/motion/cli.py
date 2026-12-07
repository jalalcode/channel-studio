"""python -m app.motion.cli story.json narration.wav out.mp4  (prints PROGRESS <0..1> lines)"""
import json
import sys
from pathlib import Path

from app.motion.render import render_frames


def main() -> None:
    story_path, audio, out = (Path(a) for a in sys.argv[1:4])
    story = json.loads(story_path.read_text(encoding="utf-8"))
    render_frames(story, audio, out, lambda p: print(f"PROGRESS {p:.4f}", flush=True))


if __name__ == "__main__":
    main()
