"""Word timings, scene designs and the motion renderer."""
import itertools
import json
import subprocess

import pytest

from app.core.config import get_settings
from app.services import storyboard, tts
from app.services.script_parser import Scene


def scene(narration="جملة للتجربة", onscreen="كلمة"):
    return Scene(0, narration, onscreen, 0.0)


def test_words_from_elevenlabs_alignment():
    chars = list("مرحبا بك")
    starts = [i * 0.1 for i in range(len(chars))]
    ends = [s + 0.1 for s in starts]
    words = tts.words_from_alignment(chars, starts, ends)
    assert [w["w"] for w in words] == ["مرحبا", "بك"]
    assert words[0]["s"] == 0.0 and words[0]["e"] == 0.5
    assert words[1]["s"] == 0.6


def test_estimated_words_cover_the_clip():
    words = tts.estimate_words("واحد اثنان ثلاثة", 3.0)
    assert [w["w"] for w in words] == ["واحد", "اثنان", "ثلاثة"]
    assert words[0]["s"] == 0 and abs(words[-1]["e"] - 3.0) < 0.01
    assert all(a["e"] <= b["s"] + 1e-6 for a, b in itertools.pairwise(words))


def test_load_words_prefers_saved_timings(tmp_path):
    clip = tmp_path / "scene_00.mp3"
    tts.words_path(clip).write_text(json.dumps([{"w": "أ", "s": 0.1, "e": 0.2}]), encoding="utf-8")
    assert tts.load_words(clip, "نص آخر", 2)[0]["w"] == "أ"
    assert [w["w"] for w in tts.load_words(tmp_path / "missing.mp3", "نص آخر", 2)] == ["نص", "آخر"]


def test_sanitize_keeps_only_valid_visuals():
    assert storyboard.sanitize({"type": "hologram", "text": "x"}, "y")["type"] == "title"
    assert storyboard.sanitize({"type": "icon", "text": "x", "icon": "nope"}, "y")["icon"] == "sparkles"
    assert storyboard.sanitize({"type": "checklist", "text": "x", "items": ["one"]}, "y")["type"] == "title"
    assert storyboard.sanitize({"type": "stat", "text": "x"}, "y")["type"] == "title"
    assert storyboard.sanitize(None, "الكلمة") == {"type": "title", "text": "الكلمة", "accent": ""}
    d = storyboard.sanitize({"type": "checklist", "text": "x", "items": ["a", "b", "c"] * 3}, "y")
    assert d["type"] == "checklist" and len(d["items"]) == 6
    assert storyboard.sanitize({"type": "title", "text": "مرحبا بكم", "accent": "غير موجودة"}, "y")["accent"] == ""


def test_sanitize_scene_orders_beats_inside_the_narration():
    sc = scene("واحد اثنان ثلاثة أربعة خمسة", "واحد")
    raw = {"section": "قسم", "beats": [
        {"word": 3, "type": "title", "text": "أ"},  # the first beat always starts at word 0
        {"word": 2, "type": "title", "text": "ب"},
        {"word": 99, "type": "stat", "text": "ج", "value": "5"},  # clamped to the last word
        {"word": 4, "type": "title", "text": "د"},  # nothing left after the last word: dropped
    ]}
    d = storyboard.sanitize_scene(raw, sc)
    assert d["section"] == "قسم"
    assert [b["word"] for b in d["beats"]] == [0, 2, 4]
    assert storyboard.sanitize_scene({"beats": "nope"}, sc)["beats"][0] == {"word": 0, "type": "title",
                                                                             "text": "واحد", "accent": ""}


def test_automatic_design_follows_the_speech():
    designs = storyboard.automatic([
        scene("عندنا ٣ أدوات، أول أداة تصنع لك صوت طبيعي جدا وبسرعة", "٣ أدوات"),
        scene("وفي الختام لا تنسى تشترك", "اشترك الآن"),
    ])
    beats = designs[0]["beats"]
    assert [b["word"] for b in beats] == [0, 3, 7]
    assert beats[0]["type"] == "stat" and beats[0]["value"] == "٣"
    assert beats[1]["type"] == "icon"
    assert designs[1]["beats"][0]["type"] == "title"


