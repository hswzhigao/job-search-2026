#!/usr/bin/env python3
"""把 定向版/*.md 转成 officecli batch JSON，生成排版过的 .docx。"""
import json
import re
import subprocess
import sys
from pathlib import Path

SRC = Path("/Users/chigo.liao/Documents/chigo/job-search-2026/resume/定向版")
JOBS = [
    ("精简版-AI-Agent-FDE版.md", "廖志高-AI-Agent-FDE版.docx"),
    ("精简版-Java后端-IoT版.md", "廖志高-Java后端-IoT版.docx"),
    ("精简版-AI赋能版.md", "廖志高-AI赋能版.docx"),
]


def md_to_items(md: str, out: Path):
    items = []
    # 文档默认字体
    items.append({"command": "set", "path": "/",
                  "props": {"docDefaults.font": "Microsoft YaHei", "docDefaults.fontSize": "10.5pt"}})
    bold_jobs = []  # (para_path, segment)
    p_idx = 0

    def add_para(text, style=None):
        nonlocal p_idx
        p_idx += 1
        clean = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
        props = {"text": clean}
        if style:
            props["style"] = style
        items.append({"command": "add", "path": "/body", "type": "paragraph", "props": props})
        return f"/body/p[{p_idx}]"

    def add_bold_jobs(para_path, text):
        for seg in re.findall(r"\*\*(.+?)\*\*", text):
            if seg.strip():
                bold_jobs.append((para_path, seg))

    for raw in md.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith("# "):
            path = add_para(line[2:].strip(), "Heading1")
        elif line.startswith("### "):
            path = add_para(line[4:].strip(), "Heading3")
        elif line.startswith("## "):
            path = add_para(line[3:].strip(), "Heading2")
        elif line.startswith("- "):
            text = "• " + line[2:].strip()
            path = add_para(text)
            add_bold_jobs(path, text)
        else:
            text = line.strip()
            path = add_para(text)
            add_bold_jobs(path, text)

    for para_path, seg in bold_jobs:
        items.append({"command": "set", "path": para_path,
                      "props": {"find": seg, "bold": "true"}})
    return items


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"  !! {cmd[:3]} failed: {r.stderr.strip()[:300]}")
    return r


for src_name, out_name in JOBS:
    src, out = SRC / src_name, SRC / out_name
    if out.exists():
        out.unlink()
    run(["officecli", "create", str(out)])
    items = md_to_items(src.read_text(encoding="utf-8"), out)
    r = subprocess.run(["officecli", "batch", str(out), "--json"],
                       input=json.dumps(items, ensure_ascii=False), capture_output=True, text=True)
    ok = r.returncode == 0
    try:
        data = json.loads(r.stdout)
        failed = sum(1 for it in data.get("data", {}).get("Results", []) if it.get("error"))
    except Exception:
        failed = "?"
    print(f"{out_name}: batch ok={ok} failed_items={failed}")
    run(["officecli", "validate", str(out)])
print("DONE")
