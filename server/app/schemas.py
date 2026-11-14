from typing import Literal

from pydantic import BaseModel

Grade = Literal["clear", "fuzzy", "unknown"]


class AttemptIn(BaseModel):
    key: str
    self_grade: Grade | None = None
    answer_text: str | None = None
    clear: bool = False  # 清除自评标记


class BulkIn(BaseModel):
    items: list[AttemptIn]


class CustomQuestionIn(BaseModel):
    set_code: str
    section: str = ""
    title: str
    points_md: str = ""
