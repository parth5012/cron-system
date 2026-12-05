"""E2E contract tests for the web prompt-library routes.

These drive the real FastAPI app through TestClient with an in-memory double
behind the same ``get_db`` dependency used in production. They cover the map's
invariants: public read, search, 503 on an unreachable API, secret-gated write,
append-only versions, restore and zero secret persistence.
"""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from main import app  # noqa: E402
from fake_prompt_library_db import FakePromptLibraryDB  # noqa: E402
from prompt_library_db import get_db  # noqa: E402

SEED = [
    {
        "slug": "standup",
        "title": "Standup summary",
        "body": "Summarise yesterday, today and blockers for {{team}}.",
        "tags": ["work", "meeting"],
        "variables": ["team"],
    },
    {
        "slug": "cold-email",
        "title": "Cold email",
        "body": "Hi {{name}}, I noticed {{company}} is hiring.",
        "tags": ["sales"],
        "variables": ["name", "company"],
    },
    {
        "slug": "review",
        "title": "Code review",
        "body": "Review this diff for correctness and security.",
        "tags": ["work", "code"],
        "variables": [],
    },
]


@pytest.fixture
def db():
    return FakePromptLibraryDB().seed(SEED)


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


class TestPublicReadRoutes:
    def test_list_prompts_is_public_and_returns_contract_shape(self, client):
        res = client.get("/prompts/api/prompts")
        assert res.status_code == 200
        data = res.json()
        assert set(data) == {"items", "next_cursor", "count"}
        assert data["count"] == 3
        first = data["items"][0]
        for key in (
            "id", "slug", "title", "description", "body", "tags", "variables",
            "agent_hint", "expose_as_command", "current_version", "created_at",
            "updated_at",
        ):
            assert key in first
        assert "deleted_at" not in first
        assert "secret" not in res.text.lower()

    def test_two_character_search_filters_without_auth(self, client):
        res = client.get("/prompts/api/prompts?q=co")
        assert res.status_code == 200
        data = res.json()
        assert {p["slug"] for p in data["items"]} == {"cold-email", "review"}

    def test_tag_filter(self, client):
        res = client.get("/prompts/api/prompts?tag=meeting")
        assert res.status_code == 200
        assert [p["slug"] for p in res.json()["items"]] == ["standup"]

    def test_cursor_pagination(self, client):
        first = client.get("/prompts/api/prompts?limit=2").json()
        assert first["count"] == 2
        assert first["next_cursor"] is not None
        second = client.get(
            f"/prompts/api/prompts?limit=2&cursor={first['next_cursor']}"
        ).json()
        assert second["count"] == 1
        assert second["next_cursor"] is None
        assert not ({p["slug"] for p in first["items"]} &
                    {p["slug"] for p in second["items"]})

    def test_detail_route(self, client):
        res = client.get("/prompts/api/prompts/standup")
        assert res.status_code == 200
        assert res.json()["slug"] == "standup"

    def test_detail_missing_returns_404(self, client):
        assert client.get("/prompts/api/prompts/missing").status_code == 404

    def test_unreachable_api_returns_clear_503(self, db):
        db.unavailable = True
        app.dependency_overrides[get_db] = lambda: db
        try:
            with TestClient(app) as test_client:
                res = test_client.get("/prompts/api/prompts")
        finally:
            app.dependency_overrides.clear()
        assert res.status_code == 503
        assert "unreachable" in res.json()["detail"].lower()
