from PIL import Image

from app.motion.render import build_story
from app.services import formats, render
from app.services.script_parser import parse_script
from tests.test_api import data


def test_layouts_fit_their_frames():
    for k, f in formats.FORMATS.items():
        lay = formats.layout(k)
        w, h = f["size"]
        assert (lay["width"], lay["height"]) == (w, h) and w % 2 == 0 and h % 2 == 0
        # shots and caption (about 110 px tall) stay inside the layout canvas
        assert lay["scene"] + lay["scene_h"] <= lay["caption"] < lay["lh"] - 110, k
        assert lay["chip"] < lay["scene"]
        assert f["platforms"] and set(f["platforms"]) <= set(formats.PLATFORMS)


def test_story_carries_the_layout():
    designs = [{"section": "", "beats": [{"word": 0, "type": "title", "text": "مرحبا", "accent": ""}]}]
    story = build_story(designs, [[{"w": "مرحبا", "s": 0, "e": 1}]], [2.0], "#E8744F", "landscape")
    assert story["layout"]["width"] == 1920 and story["layout"]["lw"] > 1920


def test_classic_frames_use_the_format_size(tmp_path):
    scenes = parse_script("مشهد 1: نص طويل نسبيًا ليختبر الالتفاف في الإطار العريض والمربع | على الشاشة: كلمة")
    for k in formats.FORMATS:
        (frame,) = render.draw_frames(scenes, tmp_path / k, "قناة", k)
        assert Image.open(frame).size == formats.size(k)


def test_format_on_videos(client):
    v = data(client.post("/api/videos", json={"title": "فيديو يوتيوب", "format": "landscape"}))["data"]
    assert v["format"] == "landscape"
    v = data(client.patch(f"/api/videos/{v['id']}", json={"plat": ["YouTube", "TikTok"]}))["data"]
    assert v["plat"] == ["YouTube"]  # TikTok is not a landscape platform
    v = data(client.patch(f"/api/videos/{v['id']}", json={"format": "square"}))["data"]
    assert v["format"] == "square" and v["plat"] == []
    assert data(client.patch(f"/api/videos/{v['id']}", json={"format": "nope"}))["data"]["format"] == "vertical"
    meta = data(client.get("/api/meta"))["data"]
    assert {f["id"] for f in meta["formats"]} == set(formats.FORMATS)
