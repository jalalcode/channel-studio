import time

from app.services.script_parser import parse_script


def data(r):
    body = r.json()
    assert set(body) == {"success", "data", "error", "message"}
    return body


def test_health(client):
    b = data(client.get("/api/health"))
    assert b["success"] and b["data"]["status"] == "ok"


def test_meta_and_studio(client):
    assert data(client.get("/api/meta"))["data"]["ai_enabled"] is False
    b = data(client.patch("/api/studio", json={"channel": {"name": "قناة الاختبار", "len": 999}}))
    assert b["data"]["channel"]["name"] == "قناة الاختبار"
    assert b["data"]["channel"]["len"] == 180
    texts = data(client.get("/api/studio/texts"))["data"]
    assert "قناة الاختبار" in texts["md"]
    r = client.get("/api/studio/files/CLAUDE.md")
    assert r.status_code == 200 and "CLAUDE.md" in r.text


def test_ai_disabled(client):
    b = data(client.post("/api/ai/ideas"))
    assert not b["success"] and b["error"] == "ai_disabled"


def test_parse_script():
    scenes = parse_script("مشهد 1 (0-2ث): مرحبا بكم | على الشاشة: مرحبا\nسطر حر بدون صيغة")
    assert [s.onscreen for s in scenes] == ["مرحبا", "سطر حر بدون"]
    assert scenes[0].planned == 2


def wait_job(client, vid):
    for _ in range(240):
        v = data(client.get(f"/api/videos/{vid}"))["data"]
        if v["job"]["status"] != "running":
            return v
        time.sleep(0.5)
    raise AssertionError("job did not finish")


def test_pipeline_requires_watching_before_schedule(client):
    v = data(client.post("/api/videos", json={"title": "فيديو تجريبي"}))["data"]
    vid = v["id"]
    assert not data(client.post(f"/api/videos/{vid}/advance"))["success"]  # no script yet
    v = data(client.post(f"/api/videos/{vid}/template"))["data"]
    assert v["stage"] == 1 and v["script"]
    client.post(f"/api/videos/{vid}/advance")  # -> approval
    assert data(client.post(f"/api/videos/{vid}/advance"))["error"] == "checks_required"
    client.patch(f"/api/videos/{vid}", json={"checks": [True, True, True]})
    assert data(client.post(f"/api/videos/{vid}/advance"))["data"]["stage"] == 3
    assert data(client.post(f"/api/videos/{vid}/advance"))["error"] == "voice_required"

    data(client.post(f"/api/videos/{vid}/voice"))
    v = wait_job(client, vid)
    assert v["job"]["status"] == "done" and v["audio_url"]
    assert data(client.post(f"/api/videos/{vid}/advance"))["data"]["stage"] == 4

    # cannot skip review
    assert data(client.post(f"/api/videos/{vid}/advance"))["error"] == "watch_required"
    assert data(client.post(f"/api/videos/{vid}/approve-video"))["error"] == "video_required"

    data(client.post(f"/api/videos/{vid}/render"))
    v = wait_job(client, vid)
    assert v["job"]["status"] == "done", v["job"]
    assert v["video_url"] and v["video_duration"] > 5
    assert client.get(v["video_url"]).status_code == 200

    sched = {"date": "2026-12-20", "plat": ["TikTok"]}
    assert data(client.post(f"/api/videos/{vid}/schedule", json=sched))["error"] == "wrong_stage"
    assert data(client.post(f"/api/videos/{vid}/approve-video"))["data"]["stage"] == 5
    v = data(client.post(f"/api/videos/{vid}/schedule", json=sched))["data"]
    assert v["stage"] == 6 and v["plat"] == ["TikTok"]

    # editing the script afterwards drops the video and sends it back to voice
    v = data(client.post(f"/api/videos/{vid}/reopen"))["data"]
    v = data(client.patch(f"/api/videos/{vid}", json={"script": "مشهد 1 (0-3ث): نص جديد | على الشاشة: جديد"}))["data"]
    assert v["stage"] == 3 and v["video_url"] is None and not v["video_approved"]


