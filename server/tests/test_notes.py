from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.schema import CreateTable
from sqlalchemy.dialects import mysql

from app.models import TechNote


def path():
    return '/api/tech-notes/' + str(uuid4())


def test_notes_auth_and_origin(client):
    assert client.get('/api/tech-notes', headers={'X-Token': ''}).status_code == 401
    assert client.put(path(), headers={'X-Token': ''}, json={'revision': 0}).status_code == 401
    assert client.get('/api/tech-notes', headers={'Origin': 'https://elsewhere.test'}).status_code == 403
    assert client.get('/api/tech-notes', headers={'Origin': 'http://testserver'}).status_code == 200


def test_note_roundtrip_and_idempotent_create(client, db):
    p = path()
    text = '第一行\n\n我的理解：模型选工具。\n  1. 检查参数\n  2. 权限检查\n\t缩进与 emoji 📝 <script>只是文本</script>'
    r = client.put(p, json={'revision': 0, 'title': 'Tool Calling', 'body': text})
    assert r.status_code == 200 and r.headers['cache-control'] == 'no-store'
    a = r.json()
    assert a['revision'] == 1 and a['body'] == text and a['updatedAt'].endswith('+00:00')
    assert client.put(p, json={'revision': 0, 'title': 'Tool Calling', 'body': text}).json()['revision'] == 1
    assert len(client.get('/api/tech-notes').json()) == 1
    assert db.scalar(select(TechNote)).body == text
    a = client.put(p, json={'revision': 1, 'title': '修改', 'body': text + '\n第三段'}).json()
    assert a['revision'] == 2
    assert client.get(p).json()['body'] == text + '\n第三段'


def test_conflict_preserves_newer_note_and_soft_delete(client):
    p = path()
    client.put(p, json={'revision': 0, 'title': '原始'})
    a = client.put(p, json={'revision': 1, 'title': '设备 A'}).json()
    conflict = client.put(p, json={'revision': 1, 'title': '设备 B'})
    assert conflict.status_code == 409
    assert conflict.json()['detail']['current']['title'] == '设备 A'
    a = client.put(p, json={'revision': a['revision'], 'title': a['title'], 'deleted': True}).json()
    assert client.get('/api/tech-notes').json() == []
    assert client.get('/api/tech-notes?include_deleted=true').json()[0]['deleted'] is True
    a = client.put(p, json={'revision': a['revision'], 'title': a['title'], 'deleted': False}).json()
    assert a['revision'] == 4 and client.get('/api/tech-notes').json()[0]['title'] == '设备 A'


def test_validation_and_long_mysql_text(client):
    p = path()
    for body in [{'revision': True}, {'revision': '0'}, {'revision': -1}, {'revision': 0, 'deleted': 1},
                 {'revision': 0, 'extra': 'x'}, {'revision': 0, 'title': 'x'*201}, {'revision': 0, 'body': 'x'*200001}]:
        assert client.put(p, json=body).status_code == 422
    assert client.put('/api/tech-notes/not-a-uuid', json={'revision': 0}).status_code == 422
    assert client.put(p, json={'revision': 1}).status_code == 404
    text = '多行笔记\n' * 15000
    assert client.put(p, json={'revision': 0, 'body': text}).json()['body'] == text
    assert 'MEDIUMTEXT' in str(CreateTable(TechNote.__table__).compile(dialect=mysql.dialect()))
