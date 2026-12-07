"""Historical drama videos: the script format, the characters and their voices.

A drama script is plain text the user can edit (Claude writes it from the title):

    الأسلوب: cinematic photorealistic film still, ancient Middle East, warm golden light
    المكان: a sandy arena surrounded by sandstone balconies with red banners
    الشخصية الملك: man in his 60s, grey beard, golden crown, crimson robe | صوت: رجل كبير
    الشخصية السجين: young man, curly black hair, torn brown tunic, iron chains | صوت: رجل شاب
    لقطة 1 [واسعة] الراوي: امتلأت الساحة بالناس | EN: The arena was full | صورة: crowd cheering, prisoner kneeling | حركة: slow push in
    لقطة 2 [قريبة] الملك: ماذا تفعلون؟ | EN: What are you doing? | صورة: king pointing from the balcony | حركة: king points and shouts | مع: الملك

Descriptions after الأسلوب / المكان / الشخصية / صورة / حركة are English (image models follow
English best). A shot without a speaker, or with الراوي, is narration. «مع:» lists who is in the
frame (default: the speaker), so their reference portraits are used for that image.
"""
import hashlib
import re
from dataclasses import dataclass, field

from app.services.script_parser import Scene

NARRATOR = "الراوي"
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
_SHOT = re.compile(r"^\s*لقطة\s*[\d٠-٩]*\s*(?:\[([^\]]*)\])?\s*(.*)$")
_CHAR = re.compile(r"^\s*الشخصية\s+([^:：]+?)\s*[:：]\s*(.*)$")
_KEY = re.compile(r"^\s*(الأسلوب|الاسلوب|المكان)\s*[:：]\s*(.*)$")
_FIELD = re.compile(r"^\s*(EN|صورة|حركة|مع|صوت)\s*[:：]\s*(.*)$", re.IGNORECASE)

# camera words (Arabic or English) -> framing for the image prompt
CAMERAS = {
    "قريبة": "close-up shot of the face", "قريبة جدا": "extreme close-up", "متوسطة": "medium shot from the waist up",
    "واسعة": "wide establishing shot", "من فوق": "high angle shot from above", "من تحت": "low angle heroic shot",
    "من الخلف": "shot from behind the character", "close-up": "close-up shot of the face",
    "medium": "medium shot from the waist up", "wide": "wide establishing shot",
}


@dataclass
class Character:
    name: str
    look: str  # English visual description
    voice: str  # Arabic voice description (رجل كبير، امرأة…) or an ElevenLabs voice id


@dataclass
class Shot:
    index: int
    camera: str
    speaker: str
    line: str  # Arabic, spoken and subtitled
    line_en: str
    image: str  # English: what the picture shows
    motion: str  # English: how it moves (for image-to-video)
    cast: list[str] = field(default_factory=list)  # characters in the frame

    @property
    def framing(self) -> str:
        c = self.camera.strip().lower()
        return CAMERAS.get(c, c or "cinematic medium shot")


@dataclass
class Drama:
    style: str = ""
    place: str = ""
    characters: dict[str, Character] = field(default_factory=dict)
    shots: list[Shot] = field(default_factory=list)

    def scenes(self) -> list[Scene]:
        """The spoken lines as scenes, so the voice and timing code works unchanged."""
        return [Scene(s.index, s.line, s.line_en or s.line, 0.0) for s in self.shots]


