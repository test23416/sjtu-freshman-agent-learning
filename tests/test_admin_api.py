from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

import app.admin_routes as admin_routes
from app.main import app


def test_admin_page_available():
    client = TestClient(app)
    response = client.get("/admin")
    assert response.status_code == 200
    assert "知识库管理" in response.text


def test_admin_api_disabled_without_password(monkeypatch):
    monkeypatch.setattr(admin_routes, "ADMIN_PASSWORD", "")
    client = TestClient(app)
    response = client.get("/api/admin/knowledge")
    assert response.status_code == 503


def test_admin_api_rejects_wrong_password(monkeypatch):
    monkeypatch.setattr(admin_routes, "ADMIN_PASSWORD", "secret")
    client = TestClient(app)
    response = client.get("/api/admin/knowledge", headers={"X-Admin-Password": "bad"})
    assert response.status_code == 401


def test_admin_api_lists_manifest(monkeypatch):
    manifest_path = Path(".test_knowledge_manifest.json")
    manifest_path.write_text(
        """
        {
          "items": [
            {
              "id": "demo",
              "title": "测试资料",
              "category": "freshman_handbook",
              "year": "2026",
              "raw_file": "data/raw/demo.pdf",
              "knowledge_file": "data/knowledge/demo.md",
              "updated_at": "2026-07-25T00:00:00Z"
            }
          ]
        }
        """,
        encoding="utf-8",
    )
    monkeypatch.setattr(admin_routes, "ADMIN_PASSWORD", "secret")
    monkeypatch.setattr(admin_routes, "MANIFEST_PATH", manifest_path)

    try:
        client = TestClient(app)
        response = client.get("/api/admin/knowledge", headers={"X-Admin-Password": "secret"})

        assert response.status_code == 200
        assert response.json()["items"][0]["title"] == "测试资料"
    finally:
        manifest_path.unlink(missing_ok=True)


def test_admin_api_exports_zip(monkeypatch):
    manifest_path = Path(".test_knowledge_manifest.json")
    manifest_path.write_text('{"items":[]}', encoding="utf-8")
    monkeypatch.setattr(admin_routes, "ADMIN_PASSWORD", "secret")
    monkeypatch.setattr(admin_routes, "MANIFEST_PATH", manifest_path)

    try:
        client = TestClient(app)
        response = client.get(
            "/api/admin/knowledge/export",
            headers={"X-Admin-Password": "secret"},
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/zip"
        assert response.content.startswith(b"PK")
    finally:
        manifest_path.unlink(missing_ok=True)
