"""Bar chart race videos: the data script and its parsing.

The script is a few settings lines, then the data as CSV (or tab-separated, pasted from a sheet):

    العنوان: أكثر الدول زيارة في العالم
    الوصف: عدد السياح كل سنة
    الوحدة: سائح سنويًا
    المصدر: منظمة السياحة العالمية
    الأعمدة: 12
    الختام: هل بلدك هنا؟ | أخبرني ماذا تريد أن ترى بعد | شارك وعلّق لدعمي
    البيانات:
    الاسم,1997,2001,2004
    فرنسا,65549510,76658782,74572450
    إسبانيا,38177786,50093557,52072646

Wide (a column per period) or long (name, period, value rows) data both work. Countries get their
flag and flag colour automatically (Arabic, English or French names); other items get a colour
from the palette. A column named «العلم» / «flag» can give the ISO code explicitly.
"""
import csv
import io
import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from app.services import formats

FLAGS_DIR = Path(__file__).resolve().parent.parent / "motion" / "flags"
FLAGS_JSON = FLAGS_DIR.parent / "flags.json"
PALETTE = ["#e8744f", "#4f8be8", "#f2c14e", "#3fb68b", "#b06ee8", "#e85a7a", "#4fc3e8", "#9bc53d",
           "#f08a3c", "#7a86f0", "#e8c34f", "#52d1a8", "#d46ab8", "#6fb0f0", "#c9a14a"]
_SETTINGS = {
    "العنوان": "title", "الوصف": "subtitle", "الوحدة": "unit", "المصدر": "source", "الأعمدة": "bars",
    "الختام": "outro", "الثواني لكل فترة": "seconds", "المدة": "duration",
}
_SETTING = re.compile(r"^\s*(" + "|".join(sorted(map(re.escape, _SETTINGS), key=len, reverse=True)) + r")\s*[:：]\s*(.*)$")
_DATA = re.compile(r"^\s*(البيانات|data)\s*[:：]?\s*$", re.IGNORECASE)
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,")
_FLAG_COLS = {"العلم", "علم", "flag", "code", "iso", "الرمز", "رمز"}
_NAME_COLS = {"الاسم", "اسم", "name", "country", "الدولة", "البلد", "item", "entity"}


@dataclass
class Item:
    name: str
    values: list[float]
    flag: str = ""  # ISO 3166 alpha-2, lowercase, if known
    color: str = ""


@dataclass
class Race:
    title: str = ""
    subtitle: str = ""
    unit: str = ""
    source: str = ""
    bars: int = 12
    outro: list[str] = field(default_factory=list)
    seconds: float = 0.0  # per period; 0 = fit the channel's video length
    duration: float = 0.0
    periods: list[str] = field(default_factory=list)
    items: list[Item] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


@lru_cache
def flags() -> dict:
    try:
        return json.loads(FLAGS_JSON.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"colors": {}, "names": {}}


def flag_for(name: str) -> str:
    n = re.sub(r"\s+", " ", name.strip().lower())
    names = flags()["names"]
    return names.get(n) or names.get(re.sub(r"^(the|al|ال)\s*", "", n), "")


def number(raw: str) -> float | None:
    s = raw.strip().translate(_AR_DIGITS).replace(" ", "").replace(" ", "")
    if not s or s in ("-", "—", "..", "n/a", "NA"):
        return None
    s = s.replace(",", "") if re.fullmatch(r"-?[\d,]+(\.\d+)?", s) else s.replace(",", ".")
    try:
        return float(s.rstrip("%"))
    except ValueError:
        return None


def _rows(text: str) -> list[list[str]]:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        return []
    sample = "\n".join(lines[:5])
    delim = "\t" if "\t" in sample else (";" if sample.count(";") > sample.count(",") else ",")
    return [[c.strip() for c in row] for row in csv.reader(io.StringIO("\n".join(lines)), delimiter=delim)]


def _fill(values: list[float | None]) -> list[float]:
    """Gaps inside the series are interpolated; before the first value an item is 0 (not shown yet)."""
    known = [i for i, v in enumerate(values) if v is not None]
    out = [0.0] * len(values)
    for i in range(len(values)):
        if values[i] is not None:
            out[i] = values[i]
            continue
        prev = max((k for k in known if k < i), default=None)
        nxt = min((k for k in known if k > i), default=None)
        if prev is not None and nxt is not None:
            out[i] = values[prev] + (values[nxt] - values[prev]) * (i - prev) / (nxt - prev)
        elif prev is not None:
            out[i] = values[prev]
    return out


