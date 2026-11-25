"""Render the learning roadmap shared by the Markdown-based listening courses."""

import re


def read_roadmap(source, markdown):
    match = re.search(
        r"^## 学习路线｜([^\n]+)\n(.*?)(?=^## |\Z)", source, flags=re.M | re.S
    )
    if not match:
        raise ValueError("The course handbook needs a learning roadmap.")
    title, body = match.groups()
    parts = re.split(r"^### ([^\n]+)\n", body, flags=re.M)
    steps = [
        {"title": heading, "html": markdown.reset().convert(text)}
        for heading, text in zip(parts[1::2], parts[2::2])
    ]
    if not steps or not parts[0].strip():
        raise ValueError("The learning roadmap needs an overview and practice steps.")
    return {"title": title, "intro": markdown.reset().convert(parts[0]), "steps": steps}
