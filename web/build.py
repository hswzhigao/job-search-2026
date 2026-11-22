#!/usr/bin/env python3
"""把 self-test/ 下的 Markdown 题库和讲解生成单文件网页 web/index.html。

用法：
    pip3 install markdown
    python3 web/build.py

改了题目或讲解后重新运行一次即可。题库内容嵌入 index.html；后台听学依赖 shared/ 资源和受保护的 /api/listen 服务。
本地可查看题库，完整听学需通过部署站点或带 API 代理的开发服务器访问。
"""
import json
import re
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))
from app.question_content import question_blocks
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
    ("08-定向求职必练.md", "targeted"),
]
# 面试准备类文档：网页 id、导航名称、仓库内路径
DOCS = [
    ("sprint", "7天面试准备与投递", "interview/2026-11-15/7天面试准备与投递.md"),
    ("mock", "三场定向模拟面试", "interview/2026-11-15/三场定向模拟面试.md"),
    ("prep", "面试准备清单", "interview/面试准备清单.md"),
    ("stories", "项目讲述稿", "interview/项目讲述.md"),
    ("behavior", "行为面与自我介绍", "interview/行为面.md"),
    ("schedule", "求职执行计划", "plan/求职计划.md"),
]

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
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    teaching_by_no = {n: teaching for n, _, _, teaching in question_blocks(text)}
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
                    {"n": int(m.group(1)), "q": md_inline(m.group(2).strip()), "points": points,
                     "teaching": teaching_by_no[int(m.group(1))]}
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


def parse_doc(doc_id: str, path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"^# .*\n", "", text, count=1)
    html = md(text)
    # 仓库内相对链接在网页里打不开，转成普通文字
    html = re.sub(r'<a href="(?!https?://)[^"]*">(.*?)</a>', r"<span class=\"ref\">\1</span>", html)
    counter = [0]

    def task(m):
        counter[0] += 1
        checked = "checked" if m.group(1).lower() == "x" else ""
        # The rewritten checklist must not inherit ticks from unrelated old items.
        task_prefix = f"{doc_id}-20261115" if doc_id == "prep" else doc_id
        return (f'<li class="task"><label><input type="checkbox" data-task="{task_prefix}-{counter[0]}" {checked}>'
                f"<span>{m.group(2)}")

    html = re.sub(r"<li>\s*(?:<p>)?\[([ xX])\]\s*(.*?)(?=</p>|</li>|<ul>|<ol>)", task, html, flags=re.S)
    html = re.sub(r'(<li class="task"><label>.*?<span>.*?)(</p>|</li>|<ul>|<ol>)',
                  lambda m: m.group(1) + "</span></label>" + m.group(2), html, flags=re.S)
    return html


def main() -> None:
    data = {"sets": [], "guides": {}, "docs": []}
    data["portal"] = []
    for folder, url, title, description in [
        ("yuezhi-20261116", "interview-yuezhi-20261116", "悦智 Agent 架构师", "2026-11-16 · 架构、RAG、工具调用与追问"),
        ("hushangayi-20261117", "interview-hushangayi-20261117", "沪上阿姨 Agent 面试", "2026-11-17 · 两份 JD、复盘必练与口语回答"),
        ("topease-20261118", "interview-topease-20261118", "特易资讯 AI 开发面试", "2026-11-18 · OA、数据中台与 AI 编程交付"),
        ("learning-agent-20261117", "learning-agent-20261117", "Agent 面试后专项学习", "2026-11-17 · 原理、例子、参考回答与练习"),
    ]:
        manifest = json.loads((ROOT / "web" / folder / "audio-manifest.json").read_text())
        content = json.loads((ROOT / "web" / folder / "content.json").read_text())
        titles = {x["id"]: x["title"] for x in content.get("modules", content.get("questions", []))}
        tracks = []
        for mode, track in manifest.items():
            tracks.append({"id": f"portal-{folder}-{mode}", "title": title + " · " + track.get("title", {"core":"核心必练", "full":"完整巩固", "sprint":"复盘必练"}.get(mode, mode)),
                "src": "/" + url + "/" + track["src"], "duration": track["duration"],
                "chapters": [{**c, "index": i, "label": titles.get(c["id"], title)} for i,c in enumerate(track["chapters"])]})
        data["portal"].append({"group": "专项学习" if folder.startswith("learning") else "面试专题", "title": title, "description": description, "url": "/"+url+"/", "tracks": tracks})
    data["portal"] += [
        {"group":"笔记与评估", "title":"技术名词笔记", "description":"MySQL 云端保存 · 多行编辑、搜索与连续听笔记", "url":"/tech-notes/", "reader":"notes"},
        {"group":"笔记与评估", "title":"工作方式适配评估", "description":"办公室研发、客户沟通与出差交付的适配分析", "url":"/web/work-fit.html", "reader":"html"},
        {"group":"笔记与评估", "title":"简历数据支撑看板", "description":"2026-11-11 历史数据口径与项目运行分析", "url":"/简历升级/简历数据支撑看板-2026-11-11.html", "reader":"html"},
        {"group":"简历资料", "title":"完整简历", "description":"2026-11-21 · 四页、五段经历、十个项目", "url":"/resume/2026-11-21/廖志高-完整简历-2026-11-21.pdf", "word":"/resume/2026-11-21/廖志高-完整简历-2026-11-21.docx", "text":(ROOT/"resume/2026-11-21/廖志高-完整简历-2026-11-21.md").read_text()},
    ]
    for filename, set_id in SETS:
        data["sets"].append(parse_set(SELF_TEST / filename, set_id))
    for st in data["sets"]:
        items = {}
        for section in st["sections"]:
            for q in section["questions"]:
                t = q.pop("teaching")
                if t["explanation"] or t["spoken"]:
                    items[q["n"]] = {"n": q["n"], "title": re.sub("<[^>]+>", "", q["q"]),
                        "group": section["name"],
                        "html": md(t["explanation"] + "\n\n#### 追问与边界\n\n" + t["followup"]),
                        "spoken": md(t["spoken"])}
        data["guides"][st["id"]] = {"intro": "<p>先自己回答，再查看讲解。口语稿用于练表达，项目事实按本人实际经历说明。</p>", "items": items, "extras": []}
    for doc_id, title, rel in DOCS:
        path = ROOT / rel
        if path.exists():
            data["docs"].append({"id": doc_id, "title": title, "html": parse_doc(doc_id, path)})
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__DATA__*/null", payload)
    OUTPUT.write_text(html, encoding="utf-8")
    total = sum(len(s["questions"]) for st in data["sets"] for s in st["sections"])
    print(f"已生成 {OUTPUT.relative_to(ROOT)}：{len(data['sets'])} 套题，共 {total} 题")


if __name__ == "__main__":
    main()
