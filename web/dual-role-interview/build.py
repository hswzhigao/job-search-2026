"""Build the Daguan interview handbook and one chaptered, background-playable audio file."""
import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import wave

BASE = Path(__file__).resolve().parent
HANDBOOK = BASE.parents[1] / "interview/2026-12-06/达观数据-二面备考手册.md"


TERM_LINKS = {
    "B01": (2, 3, 4, 20), "B02": (2, 4), "B03": (1, 19, 13),
    "B04": (5, 6, 7), "B05": (11, 12, 20), "B06": (7, 8, 9, 23),
    "B07": (11, 12, 13), "B08": (9, 10, 20), "B09": (20, 13),
    "B10": (13, 14, 21, 23), "B11": (11, 13, 20),
    "B12": (1, 5, 9, 10, 19), "B13": (4, 6, 7, 8),
    "B14": (2, 3, 4, 7, 9), "B15": (11, 12, 13, 20),
    "C01": (15, 16, 17, 18), "C02": (1, 15, 16), "C03": (16, 17),
    "C04": (17, 20), "C05": (2, 3, 4), "C06": (19, 23),
    "C07": (1, 15, 16, 22), "C08": (11, 17, 20), "C09": (4, 9, 21),
    "C10": (7, 9, 10), "C11": (9, 10, 22), "C12": (10, 18, 19),
    "C13": (8, 9, 10, 22), "C14": (6, 7, 8),
    "C15": (8, 10, 12), "C16": (4, 10, 21), "C17": (5, 14, 24),
    "C18": (5, 14, 24), "C19": (9, 14, 21), "C20": (11, 13, 20),
    "C21": (11, 12, 13), "C22": (13, 20), "C23": (1, 17, 19),
    "C24": (7, 13, 23), "A01": (17, 19, 20), "A02": (10, 15, 17),
    "A03": (15, 16, 18), "A04": (10, 18), "A05": (7, 8, 9, 18),
    "A06": (10, 18, 19), "A07": (13, 17, 20), "A08": (10, 18, 20),
}


def parse(text):
    sections, entries, intro = [], [], []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        heading, _, body = block.partition("\n")
        parts = re.split(r"^### ([A-Z]\d\d)｜([^\n]+)\n", body, flags=re.M)
        if len(parts) == 1:
            intro.append({"title": heading, "text": body.strip()})
            continue
        group = parts[1][0]
        sections.append({"id": heading, "label": heading, "group": group})
        for i in range(1, len(parts), 3):
            key, title, details = parts[i:i+3]
            rows = re.findall(r"^\*\*([^*]+)\*\*　(.+)$", details, flags=re.M)
            expected = {
                "S": ("口语稿", "追问与接法"),
                "G": ("是什么", "优缺点", "常见场景", "面试怎么说"),
            }.get(group, ("参考回答", "详细讲解", "可能追问"))
            if tuple(name for name, _ in rows) != expected or not all(value for _, value in rows):
                raise ValueError(f"Invalid sections in {key}")
            entries.append({"id": key, "title": title.strip(), "section": heading, "group": group, "sections": rows})
    counts = {g: sum(e["group"] == g for e in entries) for g in "ABCSG"}
    if counts != {"A": 8, "B": 16, "C": 24, "S": 15, "G": 24}:
        raise ValueError(f"Unexpected handbook coverage: {counts}")
    if len({e["id"] for e in entries}) != len(entries):
        raise ValueError("Duplicate chapter ID")
    for entry in entries:
        keys = TERM_LINKS.get(entry["id"], ())
        if any(f"G{key:02}" not in {e["id"] for e in entries} for key in keys):
            raise ValueError(f"Unknown term in {entry['id']}")
        entry["terms"] = [f"G{key:02}" for key in keys]
    return {"entries": entries, "sections": sections, "intro": intro, "counts": counts}


DIRECTOR_VOICE = "zh-CN-YunjianNeural"
DIRECTOR_RATE = "-9%"
DIRECTOR_PITCH = "-3Hz"
NARRATION_REVISIONS = {
    "system": "Tingting:198",
    "director": f"{DIRECTOR_VOICE}:{DIRECTOR_RATE}:{DIRECTOR_PITCH}:v1",
}
DIRECTOR_CUES = {
    "是什么": "先解释这个概念。",
    "优缺点": "再看它的好处和代价。",
    "常见场景": "实际项目中，常见的用法是这样的。",
    "面试怎么说": "面试里可以这样回答。",
    "参考回答": "面试时，可以这样说。",
    "详细讲解": "接下来，把关键点讲清楚。",
    "可能追问": "面试官可能会接着问。",
    "口语稿": "这一段可以这样介绍。",
    "追问与接法": "如果被追问，可以这样展开。",
}


