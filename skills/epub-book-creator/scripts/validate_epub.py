#!/usr/bin/env python3
"""Check an EPUB the way stores do, as far as the standard library allows; run EPUBCheck when present.

    python validate_epub.py book.epub

Checks: mimetype first and uncompressed, container.xml, the package document, every manifest
file present and every file listed, spine and nav, cover image, well-formed XHTML, internal
links and anchors, images with alt text, no remote resources, page direction for RTL languages.

EPUBCheck (the official validator) runs too when it can be found: the `epubcheck` command,
the jar named by the EPUBCHECK_JAR variable, or the PyPI package `epubcheck` (pip install
epubcheck; needs Java). Exit status 1 when there are errors.
"""
from __future__ import annotations

import os
import posixpath
import re
import shutil
import subprocess
import sys
import zipfile
from urllib.parse import unquote
from xml.etree import ElementTree as ET

NS = {"opf": "http://www.idpf.org/2007/opf", "dc": "http://purl.org/dc/elements/1.1/",
      "c": "urn:oasis:names:tc:opendocument:xmlns:container", "x": "http://www.w3.org/1999/xhtml",
      "epub": "http://www.idpf.org/2007/ops"}
RTL = {"ar", "he", "fa", "ur", "ps", "sd", "ug", "yi", "dv", "ckb"}


def check(path: str) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        return [f"not a zip file: {path}"], []
    names = z.namelist()
    infos = z.infolist()
    if not infos or infos[0].filename != "mimetype":
        errors.append("the first file in the zip must be 'mimetype'")
    elif infos[0].compress_type != zipfile.ZIP_STORED:
        errors.append("'mimetype' must be stored without compression")
    elif z.read("mimetype") != b"application/epub+zip":
        errors.append("'mimetype' must contain exactly application/epub+zip")
    if "META-INF/container.xml" not in names:
        return errors + ["META-INF/container.xml is missing"], warnings
    cont = ET.fromstring(z.read("META-INF/container.xml"))
    rf = cont.find(".//c:rootfile", NS)
    if rf is None:
        return errors + ["container.xml has no rootfile"], warnings
    opf_path = rf.get("full-path")
    if opf_path not in names:
        return errors + [f"package document {opf_path} is missing"], warnings
    opf_dir = posixpath.dirname(opf_path)
    try:
        opf = ET.fromstring(z.read(opf_path))
    except ET.ParseError as e:
        return errors + [f"{opf_path}: not well-formed: {e}"], warnings

    md = opf.find("opf:metadata", NS)
    for tag in ("identifier", "title", "language"):
        if md is None or md.find(f"dc:{tag}", NS) is None or not (md.find(f"dc:{tag}", NS).text or "").strip():
            errors.append(f"metadata: dc:{tag} is required")
    lang = (md.find("dc:language", NS).text or "").strip().lower() if md is not None and md.find("dc:language", NS) is not None else ""
    modified = [m for m in (md.findall("opf:meta", NS) if md is not None else []) if m.get("property") == "dcterms:modified"]
    if not modified:
        errors.append("metadata: <meta property=\"dcterms:modified\"> is required")
    elif not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", (modified[0].text or "").strip()):
        errors.append("metadata: dcterms:modified must look like 2026-01-31T12:00:00Z")
    if md is not None and md.find("dc:creator", NS) is None:
        warnings.append("no author (dc:creator); stores will ask for one")
    if md is not None and md.find("dc:description", NS) is None:
        warnings.append("no description (dc:description); stores show it on the book page")

    manifest = {}
    for it in opf.findall("opf:manifest/opf:item", NS):
        href = posixpath.normpath(posixpath.join(opf_dir, unquote(it.get("href", ""))))
        manifest[it.get("id")] = dict(href=href, media=it.get("media-type", ""), props=(it.get("properties") or "").split())
        if href not in names:
            errors.append(f"manifest file missing from the zip: {href}")
        if re.match(r"https?:", it.get("href", "")):
            warnings.append(f"remote resource in manifest: {it.get('href')}")
    listed = {m["href"] for m in manifest.values()}
    for n in names:
        if n in ("mimetype", opf_path) or n.startswith("META-INF/") or n.endswith("/"):
            continue
        if n not in listed:
            errors.append(f"file in the zip but not in the manifest: {n}")

    navs = [m for m in manifest.values() if "nav" in m["props"]]
    if not navs:
        errors.append("no navigation document (manifest item with properties=\"nav\")")
    covers = [m for m in manifest.values() if "cover-image" in m["props"]]
    if not covers:
        warnings.append("no cover image (properties=\"cover-image\")")

    spine = opf.find("opf:spine", NS)
    if spine is None or not spine.findall("opf:itemref", NS):
        errors.append("the spine is empty")
    else:
        for ir in spine.findall("opf:itemref", NS):
            if ir.get("idref") not in manifest:
                errors.append(f"spine refers to unknown id {ir.get('idref')}")
        if lang.split("-")[0] in RTL and spine.get("page-progression-direction") != "rtl":
            warnings.append(f"language '{lang}' reads right to left but the spine has no page-progression-direction=\"rtl\"")

    ids_by_file: dict[str, set] = {}
    links: list[tuple[str, str, str]] = []
    for m in manifest.values():
        if m["media"] != "application/xhtml+xml" or m["href"] not in names:
            continue
        raw = z.read(m["href"])
        try:
            root = ET.fromstring(raw)
        except ET.ParseError as e:
            errors.append(f"{m['href']}: not well-formed XHTML: {e}")
            continue
        ids_by_file[m["href"]] = {el.get("id") for el in root.iter() if el.get("id")}
        text = raw.decode("utf-8", "replace")
        if "<svg" in text and "svg" not in m["props"] and "<svg" in re.sub(r"<!--.*?-->", "", text, flags=re.S):
            errors.append(f"{m['href']}: contains inline SVG but its manifest item lacks properties=\"svg\"")
        for el in root.iter():
            tag = el.tag.split("}")[-1]
            if tag == "img":
                if el.get("alt") is None:
                    errors.append(f"{m['href']}: <img src=\"{el.get('src')}\"> has no alt attribute")
                elif not el.get("alt").strip() and "cover" not in m["href"]:
                    warnings.append(f"{m['href']}: image {el.get('src')} has empty alt text (fine only for decoration)")
                src = el.get("src", "")
                if re.match(r"https?:", src):
                    errors.append(f"{m['href']}: remote image {src}; put the file inside the book")
                links.append((m["href"], src, "img"))
            elif tag == "a" and el.get("href"):
                links.append((m["href"], el.get("href"), "a"))
            elif tag == "link" and el.get("href"):
                links.append((m["href"], el.get("href"), "link"))
            elif tag == "image":
                href = el.get("{http://www.w3.org/1999/xlink}href") or el.get("href")
                if href:
                    links.append((m["href"], href, "img"))
    for src_file, href, kind in links:
        if re.match(r"(https?|mailto|tel):", href):
            continue
        target, _, frag = href.partition("#")
        tpath = posixpath.normpath(posixpath.join(posixpath.dirname(src_file), unquote(target))) if target else src_file
        if tpath not in names:
            errors.append(f"{src_file}: broken {kind} link -> {href}")
        elif frag and tpath in ids_by_file and frag not in ids_by_file[tpath]:
            errors.append(f"{src_file}: link to a missing anchor -> {href}")
    return errors, warnings


