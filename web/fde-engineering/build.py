"""Render the FDE handbook for the site and prebuild its continuous audio."""

import asyncio
import json
import re
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
AUDIO = ROOT / "audio"
ANSWER_TITLE = "做一个 Agent，涉及哪些工程？"
SAMPLE_TITLE = "一选招聘初筛口述示范"
LAYERS = ["数据工程", "模型工程", "Agent 应用工程", "评测工程", "交付与运维"]
sys.path.insert(0, str(ROOT.parent / "java-ai-review"))
sys.path.insert(0, str(ROOT.parent / "shared"))
from build_audio import mix, prepare
from course_sections import read_roadmap


def spoken_clip(key, title, markdown_text):
    text = re.sub(r"\[[^\]]+\]\([^)]+\)", "", markdown_text).strip()
    text = text.replace("**", "").replace("`", "").replace("｜", "，")
    return ({"id": key, "title": title, "question": title},
            title.replace("｜", "，") + "。\n" + text)


def opening_clips(key, title, sections):
    return [
        spoken_clip(key, title, sections[0]),
        *(spoken_clip(f"{key}-{index}", heading, body)
          for index, (heading, body) in enumerate(zip(sections[1::2], sections[2::2]), 1)),
    ]


def read_handbook():
    md = markdown.Markdown(extensions=["fenced_code", "tables"])
    md.preprocessors.deregister("html_block")
    md.inlinePatterns.deregister("html")
    raw = (ROOT / "handbook.md").read_text(encoding="utf-8")
    blocks = re.split(r"^## ([^\n]+)\n", raw, flags=re.M)
    modules = []
    clips = {}
    plan = ""
    answer = {}
    sample = ""
    opening = []
    for heading, body in zip(blocks[1::2], blocks[2::2]):
        number, sep, title = heading.partition("｜")
        if number == "学习路线" and sep:
            opening.extend(opening_clips("roadmap", title, re.split(r"^### ([^\n]+)\n", body, flags=re.M)))
        elif heading == ANSWER_TITLE:
            framework, _, sample = body.partition(f"\n### {SAMPLE_TITLE}\n")
            parts = re.split(r"^### ([^\n]+)\n", framework, flags=re.M)
            layers = [{"title": label, "html": md.reset().convert(text)}
                      for label, text in zip(parts[1::2], parts[2::2])]
            if [layer["title"].partition("｜")[0] for layer in layers] != LAYERS:
                raise ValueError("The interview answer needs the five ordered engineering layers.")
            answer = {"title": heading, "framework": md.reset().convert(parts[0]),
                      "layers": layers, "sampleTitle": SAMPLE_TITLE, "sample": md.reset().convert(sample)}
            opening.extend(opening_clips("agent-engineering", heading, parts))
            opening.append(({"id": "sample-answer", "title": SAMPLE_TITLE, "question": ANSWER_TITLE},
                            SAMPLE_TITLE + "。\n" + sample.strip()))
        elif heading == "七天训练计划":
            plan = md.reset().convert(body)
        elif sep and re.fullmatch(r"\d{2}", number):
            modules.append({"id": number, "title": title, "html": md.reset().convert(body)})
            subheads = re.split(r"^### ([^\n]+)\n", body, flags=re.M)
            clip_list = []
            for subtitle, spoken in zip(subheads[1::2], subheads[2::2]):
                prefix, divider, label = subtitle.partition("｜")
                if not divider or not prefix.startswith(("听学 ", "口述自测")):
                    continue
                display = title + " · " + label
                introduction = title + "。" if not clip_list else ""
                if prefix == "口述自测":
                    introduction += "口述自测。"
                track = introduction + label + "。\n" + spoken.strip()
                meta = {"id": number + "-" + str(len(clip_list) + 1), "title": display, "question": label}
                clip_list.append((meta, track))
            if len(clip_list) != 3 or any(len(text) > 1800 for _, text in clip_list):
                raise ValueError(f"Invalid spoken sections in module {number}")
            clips[number] = clip_list
    expected = [f"{i:02}" for i in range(1, 8)]
    if [module["id"] for module in modules] != expected or not plan or not sample.strip() or not opening:
        raise ValueError("The handbook needs a sample answer, seven ordered modules and a practice plan.")
    data = {"modules": modules, "plan": plan, "interviewAnswer": answer,
            "roadmap": read_roadmap(raw, md)}
    (ROOT / "content.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return modules, opening + [item for clip_list in clips.values() for item in clip_list]


async def build():
    modules, clips = read_handbook()
    (AUDIO / "chunks").mkdir(parents=True, exist_ok=True)
    limit = asyncio.Semaphore(5)
    entries = await asyncio.gather(*(
        prepare(meta, limit, AUDIO, text=spoken)
        for meta, spoken in clips
    ))
    tracks = {"all": mix("all", "FDE 面试专项听学 · 完整课程", entries, AUDIO)}
    sample_entry = next(entry for entry in entries if entry[0]["id"] == "sample-answer")
    tracks["sample-answer"] = mix("sample-answer", SAMPLE_TITLE, [sample_entry], AUDIO)
    for module in modules:
        number = module["id"]
        items = [entry for entry in entries if entry[0]["id"].startswith(number + "-")]
        tracks[number] = mix("lesson-" + number, module["title"], items, AUDIO)
    temp = ROOT / "audio-manifest.tmp"
    temp.write_text(json.dumps(tracks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(ROOT / "audio-manifest.json")
    print(f"Built {len(tracks)} tracks with {len(entries)} chapters in the full course.")


if __name__ == "__main__":
    asyncio.run(build())
