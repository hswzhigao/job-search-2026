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
    from app.main import app

    with TestClient(app) as c:
        c.headers.update({"X-Token": "test-token"})
        yield c


AUTH = {"X-Token": "test-token"}
