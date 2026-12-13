"""Downloadable PDFs for saved resume versions and the unchanged uploaded original."""

import os
import re
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate
from sqlalchemy.orm import Session

from .accounts import workspace_account
from .db import get_db
from .resumes import ResumeVersion, owned

router = APIRouter(prefix="/api/workspace/resumes", tags=["resume PDF"])
FONT_PATH = Path(os.getenv("RESUME_PDF_FONT", "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"))
FONT_NAME = "ResumeCJK"
if FONT_PATH.is_file():
    pdfmetrics.registerFont(TTFont(FONT_NAME, str(FONT_PATH)))
else:
    FONT_NAME = "STSong-Light"
    pdfmetrics.registerFont(UnicodeCIDFont(FONT_NAME))


def styled_text(value: str) -> str:
    # The embedded CJK fallback face intentionally omits most Latin glyphs.
    latin = re.compile(r"[ -~\u00a0-\u00ff\u2010-\u2027]+")
    parts = []
    offset = 0
    for match in latin.finditer(value):
        if match.start() > offset:
            parts.append(escape(value[offset:match.start()]))
        parts.append('<font name="Helvetica">' + escape(match[0]) + '</font>')
        offset = match.end()
    parts.append(escape(value[offset:]))
    return "".join(parts)


def imported_layout(title: str, text: str, filename: str) -> tuple[str, str]:
    """For PDF-derived text only. Do not edit the stored resume or original attachment."""
    lines = text.splitlines()
    # Poppler emits right-aligned footers as separate lines. Require a complete
    # sequence ending at EOF rather than discarding all isolated numeric lines.
    numbered = [(i, line.strip()) for i, line in enumerate(lines)
                if re.fullmatch(r"\s*[1-8]\s*", line)]
    if (len(numbered) >= 2 and numbered[-1][0] == len(lines) - 1
            and all(value == str(n) for n, (_, value) in enumerate(numbered, 1))
            and all(i > 0 and not lines[i - 1].strip() for i, _ in numbered)):
        for i, _ in numbered:
            lines[i] = ""
    if title == filename[:-4][:120].strip():
        title = "个人简历"
        first = lines[0].strip() if lines else ""
        if first and len(first) <= 42 and not re.search(r"[@:：#。]|[0-9]{5}", first):
            if re.fullmatch(r"[\u4e00-\u9fff]{2,4}", first) or re.search(
                r"工程师|开发|经理|设计师|顾问|分析师|运营|应聘|简历|[·|]|engineer|developer", first, re.I
            ):
                if first not in {"工作经历", "自我评价", "专业技能", "个人简介", "个人优势", "基本信息", "个人信息", "教育经历", "项目经历", "求职意向"}:
                    title = first
    return title, "\n".join(lines)


