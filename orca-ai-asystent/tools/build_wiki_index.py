#!/usr/bin/env python3
"""Build the bundled knowledge base from the OrcaSlicer Wiki.

Usage:
    python tools/build_wiki_index.py [path/to/OrcaSlicer_WIKI]

Without a path the script clones https://github.com/OrcaSlicer/OrcaSlicer_WIKI
(shallow) into a temporary folder. The result is written to
src/orca_ai_assistant/wiki_index.json.gz: every Wiki page as cleaned Markdown,
split into sections, ready for the plugin's offline search.
"""
from __future__ import annotations

import datetime as _dt
import gzip
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

WIKI_GIT = "https://github.com/OrcaSlicer/OrcaSlicer_WIKI.git"
PAGE_URL = "https://github.com/OrcaSlicer/OrcaSlicer/wiki/{}"
OUT = Path(__file__).resolve().parents[1] / "src" / "orca_ai_assistant" / "wiki_index.json.gz"

# Folders that hold no end-user knowledge (or only noise for troubleshooting).
SKIP_DIRS = {".github", "images", "overrides", "web_extras", "releases"}
SKIP_FILES = {"README.md", "AGENTS.md", "CLAUDE.md"}

_IMG_MD = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_IMG_HTML = re.compile(r"<img\b[^>]*>", re.I)
_HTML_TAG = re.compile(r"</?(?:div|span|p|br|center|a|b|i|u|sup|sub|details|summary|kbd|table|tr|td|th|thead|tbody)\b[^>]*>", re.I)
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
_EMPTY_LINK = re.compile(r"\[\s*\]\([^)]*\)")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


def clean(md: str) -> str:
    md = _HTML_COMMENT.sub("", md)
    md = _IMG_MD.sub("", md)
    md = _IMG_HTML.sub("", md)
    md = _HTML_TAG.sub("", md)
    md = _EMPTY_LINK.sub("", md)
    md = re.sub(r"[ \t]+\n", "\n", md)
    md = re.sub(r"\n{3,}", "\n\n", md)
    return md.strip()


def split_sections(md: str, page_title: str) -> list[dict]:
    sections: list[dict] = []
    current = {"title": page_title, "level": 1, "lines": []}
    in_code = False
    for line in md.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
        m = None if in_code else _HEADING.match(line)
        if m and len(m.group(1)) >= 2:
            if "".join(current["lines"]).strip():
                sections.append(current)
            current = {"title": m.group(2).strip(), "level": len(m.group(1)), "lines": []}
            continue
        current["lines"].append(line)
    if "".join(current["lines"]).strip():
        sections.append(current)
    return [
        {"title": s["title"], "level": s["level"], "text": "\n".join(s["lines"]).strip()}
        for s in sections
    ]


def build(wiki: Path) -> dict:
    pages = []
    for path in sorted(wiki.rglob("*.md")):
        rel = path.relative_to(wiki)
        if rel.parts[0] in SKIP_DIRS or rel.name in SKIP_FILES:
            continue
        raw = path.read_text(encoding="utf-8", errors="replace")
        md = clean(raw)
        if len(md) < 40:
            continue
        title = path.stem.replace("_", " ")
        for line in md.splitlines():
            m = _HEADING.match(line)
            if m and len(m.group(1)) == 1:
                title = m.group(2).strip()
                break
        pages.append(
            {
                "id": path.stem,
                "path": str(rel.as_posix()),
                "category": rel.parts[0] if len(rel.parts) > 1 else "",
                "title": title,
                "url": PAGE_URL.format(path.stem),
                "text": md,
                "sections": split_sections(md, title),
            }
        )
    commit = ""
    try:
        commit = subprocess.run(
            ["git", "-C", str(wiki), "log", "-1", "--format=%H %cs"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except Exception:
        pass
    return {
        "source": "https://github.com/OrcaSlicer/OrcaSlicer_WIKI",
        "commit": commit,
        "built": _dt.date.today().isoformat(),
        "pages": pages,
    }


def main() -> int:
    if len(sys.argv) > 1:
        wiki = Path(sys.argv[1]).resolve()
        data = build(wiki)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "clone", "--depth", "1", WIKI_GIT, tmp + "/wiki"], check=True)
            data = build(Path(tmp) / "wiki")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT, "wt", encoding="utf-8", compresslevel=9) as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    n_sec = sum(len(p["sections"]) for p in data["pages"])
    print(f"{len(data['pages'])} pages, {n_sec} sections -> {OUT} ({OUT.stat().st_size // 1024} KiB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
