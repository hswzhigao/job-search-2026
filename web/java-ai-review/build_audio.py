"""Generate one continuous MP3 for the bank and for each of its modules."""

import asyncio
import argparse
import hashlib
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent
VOICE = "zh-CN-YunxiNeural"
RATE = "+10%"


def script(q):
    if "module_id" in q:
        parts = [q["id"] + "，" + q["question"]] + [
            label + "。" + q[key]
            for label, key in [
                ("考察点", "focus"), ("参考回答", "reference_answer"), ("易错点", "pitfalls"),
                ("可能追问", "follow_up"), ("可关联的既有经历", "project_anchor"),
            ]
        ]
    else:
        parts = [
            q["id"] + "，" + q["title"],
            "面试题。" + q["question"],
            "当时回答要点。" + q["user_answer"],
            "核心答案。" + q["correct"],
            "容易踩坑。" + q["pitfalls"],
            "自测题。" + q["review"],
        ]
    return "\n".join(re.sub(r"`([^`]+)`|\*\*([^*]+)\*\*", lambda match: match[1] or match[2], part) for part in parts)


async def prepare(question, limit, audio, text=None):
    text = script(question) if text is None else text
    digest = hashlib.sha256(f"{VOICE}|{RATE}|{text}".encode()).hexdigest()[:12]
    path = audio / "chunks" / f"{question['id']}-{digest}.mp3"
    if not path.exists():
        async with limit:
            temp = path.with_suffix(".part")
            for attempt in range(3):
                try:
                    await asyncio.wait_for(edge_tts.Communicate(text, VOICE, rate=RATE).save(temp), timeout=50)
                    temp.replace(path)
                    break
                except Exception:
                    temp.unlink(missing_ok=True)
                    if attempt == 2:
                        raise
                    await asyncio.sleep(2 * (attempt + 1))
            print(f"Prepared {question['id']}", flush=True)
    return question, path, duration(path)


def duration(path):
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]))


def mix(key, title, entries, audio):
    revision = hashlib.sha256("\n".join(path.name for _, path, _ in entries).encode()).hexdigest()[:12]
    name = f"{key}-{revision}.mp3"
    target = audio / name
    if not target.exists():
        listing = audio / f"{key}.txt"
        listing.write_text("".join(f"file 'chunks/{path.name}'\n" for _, path, _ in entries))
        temp = audio / f"{key}.part.mp3"
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "1",
            "-i", str(listing), "-c:a", "copy", "-metadata", "title=" + title, str(temp),
        ], check=True)
        temp.replace(target)
        listing.unlink()
    chapters = []
    position = 0.0
    for index, (q, _, length) in enumerate(entries):
        chapters.append({
            "id": q["id"], "index": index, "label": q["id"] + " · " + q.get("title", q["question"]),
            "start": round(position, 3), "end": round(position + length, 3),
        })
        position += length
    seconds = duration(target)
    chapters[-1]["end"] = seconds
    return {"id": audio.parent.name + "-" + key + "-" + revision, "title": title, "src": "audio/" + name,
            "duration": seconds, "chapters": chapters}


async def main(root, title):
    data = json.loads((root / "questions.json").read_text())
    audio = root / "audio"
    (audio / "chunks").mkdir(parents=True, exist_ok=True)
    limit = asyncio.Semaphore(5)
    entries = await asyncio.gather(*(prepare(q, limit, audio) for q in data["questions"]))
    groups = defaultdict(list)
    for entry in entries:
        q = entry[0]
        groups[q.get("module_id") or q["id"].split("-")[0]].append(entry)
    tracks = {"all": mix("all", title, entries, audio)}
    for key, group in groups.items():
        q = group[0][0]
        label = q["module"] if "module" in q else q["section"].split("｜", 1)[1]
        tracks[key] = mix(key.lower(), label, group, audio)
    temp = root / "audio-manifest.tmp"
    temp.write_text(json.dumps(tracks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(root / "audio-manifest.json")
    print("Built", len(tracks), "tracks", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fde", action="store_true", help="build the FDE review audio")
    fde = parser.parse_args().fde
    asyncio.run(main(ROOT.parent / "fde-review" if fde else ROOT,
                     "FDE 专项模拟面试 · 完整复习" if fde else "Java 全栈 + AI · 完整复习"))
