"""Turns the script text into scenes.

Expected line format (one scene per line):
    مشهد 1 (0-2ث): النص المنطوق | على الشاشة: كلمة مفتاحية
Lines that don't follow it are still used: the whole line is narration.
"""
import hashlib
import re
from dataclasses import dataclass

_LINE = re.compile(r"^\s*مشهد\s*[\d٠-٩]+\s*(?:\(\s*([\d٠-٩.]+)\s*[-–]\s*([\d٠-٩.]+)\s*ث?\s*\))?\s*[:：]\s*(.*)$")
_ONSCREEN = re.compile(r"على\s*الشاشة\s*[:：]\s*(.*)$")
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


@dataclass
class Scene:
    index: int
    narration: str
    onscreen: str
    planned: float  # seconds from the script, 0 if unknown


def _num(s: str | None) -> float | None:
    if not s:
        return None
    try:
        return float(s.translate(_AR_DIGITS))
    except ValueError:
        return None


def parse_script(script: str) -> list[Scene]:
    scenes: list[Scene] = []
    for raw in script.splitlines():
        line = raw.strip()
        if not line:
            continue
        m = _LINE.match(line)
        start = end = None
        body = line
        if m:
            start, end, body = _num(m.group(1)), _num(m.group(2)), m.group(3)
        parts = body.split("|", 1)
        narration = parts[0].strip()
        onscreen = ""
        if len(parts) > 1:
            om = _ONSCREEN.search(parts[1])
            onscreen = (om.group(1) if om else parts[1]).strip()
        if not onscreen:
            onscreen = " ".join(narration.split()[:3])
        planned = (end - start) if start is not None and end is not None and end > start else 0.0
        if narration or onscreen:
            scenes.append(Scene(len(scenes), narration, onscreen, planned))
    return scenes


def script_hash(script: str, *extra: str) -> str:
    h = hashlib.sha1(script.strip().encode())
    for e in extra:
        h.update(b"|" + e.encode())
    return h.hexdigest()[:16]
