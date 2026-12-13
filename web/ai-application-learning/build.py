"""Generate the private course from the existing AI application question bank."""

import argparse
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web"))
from build import md, parse_set


def page():
    questions = parse_set(ROOT / "self-test" / "04-AI应用.md", "ai")
    sections = []
    for section in questions["sections"]:
        cards = []
        for question in section["questions"]:
            teaching = question["teaching"]
            cards.append(f'''<article class="ai-question" id="q-{question["n"]}">
  <h3>{question["n"]}. {question["q"]}</h3>
  <button type="button" data-listen="question">▶ 播放题目</button>
  <details>
    <summary>展开详细讲解、口语回答与追问</summary>
    <div data-part="explanation"><h4>详细讲解</h4>{md(teaching["explanation"])}</div>
    <button type="button" data-listen="explanation">▶ 播放讲解</button>
    <div data-part="spoken"><h4>口语回答</h4>{md(teaching["spoken"])}</div>
    <button type="button" data-listen="spoken">▶ 播放口语回答</button>
    <div data-part="followup"><h4>追问与边界</h4>{md(teaching["followup"])}</div>
    <button type="button" data-listen="followup">▶ 播放追问</button>
  </details>
</article>''')
        sections.append(f'<section><h2>{escape(section["name"])}</h2>{"".join(cards)}</section>')
    return (Path(__file__).with_name("template.html").read_text(encoding="utf-8")
            .replace("<!-- QUESTIONS -->", "\n".join(sections)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    args.output.write_text(page(), encoding="utf-8")
