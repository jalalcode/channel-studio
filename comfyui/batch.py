"""Generate every scene of a scenes JSON file with ComfyUI, then join them.

    python batch.py scenes.json
    python batch.py scenes.json --only s01,s03 --force
    python batch.py scenes.json --dry-run          # write the prepared API JSONs only

Each scene picks a workflow by its ``mode`` (t2v, i2v, v2v...). The workflow
must be an API export whose nodes carry these titles (rename the nodes in the
ComfyUI interface before exporting); a title that is missing is just skipped:

    POSITIVE_PROMPT  text           scene "prompt"
    NEGATIVE_PROMPT  text           "negative"
    SAMPLER          seed/noise_seed, steps, cfg, denoise
    LATENT           width, height, length   (frames)
    VIDEO_OUT        fps / frame_rate
    SAVE             filename_prefix
    INPUT_IMAGE      image          scene "image" (local file, uploaded)
    INPUT_VIDEO      video / file   scene "video" (local file, uploaded)

Anything else can be set per scene with "overrides": {"NODE TITLE": {"input": value}}.
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

from comfy_client import (DEFAULT_SERVER, VIDEO_EXTS, ComfyClient, ComfyError,
                          clone, load_workflow, nodes_by_title, set_input)

# scene key -> (node title, candidate input names)
FIELDS: dict[str, list[tuple[str, list[str]]]] = {
    "prompt":   [("POSITIVE_PROMPT", ["text", "prompt"])],
    "negative": [("NEGATIVE_PROMPT", ["text", "prompt"])],
    "seed":     [("SAMPLER", ["seed", "noise_seed"])],
    "steps":    [("SAMPLER", ["steps"])],
    "cfg":      [("SAMPLER", ["cfg"])],
    "denoise":  [("SAMPLER", ["denoise"])],
    "width":    [("LATENT", ["width"]), ("INPUT_VIDEO", ["custom_width"])],
    "height":   [("LATENT", ["height"]), ("INPUT_VIDEO", ["custom_height"])],
    "frames":   [("LATENT", ["length", "num_frames"]), ("INPUT_VIDEO", ["frame_load_cap"])],
    "fps":      [("VIDEO_OUT", ["fps", "frame_rate"]), ("INPUT_VIDEO", ["force_rate"])],
    "skip_frames": [("INPUT_VIDEO", ["skip_first_frames"])],
}
META_KEYS = {"id", "mode", "image", "video", "overrides", "frame_multiple", "workflow"}


def prepare(base: dict, scene: dict, client: ComfyClient | None,
            root: Path, warn) -> dict:
    wf = clone(base)
    for key, value in scene.items():
        if key in META_KEYS or value is None:
            continue
        targets = FIELDS.get(key)
        if targets is None:
            warn(f"unknown key '{key}' ignored (use overrides for custom inputs)")
            continue
        hit = False
        for title, names in targets:
            hit |= set_input(wf, title, names, value)
        if not hit and key not in {"skip_frames"}:
            warn(f"'{key}' not applied: no node titled {targets[0][0]} with that input")

    for key, title, names in (("image", "INPUT_IMAGE", ["image"]),
                              ("video", "INPUT_VIDEO", ["video", "file"])):
        if scene.get(key):
            if not nodes_by_title(wf, title):
                raise ComfyError(f"scene has '{key}' but the workflow has no node titled {title}")
            src = (root / scene[key]).resolve()
            if not src.exists():
                raise ComfyError(f"{key} file not found: {src}")
            name = client.upload(src) if client else src.name
            set_input(wf, title, names, name)

    for title, inputs in (scene.get("overrides") or {}).items():
        if not nodes_by_title(wf, title):
            warn(f"override: no node titled '{title}'")
        for name, value in inputs.items():
            if not set_input(wf, title, [name], value):
                warn(f"override: '{title}' has no settable input '{name}'")

    set_input(wf, "SAVE", ["filename_prefix"], f"channel-studio/{scene['id']}")
    return wf


def _probe(video: Path) -> tuple[int, int, str]:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate", "-of", "json", str(video)],
        capture_output=True, text=True, check=True).stdout
    st = json.loads(out)["streams"][0]
    return st["width"], st["height"], st["r_frame_rate"]


def concat(videos: list[Path], out: Path, audio: Path | None) -> None:
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        print("⚠️  ffmpeg/ffprobe not found in PATH: scenes kept separate, nothing joined.")
        return
    # Scenes from different workflows may differ in codec, size or fps, so use
    # the concat filter and fit every scene to the first one's frame.
    w, h, fps = _probe(videos[0])
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for v in videos:
        cmd += ["-i", str(v)]
    if audio:
        cmd += ["-i", str(audio)]
    chains = "".join(
        f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p[v{i}];"
        for i in range(len(videos)))
    joins = "".join(f"[v{i}]" for i in range(len(videos)))
    cmd += ["-filter_complex", f"{chains}{joins}concat=n={len(videos)}:v=1:a=0[v]", "-map", "[v]"]
    if audio:
        cmd += ["-map", f"{len(videos)}:a", "-c:a", "aac", "-shortest"]
    cmd += ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(out)]
    subprocess.run(cmd, check=True)
    print(f"🎞️  joined video: {out}")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):  # emoji-safe on old Windows consoles
        sys.stdout.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("scenes", type=Path)
    ap.add_argument("--server", default=DEFAULT_SERVER)
    ap.add_argument("--out", type=Path, default=None, help="default: <scenes dir>/renders")
    ap.add_argument("--only", default="", help="comma separated scene ids")
    ap.add_argument("--force", action="store_true", help="re-render scenes that already have a video")
    ap.add_argument("--dry-run", action="store_true", help="write prepared workflows, do not call ComfyUI")
    ap.add_argument("--no-concat", action="store_true")
    args = ap.parse_args(argv)

    cfg = json.loads(args.scenes.read_text(encoding="utf-8"))
    root = args.scenes.parent
    out_root = args.out or root / "renders"
    defaults = cfg.get("defaults", {})
    workflows = cfg.get("workflows") or {"t2v": cfg.get("workflow")}
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    client = None if args.dry_run else ComfyClient(args.server)
    loaded: dict[str, dict] = {}
    finished: list[Path] = []
    failed = 0

    scenes = cfg.get("scenes", [])
    ids = [s.get("id") for s in scenes]
    if None in ids or len(set(ids)) != len(ids):
        print("❌ every scene needs a unique 'id'")
        return 2

    for i, raw in enumerate(scenes, 1):
        scene = {**defaults, "negative": cfg.get("negative"), **raw}
        sid = scene["id"]
        if only and sid not in only:
            continue
        tag = f"[{i}/{len(scenes)}] {sid}"

        def warn(msg, tag=tag):
            print(f"   ⚠️  {tag}: {msg}")

        mult = scene.get("frame_multiple")
        if mult and scene.get("frames") and (scene["frames"] - 1) % mult:
            n = (scene["frames"] - 1) // mult * mult + 1
            warn(f"frames={scene['frames']} is not {mult}n+1, using {n}")
            scene["frames"] = n
        if scene.get("seed") is None:
            scene["seed"] = random.randint(0, 2**32 - 1)

        scene_dir = out_root / sid
        existing = [p for p in scene_dir.glob("*") if p.suffix.lower() in VIDEO_EXTS] \
            if scene_dir.exists() else []
        if existing and not args.force and not args.dry_run:
            print(f"⏭️  {tag}: already rendered ({existing[0].name})")
            finished.append(sorted(existing)[0])
            continue

        mode = scene.get("mode", "t2v")
        wf_path = scene.get("workflow") or workflows.get(mode)
        if not wf_path:
            print(f"❌ {tag}: no workflow for mode '{mode}'")
            failed += 1
            continue
        try:
            if wf_path not in loaded:
                loaded[wf_path] = load_workflow(root / wf_path)
            wf = prepare(loaded[wf_path], scene, client, root, warn)
            if args.dry_run:
                scene_dir.mkdir(parents=True, exist_ok=True)
                dest = scene_dir / f"{sid}_api.json"
                dest.write_text(json.dumps(wf, indent=2, ensure_ascii=False), encoding="utf-8")
                print(f"📝 {tag}: {dest}")
                continue
            print(f"🎬 {tag} ({mode}, seed {scene['seed']}): {str(scene.get('prompt', ''))[:60]}")
            files = client.run(wf, scene_dir, on_tick=lambda t: print(
                f"   … {int(t)}s", end="\r", flush=True))
            videos = [f for f in files if f.suffix.lower() in VIDEO_EXTS]
            print(f"   ✅ {', '.join(f.name for f in files) or 'no files returned'}")
            if videos:
                finished.append(videos[0])
            else:
                warn("no video in the outputs (does the workflow end with a save-video node?)")
        except ComfyError as e:
            print(f"❌ {tag}: {e}")
            failed += 1
            if "Cannot reach ComfyUI" in str(e):
                break

    if not args.dry_run and not args.no_concat and len(finished) > 1 and not only and not failed:
        audio = cfg.get("audio")
        concat(finished, out_root / "final.mp4", (root / audio) if audio else None)
    if failed:
        print(f"\n{failed} scene(s) failed. Fix them and run again: finished scenes are skipped.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
