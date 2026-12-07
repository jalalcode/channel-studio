"""Historical drama videos: script format, voices, fal.ai client, media cache and the full pipeline."""
import asyncio
import json
import subprocess
import time

import httpx
import pytest

from app.core.config import get_settings
from app.services import drama, drama_media, fal, texts

SCRIPT = """الأسلوب: cinematic photorealistic, ancient city
المكان: a palace courtyard
الشخصية الملك: old man, grey beard, golden crown | صوت: رجل كبير
الشخصية الملكة: woman in her 40s, dark hair, blue robe | صوت: امرأة
لقطة 1 [واسعة] الراوي: في ذلك اليوم | EN: That day | صورة: the courtyard at dawn | حركة: slow push in
لقطة 2 [قريبة] الملك: ماذا تفعلون؟ | EN: What are you doing? | صورة: king pointing | حركة: points | مع: الملك، الملكة
لقطة ٣ الملكة: لا شيء يا مولاي | EN: Nothing, my lord | صورة: queen bowing
"""


def data(r):
    return r.json()


def test_parse_reads_characters_shots_and_cast():
    d = drama.parse(SCRIPT)
    assert d.style.startswith("cinematic") and d.place == "a palace courtyard"
    assert list(d.characters) == ["الملك", "الملكة"]
    assert [s.speaker for s in d.shots] == [drama.NARRATOR, "الملك", "الملكة"]
    assert d.shots[1].line == "ماذا تفعلون؟" and d.shots[1].line_en == "What are you doing?"
    assert d.shots[1].cast == ["الملك", "الملكة"]
    assert d.shots[0].cast == [] and d.shots[2].cast == ["الملكة"]
    assert d.shots[0].framing == "wide establishing shot"
    assert drama.problems(d) == []
    assert drama.is_drama_script(SCRIPT) and not drama.is_drama_script("مشهد 1 (0-2ث): نص")


def test_problems_name_missing_characters():
    d = drama.parse("لقطة 1 الوزير: كلام")
    assert "الوزير" in drama.problems(d)[0]
    assert drama.problems(drama.parse("")) and drama.problems(drama.parse(""))[0].startswith("لا توجد لقطات")


def test_each_character_gets_its_own_voice():
    d = drama.parse(SCRIPT)
    narrator = {"elevenlabs": "NARR", "edge": "ar-SA-HamedNeural"}
    voices = drama.cast_voices(d, narrator)
    assert voices[0] == narrator
    assert voices[1]["edge"] != narrator["edge"] and voices[1]["edge"] in drama.EDGE["old_man"]
    assert voices[2]["edge"] in drama.EDGE["woman"] and voices[2]["elevenlabs"] in drama.ELEVEN["woman"]
    d2 = drama.parse("الشخصية أ: x | صوت: pNInz6obpgDQGcFmaJgB\nلقطة 1 أ: كلام")
    assert drama.cast_voices(d2, narrator)[0]["elevenlabs"] == "pNInz6obpgDQGcFmaJgB"


def test_prompts_carry_the_character_looks():
    d = drama.parse(SCRIPT)
    p = drama.shot_prompt(d, d.shots[1])
    assert "grey beard" in p and "blue robe" in p and "reference images" in p and "a palace courtyard" in p
    assert "reference images" not in drama.shot_prompt(d, d.shots[0])


def test_template_is_a_valid_drama():
    d = drama.parse(texts.drama_template({}, "عنوان"))
    assert len(d.shots) == 5 and not drama.problems(d)


def test_estimate_counts_portraits_shots_and_clips(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "fal_image_cost", 0.04)
    monkeypatch.setattr(s, "fal_video_cost", 0.25)
    est = drama_media.estimate(drama.parse(SCRIPT), [3.0, 4.0, 7.0], animate=True)
    assert est["images"] == round((2 + 3) * 0.04, 2)  # 2 characters in frame + 3 shots
    assert est["video"] == 1.0  # 5 s + 5 s + 10 s clips
    assert est["total"] == round(est["images"] + 1.0, 2)


