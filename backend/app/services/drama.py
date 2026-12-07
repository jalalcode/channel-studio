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
_KEY = re.compile(r"^\s*(الأسلوب|الاسلوب|المكان|النوع|اللهجة|العلامة|السعر|الطلب|الراوي)\s*[:：]\s*(.*)$")
_FIELD = re.compile(r"^\s*(EN|صورة|حركة|مع|صوت|نص|قبل)\s*[:：]\s*(.*)$", re.IGNORECASE)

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
    text: str = ""  # ad: a short headline shown big on screen (نص:)
    before: str = ""  # before/after: English, the "before" picture; `image` is then the "after" (قبل:)

    @property
    def framing(self) -> str:
        c = self.camera.strip().lower()
        return CAMERAS.get(c, c or "cinematic medium shot")


CARTOON = "cartoon"
HISTORY = "history"
AD = "ad"
BEFORE_AFTER = "beforeafter"
GENRES = (HISTORY, CARTOON, AD, BEFORE_AFTER)
ADS = (AD, BEFORE_AFTER)  # product ads: one narrator, headlines, an end card
CARTOON_STYLE = ("adorable 3D animated feature film still, cute fluffy anthropomorphic animal characters with big "
                 "expressive eyes, soft warm cinematic lighting, highly detailed fur, vibrant colours, shallow depth of field")
HISTORY_STYLE = "cinematic photorealistic film still, warm natural light, shallow depth of field"
AD_STYLE = ("premium 3D product commercial render, luxury advertising visual, octane render, soft studio lighting with "
            "warm golden rim light, rich fabric and material detail, glossy reflections, elegant, shallow depth of field")


def genre_of(word: str) -> str:
    w = word.strip().lower()
    if any(k in w for k in ("قبل", "before")):
        return BEFORE_AFTER
    if any(k in w for k in ("إعلان", "اعلان", "إشهار", "اشهار", "منتج", "advert", "commercial", "promo")) or w in ("ad", "ads"):
        return AD
    return CARTOON if any(k in w for k in ("كرتون", "رسوم", "انمي", "أنمي", "cartoon", "animated", "3d")) else HISTORY


@dataclass
class Drama:
    style: str = ""
    place: str = ""
    genre: str = HISTORY  # history (photorealistic, two-line subtitle) | cartoon (3D animals) | ad (3D product ad)
    dialect: str = ""  # Arabic dialect name: picks matching edge-tts voices (مغربية، مصرية…)
    narrator: str = ""  # the narrator's voice kind (امرأة، رجل…): an ad is usually one voice-over
    brand: str = ""  # ad end card: brand or shop name
    price: str = ""  # ad end card: price line
    cta: str = ""  # ad end card: how to order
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
            k, val = m.group(1), m.group(2).strip()
            if k == "المكان":
                d.place = val
            elif k == "النوع":
                d.genre = genre_of(val)
            elif k == "اللهجة":
                d.dialect = val
            elif k == "العلامة":
                d.brand = val
            elif k == "السعر":
                d.price = val
            elif k == "الطلب":
                d.cta = val
            elif k == "الراوي":
                d.narrator = val
            else:
                d.style = val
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
                                    f.get("حركة", ""), cast, f.get("نص", ""), f.get("قبل", "")))
    if not d.style:
        d.style = CARTOON_STYLE if d.genre == CARTOON else AD_STYLE if d.genre in ADS else HISTORY_STYLE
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
    if any(w in d for w in ("طفل", "طفلة", "صبي", "ولد", "بنت صغيرة", "صغير", "صغيرة", "قطة", "قط ", "كتكوت",
                            "أرنب", "ارنب", "حيوان", "كرتون", "cute", "kid")) or d in ("قط", "صغير"):
        return "child"
    if any(w in d for w in ("امرأة", "امراة", "فتاة", "سيدة", "أنثى", "عجوز امرأة", "ملكة", "woman", "female")):
        return "woman"
    if any(w in d for w in ("كبير", "شيخ", "عجوز", "مسن", "old")):
        return "old_man"
    return "man"


# edge-tts voices per dialect: (male, female)
DIALECTS = {
    "مغرب": ("ar-MA-JamalNeural", "ar-MA-MounaNeural"), "دارج": ("ar-MA-JamalNeural", "ar-MA-MounaNeural"),
    "مصر": ("ar-EG-ShakirNeural", "ar-EG-SalmaNeural"), "خليج": ("ar-SA-HamedNeural", "ar-SA-ZariyahNeural"),
    "سعود": ("ar-SA-HamedNeural", "ar-SA-ZariyahNeural"), "إمارات": ("ar-AE-HamdanNeural", "ar-AE-FatimaNeural"),
    "امارات": ("ar-AE-HamdanNeural", "ar-AE-FatimaNeural"), "كويت": ("ar-KW-FahedNeural", "ar-KW-NouraNeural"),
    "شام": ("ar-SY-LaithNeural", "ar-SY-AmanyNeural"), "سوري": ("ar-SY-LaithNeural", "ar-SY-AmanyNeural"),
    "لبنان": ("ar-LB-RamiNeural", "ar-LB-LaylaNeural"), "أردن": ("ar-JO-TaimNeural", "ar-JO-SanaNeural"),
    "اردن": ("ar-JO-TaimNeural", "ar-JO-SanaNeural"), "جزائر": ("ar-DZ-IsmaelNeural", "ar-DZ-AminaNeural"),
    "تونس": ("ar-TN-HediNeural", "ar-TN-ReemNeural"), "عراق": ("ar-IQ-BasselNeural", "ar-IQ-RanaNeural"),
    "يمن": ("ar-YE-SalehNeural", "ar-YE-MaryamNeural"), "ليبي": ("ar-LY-OmarNeural", "ar-LY-ImanNeural"),
}
# pitch per kind of character (edge-tts): small/cute creatures sound higher, old men a bit lower
PITCH = {"child": 35, "old_man": -8, "man": 0, "woman": 0}


