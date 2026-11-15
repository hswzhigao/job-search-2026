"""Frontend catalog and server references must use the same stable question identities."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("web_build", ROOT / "web/build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def test_frontend_backend_question_identity_and_teaching_match():
    from app.sync import parse_set as server_parse

    for filename, code in build.SETS:
        path = ROOT / "self-test" / filename
        frontend = build.parse_set(path, code)
        backend = server_parse(path)
        front_questions = [q for section in frontend["sections"] for q in section["questions"]]
        back_questions = [q for section in backend["sections"] for q in section["questions"]]
        assert [q["n"] for q in front_questions] == [q["n"] for q in back_questions]
        for front, back in zip(front_questions, back_questions):
            assert front["teaching"]["spoken"] in back["points_md"]
            assert front["points"]


def test_rewritten_checklist_does_not_reuse_old_task_marks():
    html = build.parse_doc("prep", ROOT / "interview/面试准备清单.md")
    assert 'data-task="prep-20261115-1"' in html
    assert 'data-task="prep-1"' not in html