def render_pdf(title: str, text: str) -> bytes:
    title = "".join(char for char in title if char >= " ").strip() or "简历"
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=A4, title=title, invariant=1,
                            leftMargin=49, rightMargin=49, topMargin=47, bottomMargin=44)
    palette = {"title":"#123834", "section":"#08685e", "role":"#193c40", "body":"#293b42"}
    styles = {
        key: ParagraphStyle(key, fontName=FONT_NAME, fontSize=size, leading=leading, wordWrap="CJK",
                            textColor=colors.HexColor(palette[key]), spaceBefore=before, spaceAfter=after,
                            keepWithNext=key != "body")
        for key, size, leading, before, after in (
            ("title", 22, 30, 0, 9), ("section", 13, 20, 9, 5), ("role", 11.5, 18, 5, 3),
            ("body", 10.5, 17, 0, 3),
        )
    }
    styles["bullet"] = ParagraphStyle("bullet", parent=styles["body"], leftIndent=13, firstLineIndent=-12)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    # Prefer a supplied document heading over filenames such as "投递版-v3".
    if lines:
        first = re.sub(r"^#\s+", "", lines[0]).strip()
        if first == title or (lines[0].startswith("# ") and len(first) <= 60) or (
            re.fullmatch(r"[\u4e00-\u9fff]{2,4}", first) and first in title
        ):
            title = first
            lines.pop(0)
    doc.title = title
    parts = [Paragraph(styled_text(title), styles["title"])]
    common = re.compile(r"^(个人(优势|简介|信息|总结)|基本信息|求职意向|专业技能|核心技能|技术栈|技能清单|"
                        r"(教育|工作|实习|项目)(经历|背景|经验)|代表项目|个人项目|自我评价|荣誉证书|"
                        r"skills|experience|education|work experience|projects|summary|profile)[:：]?$", re.I)
    for line in lines:
        heading = re.match(r"^(#{1,6})\s+(.+)", line)
        label = heading[2] if heading else line
        label = re.sub(r"\*\*([^*]+)\*\*|\x60([^\x60]+)\x60", lambda match: match[1] or match[2], label)
        label = "".join(character for character in label if character >= " " or character == "\t")
        if heading:
            key = "section" if len(heading[1]) <= 2 else "role"
        elif common.fullmatch(re.sub(r"\s+", " ", label)):
            key = "section"
        elif re.match(r"^([-*]\s+|[•●▪])", label):
            label = re.sub(r"^([-*]\s+|[•●▪]\s*)", "•  ", label)
            key = "bullet"
        else:
            key = "body"
        parts.append(Paragraph(styled_text(label), styles[key]))

    def page_number(canvas, _):
        canvas.setFillColor(colors.HexColor("#08685e"))
        canvas.rect(55, A4[1] - 37, A4[0] - 110, 2.4, stroke=0, fill=1)
        canvas.setStrokeColor(colors.HexColor("#d6e2df"))
        canvas.line(55, 35, A4[0] - 55, 35)
        canvas.setFillColor(colors.HexColor("#52676b"))
        canvas.setFont("Helvetica", 8.5)
        canvas.drawRightString(A4[0] - 55, 20, str(canvas.getPageNumber()))

    doc.build(parts, onFirstPage=page_number, onLaterPages=page_number)
    return output.getvalue()


def pdf_response(data, filename, as_download, range_header, head):
    headers = {"Content-Disposition": ("attachment" if as_download else "inline") +
               "; filename*=UTF-8''" + quote(filename, safe=""),
               "Accept-Ranges": "bytes", "X-Content-Type-Options": "nosniff",
               "Content-Security-Policy": "frame-ancestors 'self'", "Cache-Control": "private, no-store"}
    status = 200
    if range_header:
        match = re.fullmatch(r"bytes=(\d{0,12})-(\d{0,12})", range_header)
        if not match or not (match[1] or match[2]):
            return Response(status_code=416, headers={"Content-Range": f"bytes */{len(data)}"})
        start = int(match[1]) if match[1] else max(len(data) - int(match[2]), 0)
        end = min(int(match[2]), len(data) - 1) if match[1] and match[2] else len(data) - 1
        if start > end:
            return Response(status_code=416, headers={"Content-Range": f"bytes */{len(data)}"})
        headers["Content-Range"] = f"bytes {start}-{end}/{len(data)}"
        data = data[start:end + 1]
        status = 206
    headers["Content-Length"] = str(len(data))
    return Response(b"" if head else data, status_code=status, media_type="application/pdf", headers=headers)


@router.api_route("/{resume_id}/pdf", methods=["GET", "HEAD"])
def pdf(resume_id: str, request: Request, original: bool = False, download: bool = False,
        revision: int | None = None, user=Depends(workspace_account), db: Session = Depends(get_db)):
    row = owned(db, user.id, resume_id)
    if original:
        if row.content_type != "application/pdf" or not row.source:
            raise HTTPException(404, "这份简历没有 PDF 原件。")
        data, filename = row.source, row.filename
    else:
        version = db.get(ResumeVersion, (row.id, revision if revision is not None else row.revision))
        if not version:
            raise HTTPException(404, "找不到该简历版本。")
        title, text, number = version.title, version.text, version.revision
        if row.content_type == "application/pdf" and row.filename:
            title, text = imported_layout(title, text, row.filename)
        db.rollback()
        filename = f"{title}-v{number}.pdf"
        data = render_pdf(title, text)
    return pdf_response(data, filename, download, request.headers.get("range"), request.method == "HEAD")