async def synthesize_director(spoken, path):
    import edge_tts

    for attempt in range(4):
        try:
            await asyncio.wait_for(
                edge_tts.Communicate(spoken, DIRECTOR_VOICE, rate=DIRECTOR_RATE,
                                     pitch=DIRECTOR_PITCH).save(str(path)),
                timeout=55,
            )
            return
        except (OSError, RuntimeError, TimeoutError, edge_tts.exceptions.EdgeTTSException):
            if attempt == 3:
                raise
            await asyncio.sleep(2 ** attempt)


def speak(entry, cache, narration):
    title = entry["title"].rstrip("？。")
    spoken = title + "。\n" + "\n".join(
        (DIRECTOR_CUES[name] if narration == "director" else name + "。") + "\n" + re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
        for name, value in entry["sections"]
    )
    digest = hashlib.sha256((NARRATION_REVISIONS[narration] + spoken).encode()).hexdigest()[:16]
    target = cache / f'{entry["id"]}-{digest}.wav'
    if target.exists():
        return target
    with tempfile.TemporaryDirectory(dir=cache) as directory:
        temp = Path(directory)
        output = temp / "speech.wav"
        if narration == "director":
            source = temp / "speech.mp3"
            asyncio.run(synthesize_director(spoken, source))
            subprocess.run(["ffmpeg", "-v", "error", "-i", str(source), "-ar", "22050",
                            "-ac", "1", "-c:a", "pcm_s16le", str(output)], check=True)
        else:
            text = temp / "script.txt"
            text.write_text(spoken)
            source = temp / "speech.aiff"
            subprocess.run(["say", "-v", "Tingting", "-r", "198", "-f", str(text), "-o", str(source)], check=True)
            subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16", str(source), str(output)], check=True)
        output.replace(target)
    return target


def merge(data, clips, out, filename, narration):
    with tempfile.TemporaryDirectory() as directory:
        master = Path(directory) / "full.wav"
        frame_count = 0
        rate = 22050
        silence = b"\x00" * (rate // 2 * 2)
        with wave.open(str(master), "wb") as target:
            target.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            for entry, clip in zip(data["entries"], clips, strict=True):
                with wave.open(str(clip), "rb") as source:
                    if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (1, 2, rate):
                        raise ValueError(f"Unexpected format: {clip}")
                    entry["start"] = round(frame_count / rate, 3)
                    frames = source.getnframes()
                    target.writeframesraw(source.readframes(frames))
                    target.writeframesraw(silence)
                    frame_count += frames + len(silence) // 2
        temp = out / "study.new.m4a"
        if narration == "director":
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(master), "-c:a", "aac",
                            "-b:a", "48000", "-movflags", "+faststart", str(temp)], check=True)
        else:
            subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "40000", str(master), str(temp)], check=True)
        temp.replace(out / filename)
    return round(frame_count / rate, 3)


def build(output, cache, handbook, narration, with_audio=True):
    output.mkdir(parents=True, exist_ok=True)
    source = handbook.read_text()
    data = parse(source)
    (output / "handbook.md").write_text(source)
    for asset in ("index.html", "study.css", "study.js", "ask.js"):
        file = BASE / asset
        if file.exists():
            shutil.copyfile(file, output / asset)
    shutil.copyfile(BASE.parent / "shared/academy.css", output / "academy.css")
    if with_audio:
        cache.mkdir(parents=True, exist_ok=True)
        revision = hashlib.sha256((NARRATION_REVISIONS[narration] + source).encode()).hexdigest()[:12]
        filename = f"study-{revision}.m4a" if narration == "director" else "study.m4a"
        with ThreadPoolExecutor(max_workers=6 if narration == "director" else 3) as pool:
            clips = list(pool.map(lambda entry: speak(entry, cache, narration), data["entries"]))
        data["audio"] = {
            "src": f"{filename}?v={revision}",
            "revision": revision,
            "duration": merge(data, clips, output, filename, narration),
        }
    (output / "content.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(f'{len(data["entries"])} chapters built. Audio seconds: {data.get("audio", {}).get("duration", 0)}')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--handbook", type=Path, default=HANDBOOK)
    parser.add_argument("--narration", choices=NARRATION_REVISIONS, default="system")
    parser.add_argument("--text-only", action="store_true")
    args = parser.parse_args()
    build(args.output, args.cache, args.handbook, args.narration, with_audio=not args.text_only)
