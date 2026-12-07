from app import learning_library
from app.resume_match import MatchResult, verify_citations
from .test_workspace import account_client


def test_library_files_and_index_are_account_scoped(client, db, monkeypatch, tmp_path):
    monkeypatch.setattr(learning_library, "_index", None)
    monkeypatch.setattr(learning_library, "RAG_DIR", tmp_path)
    monkeypatch.setattr(learning_library, "extract_pages", lambda source, mime: ["", "Redis 热点缓存需要合理配置 TTL。"])
    monkeypatch.setattr(learning_library, "embed", lambda texts, **kwargs: [[1.0]+[0.0]*511 for _ in texts])
    url = "/api/workspace/library"
    source = b"%PDF-1.7\nprivate original"
    with account_client(db, "alice") as alice, account_client(db, "bob") as bob:
        uploaded = alice.post(url + "/documents", content=source, headers={"X-Document-Name":"cache.pdf"})
        assert uploaded.status_code == 201
        doc = uploaded.json()
        duplicate = alice.post(url + "/documents", content=source)
        assert duplicate.json()["id"] == doc["id"]
        file = url + "/documents/" + doc["id"]
        assert bob.get(file + "/pdf").status_code == 404
        assert bob.get(url + "/documents").json() == []
        assert bob.post(url + "/ask", json={"question":"Redis 缓存"}).json()["sources"] == []
        assert bob.post(url + "/ask", json={"question":"Redis 缓存","document_id":doc["id"]}).status_code == 404
        assert alice.get(file + "/pdf").content == source
        hit = alice.post(url + "/ask", json={"question":"Redis 缓存"}).json()["sources"][0]
        assert hit["page"] == 2 and hit["document_id"] == doc["id"]
        assert alice.delete(file).status_code == 204
        assert alice.post(url + "/ask", json={"question":"Redis 缓存"}).json()["sources"] == []
    learning_library._index.close()


def test_resume_checks_quote_against_the_cited_span():
    assessment = MatchResult(role_fit=70,technical_fit=80,evidence_quality=70,summary="test",
                             matched=[{"requirement":"Redis","evidence":"Redis TTL","evidence_id":"E1"},
                                      {"requirement":"Kafka","evidence":"Kafka"}],
                             gaps=[],edits=["补充示例"],interview_topics=["缓存"])
    new = verify_citations({"assessment":assessment,"evidence":[{"id":"E1","text":"配置 Redis TTL 防止热点回源"}]})
    assert [item.requirement for item in new["assessment"].matched] == ["Redis"]