def test_build_story_times_beats_from_words():
    from app.motion.render import build_story

    designs = [
        {"section": "أ", "beats": [{"word": 0, "type": "title", "text": "a", "accent": ""},
                                   {"word": 2, "type": "title", "text": "b", "accent": ""},
                                   {"word": 3, "type": "title", "text": "too soon", "accent": ""}]},
        {"section": "ب", "beats": [{"word": 0, "type": "icon", "text": "c", "icon": "mic"}]},
    ]
    words = [[{"w": f"w{i}", "s": i * 0.6, "e": i * 0.6 + 0.4} for i in range(4)],
             [{"w": "x", "s": 0.0, "e": 0.4}]]
    story = build_story(designs, words, [3.0, 1.5], "#E8744F")
    assert story["duration"] == 4.5
    assert [(sh["start"], sh["end"]) for sh in story["shots"]] == [(0.0, 1.2), (1.2, 3.0), (3.0, 4.5)]
    assert story["captions"][1]["words"][0]["s"] == 3.0
    assert set(story["icons"]) == {"sparkles", "mic"}


def _motion_ready() -> bool:
    from app.motion.render import available

    return available()[0]


@pytest.mark.skipif(not _motion_ready(), reason="Chromium for Playwright is not installed")
def test_motion_render_makes_a_video(tmp_path):
    from app.motion.render import FPS, build_story, mix_audio, render_frames
    from app.services import media_tools

    designs = [
        {"section": "خطوات", "beats": [{"word": 0, "type": "checklist", "text": "قائمة", "items": ["أول", "ثاني"]}]},
        {"section": "خطوات", "beats": [{"word": 0, "type": "stat", "text": "أدوات", "value": "3"}]},
    ]
    clips = []
    for i in range(2):
        c = tmp_path / f"s{i}.mp3"
        media_tools.silence(c, 1.0)
        clips.append(c)
    durations = [1.0, 1.0]
    story = build_story(designs, [tts.estimate_words("كلمة كلمة", 0.8)] * 2, durations, "#E8744F")
    audio = tmp_path / "n.wav"
    mix_audio(clips, durations, audio)
    out = tmp_path / "v.mp4"
    seen = []
    render_frames(story, audio, out, seen.append, n_workers=2)
    s = get_settings()
    probe = subprocess.run([s.ffprobe_bin, "-v", "error", "-count_frames", "-select_streams", "v",
                            "-show_entries", "stream=nb_read_frames,width,height", "-of", "json", str(out)],
                           capture_output=True, text=True, check=True)
    stream = json.loads(probe.stdout)["streams"][0]
    assert (stream["width"], stream["height"]) == (1080, 1920)
    assert int(stream["nb_read_frames"]) == 2 * FPS
    assert seen and seen[-1] == 1.0


# ---------- footage, captions and sound ----------

def test_pick_file_prefers_portrait_close_to_1080p():
    from app.services import broll

    video = {"id": 1, "duration": 8, "video_files": [
        {"file_type": "video/mp4", "width": 1920, "height": 1080, "link": "landscape"},
        {"file_type": "video/mp4", "width": 540, "height": 960, "link": "small"},
        {"file_type": "video/mp4", "width": 1080, "height": 1920, "link": "hd"},
        {"file_type": "video/mp4", "width": 2160, "height": 3840, "link": "4k"},
    ]}
    assert broll.pick_file(video)["link"] == "hd"
    assert broll.pick_file({"video_files": [{"file_type": "video/mp4", "width": 1920, "height": 1080}]}) is None


def test_pick_video_skips_used_and_prefers_long_enough():
    from app.services import broll

    f = [{"file_type": "video/mp4", "width": 1080, "height": 1920, "link": "x"}]
    videos = [{"id": 1, "duration": 3, "video_files": f}, {"id": 2, "duration": 2, "video_files": f},
              {"id": 3, "duration": 12, "video_files": f}]
    assert broll.pick_video(videos, 6, set())[0]["id"] == 3
    assert broll.pick_video(videos, 6, {"v3"})[0]["id"] == 1
    assert broll.pick_video(videos, 6, {"v1", "v2", "v3"}) is None