def test_fal_client_sends_refs_and_waits_for_the_queue(tmp_path, monkeypatch):
    from PIL import Image

    ref = tmp_path / "ref.png"
    Image.new("RGB", (64, 64), (200, 50, 50)).save(ref)
    calls = []
    polls = {"n": 0}

    def handler(req: httpx.Request) -> httpx.Response:
        calls.append((req.method, str(req.url), req.headers.get("authorization"),
                      json.loads(req.content) if req.content else None))
        url = str(req.url)
        if req.method == "POST":
            return httpx.Response(200, json={"request_id": "r1", "status_url": "https://queue.fal.run/m/requests/r1/status",
                                             "response_url": "https://queue.fal.run/m/requests/r1"})
        if url.endswith("/status"):
            polls["n"] += 1
            return httpx.Response(200, json={"status": "IN_PROGRESS" if polls["n"] < 2 else "COMPLETED"})
        if url.endswith("/requests/r1"):
            return httpx.Response(200, json={"images": [{"url": "https://cdn.test/a.jpg"}]})
        return httpx.Response(200, content=b"JPEGDATA")

    real = httpx.AsyncClient
    monkeypatch.setattr(fal.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    monkeypatch.setattr(fal, "POLL_EVERY", 0.01)
    s = get_settings()
    monkeypatch.setattr(s, "fal_key", "k-123")
    out = asyncio.run(fal.image("a king", tmp_path / "shot.jpg", [ref]))
    assert out.read_bytes() == b"JPEGDATA"
    method, url, auth, body = calls[0]
    assert url == f"https://queue.fal.run/{s.fal_edit_model}" and auth == "Key k-123"
    assert body["prompt"] == "a king" and body["aspect_ratio"] == "9:16"
    assert body["image_urls"][0].startswith("data:image/jpeg;base64,")


def test_fal_reports_a_bad_key(monkeypatch, tmp_path):
    real = httpx.AsyncClient
    monkeypatch.setattr(fal.httpx, "AsyncClient",
                        lambda **kw: real(transport=httpx.MockTransport(lambda r: httpx.Response(401)), **kw))
    monkeypatch.setattr(get_settings(), "fal_key", "bad")
    with pytest.raises(fal.FalError, match="غير صالح"):
        asyncio.run(fal.image("x", tmp_path / "x.jpg"))


def _test_clip(path):
    subprocess.run([get_settings().ffmpeg_bin, "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    "testsrc2=s=540x960:d=1", "-pix_fmt", "yuv420p", str(path)], check=True)
    return path


def test_media_is_cached_and_animated(tmp_path, monkeypatch):
    from PIL import Image

    made = {"image": [], "video": []}

    async def fake_image(prompt, dest, refs=None, aspect="9:16"):
        made["image"].append((dest.name, [r.name for r in refs or []]))
        dest.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (90, 160), (90, 60, 40)).save(dest)
        return dest

    async def fake_video(prompt, still, dest, seconds):
        made["video"].append(dest.name)
        return _test_clip(dest)

    monkeypatch.setattr(get_settings(), "fal_key", "k")
    monkeypatch.setattr(fal, "image", fake_image)
    monkeypatch.setattr(fal, "video", fake_video)
    d = drama.parse(SCRIPT)
    noop = lambda p, stage: None  # noqa: E731
    bgs, notes = asyncio.run(drama_media.make(d, tmp_path, [2.0, 2.0, 2.0], False, noop))
    assert notes == [] and [b["kind"] for b in bgs] == ["image"] * 3
    assert len(made["image"]) == 2 + 3  # portraits, then shots
    shot2 = [m for m in made["image"] if m[0].startswith("shot_01")][0]
    assert len(shot2[1]) == 2  # both portraits sent as references

    made["image"].clear()
    bgs, _ = asyncio.run(drama_media.make(d, tmp_path, [2.0, 2.0, 2.0], True, noop))
    assert made["image"] == []  # everything cached: nothing paid twice
    assert len(made["video"]) == 3 and all(b["kind"] == "frames" for b in bgs)

    d.shots[2].image = "queen walking away"  # one shot changes -> only it is redone
    made["video"].clear()
    asyncio.run(drama_media.make(d, tmp_path, [2.0, 2.0, 2.0], True, noop))
    assert [m[0][:7] for m in made["image"]] == ["shot_02"] and len(made["video"]) == 1


def test_missing_columns_are_added_to_an_old_database(tmp_path, monkeypatch):
    from sqlalchemy import create_engine, inspect, text

    from app.core import db

    old = create_engine(f"sqlite:///{tmp_path}/old.db")
    with old.begin() as c:
        c.execute(text("CREATE TABLE video (id VARCHAR PRIMARY KEY, title VARCHAR)"))
        c.execute(text("INSERT INTO video VALUES ('a', 't')"))
    monkeypatch.setattr(db, "engine", old)
    db._add_missing_columns()
    cols = {c["name"] for c in inspect(old).get_columns("video")}
    assert {"kind", "mode", "animate", "genre"} <= cols
    with old.connect() as c:
        assert c.execute(text("SELECT kind, mode, animate FROM video")).one() == ("explainer", "motion", 0)


def test_an_early_build_mode_moves_out_of_kind(tmp_path, monkeypatch):
    """This branch first kept motion/drama/race in "kind", which now names the video template."""
    from sqlalchemy import create_engine, text

    from app.core import db

    old = create_engine(f"sqlite:///{tmp_path}/old.db")
    with old.begin() as c:
        c.execute(text("CREATE TABLE video (id VARCHAR PRIMARY KEY, title VARCHAR, kind VARCHAR)"))
        c.execute(text("INSERT INTO video VALUES ('a', 't', 'drama'), ('b', 't', 'tips')"))
    monkeypatch.setattr(db, "engine", old)
    db._add_missing_columns()
    with old.connect() as c:
        rows = c.execute(text("SELECT id, kind, mode FROM video ORDER BY id")).all()
    assert [tuple(r) for r in rows] == [("a", "explainer", "drama"), ("b", "tips", "motion")]


def _motion_ready() -> bool:
    from app.motion.render import available

    return available()[0]


def wait_job(client, vid, timeout=240):
    end = time.time() + timeout
    while time.time() < end:
        v = data(client.get(f"/api/videos/{vid}"))["data"]
        if v["job"]["status"] != "running":
            return v
        time.sleep(0.3)
    raise AssertionError("job did not finish")


@pytest.mark.skipif(not _motion_ready(), reason="Chromium for Playwright is not installed")
def test_drama_pipeline_with_placeholder_pictures(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "fal_key", "")
    v = data(client.post("/api/videos", json={"title": "قصة الملك", "mode": "drama"}))["data"]
    assert v["mode"] == "drama" and v["drama"]["shots"] == 0
    vid = v["id"]
    v = data(client.post(f"/api/videos/{vid}/template"))["data"]
    assert v["drama"]["shots"] == 5 and v["drama"]["problems"] == [] and v["drama"]["cost"]["images"] > 0
    bad = data(client.patch(f"/api/videos/{vid}", json={"script": v["script"] + "\nلقطة 9 الوزير: كلام"}))["data"]
    assert "الوزير" in bad["drama"]["problems"][0]
    assert data(client.post(f"/api/videos/{vid}/advance"))["error"] == "drama_script"
    client.patch(f"/api/videos/{vid}", json={"script": v["script"]})
    client.post(f"/api/videos/{vid}/advance")
    client.patch(f"/api/videos/{vid}", json={"checks": [True, True, True]})
    client.post(f"/api/videos/{vid}/advance")
    data(client.post(f"/api/videos/{vid}/voice"))
    assert wait_job(client, vid)["job"]["status"] == "done"
    client.post(f"/api/videos/{vid}/advance")
    data(client.post(f"/api/videos/{vid}/render"))
    v = wait_job(client, vid)
    assert v["job"]["status"] == "done", v["job"]
    assert "FAL_KEY" in (v["job"]["message"] or "")
    assert v["video_url"] and v["video_duration"] > 5
    # turning animation on keeps the voice and asks for a new video
    v = data(client.patch(f"/api/videos/{vid}", json={"animate": True}))["data"]
    assert v["animate"] and v["video_url"] is None and v["audio_url"] and v["stage"] == 4


# ---------- cartoon style ----------

def test_cartoon_genre_dialect_voices_and_prompts():
    d = drama.parse(texts.cartoon_template({"channel": {"dialect": "مغربية"}}, "نهار الشتا"))
    assert d.genre == drama.CARTOON and d.dialect == "مغربية" and not drama.problems(d)
    p = drama.shot_prompt(d, d.shots[0])
    assert "3D animated" in p and "realistic" not in p and "yellow raincoat" in p
    assert "one character" in drama.portrait_prompt(d, d.characters["القطة"])
    voices = drama.cast_voices(d, {"elevenlabs": "N", "edge": "ar-SA-HamedNeural"})
    assert voices[0]["edge"] == "ar-MA-MounaNeural" and voices[0]["edge_pitch"] == "+35Hz"


def test_dialect_narrator_and_same_voice_characters_differ_by_pitch():
    d = drama.parse("النوع: كرتون\nاللهجة: مصرية\nالشخصية أ: x | صوت: رجل شاب\nالشخصية ب: y | صوت: رجل شاب\n"
                    "لقطة 1 الراوي: كلام\nلقطة 2 أ: كلام\nلقطة 3 ب: كلام")
    v = drama.cast_voices(d, {"elevenlabs": "N", "edge": "ar-SA-HamedNeural"})
    assert v[0]["edge"] == "ar-EG-ShakirNeural"  # the narrator speaks the dialect too
    assert v[1]["edge"] == v[2]["edge"] == "ar-EG-ShakirNeural"
    assert len({v[0]["edge_pitch"], v[1]["edge_pitch"], v[2]["edge_pitch"]}) == 3


def test_edge_gets_the_character_pitch(tmp_path, monkeypatch):
    import edge_tts

    from app.services import tts
    from app.services.script_parser import Scene

    seen = {}

    class FakeCommunicate:
        def __init__(self, text, voice, *, pitch="+0Hz", boundary="SentenceBoundary", proxy=None):
            seen.update(voice=voice, pitch=pitch, text=text)

        async def stream(self):
            yield {"type": "audio", "data": b""}

    monkeypatch.setattr(edge_tts, "Communicate", FakeCommunicate)
    monkeypatch.setattr(tts.media_tools, "duration", lambda p: 1.0)
    monkeypatch.setattr(tts, "provider_chain", lambda: ["edge"])
    asyncio.run(tts.synthesize_scenes([Scene(0, "مرحبا 😻 بيكم 🌧️", "", 0)], tmp_path, None,
                                      [{"edge": "ar-MA-MounaNeural", "edge_pitch": "+35Hz"}]))
    # emoji stay in the subtitle but are never sent to the voice
    assert seen == {"voice": "ar-MA-MounaNeural", "pitch": "+35Hz", "text": "مرحبا بيكم"}


def test_cartoon_video_uses_the_cartoon_template(client):
    v = data(client.post("/api/videos", json={"title": "قطة تحت الشتا", "mode": "drama", "genre": "cartoon"}))["data"]
    assert v["genre"] == "cartoon"
    v = data(client.post(f"/api/videos/{v['id']}/template"))["data"]
    assert "النوع: كرتون" in v["script"] and v["drama"]["problems"] == []
    m = data(client.post("/api/videos", json={"title": "عادي", "genre": "cartoon"}))["data"]
    assert m["mode"] == "motion" and m["genre"] == "history"  # genre only applies to dramas


def test_ad_script_parses_brand_price_headlines_and_voice():
    from app.services import texts

    d = drama.parse(texts.ad_template({"channel": {"dialect": "مغربية"}}, "قفطان ملكي"))
    assert d.genre == drama.AD and d.style == drama.AD_STYLE
    assert (d.brand, d.price) == ("دار القفطان", "1490 درهم") and "واتساب" in d.cta
    assert d.shots[0].text == "قفطان ملكي" and d.shots[1].text == "صنعة يدوية" and d.shots[-1].text == ""
    assert all(s.cast == ["القفطان"] for s in d.shots) and drama.problems(d) == []
    # one female voice-over in the dialect for every shot
    voices = drama.cast_voices(d, {"elevenlabs": "x", "edge": "y"})
    assert {v["edge"] for v in voices} == {"ar-MA-MounaNeural"}
    # product prompts: a product reference, and keep the product exactly as in it
    assert "Product reference image" in drama.portrait_prompt(d, d.characters["القفطان"])
    p = drama.shot_prompt(d, d.shots[1])
    assert "Keep the product's colours" in p and "emerald green velvet" in p and "no text" in p


def test_ad_story_carries_headlines_and_end_card():
    from app.motion.render import build_drama_story
    from app.services import texts

    d = drama.parse(texts.ad_template({"channel": {}}, "قفطان"))
    n = len(d.shots)
    story = build_drama_story(d.shots, [[]] * n, [2.0] * n, "#E8744F", [None] * n, "", d.genre,
                              {"brand": d.brand, "price": d.price, "cta": ""})
    assert story["genre"] == "ad" and story["captions"][1]["text"] == "صنعة يدوية"
    assert story["end_card"] == {"brand": "دار القفطان", "price": "1490 درهم"}  # empty fields dropped


def test_ad_video_uses_the_ad_template(client):
    v = data(client.post("/api/videos", json={"title": "قفطان ملكي", "mode": "drama", "genre": "ad"}))["data"]
    assert v["genre"] == "ad"
    v = data(client.post(f"/api/videos/{v['id']}/template"))["data"]
    assert "النوع: إعلان" in v["script"] and v["drama"]["problems"] == [] and v["drama"]["characters"] == ["القفطان"]


def test_before_after_script_parses_the_before_pictures():
    d = drama.parse(texts.before_after_template({"channel": {}}, "لمعة"))
    assert d.genre == drama.BEFORE_AFTER and d.style == drama.AD_STYLE and drama.problems(d) == []
    ba = [s for s in d.shots if s.before]
    assert [s.index for s in ba] == [0, 3] and "tarnished" in ba[0].before and "mirror shine" in ba[0].image
    assert "Exactly the same picture as the reference image" in drama.after_prompt(d, ba[0])
    assert "tarnished" in drama.before_prompt(d, ba[0]) and "no text" in drama.before_prompt(d, ba[0])
    # a before/after shot costs two pictures and is never animated
    cost = drama_media.estimate(d, [3.0] * 5, True)
    s = get_settings()
    assert cost["images"] == round((1 + 5 + 2) * s.fal_image_cost, 2)
    assert cost["video"] == round(3 * s.fal_video_cost, 2)


def test_before_after_media_draws_after_from_before(tmp_path, monkeypatch):
    from PIL import Image

    made = []

    async def fake_image(prompt, dest, refs=None, aspect="9:16"):
        made.append((dest.name, [r.name for r in refs or []]))
        dest.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (90, 160), (90, 60, 40)).save(dest)
        return dest

    async def fake_video(prompt, still, dest, seconds):
        made.append((dest.name, []))
        return _test_clip(dest)

    monkeypatch.setattr(get_settings(), "fal_key", "k")
    monkeypatch.setattr(fal, "image", fake_image)
    monkeypatch.setattr(fal, "video", fake_video)
    d = drama.parse(texts.before_after_template({"channel": {}}, "لمعة"))
    bgs, _ = asyncio.run(drama_media.make(d, tmp_path, [3.0] * 5, True, lambda p, s: None))
    names = [m[0] for m in made]
    after0 = next(m for m in made if m[0].startswith("shot_00"))
    before0 = next(n for n in names if n.startswith("before_00"))
    assert after0[1] == [before0] and names.index(before0) < names.index(after0[0])  # after drawn from before
    assert bgs[0]["kind"] == "image" and bgs[0]["before"].endswith(before0)
    assert "before" not in bgs[1] and bgs[1]["kind"] == "frames"  # normal shots still animate
    assert sum(n.startswith("clip_") for n in names) == 3  # the two before/after shots are not animated
    made.clear()
    asyncio.run(drama_media.make(d, tmp_path, [3.0] * 5, True, lambda p, s: None))
    assert made == []  # all cached


def test_before_after_placeholders_have_both_pictures(tmp_path):
    d = drama.parse(texts.before_after_template({"channel": {}}, "لمعة"))
    bgs, notes = asyncio.run(drama_media.make(d, tmp_path, [3.0] * 5, False, lambda p, s: None))
    assert notes and "before" in bgs[0] and "before" in bgs[3] and "before" not in bgs[2]


def test_before_after_video_uses_its_template(client):
    v = data(client.post("/api/videos", json={"title": "لمعة", "mode": "drama", "genre": "beforeafter"}))["data"]
    v = data(client.post(f"/api/videos/{v['id']}/template"))["data"]
    assert "النوع: قبل وبعد" in v["script"] and v["drama"]["problems"] == []
