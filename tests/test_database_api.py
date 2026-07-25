from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.database import Base, SessionLocal
from app.main import app
from app.schemas import ChatResponse
import app.routes as routes


@pytest.fixture(autouse=True)
def sqlite_db(monkeypatch):
    monkeypatch.setenv("USER_ID_SALT", "test-salt")
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SessionLocal.configure(bind=engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture(autouse=True)
def fake_agent(monkeypatch):
    def _fake_chat(request):
        return ChatResponse(
            answer=f"回答：{request.message}",
            sources=[],
            used_llm=False,
            cards=[],
        )

    monkeypatch.setattr(routes, "chat_with_agent", _fake_chat)


@pytest.fixture()
def client():
    return TestClient(app)


def test_create_anonymous_user(client):
    response = client.get("/api/profile")
    assert response.status_code == 200
    assert response.json()["role"] == "unknown"


def test_save_and_read_profile(client):
    headers = {"X-User-ID": "student-a"}
    payload = {"campus": "闵行校区", "grade": "2026", "major": "计算机", "role": "student"}
    put_response = client.put("/api/profile", json=payload, headers=headers)
    assert put_response.status_code == 200

    get_response = client.get("/api/profile", headers=headers)
    assert get_response.status_code == 200
    assert get_response.json()["campus"] == "闵行校区"
    assert get_response.json()["major"] == "计算机"


def test_first_chat_creates_session(client):
    response = client.post(
        "/api/chat",
        json={"message": "报到当天要做什么"},
        headers={"X-User-ID": "student-a"},
    )
    body = response.json()
    assert response.status_code == 200
    assert body["session_id"]
    assert body["answer"] == "回答：报到当天要做什么"


def test_second_chat_reuses_session(client):
    headers = {"X-User-ID": "student-a"}
    first = client.post("/api/chat", json={"message": "第一问"}, headers=headers).json()
    second = client.post(
        "/api/chat",
        json={"message": "第二问", "session_id": first["session_id"]},
        headers=headers,
    ).json()
    assert second["session_id"] == first["session_id"]

    messages = client.get(f"/api/sessions/{first['session_id']}/messages", headers=headers).json()
    assert [message["role"] for message in messages["messages"]] == [
        "user",
        "assistant",
        "user",
        "assistant",
    ]


def test_users_cannot_read_other_user_sessions(client):
    first = client.post(
        "/api/chat",
        json={"message": "只属于 A"},
        headers={"X-User-ID": "student-a"},
    ).json()
    response = client.get(
        f"/api/sessions/{first['session_id']}/messages",
        headers={"X-User-ID": "student-b"},
    )
    assert response.status_code == 404


def test_checklist_progress_save_and_read(client):
    headers = {"X-User-ID": "student-a"}
    payload = {"items": [{"item_key": "bring-id-card", "completed": True}]}
    put_response = client.put(
        "/api/checklists/freshman_checklist/progress",
        json=payload,
        headers=headers,
    )
    assert put_response.status_code == 200

    get_response = client.get("/api/checklists/freshman_checklist/progress", headers=headers)
    assert get_response.json()["progress"] == {"bring-id-card": True}


def test_feedback_save(client):
    headers = {"X-User-ID": "student-a"}
    session = client.post("/api/sessions", json={"title": "反馈测试"}, headers=headers).json()
    response = client.post(
        "/api/feedback",
        json={"session_id": session["id"], "rating": 1, "comment": "有帮助"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["id"] == 1


def test_chat_degrades_when_database_unavailable(client, monkeypatch):
    def _broken_session():
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(routes, "SessionLocal", _broken_session)
    response = client.post("/api/chat", json={"message": "数据库挂了也要回答"})
    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "回答：数据库挂了也要回答"
    assert body["session_id"] is None


def test_delete_session_cascades_messages(client):
    headers = {"X-User-ID": "student-a"}
    chat = client.post("/api/chat", json={"message": "待删除"}, headers=headers).json()
    session_id = chat["session_id"]
    before = client.get(f"/api/sessions/{session_id}/messages", headers=headers)
    assert len(before.json()["messages"]) == 2

    delete_response = client.delete(f"/api/sessions/{session_id}", headers=headers)
    assert delete_response.status_code == 200

    after = client.get(f"/api/sessions/{session_id}/messages", headers=headers)
    assert after.status_code == 404
