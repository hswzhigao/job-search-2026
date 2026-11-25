"""Render the podcast handout and cut the original MP3 at reviewed chapter boundaries."""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "java-ai-review" / "audio" / "java-study-podcast-acb328dda7a4.mp3"
AUDIO = ROOT / "audio"
sys.path.insert(0, str(ROOT.parent / "shared"))
from course_sections import read_roadmap


def duration(path):
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]))


def write_json(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def cue(chapter, index, start, end):
    return {"id": chapter["id"], "index": index, "label": chapter["title"], "start": start, "end": end}


def render(chapters):
    source = (ROOT / "handbook.md").read_text(encoding="utf-8")
    markdown_parts = re.split(r"^## (\d{2})｜([^\n]+)\n", source, flags=re.M)
    md = markdown.Markdown(extensions=["fenced_code", "tables"])
    md.preprocessors.deregister("html_block")
    md.inlinePatterns.deregister("html")
    lessons = [
        {"id": key, "title": title, "html": md.reset().convert(body)}
        for key, title, body in zip(markdown_parts[1::3], markdown_parts[2::3], markdown_parts[3::3])
    ]
    if [(item["id"], item["title"]) for item in lessons] != [
        (chapter["id"], chapter["title"]) for chapter in chapters
    ]:
        raise ValueError("Podcast handout headings do not match the chapter index.")
    for lesson, chapter in zip(lessons, chapters):
        lesson.update(start=chapter["start"], summary=chapter["summary"])
    return lessons, read_roadmap(source, md)


def build():
    chapters = json.loads((ROOT / "chapters.json").read_text(encoding="utf-8"))
    starts = [item["start"] for item in chapters]
    length = duration(SOURCE)
    if not starts or starts[0] != 0 or not all(a < b for a, b in zip(starts, starts[1:] + [length])):
        raise ValueError("Podcast chapter start times must span the original recording in order.")
    ids = [c["id"] for c in chapters]
    if ids != [f"{i:02}" for i in range(1, len(chapters) + 1)]:
        raise ValueError("Podcast chapter IDs must be unique ordered numbers.")
    lessons, roadmap = render(chapters)
    AUDIO.mkdir(exist_ok=True)
    original = f"../java-ai-review/audio/{SOURCE.name}"
    full = {"id": f"/java-ai-review/audio/{SOURCE.name}", "title": "Java 学习播客 · 原版",
            "src": original, "duration": length, "chapters": []}
    tracks = {"all": full}
    version = hashlib.sha256(SOURCE.read_bytes()).hexdigest()[:12]
    for index, (chapter, end) in enumerate(zip(chapters, starts[1:] + [length])):
        start = chapter["start"]
        key = chapter["id"]
        revision = hashlib.sha256(f"{version}|{start}|{end}".encode()).hexdigest()[:10]
        path = AUDIO / f"chapter-{key}-{revision}.mp3"
        if not path.exists():
            temp = path.with_suffix(".part.mp3")
            subprocess.run([
                "ffmpeg", "-v", "error", "-y", "-ss", str(start), "-i", str(SOURCE),
                "-t", str(end - start), "-map", "0:a:0", "-map_metadata", "-1", "-c:a", "copy",
                "-metadata", "title=" + chapter["title"], str(temp),
            ], check=True)
            temp.replace(path)
        clip_seconds = duration(path)
        if abs(clip_seconds - (end - start)) > .15:
            raise ValueError(f"Podcast clip {key} does not match its reviewed range.")
        full["chapters"].append(cue(chapter, index, start, end))
        tracks[key] = {"id": "java-podcast-" + revision, "title": chapter["title"],
                       "src": "audio/" + path.name, "duration": clip_seconds,
                       "chapters": [cue(chapter, 0, 0, clip_seconds)]}
    write_json(ROOT / "content.json", {"modules": lessons, "roadmap": roadmap})
    write_json(ROOT / "audio-manifest.json", tracks)
    print(f"Built {len(chapters)} reviewed chapters from {length:.1f} seconds of original audio.")


if __name__ == "__main__":
    build()