def dialect_voices(dialect: str) -> tuple[str, str] | None:
    return next((v for k, v in DIALECTS.items() if k in dialect), None)


def cast_voices(d: Drama, narrator: dict) -> list[dict]:
    """One voice per shot: the narrator's for narration, a distinct one per character.
    A voice is {elevenlabs: id, edge: name, edge_pitch: "+0Hz"}. With a dialect, edge voices come from it;
    two characters on the same edge voice are told apart by pitch."""
    local = dialect_voices(d.dialect)
    nk = voice_kind(d.narrator) if d.narrator else ""
    if local:
        narrator = {**narrator, "edge": local[1] if nk in ("woman", "child") else local[0], "edge_pitch": "+0Hz"}
    elif nk:
        narrator = {**narrator, "edge": EDGE[nk][0], "edge_pitch": "+0Hz"}
    if nk:
        narrator["elevenlabs"] = ELEVEN[nk][0]
    taken_eleven = {narrator.get("elevenlabs")}
    taken_edge = {(narrator.get("edge"), 0)}
    per_char: dict[str, dict] = {}
    for name, ch in d.characters.items():
        kind = voice_kind(ch.voice)
        v: dict = {}
        if _ELEVEN_ID.match(ch.voice.strip()):
            v["elevenlabs"] = ch.voice.strip()
        else:
            options = ELEVEN[kind]
            v["elevenlabs"] = next((o for o in options if o not in taken_eleven), options[len(per_char) % len(options)])
        taken_eleven.add(v["elevenlabs"])
        if local:
            edge = local[1] if kind in ("woman", "child") else local[0]
        else:
            options = EDGE[kind]
            edge = next((o for o in options if all(o != e for e, _ in taken_edge)), options[len(per_char) % len(options)])
        pitch = PITCH[kind]
        while (edge, pitch) in taken_edge:  # same voice as someone else: shift the pitch
            pitch += 12
        taken_edge.add((edge, pitch))
        v["edge"] = edge
        v["edge_pitch"] = f"{pitch:+d}Hz"
        per_char[name] = v
    return [per_char.get(s.speaker, narrator) if s.speaker != NARRATOR else narrator for s in d.shots]


# ---------- prompts ----------

def portrait_prompt(d: Drama, ch: Character) -> str:
    if d.genre in ADS:  # the product (or a model wearing it) on its own, as the reference for every shot
        return (f"{d.style}. Product reference image: the whole product, centered, front view, "
                f"plain light grey studio background, even soft lighting, no text, no logo. {ch.look}")
    who = "one character" if d.genre == CARTOON else "one person"
    return (f"{d.style}. Character reference sheet: {who}, full body, standing, facing the camera, "
            f"plain light grey studio background, even lighting, no text. {ch.look}")


def shot_prompt(d: Drama, s: Shot) -> str:
    who = " ".join(f"{name}: {d.characters[name].look}." for name in s.cast)
    keep = ("Keep every character's face, hair, beard, body and clothing exactly as in the reference images. "
            if s.cast else "")
    if d.genre in ADS and s.cast:
        keep = "Keep the product's colours, fabric, pattern, embroidery and shape exactly as in the reference images. "
    finish = {CARTOON: "3D animated film look, soft lighting, cute and expressive",
              AD: "high-end commercial look, the product is the hero, crisp detail, empty space at the top for a title",
              BEFORE_AFTER: "high-end commercial look, crisp detail, empty space at the top for a title",
              }.get(d.genre, "realistic, dramatic lighting")
    return (f"{d.style}. {s.framing}. Setting: {d.place}. Scene: {s.image}. {who} {keep}"
            f"Vertical 9:16 cinematic composition, {finish}, no text, no captions, no watermark.")


def before_prompt(d: Drama, s: Shot) -> str:
    """The "before" picture of a before/after shot: the problem, plainly lit, no product."""
    return (f"{d.style}. {s.framing}. Setting: {d.place}. Scene: {s.before}. "
            "Vertical 9:16 composition, the subject centered and fully visible, realistic materials, "
            "empty space at the top for a title, no text, no captions, no watermark.")


def after_prompt(d: Drama, s: Shot) -> str:
    """The "after" picture, drawn from the "before" one so the camera and framing match exactly."""
    return (f"Exactly the same picture as the reference image: same camera, framing, background, objects and "
            f"position. Change only this: {s.image}. Keep everything else identical. "
            "Clean, bright, high-end commercial result. No text, no captions, no watermark.")


def motion_prompt(d: Drama, s: Shot) -> str:
    kind = {CARTOON: "Smooth, playful 3D animation",
            AD: "Smooth premium commercial camera move (slow orbit or push in), fabric and light move gently",
            BEFORE_AFTER: "Smooth premium commercial camera move (slow orbit or push in), light moves gently",
            }.get(d.genre, "Realistic motion")
    return (f"{s.motion or 'subtle natural movement, slow cinematic camera push in'}. "
            f"{kind}, keep faces, products and clothing consistent, no text.")


def key(*parts: str) -> str:
    h = hashlib.sha1()
    for p in parts:
        h.update(p.encode())
        h.update(b"\0")
    return h.hexdigest()[:12]
