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
