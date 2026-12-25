#!/usr/bin/env python3
"""从 notes/*.md 重建 index.html 内嵌课程数据，无需第三方依赖。"""
from __future__ import annotations

import json
import re
from datetime import date
from html import escape as html_escape
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
NOTES_DIR = ROOT / "notes"
INDEX = ROOT / "index.html"
SITE_URL = "https://chenhongbo01.github.io/est-learning/"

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


def static_card(note: dict) -> str:
    return f'''<a class="note-card" href="courses/{note["id"]}/">
  <div class="note-top"><span class="category-tag">{html_escape(note["category"])}</span><span class="note-status">可在线阅读</span></div>
  <h3>{html_escape(note["title"])}</h3>
  <p class="note-summary">{html_escape(note["summary"])}</p>
  <div class="note-meta"><span>{html_escape(note.get("semester") or "课程笔记")}</span><span>{note["pages"]} 页</span></div>
  <div class="note-bottom"><span>{html_escape(note["chapters"][0]) if note["chapters"] else "查看课程详情"}</span><span class="note-open">阅读全文</span></div>
</a>'''


def static_home(notes: list[dict]) -> str:
    total = sum(note["pages"] for note in notes)
    cards = "\n".join(static_card(note) for note in notes)
    return f'''<section class="hero">
  <div class="hero-copy">
    <div class="hero-kicker">ESTUDY · 电子科学与技术</div>
    <h1>把一学期的知识，<br><em>整理成随时能用的笔记。</em></h1>
    <p class="hero-description">按课程与大一上至大三下学期整理电子科学与技术专业学习资料。提供高等数学、大学物理、电路、模拟电子技术与 C 语言等课程笔记，支持检索、PDF 在线阅读和本机学习进度记录。</p>
    <div class="hero-stats"><div class="hero-stat"><span class="hero-stat-value">{len(notes)}</span><span class="hero-stat-label">已整理课程</span></div><div class="hero-stat"><span class="hero-stat-value">{total}</span><span class="hero-stat-label">笔记总页数</span></div><div class="hero-stat"><span class="hero-stat-value">免费</span><span class="hero-stat-label">无需注册</span></div></div>
  </div>
</section>
<section aria-labelledby="staticLibraryTitle">
  <div class="section-heading"><div><p class="eyebrow">Course Library</p><h2 id="staticLibraryTitle">课程笔记</h2></div><span class="result-count">共 {len(notes)} 门课程</span></div>
  <div class="note-grid">{cards}</div>
</section>
<footer class="footer"><span>电子科学与技术-学习网站 · 课程笔记独立副本</span><span>内容由<a href="https://chenhongbo01.github.io/personal-site/" target="_blank" rel="noopener noreferrer" style="color:inherit;text-decoration:underline;text-underline-offset:2px;">个人网站</a>整理同步 · 学习记录仅存于本机</span></footer>'''


def static_detail(note: dict) -> str:
    chapters = "\n".join(f"<li>{html_escape(chapter)}</li>" for chapter in note["chapters"])
    pdf = html_escape(note["pdf"], quote=True)
    title = html_escape(note["title"])
    return f'''<a class="back-link" href="./">返回全部课程</a>
<header class="detail-header">
  <div class="detail-kicker"><span class="category-tag">{html_escape(note["category"])}</span><span>{html_escape(note.get("semester") or "课程笔记")}</span><span>·</span><span>{note["pages"]} 页</span></div>
  <h1>{title}</h1>
  <p class="detail-summary">{html_escape(note["summary"])}</p>
  <div class="detail-actions"><a class="primary-button" href="{pdf}" target="_blank" rel="noopener">打开 PDF</a><a class="secondary-button" href="{pdf}" download="{html_escape(note["pdfName"], quote=True)}">下载 PDF</a></div>
</header>
<section class="progress-editor" aria-labelledby="staticProgressTitle">
  <div class="progress-editor-head"><span class="progress-editor-title" id="staticProgressTitle">我的学习进度 · 未开始</span><span class="progress-editor-value">0%</span></div>
  <p class="local-note">启用 JavaScript 后可记录学习进度；记录仅保存在当前浏览器。</p>
</section>
<div class="detail-layout">
  <section class="reader-panel" aria-label="PDF 阅读器"><div class="reader-header"><span class="reader-title">课程 PDF 阅读器</span><span class="reader-badge">翻页 · 缩放 · 全文搜索 · 打印</span></div><div class="pdf-shell"><div class="reader-placeholder"><div><h3>阅读《{title}》</h3><p>启用 JavaScript 可使用站内 PDF 阅读器，也可以直接打开或下载课程 PDF。</p><a class="primary-button" href="{pdf}" target="_blank" rel="noopener">打开 {note["pages"]} 页课程笔记</a></div></div></div></section>
  <aside class="detail-side"><section class="side-card"><h2>覆盖内容</h2><ul class="outline-list">{chapters}</ul></section><section class="side-card"><h2>笔记结构</h2><p class="structure-text">{html_escape(note["structure"])}</p></section></aside>
</div>
<footer class="footer"><span>{title} · 电子科学与技术-学习网站</span><span>PDF 文件由本网站仓库直接提供</span></footer>'''