def parse(script: str) -> Race:
    r = Race()
    data_lines: list[str] = []
    in_data = False
    for line in script.splitlines():
        if not in_data and _DATA.match(line):
            in_data = True
            continue
        m = _SETTING.match(line)  # settings may also come after the data
        if m:
            key, val = _SETTINGS[m.group(1)], m.group(2).strip()
            if key == "outro":
                r.outro = [x.strip() for x in val.split("|") if x.strip()]
            elif key in ("bars", "seconds", "duration"):
                n = number(val.split()[0]) if val.split() else None
                if n:
                    setattr(r, key, int(n) if key == "bars" else n)
            else:
                setattr(r, key, val)
        elif in_data or ("," in line or "\t" in line):
            data_lines.append(line)
            in_data = True
    r.bars = max(3, min(20, r.bars))

    rows = _rows("\n".join(data_lines))
    if len(rows) < 2:
        r.errors.append("لا توجد بيانات. ضع سطر «البيانات:» ثم جدولًا: الاسم ثم عمود لكل سنة.")
        return r
    header = rows[0]
    flag_col = next((i for i, h in enumerate(header) if h.strip().lower() in _FLAG_COLS), None)
    lower = [h.strip().lower() for h in header]
    # long format: name, period, value (three columns, periods repeat)
    data_cols = [i for i in range(len(header)) if i != flag_col]
    if len(data_cols) == 3 and len(rows) > 3 and lower[data_cols[0]] in _NAME_COLS | {""} and number(header[data_cols[2]]) is None:
        ni, pi, vi = data_cols
        periods: list[str] = []
        table: dict[str, dict[str, float | None]] = {}
        codes: dict[str, str] = {}
        for row in rows[1:]:
            if len(row) <= max(ni, pi, vi) or not row[ni]:
                continue
            if row[pi] not in periods:
                periods.append(row[pi])
            table.setdefault(row[ni], {})[row[pi]] = number(row[vi])
            if flag_col is not None and flag_col < len(row):
                codes[row[ni]] = row[flag_col].lower()
        periods = sorted(periods, key=lambda p: (number(p) is None, number(p) or 0, p))
        r.periods = periods
        for name, by in table.items():
            r.items.append(Item(name, _fill([by.get(p) for p in periods]), codes.get(name, "")))
    else:
        name_col = data_cols[0]
        period_cols = data_cols[1:]
        r.periods = [header[i] for i in period_cols]
        for row in rows[1:]:
            if len(row) <= name_col or not row[name_col]:
                continue
            vals = [number(row[i]) if i < len(row) else None for i in period_cols]
            if all(v is None for v in vals):
                continue
            code = row[flag_col].lower() if flag_col is not None and flag_col < len(row) else ""
            r.items.append(Item(row[name_col], _fill(vals), code))

    colors = flags()["colors"]
    for k, it in enumerate(r.items):
        it.flag = it.flag if it.flag in colors else flag_for(it.name)
        it.color = colors.get(it.flag) or PALETTE[k % len(PALETTE)]
    if len(r.periods) < 2:
        r.errors.append("تحتاج فترتين على الأقل (عمودين من السنوات) ليتحرك السباق.")
    if len(r.items) < 2:
        r.errors.append("تحتاج عنصرين على الأقل (سطرين من البيانات).")
    return r


def seconds_per_period(r: Race, target: float) -> float:
    """Explicit setting, else spread the race over the target length (0.5 to 3 s a period)."""
    if r.seconds:
        return max(0.3, min(6.0, r.seconds))
    goal = r.duration or target
    return max(0.5, min(3.0, (goal - 4.0) / max(1, len(r.periods) - 1)))


INTRO = 1.0  # seconds on the first period while the title appears
OUTRO = 3.5  # seconds on the last period at the end


def story(r: Race, target: float, accent: str, fonts: dict, watermark: str = "") -> dict:
    spp = seconds_per_period(r, target)
    duration = INTRO + spp * (len(r.periods) - 1) + OUTRO
    return {
        "mode": "race",
        "accent": accent,
        "theme": {"accent": accent},
        "layout": formats.layout("vertical"),  # the race is laid out for 9:16
        "fonts": fonts,
        "watermark": watermark,
        "duration": round(duration, 3),
        "intro": INTRO,
        "spp": spp,
        "title": r.title,
        "subtitle": r.subtitle,
        "unit": r.unit,
        "source": r.source,
        "bars": r.bars,
        "outro": r.outro,
        "periods": r.periods,
        "decimals": 1 if any(v % 1 for it in r.items for v in it.values) else 0,
        "items": [{"name": it.name, "values": it.values, "color": it.color,
                   "flag": (FLAGS_DIR / f"{it.flag}.svg").resolve().as_uri() if it.flag else ""} for it in r.items],
        "captions": [],
        "shots": [],
    }
