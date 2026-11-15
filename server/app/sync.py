import hashlib
import re
from pathlib import Path

import markdown

from .models import Question, QuestionSet
from .question_content import question_blocks, reference_markdown

QUESTION_RE = re.compile(r"^- \[[ xX]\] (\d+)\.\s*(.+)$")
DETAILS_RE = re.compile(r"<details><summary>.*?</summary>(.*?)</details>", re.S)

SETS = [
    ("01-Java核心.md", "java", "Java 核心"),
    ("02-中间件与数据库.md", "middleware", "中间件与数据库"),
    ("03-系统设计.md", "design", "系统设计"),
    ("04-AI应用.md", "ai", "AI 应用"),
    ("05-Go与全栈.md", "go", "Go 与全栈"),
    ("06-项目深挖.md", "projects", "项目深挖"),
    ("07-线上排查与场景题.md", "scenarios", "线上排查与场景题"),
    ("08-定向求职必练.md", "targeted", "定向求职必练"),
]


def parse_set(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    content = {n: reference_markdown(points, teaching) for n, _, points, teaching in question_blocks(text)}
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), path.stem)
    title = re.sub(r"^自测 \d+：", "", title)
    sections, i = [], 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("## "):
            name = line[3:].strip()
            if name != "结果":
                sections.append({"name": name, "questions": []})
            i += 1
            continue
        m = QUESTION_RE.match(line)
        if m:
            if not sections:
                sections.append({"name": "", "questions": []})
            points_md = content[int(m.group(1))]
            if i + 1 < len(lines):
                d = DETAILS_RE.search(lines[i + 1])
                if d:
                    i += 1
            sections[-1]["questions"].append(
                {"n": int(m.group(1)), "title": m.group(2).strip(), "points_md": points_md}
            )
        i += 1
    return {"title": title, "sections": sections}


def sync_all(sync_dir: str, db) -> dict:
    root = Path(sync_dir)
    stats = {"added": 0, "updated": 0, "disabled": 0}
    for filename, code, name in SETS:
        path = root / filename
        if not path.exists():
            continue
        parsed = parse_set(path)
        qs = db.query(QuestionSet).filter_by(code=code).one_or_none()
        if qs is None:
            qs = QuestionSet(code=code, name=name, source_file=filename)
            db.add(qs)
            db.flush()
        seen: set[int] = set()
        for sec in parsed["sections"]:
            for q in sec["questions"]:
                seen.add(q["n"])
                content_hash = hashlib.sha256(
                    f"{sec['name']}|{q['title']}|{q['points_md']}".encode()
                ).hexdigest()
                row = db.query(Question).filter_by(set_id=qs.id, order_no=q["n"]).one_or_none()
                if row is None:
                    row = Question(set_id=qs.id, order_no=q["n"], is_custom=False)
                    db.add(row)
                    stats["added"] += 1
                elif row.content_hash == content_hash and row.active:
                    continue
                else:
                    stats["updated"] += 1
                row.section = sec["name"]
                row.title = q["title"]
                row.points_md = q["points_md"]
                row.points_html = (
                    markdown.markdown(q["points_md"], extensions=["tables"]) if q["points_md"] else ""
                )
                row.content_hash = content_hash
                row.active = True
        for row in (
            db.query(Question)
            .filter(Question.set_id == qs.id, Question.is_custom.is_(False), Question.active.is_(True))
            .all()
        ):
            if row.order_no not in seen:
                row.active = False
                stats["disabled"] += 1
    db.commit()
    return stats
