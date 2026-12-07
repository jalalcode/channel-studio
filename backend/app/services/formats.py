"""Video formats: frame size, where things sit in it, and which platforms each suits.

The motion template is laid out on a "layout" canvas (lw × lh) that is scaled by `scale`
into the frame: the background fills the whole frame, while the section chip, the shots and
the caption follow the positions below (in layout pixels). A larger layout than the frame
(scale < 1) leaves more room around the shots, which suits short or wide frames.
"""
from typing import Any

DEFAULT = "vertical"

FORMATS: dict[str, dict[str, Any]] = {
    "vertical": {
        "name": "عمودي 9:16",
        "desc": "TikTok وShorts وReels",
        "size": (1080, 1920),
        "platforms": ["TikTok", "YouTube Shorts", "Instagram Reels"],
        # the bottom quarter is covered by the apps' buttons and description, so the caption stays above it
        "motion": {"scale": 1.0, "chip": 120, "scene": 260, "scene_h": 920, "caption": 1250},
        "classic": {"keyword": 0.333, "caption_bottom": 0.73, "max_lines": 4},
    },
    "portrait": {
        "name": "طولي 4:5",
        "desc": "منشور Instagram وFacebook",
        "size": (1080, 1350),
        "platforms": ["Instagram", "Facebook"],
        "motion": {"scale": 0.9, "chip": 70, "scene": 170, "scene_h": 900, "caption": 1250},
        "classic": {"keyword": 0.36, "caption_bottom": 0.88, "max_lines": 3},
    },
    "square": {
        "name": "مربع 1:1",
        "desc": "Instagram وFacebook وX وLinkedIn",
        "size": (1080, 1080),
        "platforms": ["Instagram", "Facebook", "X", "LinkedIn"],
        "motion": {"scale": 0.8, "chip": 60, "scene": 150, "scene_h": 860, "caption": 1140},
        "classic": {"keyword": 0.36, "caption_bottom": 0.9, "max_lines": 2},
    },
    "landscape": {
        "name": "أفقي 16:9",
        "desc": "YouTube والمواقع والعروض",
        "size": (1920, 1080),
        "platforms": ["YouTube", "Facebook", "X", "LinkedIn"],
        "motion": {"scale": 0.85, "chip": 60, "scene": 150, "scene_h": 860, "caption": 1090},
        "classic": {"keyword": 0.36, "caption_bottom": 0.9, "max_lines": 2},
    },
}

PLATFORMS = list(dict.fromkeys(p for f in FORMATS.values() for p in f["platforms"]))


def get(fmt: str | None) -> dict[str, Any]:
    return FORMATS.get(fmt or DEFAULT, FORMATS[DEFAULT])


def valid(fmt: str | None) -> str:
    return fmt if fmt in FORMATS else DEFAULT


def size(fmt: str | None) -> tuple[int, int]:
    return tuple(get(fmt)["size"])


def layout(fmt: str | None) -> dict[str, Any]:
    """What the motion template needs: frame size, layout canvas size and positions."""
    f = get(fmt)
    w, h = f["size"]
    m = f["motion"]
    return {"width": w, "height": h, "lw": round(w / m["scale"]), "lh": round(h / m["scale"]), **m}


def public() -> list[dict[str, Any]]:
    return [{"id": k, "name": v["name"], "desc": v["desc"], "width": v["size"][0], "height": v["size"][1],
             "platforms": v["platforms"]} for k, v in FORMATS.items()]