def test_storyboard_keeps_an_english_footage_query():
    sc = Scene(0, "كلمة كلمة", "عنوان", 0)
    d = storyboard.sanitize_scene({"section": "s", "broll": "woman typing laptop!! عربي", "beats": []}, sc)
    assert d["broll"] == "woman typing laptop"
    auto = storyboard.automatic([Scene(0, "نصيحة عن الموسيقى اليوم", "عنوان", 0)])
    assert auto[0]["broll"] == "music headphones"


def test_soundtrack_mixes_music_and_whooshes(tmp_path, monkeypatch):
    from app.services import media_tools, soundtrack

    s = get_settings()
    monkeypatch.setattr(s, "media_dir", tmp_path / "media")
    monkeypatch.setattr(s, "music_dir", tmp_path / "no-music")
    voice = tmp_path / "v.mp3"
    media_tools.silence(voice, 3.0)
    out = tmp_path / "mix.wav"
    assert soundtrack.mix(voice, 3.0, [1.0, 2.0], "vid", out) == ["music", "sfx"]
    assert abs(media_tools.duration(out) - 3.0) < 0.15
    monkeypatch.setattr(s, "music", "off")
    monkeypatch.setattr(s, "sfx", False)
    assert soundtrack.mix(voice, 3.0, [1.0], "vid", out) == []


@pytest.mark.skipif(not _motion_ready(), reason="Chromium for Playwright is not installed")
def test_motion_render_with_footage(tmp_path):
    from app.motion.render import FPS, build_story, render_frames
    from app.services import broll, media_tools

    clip = tmp_path / "clip.mp4"
    subprocess.run([get_settings().ffmpeg_bin, "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    "testsrc2=s=540x960:d=1", "-pix_fmt", "yuv420p", str(clip)], check=True)
    bg = broll.background("video", clip, 1.5, tmp_path / "frames")
    assert bg["kind"] == "frames" and bg["count"] >= 15
    designs = [{"section": "", "broll": "x", "beats": [{"word": 0, "type": "title", "text": "عنوان", "accent": ""}]}]
    story = build_story(designs, [tts.estimate_words("كلمة كلمة كلمة", 0.8)], [1.0], "#E8744F", backgrounds=[bg])
    audio = tmp_path / "a.mp3"
    media_tools.silence(audio, 1.0)
    out = tmp_path / "v.mp4"
    render_frames(story, audio, out, n_workers=1)
    assert media_tools.duration(out) >= 0.9


def test_prepare_fetches_pexels_footage_with_a_fake_api(tmp_path, monkeypatch):
    import asyncio

    import httpx

    from app.services import broll

    clip = tmp_path / "clip.mp4"
    subprocess.run([get_settings().ffmpeg_bin, "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    "testsrc2=s=540x960:d=1", "-pix_fmt", "yuv420p", str(clip)], check=True)
    seen = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append((req.url.path, req.url.params.get("query"), req.headers.get("authorization")))
        if req.url.path == "/videos/search" and req.url.params["query"] == "city night":
            return httpx.Response(200, json={"videos": [{"id": 7, "duration": 9, "video_files": [
                {"file_type": "video/mp4", "width": 1080, "height": 1920, "link": "https://files.test/7.mp4"}]}]})
        if req.url.path == "/videos/search":
            return httpx.Response(200, json={"videos": []})
        if req.url.path == "/v1/search":
            return httpx.Response(200, json={"photos": []})
        return httpx.Response(200, content=clip.read_bytes())

    real = httpx.AsyncClient
    monkeypatch.setattr(broll.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    s = get_settings()
    monkeypatch.setattr(s, "media_dir", tmp_path / "media")
    monkeypatch.setattr(s, "pexels_api_key", "test-key")
    bgs, failed = asyncio.run(broll.prepare(["city night", "nothing here"], [1.0, 1.0], tmp_path / "f"))
    assert failed == 1 and bgs[1] is None
    assert bgs[0]["kind"] == "frames" and bgs[0]["count"] >= 15
    assert (tmp_path / "media" / "broll" / "pexels_v7_1920.mp4").exists()
    assert seen[0] == ("/videos/search", "city night", "test-key")