def find_epubcheck() -> list[str] | None:
    if shutil.which("epubcheck"):
        return ["epubcheck"]
    jar = os.environ.get("EPUBCHECK_JAR")
    if not jar:
        try:
            import epubcheck  # type: ignore  # PyPI package bundling the jar
            cand = os.path.join(os.path.dirname(epubcheck.__file__), "epubcheck.jar")
            jar = cand if os.path.exists(cand) else None
        except Exception:
            jar = None
    if jar and shutil.which("java"):
        return ["java", "-jar", jar]
    return None


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print(__doc__)
        return 2
    status = 0
    for path in argv:
        errors, warnings = check(path)
        print(f"\nChecks for {path}: {len(errors)} error(s), {len(warnings)} warning(s)")
        for e in errors:
            print(f"  ERROR   {e}")
        for w in warnings:
            print(f"  warning {w}")
        cmd = find_epubcheck()
        if cmd:
            try:
                env = dict(os.environ, LC_ALL="C.UTF-8", LANG="C.UTF-8")
                jcmd = cmd[:1] + ["-Dsun.jnu.encoding=UTF-8", "-Dfile.encoding=UTF-8"] + cmd[1:] if cmd[0] == "java" else cmd
                r = subprocess.run(jcmd + [path, "--quiet"], capture_output=True, text=True, timeout=300, env=env)
                out = (r.stdout + r.stderr).strip()
                lines = [ln for ln in out.splitlines() if ln.strip() and not ln.startswith("Picked up")]
                print("  EPUBCheck: " + ("passed, no errors or warnings" if r.returncode == 0 and not any(lines) else "\n    " + "\n    ".join(lines[-40:])))
                if r.returncode != 0:
                    status = 1
            except Exception as e:
                print(f"  EPUBCheck could not run: {e}")
        else:
            print("  EPUBCheck not found (optional: pip install epubcheck, needs Java) - built-in checks only")
        if errors:
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
