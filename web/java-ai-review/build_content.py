"""Check the two supplied sources agree and render the study appendices."""

import argparse
import json
import re
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
FIELDS = {
    "优先级": "priority", "难度": "difficulty", "面试题": "question",
    "当时回答要点": "user_answer", "核心答案": "correct", "容易踩坑": "pitfalls", "自测题": "review",
}


def render_markdown():
    md = markdown.Markdown(extensions=["fenced_code", "tables", "codehilite"])
    md.preprocessors.deregister("html_block")
    md.inlinePatterns.deregister("html")
    return md


def build_java(source, bank, md):
    blocks = re.split(r"^## (\d{2})｜([^\n]+)\n", source, flags=re.M)
    questions = []
    appendices = []
    for section, heading, content in zip(blocks[1::3], blocks[2::3], blocks[3::3]):
        if 1 <= int(section) <= 7:
            cards = re.split(r"^### \[([A-Z]+-\d+)\] ([^\n]+)\n", content, flags=re.M)
            for q_id, title, body in zip(cards[1::3], cards[2::3], cards[3::3]):
                fields = dict(re.findall(r"(?:^- |；)\*\*([^\n]+?)\*\*：(.+?)(?=；\*\*难度\*\*：|$)", body, re.M))
                questions.append({
                    "id": q_id, "title": title, "section": f"{section}｜{heading}",
                    **{key: fields[label] for label, key in FIELDS.items()},
                })
        elif section in {"08", "10", "11"}:
            body = re.sub(r"\n---\s*\Z", "", content)
            appendices.append({"id": section, "title": heading, "html": md.reset().convert(body)})
    if questions != bank["questions"] or len({q["id"] for q in questions}) != len(questions):
        raise ValueError("Markdown 与 JSON 的题目、字段或顺序不一致")
    return appendices


def build_fde(source, bank, md):
    fields = {
        "考察点": "focus", "参考回答": "reference_answer", "易错点": "pitfalls",
        "面试官可能追问": "follow_up", "可关联的既有经历": "project_anchor",
    }
    appendix_titles = {
        "一页速览：FDE面试的六条主线": "overview",
        "面试评分维度（建议，非昨日真实评分）": "rubric",
        "建议的7天复习顺序": "week",
        "可用于真实FDE面试的素材整理（待用户自行核实）": "examples",
    }
    blocks = re.split(r"^## ([^\n]+)\n", source, flags=re.M)
    questions = []
    modules = []
    appendices = []
    for heading, content in zip(blocks[1::2], blocks[2::2]):
        module_id, separator, module = heading.partition("｜")
        if separator and re.fullmatch(r"M\d+", module_id):
            cards = re.split(r"^### (FDE\d+)｜([^\n]+)\n", content, flags=re.M)
            for q_id, question, body in zip(cards[1::3], cards[2::3], cards[3::3]):
                body = re.sub(r"\n---\s*\Z", "", body)
                parts = re.split(r"^\*\*([^\n]+?)：\*\*", body, flags=re.M)
                values = dict(zip(parts[1::2], (value.strip() for value in parts[2::2])))
                questions.append({
                    "id": q_id, "module_id": module_id, "module": module, "question": question,
                    **{key: values[label] for label, key in fields.items()},
                })
            modules.append({"id": module_id, "name": module, "question_count": len(cards[1::3])})
        elif heading in appendix_titles:
            body = re.split(r"\n---\s*\n", content, maxsplit=1)[0]
            appendices.append({"id": appendix_titles[heading], "title": heading, "html": md.reset().convert(body)})
    expected = [{k: q[k] for k in ("id", "module_id", "module", "question", *fields.values())}
                for q in bank["questions"]]
    authored = all(
        q["source"] == "newly_authored_practice" and q["is_original_question"] is False
        and q["user_original_answer"] is None and q["original_score"] is None
        for q in bank["questions"]
    )
    if (questions != expected or modules != bank["modules"] or len(questions) != bank["total_questions"]
            or len({q["id"] for q in questions}) != len(questions) or not authored):
        raise ValueError("FDE 手册与 JSON 的题目、来源或分组不一致")
    return appendices


def build(fde=False):
    root = ROOT.parent / "fde-review" if fde else ROOT
    source = (root / "review.md").read_text(encoding="utf-8")
    bank = json.loads((root / "questions.json").read_text(encoding="utf-8"))
    appendices = (build_fde if fde else build_java)(source, bank, render_markdown())
    (root / "materials.json").write_text(
        json.dumps(appendices, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Verified {len(bank['questions'])} questions and rendered {len(appendices)} study appendices.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fde", action="store_true", help="verify and render the FDE review handout")
    build(parser.parse_args().fde)
