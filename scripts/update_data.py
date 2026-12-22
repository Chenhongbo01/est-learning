#!/usr/bin/env python3
"""从 notes/*.md 重建 index.html 内嵌课程数据，无需第三方依赖。"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
NOTES_DIR = ROOT / "notes"
INDEX = ROOT / "index.html"

CATEGORY_RULES = (
    ("数学基础", ("高等数学", "线性代数", "概率论")),
    ("物理基础", ("大学物理", "固体物理")),
    ("电子专业", ("模拟电子", "电路")),
    ("编程基础", ("C语言", "C 语言")),
)
ID_RULES = (
    ("calculus-1", ("高等数学（上）",)),
    ("calculus-2", ("高等数学（下）",)),
    ("linear-algebra", ("线性代数",)),
    ("probability", ("概率论",)),
    ("physics-1", ("大学物理（上）",)),
    ("physics-2", ("大学物理（下）",)),
    ("solid-state", ("固体物理",)),
    ("analog-electronics", ("模拟电子",)),
    ("circuit", ("电路",)),
    ("c-language", ("C语言",)),
)
ORDER = [
    "calculus-1", "calculus-2", "linear-algebra", "probability",
    "physics-1", "physics-2", "solid-state", "circuit",
    "analog-electronics", "c-language",
]


def match_value(pattern: str, text: str, default: str = "") -> str:
    match = re.search(pattern, text, re.MULTILINE)
    return match.group(1).strip() if match else default


def group(title: str, rules) -> str:
    for result, keywords in rules:
        if any(keyword in title for keyword in keywords):
            return result
    return title


def parse_note(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    front_match = re.search(r"\A---\s*\n(.*?)\n---", text, re.DOTALL)
    front = front_match.group(1) if front_match else ""
    if not front:
        raise ValueError(f"缺少 front matter: {path.name}")
    body = text.split("---", 2)[2].strip()
    title = match_value(r'^title:\s*["\']?(.*?)["\']?$', front)
    date = match_value(r"^date:\s*(.+)$", front)
    semester = match_value(r"^semester:\s*(.+)$", front)
    tags_text = match_value(r"^tags:\s*\[(.*?)\]", front)
    tags = [item.strip() for item in tags_text.split(",") if item.strip()]
    remote_pdf = match_value(r"^    file:\s*(.+)$", front)
    if not remote_pdf:
        raise ValueError(f"缺少 PDF 附件: {path.name}")
    pdf_name = unquote(Path(urlparse(remote_pdf).path).name)
    pdf_path = ROOT / "assets" / "pdfs" / pdf_name
    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF 不存在: {pdf_path}")

    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", body) if part.strip()]
    summary = next((part.replace("\n", " ") for part in paragraphs if not part.startswith("#") and not part.startswith("-") and not part.startswith(">")), "")
    coverage_match = re.search(r"## 覆盖内容\s*\n(.*?)(?=\n## |\Z)", body, re.DOTALL)
    coverage = coverage_match.group(1) if coverage_match else ""
    chapters = [line[2:].strip() for line in coverage.splitlines() if line.strip().startswith("- ")]
    structure_match = re.search(r"## 笔记结构\s*\n(.*?)(?=\n## |\Z)", body, re.DOTALL)
    structure_text = structure_match.group(1) if structure_match else ""
    structure = " ".join(line.strip() for line in structure_text.splitlines() if line.strip() and not line.strip().startswith(">"))
    pages_match = re.search(r"共\s*(\d+)\s*页", summary)
    pages = int(pages_match.group(1)) if pages_match else 0
    note_id = group(title, ID_RULES)
    return {
        "id": note_id,
        "title": title,
        "date": date,
        "semester": semester,
        "category": group(title, CATEGORY_RULES),
        "tags": tags,
        "pages": pages,
        "summary": summary,
        "chapters": chapters,
        "structure": structure,
        "pdf": f"assets/pdfs/{pdf_name}",
        "pdfName": pdf_name,
        "source": f"notes/{path.name}",
    }


def main() -> None:
    notes = [parse_note(path) for path in NOTES_DIR.glob("*.md")]
    if not notes:
        raise RuntimeError("notes/ 中没有 Markdown 笔记")
    ids = [note["id"] for note in notes]
    if len(ids) != len(set(ids)):
        raise ValueError(f"课程 ID 重复: {ids}")
    notes.sort(key=lambda note: ORDER.index(note["id"]) if note["id"] in ORDER else len(ORDER))
    html = INDEX.read_text(encoding="utf-8")
    payload = json.dumps(notes, ensure_ascii=False, indent=2)
    pattern = r"const NOTES = /\* NOTES_DATA_START \*/.*?/\* NOTES_DATA_END \*/;"
    replacement = "const NOTES = /* NOTES_DATA_START */\n" + payload + "\n/* NOTES_DATA_END */;"
    updated, count = re.subn(pattern, replacement, html, flags=re.DOTALL)
    if count != 1:
        raise RuntimeError("index.html 中未找到唯一的 NOTES 数据标记")
    INDEX.write_text(updated, encoding="utf-8")
    print(f"已更新 {len(notes)} 门课程，共 {sum(note['pages'] for note in notes)} 页。")
    for note in notes:
        print(f"- {note['category']} | {note['title']} | {note['pages']} 页 | {note['pdfName']}")


if __name__ == "__main__":
    main()
