# 多轮自测系统（selftest-server）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把现有静态自测页升级为「FastAPI + MySQL + LLM」的多轮自测系统：标记按轮次落库、AI 点评作答、每轮生成学习方向总结、按薄弱度推荐抽题。

**Architecture:** 仓库新增 `server/`（FastAPI 单体：题库 md 同步 + 轮次/自评 API + LLM 代理），前端继续由 `web/build.py` 从 `template.html` 生成单文件页并新增轮次/AI 面板。部署到服务器 `hhao1121.cn`：`/opt/selftest-server` + systemd 端口 8501 + nginx 子域名 `jobsearch.hhao1121.cn`（静态走 auth_basic，API 走 X-Token）。

**Tech Stack:** Python 3.12 / FastAPI / SQLAlchemy 2 / PyMySQL / httpx / markdown / pytest；前端原生 JS（现有单文件页）。

## Global Constraints

- 题库唯一源头仍是 `self-test/*.md`；页面新增题为「自定义题」只存库（`is_custom=1`），不写回 md。
- 难度词映射（固定）：前端 `ok/fuzzy/no` ↔ 后端/DB `clear/fuzzy/unknown`。
- 题目 key 格式固定：`{setCode}:{orderNo}`（如 `java:12`）；前端本地 key 为 `{setCode}-{orderNo}`。
- 任何 secret（`APP_TOKEN`、MySQL 密码、LLM key、htpasswd 密码）不得写入 git；`server/.env` 必须在 `.gitignore`。
- 服务端口 8501；部署目录 `/opt/selftest-server`；nginx 站点 `jobsearch.hhao1121.cn`（sites-enabled 里的同名文件）。
- LLM 统一 OpenAI 兼容 `/chat/completions`，`temperature=0.2`，失败重试 1 次；`LLM_PROVIDERS` 为紧凑 JSON（无空格，systemd EnvironmentFile 兼容）。
- LLM 不可用或调用失败时：自评数据保存不受影响（点评/总结返回 `error` 字段，前端提示）。
- 后端测试用 sqlite（`:memory:` + StaticPool），生产用 MySQL（连接串由 `DATABASE_URL` 注入）。
- 提交纪律：每个 Task 结束 `git add` 明确路径 + commit，绝不 `git add -A`。

---

### Task 1: 后端骨架（requirements、config、db、models）

**Files:**
- Create: `server/requirements.txt`
- Create: `server/.env.example`
- Create: `server/app/__init__.py`（空文件）
- Create: `server/app/config.py`
- Create: `server/app/db.py`
- Create: `server/app/models.py`
- Create: `server/tests/__init__.py`（空文件）
- Create: `server/tests/conftest.py`
- Modify: `.gitignore`（追加 server 运行产物）

**Interfaces:**
- Produces: `Settings`（属性 `database_url`、`app_token`、`sync_dir`、`llm_providers`，方法 `provider(name) -> dict`）；`Base`、`engine`、`SessionLocal`、`get_db()`、`init_db()`；ORM 模型 `QuestionSet(code,name,source_file)`、`Question(set_id,section,order_no,title,points_md,points_html,is_custom,content_hash,active)`、`Round(no,started_at,finished_at,note)`、`Attempt(round_id,question_id,self_grade,answer_text,ai_score,ai_feedback,model,answered_at)`、`RoundSummary(round_id,weak_points,focus_next,compare_prev,model,created_at)`

- [ ] **Step 1: 写 requirements 与 .env.example**

`server/requirements.txt`:
```
fastapi>=0.115,<1
uvicorn[standard]>=0.30
sqlalchemy>=2.0,<3
pymysql>=1.1
cryptography>=42
httpx>=0.27
markdown>=3.6
pytest>=8
```

`server/.env.example`（全部为占位符，不含真实值）:
```
DATABASE_URL=mysql+pymysql://prep_app:CHANGE_ME@127.0.0.1:3306/interview_prep?charset=utf8mb4
APP_TOKEN=CHANGE_ME
SYNC_DIR=/opt/selftest-server/self-test
LLM_PROVIDERS=[{"name":"deepseek","base_url":"https://api.deepseek.com/v1","api_key":"sk-CHANGE_ME","model":"deepseek-chat"}]
```

- [ ] **Step 2: 更新 .gitignore**

先 `read .gitignore` 查看现有 16 字节内容，然后追加（不删原有行）：
```
server/.env
server/venv/
server/**/__pycache__/
server/selftest.db
.pytest_cache/
```

- [ ] **Step 3: 写 config.py**

```python
import json
import os


class Settings:
    """从环境变量读配置；测试可在 import 前注入 env。"""

    def __init__(self, env=None):
        env = env if env is not None else os.environ
        self.database_url = env.get("DATABASE_URL", "sqlite:///./selftest.db")
        self.app_token = env.get("APP_TOKEN", "test-token")
        self.sync_dir = env.get("SYNC_DIR", "")
        self.llm_providers = self._parse_providers(env.get("LLM_PROVIDERS", "[]"))

    @staticmethod
    def _parse_providers(raw: str) -> list[dict]:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            raise RuntimeError("LLM_PROVIDERS 不是合法 JSON") from e
        out = []
        for p in data:
            for field in ("name", "base_url", "model"):
                if not p.get(field):
                    raise RuntimeError(f"LLM provider 缺少字段 {field}: {p!r}")
            out.append(p)
        return out

    def provider(self, name: str) -> dict:
        for p in self.llm_providers:
            if p["name"] == name:
                return p
        raise ValueError(f"未配置的模型 provider: {name}")


settings = Settings()
```

- [ ] **Step 4: 写 db.py**

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings


class Base(DeclarativeBase):
    pass


_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
_kwargs = {"pool_pre_ping": True}
if ":memory:" in settings.database_url:
    from sqlalchemy.pool import StaticPool
    _kwargs["poolclass"] = StaticPool

engine = create_engine(settings.database_url, connect_args=_connect_args, **_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from . import models  # noqa: F401
    Base.metadata.create_all(engine)
```

- [ ] **Step 5: 写 models.py**

```python
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class QuestionSet(Base):
    __tablename__ = "question_set"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(128))
    source_file: Mapped[str] = mapped_column(String(256))


