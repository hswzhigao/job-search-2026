#!/usr/bin/env python3
"""Apply the shared theme to a deployed site snapshot or the source pages."""
import argparse
import re
from pathlib import Path

THEME = Path(__file__).resolve().parent
WEB = THEME.parent
STYLESHEET = WEB / "shared/academy.css"
PUBLIC_STYLESHEET = "daguan-second-round/academy.css"

PAGES = {
    "index.html": "home",
    "web/index.html": "home",
    "web/template.html": "home",
    "web/work-fit.html": "work",
    "daguan-second-round/index.html": "daguan",
    "fde-engineering/index.html": "course",
    "fde-review/index.html": "bank",
    "interview-hushangayi-20261117/index.html": "legacy",
    "interview-topease-20261118/index.html": "topease",
    "interview-yuezhi-20261116/index.html": "legacy",
    "java-ai-review/index.html": "bank",
    "java-podcast/index.html": "course",
    "learning-agent-20261117/index.html": "agent",
    "mock-interview/index.html": "tools",
    "tech-notes/index.html": "notes",
    "简历升级/简历数据支撑看板-2026-11-11.html": "dashboard",
}
NAVIGATION = [
    ("home", "/", "学习首页"),
    ("agent", "/ai-agent-sprint/", "Agent 七天训练"),
    ("java", "/java-learning/", "Java 研修"),
    ("tools", "/mock-interview/", "模拟面试"),
    ("notes", "/tech-notes/", "技术笔记"),
    ("account", "/account/", "账号"),
]


def navigation(active):
    links = []
    for section, url, label in NAVIGATION:
        current = ' aria-current="page"' if active == section else ""
        links.append(f'<a href="{url}"{current}>{label}</a>')
    return (
        '\n<div class="academy-bar"><div class="academy-bar-inner">'
        '<a class="academy-brand" href="/">'
        '<span class="academy-brand-mark" aria-hidden="true">习</span>面试学习中心</a>'
        '<nav class="academy-links" aria-label="全站导航">'
        + "".join(links)
        + '</nav></div></div>\n'
    )


def decorate(markup, route, family, hero):
    if '<div class="academy-bar">' in markup:
        return markup
    stylesheet = PUBLIC_STYLESHEET if family == "daguan" else "shared/academy.css"
    active = "java" if route.startswith(("java-ai-review/", "java-podcast/")) else family

    def decorate_body(match):
        attrs = match.group(1)
        classes = f"academy academy-{family}"
        if re.search(r'\bclass\s*=', attrs):
            attrs = re.sub(
                r'(\bclass\s*=\s*["\'])',
                lambda attr: attr.group(1) + classes + " ",
                attrs,
                count=1,
            )
        else:
            attrs += f' class="{classes}"'
        return f"<body{attrs}>" + navigation(active)

    markup, bodies = re.subn(r"<body\b([^>]*)>", decorate_body, markup, count=1, flags=re.I)
    markup, heads = re.subn(
        r"</head>",
        f'<link rel="stylesheet" href="/{stylesheet}">\n</head>',
        markup, count=1, flags=re.I,
    )
    if bodies != 1 or heads != 1:
        raise ValueError(f"Missing HTML document structure: {route}")

    if family == "home":
        progress = (THEME / "progress.js").read_text(encoding="utf-8")
        markup = markup.replace("function renderOverview()", progress + "\nfunction renderOverview()", 1)
        overview = markup.index("function renderOverview()")
        start = markup.index("<h1>总览</h1>", overview)
        stop = markup.index("${renderPortal()}", start)
        markup = markup[:start] + hero.rstrip() + "\n    " + markup[stop:]

        start = markup.index('<table class="summary">', overview)
        stop = markup.index("</table>", start) + len("</table>")
        markup = markup[:start] + '<div class="summary-scroll">' + markup[start:stop] + '</div>' + markup[stop:]
    return markup


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def source_path(route):
    if route == "index.html":
        return WEB / "index.html"
    if route.startswith("web/") or route.startswith("简历升级/"):
        return WEB.parent / route
    if route.startswith("interview-"):
        return WEB / route.removeprefix("interview-")
    if route.startswith("daguan-second-round/"):
        return WEB / "dual-role-interview/index.html"
    return WEB / route


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?")
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--repository", action="store_true")
    args = parser.parse_args()
    if args.repository == bool(args.source and args.output):
        parser.error("Use --repository or provide both the source and output directories.")

    hero = (THEME / "hero.html").read_text(encoding="utf-8")
    for route, family in PAGES.items():
        origin = source_path(route) if args.repository else args.source / route
        if args.repository and (route == "index.html" or not origin.exists()):
            continue
        target = origin if args.repository else args.output / route
        write(target, decorate(origin.read_text(encoding="utf-8"), route, family, hero))

    if not args.repository:
        css = STYLESHEET.read_text(encoding="utf-8")
        for route in ("shared/academy.css", PUBLIC_STYLESHEET):
            write(args.output / route, css)


if __name__ == "__main__":
    main()
