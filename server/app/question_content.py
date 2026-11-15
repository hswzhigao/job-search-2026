"""Parse teaching sections without changing a question's set code or number."""
import re

QUESTION_RE = re.compile(r"^- \[[ xX]\] (\d+)\.\s*(.+)$", re.M)
DETAILS_RE = re.compile(r"<details><summary>.*?</summary>(.*?)</details>", re.S)


def teaching_sections(body: str) -> dict[str, str]:
    parts = re.split(r"^#### (详细讲解|口语回答|追问与边界)\s*$", body, flags=re.M)
    result = {"explanation": "", "spoken": "", "followup": ""}
    names = {"详细讲解": "explanation", "口语回答": "spoken", "追问与边界": "followup"}
    for index in range(1, len(parts), 2):
        result[names[parts[index]]] = parts[index + 1].strip()
    return result


def question_blocks(text: str):
    matches = list(QUESTION_RE.finditer(text))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[match.end():end]
        body = re.split(r"^## ", body, maxsplit=1, flags=re.M)[0]
        details = DETAILS_RE.search(body)
        yield int(match[1]), match[2].strip(), details[1].strip() if details else "", teaching_sections(body)


def reference_markdown(points: str, teaching: dict) -> str:
    labels = [("详细讲解", "explanation"), ("口语回答", "spoken"), ("追问与边界", "followup")]
    return points + "".join(f"\n\n#### {label}\n\n{teaching[key]}" for label, key in labels if teaching[key])