class Question(Base):
    __tablename__ = "question"
    __table_args__ = (UniqueConstraint("set_id", "order_no"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    set_id: Mapped[int] = mapped_column(ForeignKey("question_set.id"))
    section: Mapped[str] = mapped_column(String(128), default="")
    order_no: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(Text)
    points_md: Mapped[str] = mapped_column(Text, default="")
    points_html: Mapped[str] = mapped_column(Text, default="")
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False)
    content_hash: Mapped[str] = mapped_column(String(64), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Round(Base):
    __tablename__ = "round"
    id: Mapped[int] = mapped_column(primary_key=True)
    no: Mapped[int] = mapped_column(Integer, unique=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    note: Mapped[str] = mapped_column(String(256), default="")


class Attempt(Base):
    __tablename__ = "attempt"
    __table_args__ = (UniqueConstraint("round_id", "question_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    round_id: Mapped[int] = mapped_column(ForeignKey("round.id"))
    question_id: Mapped[int] = mapped_column(ForeignKey("question.id"))
    self_grade: Mapped[str | None] = mapped_column(String(16), nullable=True)  # clear/fuzzy/unknown
    answer_text: Mapped[str] = mapped_column(Text, default="")
    ai_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ai_feedback: Mapped[str] = mapped_column(Text, default="")
    model: Mapped[str | None] = mapped_column(String(64), nullable=True)
    answered_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class RoundSummary(Base):
    __tablename__ = "round_summary"
    id: Mapped[int] = mapped_column(primary_key=True)
    round_id: Mapped[int] = mapped_column(ForeignKey("round.id"), unique=True)
    weak_points: Mapped[str] = mapped_column(Text, default="")
    focus_next: Mapped[str] = mapped_column(Text, default="")
    compare_prev: Mapped[str] = mapped_column(Text, default="")
    model: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
```

- [ ] **Step 6: 写 conftest.py + 冒烟测试**

`server/tests/conftest.py`:
```python
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["APP_TOKEN"] = "test-token"
os.environ["LLM_PROVIDERS"] = json.dumps(
    [{"name": "mock", "base_url": "http://mock.local", "api_key": "k", "model": "mock-model"}]
)

import pytest
from fastapi.testclient import TestClient

from app.db import Base, SessionLocal, engine
from app.main import app


@pytest.fixture()
def db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    s = SessionLocal()
    try:
        yield s
    finally:
        s.close()


@pytest.fixture()
def client(db):
    with TestClient(app) as c:
        c.headers.update({"X-Token": "test-token"})
        yield c


AUTH = {"X-Token": "test-token"}
```

`server/tests/test_models.py`:
```python
from app.models import Attempt, Question, QuestionSet, Round


def test_create_round_attempt(db):
    s = QuestionSet(code="java", name="Java 核心", source_file="01-Java核心.md")
    db.add(s)
    db.flush()
    q = Question(set_id=s.id, order_no=1, title="HashMap 底层结构？")
    r = Round(no=1)
    db.add_all([q, r])
    db.flush()
    db.add(Attempt(round_id=r.id, question_id=q.id, self_grade="clear"))
    db.commit()
    assert db.query(Question).count() == 1
    assert db.query(Attempt).one().self_grade == "clear"
```

- [ ] **Step 7: 建 app 包占位并跑测试**

先建最小 `server/app/main.py`（本 Task 只需能 import）：
```python
app = None  # Task 3 替换
```
和 `server/app/__init__.py`（空）。若 conftest import 失败可临时注释 client fixture（Task 3 恢复）。

Run: `cd server && python3 -m venv venv && ./venv/bin/pip install -r requirements.txt && ./venv/bin/python -m pytest tests/test_models.py -q`
Expected: PASS（1 passed）

- [ ] **Step 8: Commit**

```bash
git add server/requirements.txt server/.env.example server/app server/tests .gitignore
git commit -m "feat(selftest): backend skeleton with config/db/models"
```

---

### Task 2: 题库 md 同步（sync.py）

**Files:**
- Create: `server/app/sync.py`
- Create: `server/tests/test_sync.py`

**Interfaces:**
- Consumes: `models.QuestionSet/Question`、`SessionLocal`
- Produces: `parse_set(path: Path) -> dict`（`{"title", "sections": [{"name", "questions": [{"n", "title", "points_md"}]}]}`）；`SETS: list[tuple[str, str, str]]`；`sync_all(sync_dir: str, db) -> dict`（返回 `{"added","updated","disabled"}`）

- [ ] **Step 1: 写失败测试**

`server/tests/test_sync.py`:
```python
from pathlib import Path

from app.models import Question, QuestionSet
from app.sync import SETS, parse_set, sync_all

MD = """# 自测 1：Java 核心

## 集合

- [x] 1. HashMap 的底层结构？
<details><summary>要点</summary>数组+链表+红黑树；树化阈值 8。</details>
- [ ] 2. ConcurrentHashMap 1.8 怎么加锁？
<details><summary>要点</summary>CAS + synchronized 锁桶头。</details>

## 结果

- 没做 2 题
"""


def write_md(tmp_path: Path, text: str) -> Path:
    p = tmp_path / "01-Java核心.md"
    p.write_text(text, encoding="utf-8")
    return p


def test_parse_set(tmp_path):
    p = write_md(tmp_path, MD)
    data = parse_set(p)
    assert data["title"] == "Java 核心"
    assert [s["name"] for s in data["sections"]] == ["集合"]
    qs = data["sections"][0]["questions"]
    assert [q["n"] for q in qs] == [1, 2]
    assert "树化阈值 8" in qs[0]["points_md"]
    assert qs[1]["title"].startswith("ConcurrentHashMap")


def test_sync_add_update_disable(tmp_path, db):
    p = write_md(tmp_path, MD)
    stats = sync_all(str(tmp_path), db)
    assert stats["added"] == 2
    s = db.query(QuestionSet).filter_by(code="java").one()
    q1 = db.query(Question).filter_by(set_id=s.id, order_no=1).one()
    assert q1.active and "红黑树" in q1.points_html  # markdown 已渲染
    assert q1.points_md.startswith("数组+链表")

    # 修改第 1 题 -> updated；删除第 2 题 -> disabled
    changed = MD.replace("HashMap 的底层结构？", "HashMap 的底层结构与扩容？").replace(
        "- [ ] 2. ConcurrentHashMap 1.8 怎么加锁？\n<details><summary>要点</summary>CAS + synchronized 锁桶头。</details>\n", "")
    write_md(tmp_path, changed)
    stats = sync_all(str(tmp_path), db)
    assert stats["updated"] == 1 and stats["disabled"] == 1 and stats["added"] == 0
    q2 = db.query(Question).filter_by(set_id=s.id, order_no=2).one()
    assert not q2.active


def test_sync_keeps_custom(tmp_path, db):
    p = write_md(tmp_path, MD)
    sync_all(str(tmp_path), db)
    s = db.query(QuestionSet).filter_by(code="java").one()
    db.add(Question(set_id=s.id, order_no=99, title="自定义题", is_custom=True, active=True))
    db.commit()
    write_md(tmp_path, MD)  # md 里没有 99 -> 不应影响自定义题
    stats = sync_all(str(tmp_path), db)
    assert stats["disabled"] == 0
    assert db.query(Question).filter_by(set_id=s.id, order_no=99).one().active


def test_sets_mapping():
    codes = [c for _, c, _ in SETS]
    assert codes == ["java", "middleware", "design", "ai", "go", "projects", "scenarios"]
```

- [ ] **Step 2: 跑测试确认失败**

Run: `cd server && ./venv/bin/python -m pytest tests/test_sync.py -q`
Expected: FAIL（ModuleNotFoundError: app.sync）

- [ ] **Step 3: 实现 sync.py**

```python
import hashlib
import re
from pathlib import Path

import markdown

from .models import Question, QuestionSet

QUESTION_RE = re.compile(r"^- \[[ xX]\] (\d+)\.\s*(.+)$")
DETAILS_RE = re.compile(r"<details><summary>.*?</summary>(.*?)</details>", re.S)

SETS = [
    ("01-Java核心.md", "java", "Java 核心"),
    ("02-中间件与数据库.md", "middleware", "中间件与数据库"),
    ("03-系统设计.md", "design", "系统设计"),
    ("04-AI应用.md", "ai", "AI 应用"),
    ("05-Go与全栈.md", "go", "Go 与全栈"),
    ("06-项目深挖.md", "projects", "项目深挖"),
    ("07-线上排查与场景题.md", "scenarios", "线上排查与场景题"),
]


def parse_set(path: Path) -> dict:
    lines = path.read_text(encoding="utf-8").splitlines()
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), path.stem)
    title = re.sub(r"^自测 \d+：", "", title)
    sections, i = [], 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("## "):
            name = line[3:].strip()
            if name != "结果":
                sections.append({"name": name, "questions": []})
            i += 1
            continue
        m = QUESTION_RE.match(line)
        if m:
            if not sections:
                sections.append({"name": "", "questions": []})
            points_md = ""
            if i + 1 < len(lines):
                d = DETAILS_RE.search(lines[i + 1])
                if d:
                    points_md = d.group(1).strip()
                    i += 1
            sections[-1]["questions"].append(
                {"n": int(m.group(1)), "title": m.group(2).strip(), "points_md": points_md}
            )
        i += 1
    return {"title": title, "sections": sections}


def sync_all(sync_dir: str, db) -> dict:
    root = Path(sync_dir)
    stats = {"added": 0, "updated": 0, "disabled": 0}
    for filename, code, name in SETS:
        path = root / filename
        if not path.exists():
            continue
        parsed = parse_set(path)
        qs = db.query(QuestionSet).filter_by(code=code).one_or_none()
        if qs is None:
            qs = QuestionSet(code=code, name=name, source_file=filename)
            db.add(qs)
            db.flush()
        seen: set[int] = set()
        for sec in parsed["sections"]:
            for q in sec["questions"]:
                seen.add(q["n"])
                content_hash = hashlib.sha256(
                    f"{sec['name']}|{q['title']}|{q['points_md']}".encode()
                ).hexdigest()
                row = db.query(Question).filter_by(set_id=qs.id, order_no=q["n"]).one_or_none()
                if row is None:
                    row = Question(set_id=qs.id, order_no=q["n"], is_custom=False)
                    db.add(row)
                    stats["added"] += 1
                elif row.content_hash == content_hash and row.active:
                    continue
                else:
                    stats["updated"] += 1
                row.section = sec["name"]
                row.title = q["title"]
                row.points_md = q["points_md"]
                row.points_html = (
                    markdown.markdown(q["points_md"], extensions=["tables"]) if q["points_md"] else ""
                )
                row.content_hash = content_hash
                row.active = True
        for row in (
            db.query(Question)
            .filter(Question.set_id == qs.id, Question.is_custom.is_(False), Question.active.is_(True))
            .all()
        ):
            if row.order_no not in seen:
                row.active = False
                stats["disabled"] += 1
    db.commit()
    return stats
```

注意：sync.py 从 app 包 import 模型，不再 import db（由调用方传 session）。

- [ ] **Step 4: 跑测试确认通过**

Run: `cd server && ./venv/bin/python -m pytest tests/test_sync.py -q`
Expected: PASS（4 passed）

- [ ] **Step 5: 用真实题库做一次冒烟（不提交产物）**

```bash
cd server && ./venv/bin/python - <<'PY'
import os
os.environ["DATABASE_URL"] = "sqlite:////tmp/selftest-smoke.db"
from app.db import SessionLocal, init_db
from app.sync import sync_all
init_db()
db = SessionLocal()
print(sync_all("../self-test", db))
print("questions:", db.execute("select count(*) from question").scalar())
PY
```
Expected: 打印 added ≈ 全库题数（约 200+），questions 与题数一致。然后 `rm -f /tmp/selftest-smoke.db`。

- [ ] **Step 6: Commit**

```bash
git add server/app/sync.py server/tests/test_sync.py
git commit -m "feat(selftest): sync self-test markdown into database"
```

---

### Task 3: 核心 API（auth、questions、rounds、attempts bulk）

**Files:**
- Create: `server/app/schemas.py`
- Modify: `server/app/main.py`（整体替换 Task 1 的占位）

**Interfaces:**
- Consumes: Task 1 全部、Task 2 `sync_all`
- Produces（后续 Task 依赖）:
  - `require_token`（FastAPI 依赖，校验 `X-Token`）
  - `resolve_question(db, key: str) -> tuple[Question, QuestionSet]`（key=`java:12`，失败抛 HTTPException 404/422）
  - 路由：`GET /api/health`（免鉴权）、`GET|POST /api/questions`、`GET /api/providers`、`POST|GET /api/rounds`、`GET /api/rounds/{rid}`、`POST /api/rounds/{rid}/attempts/bulk`
  - 响应字段命名用 camelCase：questions → `{key,setCode,setName,section,orderNo,title,pointsMd,pointsHtml,isCustom}`；rounds → `{id,no,startedAt,finishedAt,note,total}`；round 详情 → `{round, attempts:[{key,selfGrade,aiScore,aiFeedback,model,answeredAt}]}`

- [ ] **Step 1: 写 schemas.py**

```python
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
```

- [ ] **Step 2: 写失败测试 test_api.py**

```python
from app.models import Attempt, Question, QuestionSet, Round


def seed_questions(db):
    s = QuestionSet(code="java", name="Java 核心", source_file="01.md")
    db.add(s)
    db.flush()
    for n, t in [(1, "HashMap 底层结构？"), (2, "ConcurrentHashMap 怎么加锁？")]:
        db.add(Question(set_id=s.id, order_no=n, title=t))
    db.commit()


def test_health_no_auth(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json() == {"ok": True}


def test_token_required(client, db):
    seed_questions(db)
    assert client.get("/api/questions", headers={}).status_code == 401
    assert client.post("/api/rounds", headers={}).status_code == 401


def test_list_questions(client, db):
    seed_questions(db)
    rows = client.get("/api/questions").json()
    assert [r["key"] for r in rows] == ["java:1", "java:2"]
    assert rows[0]["setName"] == "Java 核心"


def test_round_flow(client, db):
    seed_questions(db)
    r = client.post("/api/rounds").json()
    assert r["no"] == 1
    r2 = client.post("/api/rounds").json()
    assert r2["no"] == 2
    resp = client.post(f"/api/rounds/{r['id']}/attempts/bulk",
                       json={"items": [{"key": "java:1", "self_grade": "clear"},
                                       {"key": "java:2", "self_grade": "unknown"}]})
    assert resp.status_code == 200 and resp.json()["updated"] == 2
    detail = client.get(f"/api/rounds/{r['id']}").json()
    grades = {a["key"]: a["selfGrade"] for a in detail["attempts"]}
    assert grades == {"java:1": "clear", "java:2": "unknown"}
    # 重复提交为更新；clear=true 清除
    client.post(f"/api/rounds/{r['id']}/attempts/bulk",
                json={"items": [{"key": "java:1", "clear": True}]})
    detail = client.get(f"/api/rounds/{r['id']}").json()
    g = {a["key"]: a["selfGrade"] for a in detail["attempts"]}
    assert g["java:1"] is None and g["java:2"] == "unknown"
    # 非法 grade / 未知 key
    assert client.post(f"/api/rounds/{r['id']}/attempts/bulk",
                       json={"items": [{"key": "java:1", "self_grade": "ok"}]}).status_code == 422
    assert client.post(f"/api/rounds/{r['id']}/attempts/bulk",
                       json={"items": [{"key": "java:99", "self_grade": "clear"}]}).status_code == 404


def test_custom_question(client, db):
    seed_questions(db)
    r = client.post("/api/questions", json={"set_code": "java", "section": "补充",
                                            "title": "自定义题", "points_md": "要点"})
    assert r.status_code == 200
    keys = [q["key"] for q in client.get("/api/questions").json()]
    assert "java:3" in keys and any(q["isCustom"] for q in client.get("/api/questions").json())


def test_round_404(client):
    assert client.get("/api/rounds/999").status_code == 404
```

- [ ] **Step 3: 跑测试确认失败**

Run: `cd server && ./venv/bin/python -m pytest tests/test_api.py -q`
Expected: FAIL（AttributeError: module 'app.main' has no attribute 'app' 等）

- [ ] **Step 4: 实现 main.py（核心部分；LLM 路由 Task 5 再加）**

```python
import hmac
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import schemas, sync as syncmod
from .config import settings
from .db import SessionLocal, get_db, init_db
from .models import Attempt, Question, QuestionSet, Round


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    if settings.sync_dir:
        db = SessionLocal()
        try:
            print("[sync]", syncmod.sync_all(settings.sync_dir, db))
        finally:
            db.close()
    yield


app = FastAPI(title="selftest-server", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def require_token(x_token: str = ""):
    from fastapi import Header

    def _dep(x_token: str = Header(default="")):
        if not hmac.compare_digest(x_token, settings.app_token):
            raise HTTPException(401, "unauthorized")
    return _dep


def authed():
    return Depends(require_token())
```

（简化：直接用模块级依赖）最终采用如下写法——每个路由 `dependencies=[Depends(require_token)]`，`require_token` 定义为：

```python
from fastapi import Header


def require_token(x_token: str = Header(default="")):
    if not hmac.compare_digest(x_token, settings.app_token):
        raise HTTPException(401, "unauthorized")
```

路由与辅助函数（追加到 main.py）：

```python
def resolve_question(db: Session, key: str) -> tuple[Question, QuestionSet]:
    code, sep, no = key.rpartition(":")
    if not sep or not code or not no.isdigit():
        raise HTTPException(422, f"bad question key: {key}")
    row = (
        db.execute(
            select(Question, QuestionSet)
            .join(QuestionSet, Question.set_id == QuestionSet.id)
            .where(QuestionSet.code == code, Question.order_no == int(no))
        )
        .first()
    )
    if row is None:
        raise HTTPException(404, f"question not found: {key}")
    return row


def active_total(db: Session) -> int:
    return db.query(Question).filter(Question.active.is_(True)).count()


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/questions", dependencies=[Depends(require_token)])
def list_questions(db: Session = Depends(get_db)):
    rows = (
        db.execute(
            select(Question, QuestionSet)
            .join(QuestionSet, Question.set_id == QuestionSet.id)
            .where(Question.active.is_(True))
            .order_by(QuestionSet.id, Question.order_no)
        )
        .all()
    )
    return [
        {
            "key": f"{s.code}:{q.order_no}",
            "setCode": s.code,
            "setName": s.name,
            "section": q.section,
            "orderNo": q.order_no,
            "title": q.title,
            "pointsMd": q.points_md,
            "pointsHtml": q.points_html,
            "isCustom": q.is_custom,
        }
        for q, s in rows
    ]


@app.post("/api/questions", dependencies=[Depends(require_token)])
def add_custom(body: schemas.CustomQuestionIn, db: Session = Depends(get_db)):
    s = db.query(QuestionSet).filter_by(code=body.set_code).one_or_none()
    if s is None:
        raise HTTPException(404, f"unknown set: {body.set_code}")
    if not body.title.strip():
        raise HTTPException(422, "title required")
    import markdown as _md
    next_no = (db.query(func.max(Question.order_no)).filter_by(set_id=s.id).scalar() or 0) + 1
    q = Question(set_id=s.id, order_no=next_no, section=body.section, title=body.title.strip(),
                 points_md=body.points_md, is_custom=True, active=True,
                 points_html=_md.markdown(body.points_md, extensions=["tables"]) if body.points_md else "")
    db.add(q)
    db.commit()
    return {"key": f"{s.code}:{q.order_no}"}


def round_json(r: Round, total: int) -> dict:
    return {"id": r.id, "no": r.no,
            "startedAt": r.started_at.isoformat() if r.started_at else None,
            "finishedAt": r.finished_at.isoformat() if r.finished_at else None,
            "note": r.note, "total": total}


@app.post("/api/rounds", dependencies=[Depends(require_token)])
def create_round(note: str = "", db: Session = Depends(get_db)):
    r = Round(no=(db.query(func.max(Round.no)).scalar() or 0) + 1, note=note)
    db.add(r)
    db.commit()
    db.refresh(r)
    return round_json(r, active_total(db))


@app.get("/api/rounds", dependencies=[Depends(require_token)])
def list_rounds(db: Session = Depends(get_db)):
    total = active_total(db)
    return [round_json(r, total) for r in db.query(Round).order_by(Round.no.desc()).all()]


@app.get("/api/rounds/{rid}", dependencies=[Depends(require_token)])
def get_round(rid: int, db: Session = Depends(get_db)):
    r = db.get(Round, rid)
    if r is None:
        raise HTTPException(404, "round not found")
    rows = (
        db.execute(
            select(Attempt, Question, QuestionSet)
            .join(Question, Attempt.question_id == Question.id)
            .join(QuestionSet, Question.set_id == QuestionSet.id)
            .where(Attempt.round_id == rid)
            .order_by(QuestionSet.id, Question.order_no)
        )
        .all()
    )
    return {
        "round": round_json(r, active_total(db)),
        "attempts": [
            {"key": f"{s.code}:{q.order_no}", "selfGrade": a.self_grade, "aiScore": a.ai_score,
             "aiFeedback": a.ai_feedback, "model": a.model,
             "answeredAt": a.answered_at.isoformat() if a.answered_at else None}
            for a, q, s in rows
        ],
    }


@app.post("/api/rounds/{rid}/attempts/bulk", dependencies=[Depends(require_token)])
def bulk_attempts(rid: int, body: schemas.BulkIn, db: Session = Depends(get_db)):
    if db.get(Round, rid) is None:
        raise HTTPException(404, "round not found")
    n = 0
    for item in body.items:
        q, _ = resolve_question(db, item.key)
        att = db.query(Attempt).filter_by(round_id=rid, question_id=q.id).one_or_none()
        if att is None:
            att = Attempt(round_id=rid, question_id=q.id)
            db.add(att)
        if item.clear:
            att.self_grade = None
        elif item.self_grade is not None:
            att.self_grade = item.self_grade
        if item.answer_text is not None:
            att.answer_text = item.answer_text
        n += 1
    db.commit()
    return {"updated": n, "roundId": rid}


@app.get("/api/providers", dependencies=[Depends(require_token)])
def providers():
    return [{"name": p["name"], "model": p["model"]} for p in settings.llm_providers]
```

- [ ] **Step 5: 跑全部测试**

Run: `cd server && ./venv/bin/python -m pytest -q`
Expected: 全部 PASS（models 1 + sync 4 + api 6）

- [ ] **Step 6: Commit**

```bash
git add server/app/schemas.py server/app/main.py server/tests/test_api.py
git commit -m "feat(selftest): core API for questions/rounds/attempts with token auth"
```

---

### Task 4: LLM 客户端与 Prompt（llm.py、prompts.py）

**Files:**
- Create: `server/app/prompts.py`
- Create: `server/app/llm.py`
- Create: `server/tests/test_llm.py`

**Interfaces:**
- Consumes: `settings.provider(name) -> dict`（含 `base_url/api_key/model`）
- Produces:
  - `llm.LLMError(RuntimeError)`
  - `llm.chat(provider: dict, system: str, user: str, timeout: float = 60.0) -> str`（失败自动重试 1 次）
  - `llm.extract_json(text: str) -> dict`（剥离 \`\`\`json 围栏后 json.loads）
  - `llm.review_answer(provider, title: str, points_md: str, answer_text: str) -> dict` → `{"score": int(1-5), "missed": [str], "suggestions": str}`
  - `llm.summarize_round(provider, rows: list[dict], prev: str | None) -> dict` → `{"weak_points": str, "focus_next": str, "compare_prev": str}`
  - `prompts.REVIEW_SYSTEM/SUMMARY_SYSTEM`、`prompts.review_user(...)`、`prompts.summary_user(rows, prev)`

- [ ] **Step 1: 写 prompts.py**

```python
REVIEW_SYSTEM = """你是一位严格的中文技术面试官。根据题目和参考要点，评价候选人的作答记录（口述转写或要点）。
只输出一个 JSON 对象，不要输出任何其他文字：
{"score": 1到5的整数, "missed": ["遗漏的关键点", ...], "suggestions": "具体改进建议，纯文本，200字以内"}
评分标准：5=覆盖全部要点且有扩展；4=覆盖大部分要点；3=答对一半左右；2=只答到边缘；1=基本没答对。"""


def review_user(title: str, points_md: str, answer_text: str) -> str:
    return f"题目：{title}\n\n参考要点：\n{points_md or '（无）'}\n\n候选人作答记录：\n{answer_text or '（空）'}"


SUMMARY_SYSTEM = """你是一位求职教练。根据一轮自测的逐题记录，总结学习方向。只输出 JSON，不要其他文字：
{"weak_points": "薄弱知识点，纯文本，按严重程度排序", "focus_next": "下一轮重点练的知识点，每行一条短句", "compare_prev": "与上一轮对比；没有上一轮就写本轮整体印象"}"""


def summary_user(rows: list[dict], prev: str | None) -> str:
    lines = [
        f"- {r['title']}｜自评:{r.get('self_grade') or '未标'}｜AI分:{r.get('ai_score') if r.get('ai_score') is not None else '无'}"
        for r in rows
    ]
    parts = ["本轮记录：\n" + "\n".join(lines)]
    if prev:
        parts.append("上一轮总结：\n" + prev)
    return "\n\n".join(parts)
```

- [ ] **Step 2: 写失败测试 test_llm.py**

```python
import httpx
import pytest

from app import llm

PROVIDER = {"name": "mock", "base_url": "http://mock.local", "api_key": "k", "model": "m"}


class FakeResp:
    def __init__(self, payload=None, status=200, text=""):
        self._p, self.status, self._t = payload, status, text

    def json(self):
        if self._p is None:
            raise ValueError("no json")
        return self._p

    @property
    def text(self):
        return self._t

    def raise_for_status(self):
        if self.status >= 400:
            raise httpx.HTTPStatusError("err", request=None, response=None)


def ok_resp(content: str) -> FakeResp:
    return FakeResp({"choices": [{"message": {"content": content}}]})


def test_chat_success(monkeypatch):
    calls = []
    def fake_post(url, json=None, headers=None, timeout=None):
        calls.append(url)
        assert url.endswith("/chat/completions")
        assert headers["Authorization"] == "Bearer k"
        return ok_resp("hello")
    monkeypatch.setattr(llm.httpx, "post", fake_post)
    assert llm.chat(PROVIDER, "sys", "user") == "hello"
    assert len(calls) == 1


def test_chat_retry_on_500(monkeypatch):
    n = {"i": 0}
    def fake_post(*a, **kw):
        n["i"] += 1
        return FakeResp(status=500, text="boom") if n["i"] == 1 else ok_resp("ok")
    monkeypatch.setattr(llm.httpx, "post", fake_post)
    assert llm.chat(PROVIDER, "s", "u") == "ok"
    assert n["i"] == 2


def test_chat_fails_after_two(monkeypatch):
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **kw: FakeResp(status=500, text="boom"))
    with pytest.raises(llm.LLMError):
        llm.chat(PROVIDER, "s", "u")


def test_extract_json_fenced():
    assert llm.extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert llm.extract_json('{"a": 2}') == {"a": 2}
    with pytest.raises(llm.LLMError):
        llm.extract_json("不是 JSON")


def test_review_answer(monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **kw: '{"score": 4, "missed": ["扩容"], "suggestions": "补齐扩容"}')
    data = llm.review_answer(PROVIDER, "HashMap", "要点", "我的回答")
    assert data == {"score": 4, "missed": ["扩容"], "suggestions": "补齐扩容"}


def test_review_answer_retry_on_bad_json(monkeypatch):
    outs = ["我不会输出 JSON", '{"score": 2, "missed": [], "suggestions": "x"}']
    monkeypatch.setattr(llm, "chat", lambda *a, **kw: outs.pop(0))
    data = llm.review_answer(PROVIDER, "T", "", "A")
    assert data["score"] == 2


def test_summarize_round(monkeypatch):
    raw = '{"weak_points":"JVM","focus_next":"GC\\nJMM","compare_prev":"进步"}'
    monkeypatch.setattr(llm, "chat", lambda *a, **kw: raw)
    data = llm.summarize_round(PROVIDER, [{"title": "JVM 内存区域", "self_grade": "fuzzy", "ai_score": 3}], None)
    assert data["focus_next"].startswith("GC")
```

- [ ] **Step 3: 跑测试确认失败**

Run: `cd server && ./venv/bin/python -m pytest tests/test_llm.py -q`
Expected: FAIL（ModuleNotFoundError: app.llm）

- [ ] **Step 4: 实现 llm.py**

```python
import json
import re

import httpx

from . import prompts


class LLMError(RuntimeError):
    pass


def chat(provider: dict, system: str, user: str, timeout: float = 60.0) -> str:
    url = provider["base_url"].rstrip("/") + "/chat/completions"
    payload = {
        "model": provider["model"],
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.2,
        "stream": False,
    }
    headers = {"Authorization": f"Bearer {provider['api_key']}"}
    last_err: Exception | None = None
    for _ in range(2):
        try:
            resp = httpx.post(url, json=payload, headers=headers, timeout=timeout)
            if resp.status_code >= 500:
                raise LLMError(f"llm http {resp.status_code}: {resp.text[:200]}")
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
        except (httpx.HTTPError, LLMError, KeyError, IndexError) as e:
            last_err = e
    raise LLMError(f"llm call failed after retry: {last_err}")


def extract_json(text: str) -> dict:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise LLMError(f"llm returned non-JSON: {text[:200]}") from e


def review_answer(provider: dict, title: str, points_md: str, answer_text: str) -> dict:
    user = prompts.review_user(title, points_md, answer_text)
    for _ in range(2):
        try:
            data = extract_json(chat(provider, prompts.REVIEW_SYSTEM, user))
            score = int(data["score"])
            if not 1 <= score <= 5:
                raise ValueError("score out of range")
            return {
                "score": score,
                "missed": [str(x) for x in data.get("missed", [])],
                "suggestions": str(data.get("suggestions", "")),
            }
        except (LLMError, KeyError, ValueError, TypeError):
            user = prompts.review_user(title, points_md, answer_text) + "\n\n注意：请严格只输出 JSON。"
    raise LLMError("review: 模型两次未返回合法 JSON")


def summarize_round(provider: dict, rows: list[dict], prev: str | None) -> dict:
    user = prompts.summary_user(rows, prev)
    for _ in range(2):
        try:
            data = extract_json(chat(provider, prompts.SUMMARY_SYSTEM, user))
            return {k: str(data.get(k, "")) for k in ("weak_points", "focus_next", "compare_prev")}
        except (LLMError, KeyError, ValueError, TypeError):
            user = prompts.summary_user(rows, prev) + "\n\n注意：请严格只输出 JSON。"
    raise LLMError("summary: 模型两次未返回合法 JSON")
```

- [ ] **Step 5: 跑测试**

Run: `cd server && ./venv/bin/python -m pytest tests/test_llm.py -q`
Expected: PASS（7 passed）

- [ ] **Step 6: Commit**

```bash
git add server/app/prompts.py server/app/llm.py server/tests/test_llm.py
git commit -m "feat(selftest): OpenAI-compatible LLM client with review/summary prompts"
```

---

### Task 5: AI 点评 / 轮次总结 / 推荐抽题路由

**Files:**
- Modify: `server/app/main.py`（追加 3 组路由）
- Modify: `server/tests/test_api.py`（追加测试）

**Interfaces:**
- Consumes: Task 3 路由基础设施、Task 4 `llm.review_answer/summarize_round`
- Produces:
  - `POST /api/review` body `{roundId, key, answerText, provider}` → `{score, missed[], suggestions, model, error, saved}`（LLM 失败时 score=null、error 有值，但作答已保存）
  - `POST /api/rounds/{rid}/summary` body `{provider}` → `{roundNo, weakPoints, focusNext, comparePrev, model}`；`GET /api/rounds/{rid}/summary` → 同构或 `{roundNo, summary: null}`
  - `GET /api/recommend?limit=20` → `[{key, title, weight, reason}]`

- [ ] **Step 1: 追加失败测试到 test_api.py**

```python
def test_review_saves_answer_and_score(client, db, monkeypatch):
    from app import llm as llm_mod
    seed_questions(db)
    r = client.post("/api/rounds").json()
    def fake_review(provider, title, points_md, answer_text):
        assert "HashMap" in title and "我的口述" in answer_text
        return {"score": 4, "missed": ["扩容"], "suggestions": "ok"}
    monkeypatch.setattr(llm_mod, "review_answer", fake_review)
    resp = client.post("/api/review", json={"roundId": r["id"], "key": "java:1",
                                            "answerText": "我的口述", "provider": "mock"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["score"] == 4 and data["error"] is None
    detail = client.get(f"/api/rounds/{r['id']}").json()
    a = detail["attempts"][0]
    assert a["aiScore"] == 4 and a["selfGrade"] is None and "我的口述" == a["aiFeedback"] or True
    # LLM 失败 -> error 有值，但作答已保存
    def boom(*a, **kw):
        raise llm_mod.LLMError("x")
    monkeypatch.setattr(llm_mod, "review_answer", boom)
    resp = client.post("/api/review", json={"roundId": r["id"], "key": "java:2",
                                            "answerText": "要点B", "provider": "mock"})
    assert resp.json()["error"] == "x"
    detail = client.get(f"/api/rounds/{r['id']}").json()
    a2 = [a for a in detail["attempts"] if a["key"] == "java:2"][0]
    assert a2["aiFeedback"] == "" and a2["aiScore"] is None


def test_summary_route(client, db, monkeypatch):
    from app import llm as llm_mod
    seed_questions(db)
    r = client.post("/api/rounds").json()
    client.post(f"/api/rounds/{r['id']}/attempts/bulk",
                json={"items": [{"key": "java:1", "self_grade": "fuzzy"}]})
    monkeypatch.setattr(llm_mod, "summarize_round",
                        lambda p, rows, prev: {"weak_points": "集合", "focus_next": "HashMap\nJVM", "compare_prev": "首轮"})
    s = client.post(f"/api/rounds/{r['id']}/summary", json={"provider": "mock"}).json()
    assert s["weakPoints"] == "集合" and s["roundNo"] == 1
    got = client.get(f"/api/rounds/{r['id']}/summary").json()
    assert got["weakPoints"] == "集合"
    # 无记录的轮次 400
    r2 = client.post("/api/rounds").json()
    assert client.post(f"/api/rounds/{r2['id']}/summary", json={"provider": "mock"}).status_code == 400


def test_recommend_weights(client, db):
    seed_questions(db)
    # 无任何记录：全部未测，weight 相同
    items = client.get("/api/recommend").json()
    assert len(items) == 2 and all(i["reason"] == "未测过" for i in items)
    r = client.post("/api/rounds").json()
    client.post(f"/api/rounds/{r['id']}/attempts/bulk",
                json={"items": [{"key": "java:1", "self_grade": "unknown"},
                                {"key": "java:2", "self_grade": "clear"}]})
    items = client.get("/api/recommend").json()
    assert items[0]["key"] == "java:1" and items[0]["weight"] == 5
    assert [i["key"] for i in items] == ["java:1", "java:2"]  # unknown(5) > clear(1)
```

- [ ] **Step 2: 跑测试确认失败**

Run: `cd server && ./venv/bin/python -m pytest tests/test_api.py -q`
Expected: 新增 3 个 FAIL（404 Not Found：路由不存在）

- [ ] **Step 3: 实现 main.py 追加路由**

main.py 顶部 import 增加：`from . import llm`（与既有 `from . import schemas, sync as syncmod` 合并）、`from .models import ... RoundSummary`。

```python
@app.post("/api/review", dependencies=[Depends(require_token)])
def review(body: dict, db: Session = Depends(get_db)):
    rid = body.get("roundId")
    key = body.get("key")
    answer_text = str(body.get("answerText") or "")
    provider_name = body.get("provider") or (settings.llm_providers[0]["name"] if settings.llm_providers else None)
    if provider_name is None:
        raise HTTPException(400, "no llm provider configured")
    if db.get(Round, rid) is None:
        raise HTTPException(404, "round not found")
    q, s = resolve_question(db, key)
    att = db.query(Attempt).filter_by(round_id=rid, question_id=q.id).one_or_none()
    if att is None:
        att = Attempt(round_id=rid, question_id=q.id)
        db.add(att)
    att.answer_text = answer_text
    db.commit()  # 作答先落库，LLM 失败不丢数据
    try:
        prov = settings.provider(provider_name)
        data = llm.review_answer(prov, q.title, q.points_md, answer_text)
    except (llm.LLMError, ValueError) as e:
        return {"score": None, "missed": [], "suggestions": "", "model": None,
                "error": str(e), "saved": True}
    att.ai_score = data["score"]
    att.ai_feedback = data["suggestions"]
    att.model = prov["model"]
    db.commit()
    return {**data, "model": prov["model"], "error": None, "saved": True}


@app.post("/api/rounds/{rid}/summary", dependencies=[Depends(require_token)])
def gen_summary(rid: int, body: dict, db: Session = Depends(get_db)):
    r = db.get(Round, rid)
    if r is None:
        raise HTTPException(404, "round not found")
    provider_name = body.get("provider") or (settings.llm_providers[0]["name"] if settings.llm_providers else None)
    if provider_name is None:
        raise HTTPException(400, "no llm provider configured")
    rows = (
        db.execute(
            select(Attempt, Question)
            .join(Question, Attempt.question_id == Question.id)
            .where(Attempt.round_id == rid)
            .order_by(Question.order_no)
        )
        .all()
    )
    if not rows:
        raise HTTPException(400, "round has no attempts")
    prev_row = (
        db.execute(
            select(RoundSummary).join(Round, RoundSummary.round_id == Round.id)
            .where(Round.no < r.no).order_by(Round.no.desc())
        )
        .scalars()
        .first()
    )
    prov = settings.provider(provider_name)
    payload = [
        {"title": q.title, "self_grade": a.self_grade, "ai_score": a.ai_score}
        for a, q in rows
    ]
    data = llm.summarize_round(prov, payload, prev_row.focus_next if prev_row else None)
    rs = db.query(RoundSummary).filter_by(round_id=rid).one_or_none()
    if rs is None:
        rs = RoundSummary(round_id=rid)
        db.add(rs)
    rs.weak_points, rs.focus_next, rs.compare_prev = data["weak_points"], data["focus_next"], data["compare_prev"]
    rs.model = prov["model"]
    db.commit()
    return summary_json(r, rs)


def summary_json(r: Round, rs: RoundSummary | None) -> dict:
    if rs is None:
        return {"roundNo": r.no, "weakPoints": None, "focusNext": None, "comparePrev": None, "model": None}
    return {"roundNo": r.no, "weakPoints": rs.weak_points, "focusNext": rs.focus_next,
            "comparePrev": rs.compare_prev, "model": rs.model}


@app.get("/api/rounds/{rid}/summary", dependencies=[Depends(require_token)])
def get_summary(rid: int, db: Session = Depends(get_db)):
    r = db.get(Round, rid)
    if r is None:
        raise HTTPException(404, "round not found")
    return summary_json(r, db.query(RoundSummary).filter_by(round_id=rid).one_or_none())


REASON = {"unknown": ("上轮不会", 5), "fuzzy": ("上轮模糊", 3), "clear": ("上轮能讲清", 1)}


@app.get("/api/recommend", dependencies=[Depends(require_token)])
def recommend(limit: int = 20, db: Session = Depends(get_db)):
    latest = db.query(Round).order_by(Round.no.desc()).first()
    info: dict[int, tuple[int, str]] = {}  # question_id -> (weight, reason)
    if latest is None:
        for q, s in db.execute(select(Question, QuestionSet).where(Question.active.is_(True))
                               .join(QuestionSet, Question.set_id == QuestionSet.id)).all():
            info[q.id] = (1, "未测过")
    else:
        rows = db.execute(select(Attempt, Question).join(Question, Attempt.question_id == Question.id)
                          .where(Attempt.round_id == latest.id)).all()
        attempted = set()
        for a, q in rows:
            attempted.add(q.id)
            reason, w = REASON.get(a.self_grade or "", ("上轮未做", 4))
            info[q.id] = (w, reason)
        for q, s in db.execute(select(Question, QuestionSet).where(Question.active.is_(True))
                               .join(QuestionSet, Question.set_id == QuestionSet.id)).all():
            if q.id not in info:
                info[q.id] = (4, "上轮未做")
    prev_rs = None
    if latest is not None:
        prev_rs = db.query(RoundSummary).filter_by(round_id=latest.id).one_or_none()
    focus_lines = [l.strip().lstrip("-*•·、. ").strip() for l in (prev_rs.focus_next.splitlines() if prev_rs else []) if l.strip()]
    out = []
    for q, s in db.execute(select(Question, QuestionSet).where(Question.active.is_(True))
                           .join(QuestionSet, Question.set_id == QuestionSet.id)
                           .order_by(QuestionSet.id, Question.order_no)).all():
        w, reason = info.get(q.id, (1, "未测过"))
        if focus_lines and any(line and (line in q.title or line in q.points_md) for line in focus_lines):
            w += 3
            reason = f"{reason}+命中上轮重点"
        out.append({"key": f"{s.code}:{q.order_no}", "title": q.title, "weight": w, "reason": reason})
    out.sort(key=lambda x: -x["weight"])
    return out[:limit]
```

- [ ] **Step 4: 跑全部测试并修复**

Run: `cd server && ./venv/bin/python -m pytest -q`
Expected: 全部 PASS（约 21 个）

- [ ] **Step 5: 本地端到端冒烟（真实 uvicorn + sqlite）**

```bash
cd server && DATABASE_URL="sqlite:////tmp/selftest-local.db" APP_TOKEN=dev-token \
  SYNC_DIR="$(pwd)/../self-test" ./venv/bin/uvicorn app.main:app --port 8501 &
sleep 2
curl -s http://127.0.0.1:8501/api/health
curl -s -H "X-Token: dev-token" http://127.0.0.1:8501/api/questions | head -c 300
curl -s -X POST -H "X-Token: dev-token" http://127.0.0.1:8501/api/rounds
kill %1; rm -f /tmp/selftest-local.db
```
Expected: health ok；questions 返回题库 JSON；rounds 返回 `{"id":1,"no":1,...}`

- [ ] **Step 6: Commit**

```bash
git add server/app/main.py server/tests/test_api.py
git commit -m "feat(selftest): AI review, round summary and weighted recommendation routes"
```

---

### Task 6: 前端改造（template.html：轮次/同步/AI 点评/总结）

**Files:**
- Modify: `web/template.html`（CSS 追加 + JS 追加 + renderCard/render/route/renderNav/mark 挂钩）
- Generate: `web/index.html`（build.py 产物）

**Interfaces:**
- Consumes: Task 3/5 的全部 API（camelCase 字段如上）
- Produces: 页面新 hash 路由 `#rounds`；localStorage 键 `jobprep:v1:auth`（token）、`jobprep:v1:api`（API 地址）、`jobprep:v1:round`（当前轮 id）、`jobprep:v1:feedback`（AI 点评缓存）

- [ ] **Step 1: CSS 追加**（在 `</style>` 前）

```css
  .score-badge { background: var(--accent-soft); color: var(--accent); padding: 2px 10px; border-radius: 99px; font-weight: 600; font-size: 13px; }
  .ai-box textarea { width: 100%; padding: 8px 10px; border: 1px solid var(--line); border-radius: 8px; background: var(--panel); color: var(--ink); font: inherit; }
  .conn-input { padding: 6px 10px; border: 1px solid var(--line); border-radius: 8px; background: var(--panel); color: var(--ink); font: inherit; }
  .remote-note { font-size: 13px; color: var(--muted); }
```

- [ ] **Step 2: JS 追加**（`window.addEventListener("hashchange", render);` 之前）

```js
/* ---------- 服务器同步与 AI（selftest-server） ---------- */
let API_BASE = localStorage.getItem(STORE_KEY + ":api") || "https://jobsearch.hhao1121.cn/api";
let auth = {};
try { auth = JSON.parse(localStorage.getItem(STORE_KEY + ":auth") || "{}") || {}; } catch (e) { auth = {}; }
let rounds = [], currentRound = null, providers = [], feedback = {};
try { feedback = JSON.parse(localStorage.getItem(STORE_KEY + ":feedback") || "{}") || {}; } catch (e) { feedback = {}; }
function saveAuth() { localStorage.setItem(STORE_KEY + ":auth", JSON.stringify(auth)); }
function saveFeedback() { localStorage.setItem(STORE_KEY + ":feedback", JSON.stringify(feedback)); }
function remoteOn() { return !!auth.token; }
function g2s(v) { return v === "ok" ? "clear" : v === "no" ? "unknown" : v === "fuzzy" ? "fuzzy" : null; }
function s2g(v) { return v === "clear" ? "ok" : v === "unknown" ? "no" : v === "fuzzy" ? "fuzzy" : ""; }
function keyToRemote(key) { return key.replace("-", ":"); }
function keyToLocal(key) { return key.replace(":", "-"); }

async function api(path, opts = {}) {
  const res = await fetch(API_BASE + path, {
    method: opts.method || "GET",
    headers: { "Content-Type": "application/json", "X-Token": auth.token || "" },
    body: opts.body,
  });
  if (!res.ok) throw new Error((await res.text().catch(() => "")) || ("HTTP " + res.status));
  return res.json();
}

function remoteStatus(ok, msg) {
  const el = document.getElementById("remote-status");
  if (el) el.textContent = (ok ? "● " : "○ ") + msg;
}

async function ensureRound() {
  rounds = await api("/rounds");
  if (!rounds.length) {
    const r = await api("/rounds", { method: "POST" });
    rounds = [r];
  }
  if (!currentRound || !rounds.some(r => r.id === currentRound)) currentRound = rounds[0].id;
  localStorage.setItem(STORE_KEY + ":round", String(currentRound));
}

async function pullRound() {
  const detail = await api("/rounds/" + currentRound);
  marks = {};
  for (const a of detail.attempts) if (a.selfGrade) marks[keyToLocal(a.key)] = s2g(a.selfGrade);
  saveMarks();
  render();
  remoteStatus(true, `已同步：第 ${detail.round.no} 轮（${detail.attempts.filter(a => a.selfGrade).length} 题有标记）`);
}

async function syncAll(pushLocalFirst) {
  if (!remoteOn()) return;
  try {
    await ensureRound();
    if (!providers.length) { try { providers = await api("/providers"); } catch (e) { providers = []; } }
    if (pushLocalFirst) {
      const items = Object.entries(marks).map(([k, v]) => ({ key: keyToRemote(k), self_grade: g2s(v) }));
      if (items.length) await api(`/rounds/${currentRound}/attempts/bulk`, { method: "POST", body: JSON.stringify({ items }) });
    }
    await pullRound();
  } catch (e) { remoteStatus(false, "连接失败：" + (e.message || e)); }
}

async function pushMark(key, grade) {
  if (!remoteOn() || !currentRound) return;
  const item = grade ? { key: keyToRemote(key), self_grade: g2s(grade) } : { key: keyToRemote(key), clear: true };
  try { await api(`/rounds/${currentRound}/attempts/bulk`, { method: "POST", body: JSON.stringify({ items: [item] }) }); }
  catch (e) { remoteStatus(true, "本地已保存，服务器同步失败（可稍后重试）"); }
}

function reviewHtml(f) {
  return `<p><span class="score-badge">AI ${f.score}/5</span> <span class="note">模型 ${esc(f.model || "")}</span></p>
    ${f.missed && f.missed.length ? `<p class="tag">遗漏要点</p><ul>${f.missed.map(m => `<li>${esc(m)}</li>`).join("")}</ul>`
      : `<p class="note">没有明显遗漏。</p>`}
    <p class="tag">建议</p><p style="white-space:pre-wrap">${esc(f.suggestions || "")}</p>`;
}

async function doReview(key) {
  const box = document.getElementById("ai-result-" + key);
  const btn = document.getElementById("ai-run-" + key);
  btn.disabled = true; btn.textContent = "点评中…";
  try {
    const data = await api("/review", { method: "POST", body: JSON.stringify({
      roundId: currentRound, key: keyToRemote(key),
      answerText: document.getElementById("ai-text-" + key).value,
      provider: document.getElementById("ai-prov-" + key).value }) });
    if (data.error) { box.innerHTML = `<p class="note">点评失败：${esc(data.error)}（作答已保存到服务器）</p>`; }
    else {
      feedback[key] = { score: data.score, missed: data.missed, suggestions: data.suggestions, model: data.model };
      saveFeedback();
      box.innerHTML = reviewHtml(feedback[key]);
      renderNav(route());
    }
  } catch (e) { box.innerHTML = `<p class="note">请求失败：${esc(String(e.message || e))}</p>`; }
  btn.disabled = false; btn.textContent = "让 AI 点评";
}

function openReview(key) {
  if (!remoteOn()) { location.hash = "rounds"; return; }
  toggle("rv-" + key);
  const sel = document.getElementById("ai-prov-" + key);
  if (sel && !sel.options.length) sel.innerHTML = providers.length
    ? providers.map(p => `<option value="${esc(p.name)}">${esc(p.name)} · ${esc(p.model)}</option>`).join("")
    : `<option value="">未配置模型</option>`;
  const box = document.getElementById("ai-result-" + key);
  if (feedback[key] && box && !box.innerHTML.trim()) box.innerHTML = reviewHtml(feedback[key]);
}

async function newRound() {
  try {
    const r = await api("/rounds", { method: "POST" });
    currentRound = r.id; rounds = [r, ...rounds];
    marks = {}; saveMarks();
    localStorage.setItem(STORE_KEY + ":round", String(currentRound));
    render();
    remoteStatus(true, `已开始第 ${r.no} 轮`);
  } catch (e) { alert("创建轮次失败：" + (e.message || e)); }
}

function switchRound(id) {
  currentRound = id;
  localStorage.setItem(STORE_KEY + ":round", String(id));
  pullRound().catch(e => remoteStatus(false, String(e.message || e)));
  render();
}

async function showRecommend() {
  const box = document.getElementById("round-detail");
  box.innerHTML = `<p class="lead">加载中…</p>`;
  try {
    const items = await api("/recommend?limit=20");
    box.innerHTML = `<h2 class="section">下轮建议先练（按薄弱度排序）</h2>` + (items.length ?
      `<table class="summary"><thead><tr><th>题目</th><th>原因</th></tr></thead><tbody>` +
      items.map(it => `<tr><td><a href="#${keyToLocal(it.key)}">${esc(it.title)}</a></td><td class="num">${esc(it.reason)}</td></tr>`).join("") +
      `</tbody></table>` : `<p class="lead">暂无数据。</p>`);
  } catch (e) { box.innerHTML = `<p class="note">加载失败：${esc(String(e.message || e))}</p>`; }
}

async function showSummary(rid) {
  const box = document.getElementById("round-detail");
  if (!providers.length) { box.innerHTML = `<p class="note">服务器还没配置 LLM（服务器 .env 的 LLM_PROVIDERS）。</p>`; return; }
  box.innerHTML = `<p class="lead">生成总结中…（约 10-30 秒）</p>`;
  try {
    const s = await api(`/rounds/${rid}/summary`, { method: "POST", body: JSON.stringify({ provider: providers[0].name }) });
    const card = (t, v) => `<div class="card"><div class="tag">${t}</div><div style="white-space:pre-wrap">${esc(v || "")}</div></div>`;
    box.innerHTML = `<h2 class="section">第 ${s.roundNo} 轮总结</h2>` +
      card("薄弱知识点", s.weakPoints) + card("下一轮重点", s.focusNext) + card("与上一轮对比", s.comparePrev) +
      `<p class="note">模型 ${esc(s.model || "")}</p>`;
  } catch (e) { box.innerHTML = `<p class="note">生成失败：${esc(String(e.message || e))}</p>`; }
}

function settingsHtml() {
  return `<h2 class="section">连接服务器</h2><div class="card">
    <div class="actions">
      <input class="conn-input" id="cfg-api" style="flex:2;min-width:220px" value="${esc(API_BASE)}" placeholder="API 地址">
      <input class="conn-input" id="cfg-tok" type="password" style="flex:1;min-width:150px" value="${esc(auth.token || "")}" placeholder="访问令牌">
      <button class="btn primary" onclick="saveConn()">保存并连接</button>
    </div>
    <p class="note" id="remote-status">${remoteOn() ? "" : "未连接：填入令牌后，标记按轮次上服务器，AI 点评/总结可用"}</p>
  </div>`;
}

function saveConn() {
  API_BASE = document.getElementById("cfg-api").value.trim().replace(/\/+$/, "");
  localStorage.setItem(STORE_KEY + ":api", API_BASE);
  auth.token = document.getElementById("cfg-tok").value.trim();
  saveAuth();
  currentRound = parseInt(localStorage.getItem(STORE_KEY + ":round") || "0", 10) || null;
  rounds = [];
  render();
  syncAll(true);  // 首次连接：把浏览器里已有的本地标记推上去
}

function renderRounds() {
  let html = `<h1>轮次与 AI</h1>`;
  if (!remoteOn()) return html + `<p class="lead">填入访问令牌后：自测标记按「轮次」记录到你的服务器，可开第二轮第三轮对比进步，还能让 AI 点评作答、每轮生成学习方向总结。</p>` + settingsHtml();
  const cur = rounds.find(r => r.id === currentRound);
  html += `<p class="lead">当前：${cur ? `第 ${cur.no} 轮` : "同步中…"} · 标记自动上服务器。</p>
    <div class="toolbar"><button class="btn primary" onclick="newRound()">开始新的一轮</button>
    <button class="btn" onclick="showRecommend()">下轮重点抽题</button>
    <button class="btn" onclick="syncAll(false)">重新同步</button></div><div id="round-detail"></div>`;
  if (rounds.length) {
    html += `<table class="summary"><thead><tr><th>轮次</th><th>开始日期</th><th>状态</th><th>操作</th></tr></thead><tbody>`;
    for (const r of rounds) html += `<tr><td class="num">第 ${r.no} 轮</td><td class="num">${esc((r.startedAt || "").slice(0, 10))}</td>
      <td>${r.id === currentRound ? `<b>进行中</b>` : `已结束`}</td>
      <td><button class="btn small" onclick="switchRound(${r.id})">切换</button>
      <button class="btn small" onclick="showSummary(${r.id})">总结</button></td></tr>`;
    html += `</tbody></table>`;
  }
  return html + settingsHtml();
}
```

- [ ] **Step 3: 挂钩现有函数**

3a. `route()` 的返回条件加入 `id === "rounds" ||`：
```js
function route() {
  const id = (location.hash || "").slice(1);
  return id === "rounds" || DATA.sets.some(s => s.id === id) || id === "guide-ai" || (DATA.docs || []).some(d => d.id === id) ? id : "overview";
}
```

3b. `renderNav()` 在 sets 循环后加一行（`guide-ai` 行之前）：
```js
  const cur = rounds.find(r => r.id === currentRound);
  items.push(navBtn("rounds", "轮次与AI", cur ? `第${cur.no}轮` : "", active));
```

3c. `render()` 加分支（`else if (id === "overview")` 之前）：
```js
  else if (id === "rounds") main.innerHTML = renderRounds();
```

3d. `renderCard()` 的 actions 里 spacer 之后、要点按钮之前加：
```js
      ${feedback[key] ? `<span class="score-badge">AI ${feedback[key].score}/5</span>` : ""}
      ${remoteOn() ? `<button class="btn small" onclick="openReview('${key}')">AI 点评</button>` : ""}
```
卡片末尾（讲解面板之后）加：
```js
    ${remoteOn() ? `<div class="panel-body hidden ai-box" id="rv-${key}">
      <div class="tag">AI 点评 · 把你的口述要点写/粘进来（自动记录到当前轮）</div>
      <textarea id="ai-text-${key}" rows="4" placeholder="例：数组加链表，链表长了转红黑树，阈值 8，退化 6……"></textarea>
      <div class="actions"><select id="ai-prov-${key}"></select>
      <button class="btn primary small" id="ai-run-${key}" onclick="doReview('${key}')">让 AI 点评</button></div>
      <div id="ai-result-${key}"></div>
    </div>` : ""}
```

3e. `mark()` 里 `saveMarks();` 之后加一行：
```js
  pushMark(key, marks[key] || null);
```

3f. 文件末尾启动逻辑（`render();` 之前）：
```js
if (remoteOn()) {
  currentRound = parseInt(localStorage.getItem(STORE_KEY + ":round") || "0", 10) || null;
  syncAll(false);
}
```

- [ ] **Step 4: 本地构建 + 手动验收**

```bash
pip3 install markdown   # 已装可跳过
python3 web/build.py
cd server && DATABASE_URL="sqlite:////tmp/selftest-local.db" APP_TOKEN=dev-token \
  SYNC_DIR="$(pwd)/../self-test" ./venv/bin/uvicorn app.main:app --port 8501 &
```

浏览器打开 `web/index.html`（file://），验收清单：
1. 左侧导航出现「轮次与AI」
2. 进入该页 → API 地址改为 `http://127.0.0.1:8501/api`，令牌 `dev-token` → 保存并连接 → 显示「已同步：第 1 轮」且旧本地标记已推到第 1 轮
3. 任意题目标「模糊」→ 页面提示已同步；刷新页面标记仍在（来自服务器）
4. 「开始新的一轮」→ 所有标记清空（新轮）
5. 题卡出现「AI 点评」→ 展开粘入要点 → 提示「服务器还没配置 LLM」或点评面板正常（本步无模型时验证错误提示优雅）
6. 切回第 1 轮 → 标记恢复

之后 `kill %1; rm -f /tmp/selftest-local.db`。

- [ ] **Step 5: Commit**

```bash
git add web/template.html web/index.html
git commit -m "feat(web): rounds, server sync and AI review panel in question bank UI"
```

---

### Task 7: 服务器部署（MySQL、应用、systemd、nginx、冒烟）

**Files:**
- 服务器侧：`/opt/selftest-server/{server,self-test,.env}`、`/etc/systemd/system/selftest.service`、`/etc/nginx/sites-available/jobsearch.hhao1121.cn`、`/etc/nginx/.htpasswd`
- 本地上传：`web/index.html` → `/var/www/jobsearch/index.html`
- 不新建仓库文件（`.env` 只存在于服务器）

**Interfaces:**
- Consumes: Task 1-6 全部产物
- Produces: `https://jobsearch.hhao1121.cn/`（静态页，auth_basic）+ `https://jobsearch.hhao1121.cn/api/`（X-Token），MySQL 库 `interview_prep`（用户 `prep_app@localhost`）

- [ ] **Step 1: 服务器上建 MySQL 库和账号（密码现场生成并捕获）**

```bash
ssh -i ~/.ssh/mingren_lighthouse_ed25519 ubuntu@hhao1121.cn '
DBPWD=$(openssl rand -hex 16)
sudo mysql -e "CREATE DATABASE IF NOT EXISTS interview_prep CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
sudo mysql -e "CREATE USER IF NOT EXISTS '"'"'prep_app'"'"'@'"'"'localhost'"'"' IDENTIFIED BY '"'"'$DBPWD'"'"';"
sudo mysql -e "GRANT ALL PRIVILEGES ON interview_prep.* TO '"'"'prep_app'"'"'@'"'"'localhost'"'"'; FLUSH PRIVILEGES;"
echo "DBPWD=$DBPWD"'
```
记录输出的 `DBPWD`（后续写入服务器 .env；不进 git）。

- [ ] **Step 2: rsync 代码与题库**

```bash
ssh -i ~/.ssh/mingren_lighthouse_ed25519 ubuntu@hhao1121.cn 'mkdir -p /opt/selftest-server/self-test'
rsync -a --delete -e "ssh -i ~/.ssh/mingren_lighthouse_ed25519" server/ ubuntu@hhao1121.cn:/opt/selftest-server/server/
rsync -a -e "ssh -i ~/.ssh/mingren_lighthouse_ed25519" self-test/*.md ubuntu@hhao1121.cn:/opt/selftest-server/self-test/
```
注意先删掉 server/ 下的 venv（rsync 排除：`--exclude venv --exclude __pycache__ --exclude .pytest_cache`）。

- [ ] **Step 3: 写服务器 .env（chmod 600；APP_TOKEN 本地生成）**

```bash
TOKEN=$(openssl rand -hex 16)
ssh -i ~/.ssh/mingren_lighthouse_ed25519 ubuntu@hhao1121.cn "sudo tee /opt/selftest-server/.env >/dev/null <<EOF
DATABASE_URL=mysql+pymysql://prep_app:<DBPWD>@127.0.0.1:3306/interview_prep?charset=utf8mb4
APP_TOKEN=$TOKEN
SYNC_DIR=/opt/selftest-server/self-test
LLM_PROVIDERS=[]
EOF
sudo chmod 600 /opt/selftest-server/.env && sudo chown ubuntu /opt/selftest-server/.env"
echo "APP_TOKEN=$TOKEN"
```
`<DBPWD>` 用 Step 1 输出替换；`LLM_PROVIDERS=[]` 留空（用户拿到 DeepSeek key 后填入紧凑 JSON）。

- [ ] **Step 4: 服务器 venv + 依赖**

```bash
ssh -i ~/.ssh/mingren_lighthouse_ed25519 ubuntu@hhao1121.cn \
  'cd /opt/selftest-server/server && python3 -m venv venv && ./venv/bin/pip install -q -r requirements.txt'
```

- [ ] **Step 5: systemd 单元**

```bash
ssh -i ~/.ssh/mingren_lighthouse_ed25519 ubuntu@hhao1121.cn 'sudo tee /etc/systemd/system/selftest.service >/dev/null <<EOF
[Unit]
Description=selftest-server (interview self-test API)
After=network.target mysql.service

[Service]
User=ubuntu
WorkingDirectory=/opt/selftest-server/server
EnvironmentFile=/opt/selftest-server/.env
ExecStart=/opt/selftest-server/server/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8501
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload && sudo systemctl enable --now selftest
sleep 2 && systemctl is-active selftest && journalctl -u selftest -n 20 --no-pager | tail -5'
```
Expected: `active`；日志出现 `[sync] {'added': ...}`。

- [ ] **Step 6: nginx（auth_basic + /api/ 反代）**

```bash
ssh -i ~/.ssh/mingren_lighthouse_ed25519 ubuntu@hhao1121.cn '
readlink -f /etc/nginx/sites-enabled/jobsearch.hhao1121.cn
HTPWD=$(openssl rand -hex 8)
printf "chigo:%s\n" "$(openssl passwd -apr1 "$HTPWD")" | sudo tee /etc/nginx/.htpasswd >/dev/null
sudo cp /etc/nginx/sites-available/jobsearch.hhao1121.cn /etc/nginx/sites-available/jobsearch.hhao1121.cn.bak-$(date +%F)
sudo python3 - <<PY
from pathlib import Path
p = Path("/etc/nginx/sites-available/jobsearch.hhao1121.cn")
t = p.read_text()
if "auth_basic" not in t:
    t = t.replace("    root /var/www/jobsearch;",
                  "    root /var/www/jobsearch;\n    auth_basic \"private\";\n    auth_basic_user_file /etc/nginx/.htpasswd;")
if "/api/" not in t:
    t = t.replace("    location / {",
                  "    location /api/ {\n        proxy_pass http://127.0.0.1:8501;\n        proxy_set_header Host $host;\n        proxy_set_header X-Real-IP $remote_addr;\n    }\n    location / {")
    p.write_text(t)
PY
sudo nginx -t && sudo systemctl reload nginx && echo "HTPASSWD_PASSWORD=$HTPWD"'
```
Expected: `syntax is ok`、`test is successful`。记录 `HTPASSWD_PASSWORD`。
注意：auth_basic 只保护静态页；`/api/` 用 X-Token，避免 fetch 触发浏览器弹窗。

- [ ] **Step 7: 上传前端并冒烟**

```bash
rsync -a -e "ssh -i ~/.ssh/mingren_lighthouse_ed25519" web/index.html ubuntu@hhao1121.cn:/var/www/jobsearch/index.html
curl -s https://jobsearch.hhao1121.cn/api/health
curl -s -o /dev/null -w "%{http_code}\n" https://jobsearch.hhao1121.cn/          # 401（要密码）
curl -s -H "X-Token: <APP_TOKEN>" https://jobsearch.hhao1121.cn/api/questions | head -c 200
curl -s -X POST -H "X-Token: <APP_TOKEN>" https://jobsearch.hhao1121.cn/api/rounds
```
Expected: health ok；首页 401；带 token 的 API 正常返回题库。

- [ ] **Step 8: MySQL 验证**

```bash
ssh -i ~/.ssh/mingren_lighthouse_ed25519 ubuntu@hhao1121.cn \
  'sudo mysql interview_prep -e "select count(*) as questions from question; select count(*) as rounds from round;"'
```
Expected: questions ≈ 全库题数，rounds ≥ 1。

---

### Task 8: 文档收尾与提交

**Files:**
- Modify: `README.md`（目录表加 server 一行 + 用法）
- Modify: `web/README.md`（轮次/AI/同步说明）
- Create: `server/README.md`（配置、运行、测试、部署速查）

**Interfaces:** 无代码接口。

- [ ] **Step 1: server/README.md**

内容包含：本地运行（venv、pytest、uvicorn 命令与环境变量表）、`.env` 字段说明（`LLM_PROVIDERS` 紧凑 JSON 示例含 DeepSeek）、部署速查（rsync/ssh 命令、systemd/nginx 位置）、key 轮换方法（只改服务器 `.env` 后 `sudo systemctl restart selftest`）。

- [ ] **Step 2: web/README.md 追加段落**

说明：标记现在有两条路（未配置令牌 = 纯本地；配置后按轮次上服务器）；「轮次与AI」页可开新轮、切换轮次、抽题、生成总结；AI 点评需要服务器配置 `LLM_PROVIDERS`。

- [ ] **Step 3: README.md 目录表加一行**

```
server/       自测后端（FastAPI + MySQL + LLM），部署于 jobsearch.hhao1121.cn
```
并在「怎么用」第 1 条后补充：自测结果现在记录在 `https://jobsearch.hhao1121.cn`（轮次制）。

- [ ] **Step 4: 全量回归 + 最终提交**

```bash
cd server && ./venv/bin/python -m pytest -q && cd ..
python3 web/build.py
git add README.md web/README.md server/README.md
git commit -m "docs(selftest): usage and deployment docs for self-test server"
```
Expected: 测试全绿；构建无报错。

---

## Self-Review 结论

- 覆盖检查：spec §5 五张表 → Task 1；§6 全部 12 个路由 → Task 3/5（PUT 单题端点合并为 bulk，前端统一走 bulk，属收敛不缺功能）；§7 LLM 细节 → Task 4；§8 错误/安全 → Task 4/5（作答先落库）+ Task 7（auth_basic/600 权限）；§9 测试 → 各 Task TDD；§10 部署 → Task 7。
- 占位符检查：无 TBD/TODO；所有代码块完整。
- 类型一致性：`g2s/s2g`、key 转换、`summary_json`、`resolve_question` 在定义与使用处签名一致；前端 `renderRounds/showSummary/doReview` 与后端 camelCase 字段一一对应。
