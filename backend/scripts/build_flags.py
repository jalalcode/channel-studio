"""Bundle round-friendly square flags and the data the bar-race template needs.

    uv run --with babel python scripts/build_flags.py <path to node_modules/flag-icons>

Writes app/motion/flags/<code>.svg (flag-icons, MIT), and app/motion/flags.json:
  {"colors": {code: "#rrggbb"}, "names": {lowercase country name (ar/en/aliases): code}}
Colors are each flag's most common non-white colour, measured by drawing it in Chromium.
"""
import base64
import json
import shutil
import sys
from pathlib import Path

from babel import Locale
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent.parent / "app" / "motion"
ALIASES = {
    "us": ["usa", "u.s.", "america", "أمريكا", "امريكا", "الولايات المتحدة الأمريكية", "الولايات المتحدة"],
    "gb": ["uk", "u.k.", "britain", "great britain", "england", "بريطانيا", "إنجلترا", "انجلترا", "المملكة المتحدة"],
    "ae": ["uae", "الإمارات", "الامارات"], "sa": ["ksa", "السعودية"], "tr": ["turkey", "türkiye", "turkiye", "تركيا"],
    "ru": ["russia", "روسيا"], "kr": ["south korea", "korea", "كوريا الجنوبية", "كوريا"], "kp": ["north korea", "كوريا الشمالية"],
    "cz": ["czech republic", "czechia", "التشيك"], "nl": ["holland", "the netherlands", "هولندا"], "eg": ["مصر"],
    "ma": ["المغرب"], "dz": ["الجزائر"], "tn": ["تونس"], "ly": ["ليبيا"], "sy": ["سوريا"], "ps": ["palestine", "فلسطين"],
    "ir": ["iran", "إيران", "ايران"], "va": ["vatican", "الفاتيكان"], "hk": ["hong kong", "هونغ كونغ", "هونج كونج"],
    "tw": ["taiwan", "تايوان"], "cn": ["china", "الصين"], "vn": ["vietnam", "فيتنام"], "la": ["laos"], "mm": ["myanmar", "burma"],
    "cd": ["dr congo", "democratic republic of the congo", "الكونغو الديمقراطية"], "cg": ["congo", "الكونغو"],
    "ci": ["ivory coast", "cote d'ivoire", "ساحل العاج"], "bo": ["bolivia"], "ve": ["venezuela"], "tz": ["tanzania"],
    "md": ["moldova"], "sd": ["السودان"], "mr": ["موريتانيا"], "jo": ["الأردن", "الاردن"], "iq": ["العراق"],
    "kw": ["الكويت"], "qa": ["قطر"], "bh": ["البحرين"], "om": ["عمان", "سلطنة عمان"], "ye": ["اليمن"], "lb": ["لبنان"],
}


def main(pkg: Path) -> None:
    src = pkg / "flags" / "1x1"
    out = HERE / "flags"
    out.mkdir(exist_ok=True)
    codes = []
    for svg in sorted(src.glob("*.svg")):
        code = svg.stem
        if len(code) != 2 or code == "xx":  # skip regional flags (gb-eng…), EU/UN ones and the "unknown" flag
            continue
        shutil.copy(svg, out / svg.name)
        codes.append(code)
    shutil.copy(pkg / "LICENSE", out / "LICENSE")

    colors = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=sys.argv[2] if len(sys.argv) > 2 else None)
        page = browser.new_page()
        page.set_content("<canvas id=c width=48 height=48></canvas>")
        for code in codes:
            uri = "data:image/svg+xml;base64," + base64.b64encode((out / f"{code}.svg").read_bytes()).decode()
            colors[code] = page.evaluate("""async (uri) => {
              const img = new Image(); img.src = uri; await img.decode()
              const c = document.getElementById('c'), x = c.getContext('2d')
              x.clearRect(0, 0, 48, 48); x.drawImage(img, 0, 0, 48, 48)
              const d = x.getImageData(0, 0, 48, 48).data, bins = {}
              for (let i = 0; i < d.length; i += 4) {
                const [r, g, b] = [d[i], d[i + 1], d[i + 2]]
                const light = Math.min(r, g, b) > 215, key = [r >> 4, g >> 4, b >> 4].join()
                bins[key] = bins[key] || { n: 0, r: 0, g: 0, b: 0, light }
                Object.assign(bins[key], { n: bins[key].n + 1, r: bins[key].r + r, g: bins[key].g + g, b: bins[key].b + b })
              }
              const all = Object.values(bins).sort((a, b) => b.n - a.n)
              const best = all.find((v) => !v.light) || all[0]
              const hex = (v) => Math.round(v / best.n).toString(16).padStart(2, '0')
              return '#' + hex(best.r) + hex(best.g) + hex(best.b)
            }""", uri)
        browser.close()

    names: dict[str, str] = {}
    for lang in ("en", "ar", "fr"):
        for code, name in Locale(lang).territories.items():
            if code.lower() in colors:
                names.setdefault(name.lower(), code.lower())
    for code, extra in ALIASES.items():
        for n in extra:
            names[n.lower()] = code
    (HERE / "flags.json").write_text(json.dumps({"colors": colors, "names": names}, ensure_ascii=False, sort_keys=True),
                                     encoding="utf-8")
    print(f"{len(codes)} flags, {len(names)} names")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
