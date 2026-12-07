"""Build <slug>.<lang>.course.json (format_version 2) from a course folder.

Stand-in for the apex-create-cours build script: reads the curriculum, the written
lessons, glossary and sources, writes quiz/<id>.<lang>.json from each lesson's quiz,
checks the quality rules, and writes the import file.

    python courses/tools/build_course.py courses/makeup --lang ar
"""
import argparse, csv, json, re, sys, pathlib

SECTIONS = {"ar": ["أهداف التعلم", "المفاهيم", "مثال تطبيقي", "تمرين", "اختبار قصير", "ملخص", "سيناريو الفيديو"]}
LETTERS = {"أ": 0, "ب": 1, "ج": 2, "د": 3}
PLACEHOLDER = {"ar": "(يُكتب بواسطة apex-create-script)"}

def front_matter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    meta, key = {}, None
    for line in m.group(1).splitlines():
        if line.startswith("  - ") and key:
            meta.setdefault(key, []).append(line[4:].strip())
        elif ":" in line:
            key, val = line.split(":", 1)
            key, val = key.strip(), val.strip().strip('"')
            meta[key] = val if val else []
    return meta, text[m.end():]

def sections(body):
    parts = re.split(r"^## (.+)$", body, flags=re.M)
    return [(parts[i].strip(), parts[i + 1].strip()) for i in range(1, len(parts), 2)]

def parse_quiz(text):
    qs = []
    for block in re.split(r"\n(?=\d+\. )", "\n" + text.strip()):
        block = block.strip()
        if not block:
            continue
        lines = [l.strip() for l in block.splitlines()]
        q = re.sub(r"^\d+\.\s*", "", lines[0])
        opts = re.split(r"\s*[أبجد]\)\s*", " " + lines[1])[1:]
        m = re.match(r"\*\*الإجابة:\s*([أبجد])\.\*\*\s*(.*)", lines[2])
        qs.append({"q": q, "options": [o.strip() for o in opts], "answer": LETTERS[m.group(1)], "explain": m.group(2).strip()})
    return qs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder"); ap.add_argument("--lang", default="ar")
    a = ap.parse_args()
    root, lang = pathlib.Path(a.folder), a.lang
    cur = json.loads((root / f"curriculum.{lang}.json").read_text(encoding="utf-8"))
    problems, warnings, seen = [], [], set()
    glossary = list(csv.DictReader(open(root / "glossary.csv", encoding="utf-8")))
    out_units = []
    for u in cur["units"]:
        lessons = []
        for l in u["lessons"]:
            if l["prereq"] != "لا شيء" and l["prereq"] not in seen:
                problems.append(f"{l['id']}: prereq {l['prereq']} does not come earlier")
            seen.add(l["id"])
            item = dict(l, status="pending")
            p = root / "lessons" / lang / f"{l['id']}.md"
            if p.exists():
                meta, body = front_matter(p.read_text(encoding="utf-8"))
                secs = sections(body)
                if [s for s, _ in secs] != SECTIONS[lang]:
                    problems.append(f"{l['id']}: sections are {[s for s, _ in secs]}")
                d = dict(secs)
                quiz = parse_quiz(d.get("اختبار قصير", ""))
                if len(quiz) != 5 or any(len(q["options"]) != 4 for q in quiz):
                    problems.append(f"{l['id']}: quiz needs 5 questions × 4 options")
                if len({q["answer"] for q in quiz}) < 3:
                    warnings.append(f"{l['id']}: correct letters vary little")
                if d.get("سيناريو الفيديو") != PLACEHOLDER[lang]:
                    problems.append(f"{l['id']}: video section must hold only the placeholder")
                if not meta.get("sources"):
                    problems.append(f"{l['id']}: no source")
                if not meta.get("reviewed"):
                    problems.append(f"{l['id']}: no reviewed date")
                if meta.get("title") != l["title"]:
                    warnings.append(f"{l['id']}: title differs from curriculum")
                (root / "quiz").mkdir(exist_ok=True)
                (root / "quiz" / f"{l['id']}.{lang}.json").write_text(json.dumps(quiz, ensure_ascii=False, indent=1), encoding="utf-8")
                item.update(written=True, lesson_markdown=body.strip(), quiz=quiz,
                            sources=meta.get("sources", []), images=meta.get("images", []),
                            reviewed=meta.get("reviewed"))
            else:
                item["written"] = False
            lessons.append(item)
        unit = {k: u[k] for k in ("unit", "title", "goal")}
        uq = root / "quiz" / f"unit{u['unit']}.{lang}.json"
        us = root / "units" / f"{u['unit']}.{lang}.md"
        if uq.exists(): unit["quiz"] = json.loads(uq.read_text(encoding="utf-8"))
        if us.exists(): unit["summary_markdown"] = us.read_text(encoding="utf-8")
        unit["lessons"] = lessons
        out_units.append(unit)
    course = {"format_version": 2, "course": {k: cur[k] for k in cur if k != "units"},
              "glossary": glossary, "units": out_units}
    written = sum(l["written"] for u in out_units for l in u["lessons"])
    total = sum(len(u["lessons"]) for u in out_units)
    out = root / f"{cur['series']}.{lang}.course.json"
    out.write_text(json.dumps(course, ensure_ascii=False, indent=1), encoding="utf-8")
    for w in warnings: print("warning:", w)
    for p in problems: print("NOT OK:", p)
    print(f"{out}: {len(out_units)} units, {total} lessons, {written} written")
    print("OK" if not problems else "NOT OK")
    sys.exit(1 if problems else 0)

if __name__ == "__main__":
    main()
