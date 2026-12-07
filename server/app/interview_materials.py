"""Extract interview material in a temporary workspace with bounded input and execution."""

import re
import subprocess
import tempfile
import time
from pathlib import Path

from fastapi import HTTPException

MAX_UPLOAD = 10 * 1024 * 1024
MAX_PAGES = 8
MAX_TEXT = 30000
IMAGE_TYPES = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}


def material_extension(content_type, prefix):
    if content_type == "application/pdf" and prefix.startswith(b"%PDF-"):
        return "pdf"
    if content_type == "image/png" and prefix.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if content_type == "image/jpeg" and prefix.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if content_type == "image/webp" and prefix.startswith(b"RIFF") and prefix[8:12] == b"WEBP":
        return "webp"
    raise HTTPException(415, "请选择有效的 PDF、PNG、JPEG 或 WebP 文件。")


def extract_material(data, content_type):
    return check_extracted("\n\n".join(filter(None, extract_pages(data, content_type))))


def extract_pages(data, content_type):
    extension = material_extension(content_type, data[:12])
    deadline = time.monotonic() + 45

    def command(*args):
        try:
            remaining = max(0.1, deadline - time.monotonic())
            result = subprocess.run(args, capture_output=True, timeout=remaining, check=True)
        except FileNotFoundError as exc:
            raise HTTPException(503, "服务器暂时未配置附件识别。") from exc
        except subprocess.TimeoutExpired as exc:
            raise HTTPException(422, "识别超时，请拆分 PDF 或上传较清晰的单页截图。") from exc
        except subprocess.CalledProcessError as exc:
            raise HTTPException(422, "无法读取附件，请检查文件是否损坏、加密或受保护。") from exc
        return result.stdout.decode("utf-8", errors="replace")

    def ocr(image):
        return command("tesseract", str(image), "stdout", "-l", "chi_sim+eng").strip()

    with tempfile.TemporaryDirectory(prefix="interview-material-") as directory:
        attachment = Path(directory) / f"material.{extension}"
        attachment.write_bytes(data)
        if extension == "pdf":
            info = command("pdfinfo", str(attachment))
            pages = re.search(r"^Pages:\s+(\d+)\s*$", info, re.MULTILINE)
            if not pages or int(pages[1]) > MAX_PAGES:
                raise HTTPException(422, f"PDF 最多 {MAX_PAGES} 页，请拆分后再上传。")
            text = command("pdftotext", "-layout", str(attachment), "-").split("\f")
            extracted = []
            for number in range(1, int(pages[1]) + 1):
                page = text[number - 1].strip() if number <= len(text) else ""
                if len(re.findall(r"\w", page)) < 16:
                    image = Path(directory) / f"page-{number}"
                    command("pdftoppm", "-f", str(number), "-l", str(number), "-scale-to", "1850",
                            "-singlefile", "-png", str(attachment), str(image))
                    page = ocr(image.with_suffix(".png")) or page
                extracted.append(page)
            return [normalize_text(page) for page in extracted]
        else:
            return [normalize_text(ocr(attachment))]

def check_extracted(result):
    if not result.strip():
        raise HTTPException(422, "未识别到文字，请换清晰截图或直接粘贴文字。")
    if len(result) > MAX_TEXT:
        raise HTTPException(422, "提取的文字过长，请缩减材料或拆分上传。")
    return result


def normalize_text(result):
    return re.sub(r"(?<=[\u3400-\u9fff])[ \t]+(?=[\u3400-\u9fff])", "", result)