def replace_app(html: str, content: str) -> str:
    pattern = r'(<div class="content" id="app">).*?(</div>\s*</main>)'
    updated, count = re.subn(pattern, lambda match: match.group(1) + "\n" + content + "\n" + match.group(2), html, count=1, flags=re.DOTALL)
    if count != 1:
        raise RuntimeError("未找到唯一的静态内容容器")
    return updated


def replace_meta(html: str, attribute: str, name: str, value: str) -> str:
    pattern = rf'<meta {attribute}="{re.escape(name)}" content="[^"]*">'
    replacement = f'<meta {attribute}="{name}" content="{html_escape(value, quote=True)}">'
    updated, count = re.subn(pattern, replacement, html, count=1)
    if count != 1:
        raise RuntimeError(f"未找到 meta 标签: {name}")
    return updated


def generate_course_page(template: str, note: dict) -> str:
    page = template.replace('  <meta name="description"', '  <base href="../../">\n  <meta name="description"', 1)
    title = f'{note["title"]} | 电子科学与技术-学习网站'
    page = re.sub(r"<title>.*?</title>", f"<title>{html_escape(title)}</title>", page, count=1, flags=re.DOTALL)
    description = f'{note["title"]}，{note.get("semester") or "大学课程"}{note["category"]}学习资料。{note["summary"]} 支持 PDF 在线阅读与下载。'
    page = replace_meta(page, "name", "description", description)
    page = replace_meta(page, "property", "og:type", "article")
    page = replace_meta(page, "property", "og:title", title)
    page = replace_meta(page, "property", "og:description", description)
    course_url = f'{SITE_URL}courses/{note["id"]}/'
    page = replace_meta(page, "property", "og:url", course_url)
    page, count = re.subn(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{course_url}">', page, count=1)
    if count != 1:
        raise RuntimeError(f'未找到 canonical: {note["id"]}')
    structured = {
        "@context": "https://schema.org",
        "@type": "LearningResource",
        "name": note["title"],
        "url": course_url,
        "description": description,
        "about": note["category"],
        "educationalLevel": note.get("semester") or "大学课程",
        "inLanguage": "zh-CN",
        "isAccessibleForFree": True,
        "encodingFormat": "application/pdf",
        "contentUrl": SITE_URL + quote(note["pdf"]),
        "teaches": note["chapters"],
    }
    structured_script = '<script type="application/ld+json">\n' + json.dumps(structured, ensure_ascii=False, indent=2) + '\n  </script>'
    page, count = re.subn(r'<script type="application/ld\+json">.*?</script>', lambda _: structured_script, page, count=1, flags=re.DOTALL)
    if count != 1:
        raise RuntimeError(f'未找到结构化数据: {note["id"]}')
    page = page.replace("const CURRENT_COURSE_ID = null;", f'const CURRENT_COURSE_ID = {json.dumps(note["id"])};', 1)
    return replace_app(page, static_detail(note))


def generate_sitemap(notes: list[dict]) -> str:
    today = date.today().isoformat()
    entries = [f'  <url><loc>{SITE_URL}</loc><lastmod>{today}</lastmod><changefreq>weekly</changefreq><priority>1.0</priority></url>']
    entries.extend(f'  <url><loc>{SITE_URL}courses/{note["id"]}/</loc><lastmod>{today}</lastmod><changefreq>monthly</changefreq><priority>0.8</priority></url>' for note in notes)
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(entries) + '\n</urlset>\n'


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
    updated = replace_app(updated, static_home(notes))
    INDEX.write_text(updated, encoding="utf-8")
    for note in notes:
        course_dir = ROOT / "courses" / note["id"]
        course_dir.mkdir(parents=True, exist_ok=True)
        (course_dir / "index.html").write_text(generate_course_page(updated, note), encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n", encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(generate_sitemap(notes), encoding="utf-8")
    print(f"已更新 {len(notes)} 门课程，共 {sum(note['pages'] for note in notes)} 页，并生成独立详情页、robots.txt 和 sitemap.xml。")
    for note in notes:
        print(f"- {note['category']} | {note.get('semester') or '未设置学期'} | {note['title']} | courses/{note['id']}/ | {note['pages']} 页")


if __name__ == "__main__":
    main()
