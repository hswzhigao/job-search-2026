#!/usr/bin/env python3
"""把 self-test/ 下的 Markdown 题库和讲解生成单文件网页 web/index.html。

用法：
    pip3 install markdown
    python3 web/build.py

改了题目或讲解后重新运行一次即可。生成的 index.html 不依赖任何外部文件，
可以直接用浏览器打开，或者放到任意静态服务器（如 nginx）上。
"""
import json
import re
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
SELF_TEST = ROOT / "self-test"
TEMPLATE = Path(__file__).resolve().parent / "template.html"
OUTPUT = Path(__file__).resolve().parent / "index.html"

# 题库文件 -> 网页里的 id（只能用字母、数字、连字符）
SETS = [
    ("01-Java核心.md", "java"),
    ("02-中间件与数据库.md", "middleware"),
    ("03-系统设计.md", "design"),
    ("04-AI应用.md", "ai"),
    ("05-Go与全栈.md", "go"),
    ("06-项目深挖.md", "projects"),
    ("07-线上排查与场景题.md", "scenarios"),
]
GUIDES = {"ai": "04-AI应用-讲解.md"}

QUESTION_RE = re.compile(r"^- \[[ xX]\] (\d+)\.\s*(.+)$")
DETAILS_RE = re.compile(r"<details><summary>.*?</summary>(.*?)</details>", re.S)


def md(text: str) -> str:
    return markdown.markdown(text, extensions=["tables"])


def md_inline(text: str) -> str:
    html = md(text).strip()
    if html.startswith("<p>") and html.endswith("</p>") and html.count("<p>") == 1:
        html = html[3:-4]
    return html


def parse_set(path: Path, set_id: str) -> dict:
    lines = path.read_text(encoding="utf-8").splitlines()
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), path.stem)
    title = re.sub(r"^自测 \d+：", "", title)
    sections, current = [], None
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("## "):
            name = line[3:].strip()
            current = None if name == "结果" else {"name": name, "questions": []}
            if current:
                sections.append(current)
        else:
            m = QUESTION_RE.match(line)
            if m:
                if current is None:
                    current = {"name": "", "questions": []}
                    sections.append(current)
                points = ""
                if i + 1 < len(lines):
                    d = DETAILS_RE.search(lines[i + 1])
                    if d:
                        points = md_inline(d.group(1).strip())
                        i += 1
                current["questions"].append(
                    {"n": int(m.group(1)), "q": md_inline(m.group(2).strip()), "points": points}
                )
        i += 1
    return {"id": set_id, "title": title, "sections": [s for s in sections if s["questions"]]}


def parse_guide(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"^(## .+|### .+)$", text, flags=re.M)
    intro = parts[0]
    intro = re.sub(r"^# .*\n", "", intro, count=1)
    groups, items = [], {}
    current_group = ""
    for k in range(1, len(parts), 2):
        header, body = parts[k], parts[k + 1]
        body = re.sub(r"\n---\s*\n?$", "\n", body.rstrip() + "\n")
        if header.startswith("### "):
            heading = header[4:].strip()
            m = re.match(r"(\d+)\.\s*(.+)", heading)
            if m:
                n = int(m.group(1))
                items[n] = {"n": n, "title": m.group(2), "group": current_group, "html": md(body)}
                continue
            groups.append({"name": heading, "html": md(body)})
        else:
            current_group = header[3:].strip()
            if body.strip() and not body.strip().startswith("###"):
                groups.append({"name": current_group, "html": md(body)})
    return {"intro": md(intro), "items": items, "extras": groups}


def main() -> None:
    data = {"sets": [], "guides": {}}
    for filename, set_id in SETS:
        data["sets"].append(parse_set(SELF_TEST / filename, set_id))
    for set_id, filename in GUIDES.items():
        data["guides"][set_id] = parse_guide(SELF_TEST / filename)
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__DATA__*/null", payload)
    OUTPUT.write_text(html, encoding="utf-8")
    total = sum(len(s["questions"]) for st in data["sets"] for s in st["sections"])
    print(f"已生成 {OUTPUT.relative_to(ROOT)}：{len(data['sets'])} 套题，共 {total} 题")


if __name__ == "__main__":
    main()