def test_delete_and_restore(client):
    vid = data(client.post("/api/videos", json={"title": "للحذف"}))["data"]["id"]
    data(client.delete(f"/api/videos/{vid}"))
    assert vid not in [v["id"] for v in data(client.get("/api/videos"))["data"]]
    data(client.post(f"/api/videos/{vid}/restore"))
    assert vid in [v["id"] for v in data(client.get("/api/videos"))["data"]]


def test_voice_signature_follows_voice_settings(monkeypatch):
    from app.core.config import get_settings
    from app.services import tts

    before = tts.voice_signature()
    assert tts.voice_signature() == before  # same settings: the narration is reused
    monkeypatch.setattr(get_settings(), "elevenlabs_voice_id", "another-voice")
    assert tts.voice_signature() != before  # new voice: the narration is redone


def test_fonts_draw_arabic_without_raqm():
    """Windows Pillow has no raqm: the reshaped text must not come out as boxes."""
    from PIL import ImageFont

    from app.core.config import get_settings
    from app.services import frames

    for weight in ("Bold", "Medium"):
        f = ImageFont.truetype(str(get_settings().fonts_dir / f"ReadexPro-{weight}.ttf"), 60,
                               layout_engine=ImageFont.Layout.BASIC)
        missing = bytes(f.getmask("￿"))
        reshaped = frames._reshaper().reshape("الذكاء الاصطناعي لا يتوقف")
        for ch in set(reshaped) - {" "}:
            assert bytes(f.getmask(ch)) != missing, f"{weight}: no glyph for U+{ord(ch):04X}"


def test_shot_editor_storyboard(client):
    vid = data(client.post("/api/videos", json={"title": "تصميم اللقطات"}))["data"]["id"]
    client.patch(f"/api/videos/{vid}", json={"script": "مشهد 1: عندك ساعة ضايعة كل يوم خلني أوريك كيف | على الشاشة: ساعة"})
    assert data(client.get(f"/api/videos/{vid}/storyboard"))["error"] == "not_approved"
    client.post(f"/api/videos/{vid}/advance")  # -> script
    client.post(f"/api/videos/{vid}/advance")  # -> approval
    client.patch(f"/api/videos/{vid}", json={"checks": [True, True, True]})
    client.post(f"/api/videos/{vid}/advance")  # -> voice (stage 3)

    sb = data(client.get(f"/api/videos/{vid}/storyboard"))["data"]
    assert sb["by"] == "auto" and sb["timing"] == "estimate"
    assert sb["scenes"][0]["words"][0] == "عندك" and "checklist" in sb["types"] and "mic" in sb["icons"]
    assert sb["story"]["fonts"]["bold"].startswith("/motion-fonts/")

    edited = [{"section": "البداية", "beats": [
        {"word": 0, "type": "stat", "value": "٢٤", "text": "ساعة في اليوم"},
        {"word": 5, "type": "checklist", "text": "قائمة", "items": ["أول", "ثاني", "  "]},
        {"word": 99, "type": "bogus", "text": "x"},  # out of range: clamped to the last word
    ]}]
    prev = data(client.post(f"/api/videos/{vid}/storyboard/preview", json={"scenes": edited}))["data"]
    assert [b["type"] for b in prev["scenes"][0]["beats"]] == ["stat", "checklist", "title"]
    assert prev["scenes"][0]["beats"][1]["items"] == ["أول", "ثاني"]
    assert prev["scenes"][0]["beats"][2]["word"] == 7

    saved = data(client.put(f"/api/videos/{vid}/storyboard", json={"scenes": edited}))["data"]
    assert saved["by"] == "manual" and saved["scenes"][0]["section"] == "البداية"
    again = data(client.get(f"/api/videos/{vid}/storyboard"))["data"]
    assert again["by"] == "manual" and again["scenes"][0]["beats"][0]["value"] == "٢٤"

    # a new script drops the hand-made design
    client.patch(f"/api/videos/{vid}", json={"script": "مشهد 1: نص جديد تمامًا هنا | على الشاشة: جديد"})
    assert data(client.get(f"/api/videos/{vid}/storyboard"))["data"]["by"] == "auto"


def test_motion_template_files_only(client):
    assert client.get("/motion/motion.js").status_code == 200
    assert client.get("/motion/render.py").status_code == 404
