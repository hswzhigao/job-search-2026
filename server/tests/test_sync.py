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
    assert codes == ["java", "middleware", "design", "ai", "go", "projects", "scenarios", "targeted"]


def test_teaching_update_preserves_existing_attempt(tmp_path, db):
    from app.models import Attempt, Round

    write_md(tmp_path, MD)
    sync_all(str(tmp_path), db)
    question = db.query(Question).filter_by(order_no=1).one()
    original_id = question.id
    round_row = Round(no=1)
    db.add(round_row)
    db.flush()
    db.add(Attempt(round_id=round_row.id, question_id=original_id,
                   self_grade="fuzzy", answer_text="我自己的首次回答"))
    db.commit()
    added = "\n\n#### 详细讲解\n\n理解桶和冲突。\n\n#### 口语回答\n\n> 我先分桶再比较。\n\n#### 追问与边界\n\n不能把单次操作当业务原子性。\n"
    changed = MD.replace("- [ ] 2.", added + "\n- [ ] 2.")
    write_md(tmp_path, changed)
    result = sync_all(str(tmp_path), db)
    db.expire_all()
    updated = db.query(Question).filter_by(id=original_id).one()
    attempt = db.query(Attempt).one()
    assert result["updated"] == 1 and result["added"] == 0
    assert "口语回答" in updated.points_html and "我先分桶再比较" in updated.points_html
    assert attempt.question_id == original_id
    assert attempt.answer_text == "我自己的首次回答" and attempt.self_grade == "fuzzy"


def test_real_catalog_has_complete_teaching_without_cross_question_leakage():
    from app.question_content import question_blocks

    root = Path(__file__).resolve().parents[2] / "self-test"
    count = 0
    for filename, _, _ in SETS:
        blocks = list(question_blocks((root / filename).read_text()))
        assert len({q[0] for q in blocks}) == len(blocks)
        for _, _, points, teaching in blocks:
            count += 1
            assert points and len(teaching["explanation"]) >= 40
            assert len(teaching["spoken"]) >= 30 and teaching["followup"]
            assert "- [ ]" not in teaching["followup"]
            assert "## 结果" not in teaching["followup"]
    assert count == 186