def _fields(parts: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in parts:
        m = _FIELD.match(p)
        if m:
            out[m.group(1).upper() if m.group(1).lower() == "en" else m.group(1)] = m.group(2).strip()
    return out


def parse(script: str) -> Drama:
    d = Drama()
    for raw in script.splitlines():
        line = raw.strip()
        if not line:
            continue
        if m := _KEY.match(line):
            if m.group(1) == "المكان":
                d.place = m.group(2).strip()
            else:
                d.style = m.group(2).strip()
            continue
        if m := _CHAR.match(line):
            name = m.group(1).strip()
            parts = m.group(2).split("|")
            f = _fields(parts[1:])
            d.characters[name] = Character(name, parts[0].strip(), f.get("صوت", ""))
            continue
        if m := _SHOT.match(line):
            camera, body = (m.group(1) or "").strip(), m.group(2)
            parts = body.split("|")
            head = parts[0]
            speaker, text = NARRATOR, head.strip()
            if ":" in head or "：" in head:
                who, said = re.split(r"[:：]", head, maxsplit=1)
                if who.strip() and len(who.split()) <= 3:
                    speaker, text = who.strip(), said.strip()
            f = _fields(parts[1:])
            if f.get("مع"):
                cast = [c.strip() for c in re.split(r"[،,]", f["مع"]) if c.strip()]
            else:
                cast = [speaker] if speaker != NARRATOR else []
            if text or f.get("صورة"):
                d.shots.append(Shot(len(d.shots), camera, speaker, text, f.get("EN", ""), f.get("صورة", ""),
                                    f.get("حركة", ""), cast))
    for s in d.shots:  # only cast members that are defined characters with a look
        s.cast = [c for c in s.cast if c in d.characters and d.characters[c].look]
    return d


def problems(d: Drama) -> list[str]:
    """What stops this script from making a drama video (shown to the user)."""
    out = []
    if not d.shots:
        out.append("لا توجد لقطات. كل لقطة سطر يبدأ بـ «لقطة 1 [قريبة] الملك: …».")
    missing = sorted({s.speaker for s in d.shots if s.speaker != NARRATOR and s.speaker not in d.characters})
    if missing:
        out.append("شخصيات بلا وصف: " + "، ".join(missing) + ". أضف سطر «الشخصية الاسم: وصف | صوت: …».")
    return out


def is_drama_script(script: str) -> bool:
    return any(_SHOT.match(l) and l.strip().startswith("لقطة") for l in script.splitlines())


# ---------- voices ----------

# edge-tts Arabic voices and well-known ElevenLabs premade voices, by kind of character.
EDGE = {
    "old_man": ["ar-SA-HamedNeural", "ar-EG-ShakirNeural"],
    "man": ["ar-JO-TaimNeural", "ar-AE-HamdanNeural", "ar-KW-FahedNeural", "ar-SY-LaithNeural", "ar-EG-ShakirNeural"],
    "woman": ["ar-SA-ZariyahNeural", "ar-EG-SalmaNeural", "ar-JO-SanaNeural", "ar-AE-FatimaNeural"],
    "child": ["ar-SY-AmanyNeural", "ar-LB-LaylaNeural"],
}
ELEVEN = {
    "old_man": ["VR6AewLTigWG4xSOukaq", "2EiwWnXFnvU5JabPnv8n"],  # Arnold, Clyde
    "man": ["pNInz6obpgDQGcFmaJgB", "TxGEqnHWrfWFTfGW9XjX", "ErXwobaYiN019PkySvjV", "yoZ06aMxZJJ28mfd3POQ"],
    "woman": ["EXAVITQu4vr4xnAQ5dmV", "21m00Tcm4TlvDq8ikWAM", "MF3mGyEYCl7XYWbV9V6O", "AZnzlk1XvdvUeBnXmlld"],
    "child": ["MF3mGyEYCl7XYWbV9V6O"],
}
_ELEVEN_ID = re.compile(r"^[A-Za-z0-9]{18,24}$")


def voice_kind(desc: str) -> str:
    d = desc.strip()
    if any(w in d for w in ("طفل", "طفلة", "صبي", "ولد", "بنت صغيرة")):
        return "child"
    if any(w in d for w in ("امرأة", "امراة", "فتاة", "سيدة", "أنثى", "عجوز امرأة", "ملكة", "woman", "female")):
        return "woman"
    if any(w in d for w in ("كبير", "شيخ", "عجوز", "مسن", "old")):
        return "old_man"
    return "man"


def cast_voices(d: Drama, narrator: dict) -> list[dict]:
    """One {elevenlabs, edge} voice per shot: the narrator's for narration, a distinct one per character."""
    taken = {"elevenlabs": {narrator.get("elevenlabs")}, "edge": {narrator.get("edge")}}
    per_char: dict[str, dict] = {}
    for name, ch in d.characters.items():
        kind = voice_kind(ch.voice)
        v = {}
        for provider, table in (("elevenlabs", ELEVEN), ("edge", EDGE)):
            if provider == "elevenlabs" and _ELEVEN_ID.match(ch.voice.strip()):
                v[provider] = ch.voice.strip()
                continue
            options = table[kind]
            pick = next((o for o in options if o not in taken[provider]), options[len(per_char) % len(options)])
            taken[provider].add(pick)
            v[provider] = pick
        per_char[name] = v
    return [per_char.get(s.speaker, narrator) if s.speaker != NARRATOR else narrator for s in d.shots]


# ---------- prompts ----------

def portrait_prompt(d: Drama, ch: Character) -> str:
    return (f"{d.style}. Character reference sheet: one person, full body, standing, facing the camera, "
            f"plain light grey studio background, even lighting, no text. {ch.look}")


def shot_prompt(d: Drama, s: Shot) -> str:
    who = " ".join(f"{name}: {d.characters[name].look}." for name in s.cast)
    keep = ("Keep every character's face, hair, beard, body and clothing exactly as in the reference images. "
            if s.cast else "")
    return (f"{d.style}. {s.framing}. Setting: {d.place}. Scene: {s.image}. {who} {keep}"
            "Vertical 9:16 cinematic composition, realistic, dramatic lighting, no text, no captions, no watermark.")


def motion_prompt(d: Drama, s: Shot) -> str:
    return (f"{s.motion or 'subtle natural movement, slow cinematic camera push in'}. "
            "Realistic motion, keep faces and clothing consistent, no text.")


def key(*parts: str) -> str:
    h = hashlib.sha1()
    for p in parts:
        h.update(p.encode())
        h.update(b"\0")
    return h.hexdigest()[:12]
