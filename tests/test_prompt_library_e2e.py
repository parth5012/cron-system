"""E2E contract tests for the web prompt-library routes.

These drive the real FastAPI app through TestClient with an in-memory double
behind the same ``get_db`` dependency used in production. They cover the map's
invariants: public read, search, 503 on an unreachable API, secret-gated write,
append-only versions, restore and zero secret persistence.
"""

import shutil
import subprocess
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


@pytest.fixture(autouse=True)
def admin_secret(monkeypatch):
    monkeypatch.setenv("ADMIN_SECRET", "topsecret-value")
    monkeypatch.setenv("PROMPT_CLIENT_TOKEN", "plugin-token-value")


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


class TestPromptsPage:
    def test_page_ships_at_prompts(self, client):
        res = client.get("/prompts")
        assert res.status_code == 200
        assert "text/html" in res.headers.get("content-type", "")
        body = res.text
        assert 'id="searchInput"' in body
        assert 'id="listwrap"' in body
        assert 'id="detail"' in body
        assert 'id="tagbar"' in body
        assert "/prompts/api" in body

    @pytest.mark.parametrize("alias", ["/prompt-library", "/prompt-library/"])
    def test_static_slug_alias_redirects_to_prompts(self, client, alias):
        """The static-slug URL people share must not 404."""
        res = client.get(alias, follow_redirects=False)
        assert res.status_code in (307, 308)
        assert res.headers["location"] == "/prompts"
        followed = client.get(alias)
        assert followed.status_code == 200
        assert 'id="searchInput"' in followed.text

    def test_two_char_search_filters_without_reload(self, client):
        """The page filters the loaded list client-side: no navigation on search."""
        body = client.get("/prompts").text
        assert "q.length < 2" in body
        assert "location.reload" not in body
        assert "window.location" not in body
        # The page fetches once and filters in memory.
        assert "haystack.includes(q)" in body

    def test_page_does_not_persist_secret_in_browser_storage(self, client):
        body = client.get("/prompts").text
        assert "localStorage.setItem" in body  # theme only
        assert "prompt-library-theme" in body
        for forbidden in ("sessionStorage", "document.cookie", "adminSecret"):
            assert forbidden not in body

    def test_editor_prompts_for_secret_only_on_save(self, client):
        body = client.get("/prompts").text
        assert 'id="fSecret"' in body
        assert 'type="password"' in body
        assert "X-Admin-Secret" in body
        # Only the write calls carry the header; cancel just closes the dialog.
        # create + patch + restore + expose toggle
        assert body.count("'X-Admin-Secret': secret") == 4
        assert "$('editorCancel').onclick = closeEditor" in body
        # The secret is cleared from the DOM after every save attempt.
        assert "$('fSecret').value = ''" in body

    def test_editor_derives_variables_from_body(self, client):
        body = client.get("/prompts").text
        assert "extractVars" in body
        assert "variables: extractVars(body)" in body


class TestVersionHistory:
    def test_versions_route_returns_history_newest_first(self, client, db):
        auth = {"X-Admin-Secret": "topsecret-value"}
        client.patch("/prompts/api/prompts/standup", json={"body": "v2"}, headers=auth)
        client.patch("/prompts/api/prompts/standup", json={"body": "v3"}, headers=auth)
        res = client.get("/prompts/api/prompts/standup/versions")
        assert res.status_code == 200
        versions = res.json()
        assert [v["version"] for v in versions] == [3, 2, 1]
        assert versions[0]["body"] == "v3"

    def test_versions_missing_prompt_404(self, client):
        assert client.get("/prompts/api/prompts/nope/versions").status_code == 404

    def test_page_ships_two_click_restore(self, client):
        body = client.get("/prompts").text
        assert "loadHistory" in body
        assert "Click again to restore" in body
        assert "/restore/" in body
        # Offline disables edit and restore controls.
        assert "state.online ? '' : 'disabled'" in body

    def test_restore_failure_shows_banner_not_silent(self, client):
        body = client.get("/prompts").text
        assert "Nothing was restored" in body


class TestCopyFilledText:
    def test_page_ships_copy_with_substitution(self, client):
        body = client.get("/prompts").text
        assert 'id="copyBtn"' in body
        assert "navigator.clipboard.writeText" in body
        assert "substitute(p.body, currentVarValues())" in body
        assert "data-var=" in body

    def test_js_substitution_behavior(self):
        """Run the page's own substitute/extractVars in node against the invariant."""
        node = shutil.which("node")
        if not node:
            pytest.skip("node is not installed")
        script = Path(__file__).parent / "js_prompt_library_check.mjs"
        result = subprocess.run(
            [node, str(script)], capture_output=True, text=True, timeout=60
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert "all prompt-library JS checks passed" in result.stdout


class TestSettingsT3Tab:
    def test_page_ships_three_settings_sections(self, client):
        body = client.get("/prompts").text
        for heading in ("Bridge config", "Sync & device", "T3 orchestration"):
            assert heading in body
        assert 'id="tabSettings"' in body
        assert 'id="sAdminSecret"' in body
        assert 'id="exposeList"' in body
        assert 'id="sDelegateBtn"' in body
        assert 'id="sLaunchBtn"' in body

    def test_settings_persist_only_non_secret_values(self, client):
        body = client.get("/prompts").text
        assert "saveSettings({agent:" in body
        assert "saveSettings({model:" in body
        assert "saveSettings({bridgeUrl:" in body
        assert "saveSettings({autoSync:" in body
        # The secret field is read into a local variable only.
        assert "sAdminSecret').value" in body
        assert "localStorage.setItem(SETTINGS_KEY" in body
        assert "adminSecret:" not in body.replace("sAdminSecret", "")

    def test_expose_toggle_is_metadata_not_a_version(self, client, db):
        before = db.get_prompt("standup")["current_version"]
        res = client.patch(
            "/prompts/api/prompts/standup/metadata",
            json={"expose_as_command": True},
            headers={"X-Admin-Secret": "topsecret-value"},
        )
        assert res.status_code == 200
        assert res.json()["expose_as_command"] is True
        assert db.get_prompt("standup")["current_version"] == before
        assert len(db.list_versions("standup")) == 1

    def test_expose_toggle_requires_secret(self, client):
        res = client.patch(
            "/prompts/api/prompts/standup/metadata",
            json={"expose_as_command": True},
        )
        assert res.status_code == 401

    def test_expose_toggle_unknown_prompt_404(self, client):
        res = client.patch(
            "/prompts/api/prompts/nope/metadata",
            json={"expose_as_command": True},
            headers={"X-Admin-Secret": "topsecret-value"},
        )
        assert res.status_code == 404


class TestSecretGatedWrites:
    def test_write_without_or_wrong_secret_is_401(self, client):
        body = {"title": "New", "body": "Hello {{name}}"}
        assert client.post("/prompts/api/prompts", json=body).status_code == 401
        assert client.post(
            "/prompts/api/prompts", json=body,
            headers={"X-Admin-Secret": "wrong"},
        ).status_code == 401

    def test_secret_is_header_only_never_url(self, client):
        res = client.post(
            "/prompts/api/prompts?x_admin_secret=topsecret-value",
            json={"title": "New", "body": "Hello"},
        )
        assert res.status_code == 401

    def test_create_writes_first_version(self, client):
        res = client.post(
            "/prompts/api/prompts",
            json={
                "title": "New prompt", "body": "Hello {{name}}",
                "variables": ["name"], "tags": ["work"],
            },
            headers={"X-Admin-Secret": "topsecret-value"},
        )
        assert res.status_code == 201
        prompt = res.json()
        assert prompt["slug"] == "new-prompt"
        assert prompt["current_version"] == 1
        assert "topsecret-value" not in res.text
        assert client.get("/prompts/api/prompts/new-prompt").json() == prompt

    def test_patch_appends_version_and_can_clear_tags(self, client, db):
        auth = {"X-Admin-Secret": "topsecret-value"}
        res = client.patch(
            "/prompts/api/prompts/standup",
            json={"body": "New body", "tags": [], "change_note": "rewrite"},
            headers=auth,
        )
        assert res.status_code == 200
        assert res.json()["current_version"] == 2
        assert res.json()["tags"] == []
        assert len(db.list_versions("standup")) == 2
        assert db.list_versions("standup")[0]["change_note"] == "rewrite"

    def test_patch_without_secret_creates_no_version(self, client, db):
        before = db.get_prompt("standup")["current_version"]
        res = client.patch(
            "/prompts/api/prompts/standup", json={"body": "tampered"}
        )
        assert res.status_code == 401
        assert db.get_prompt("standup")["current_version"] == before

    def test_restore_creates_new_version_not_rewrite(self, client, db):
        auth = {"X-Admin-Secret": "topsecret-value"}
        original = db.get_prompt("standup")["body"]
        client.patch(
            "/prompts/api/prompts/standup", json={"body": "changed"}, headers=auth
        )
        res = client.post(
            "/prompts/api/prompts/standup/restore/1", headers=auth
        )
        assert res.status_code == 200
        restored = res.json()
        assert restored["current_version"] == 3
        assert restored["body"] == original
        versions = db.list_versions("standup")
        assert len(versions) == 3
        assert versions[-1]["body"] == original
        assert versions[0]["body"] == original  # version 1 untouched

    def test_restore_unknown_version_is_404(self, client):
        res = client.post(
            "/prompts/api/prompts/standup/restore/99",
            headers={"X-Admin-Secret": "topsecret-value"},
        )
        assert res.status_code == 404

    def test_delete_is_soft_and_secret_gated(self, client, db):
        auth = {"X-Admin-Secret": "topsecret-value"}
        assert client.delete("/prompts/api/prompts/standup").status_code == 401
        res = client.delete("/prompts/api/prompts/standup", headers=auth)
        assert res.status_code == 200
        assert client.get("/prompts/api/prompts/standup").status_code == 404
        # Soft delete: the row and its version history are retained.
        assert db.prompts["standup"]["deleted_at"] is not None
        assert len(db.versions["standup"]) == 1


class TestScopedClientToken:
    def test_plugin_token_can_create_and_update(self, client, db):
        auth = {"X-Prompt-Client-Token": "plugin-token-value"}
        res = client.post(
            "/prompts/api/prompts",
            json={"title": "From plugin", "body": "Remember the milk"},
            headers=auth,
        )
        assert res.status_code == 201
        slug = res.json()["slug"]
        assert client.get(f"/prompts/api/prompts/{slug}").status_code == 200

        res = client.patch(
            f"/prompts/api/prompts/{slug}",
            json={"body": "Remember the eggs"},
            headers=auth,
        )
        assert res.status_code == 200
        assert res.json()["current_version"] == 2

    def test_wrong_plugin_token_is_401(self, client):
        res = client.post(
            "/prompts/api/prompts",
            json={"title": "Nope", "body": "No"},
            headers={"X-Prompt-Client-Token": "wrong"},
        )
        assert res.status_code == 401
        assert "plugin-token-value" not in res.text

    def test_plugin_token_does_not_unlock_admin_routes(self, client):
        res = client.post(
            "/admin/upload",
            headers={"X-Prompt-Client-Token": "plugin-token-value"},
        )
        assert res.status_code in (401, 422)

    def test_plugin_token_is_header_only_never_url(self, client):
        res = client.post(
            "/prompts/api/prompts?x_prompt_client_token=plugin-token-value",
            json={"title": "Nope", "body": "No"},
        )
        assert res.status_code == 401


class TestPromptLibraryCors:
    def test_simple_request_without_origin_still_gets_wildcard(self, client):
        # T3 Code desktop strips the renderer's Origin header, so the response
        # must still carry a wildcard for the browser's CORS check to pass.
        res = client.get("/prompts/api/prompts")
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == "*"

    def test_preflight_without_origin_still_allows_writes(self, client):
        # T3 Code desktop strips Origin, so a browser preflight arrives without
        # one; the response must still carry the CORS headers or writes fail.
        res = client.options(
            "/prompts/api/prompts",
            headers={
                "Access-Control-Request-Method": "PATCH",
                "Access-Control-Request-Headers": "content-type,x-prompt-client-token",
            },
        )
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == "*"
        assert "PATCH" in res.headers.get("access-control-allow-methods", "")
        assert "x-prompt-client-token" in res.headers.get(
            "access-control-allow-headers", ""
        ).lower()

    def test_preflight_allows_plugin_write_header(self, client):
        res = client.options(
            "/prompts/api/prompts",
            headers={
                "Origin": "https://debian.tail46d59a.ts.net:8520",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,x-prompt-client-token",
            },
        )
        assert res.status_code == 200
        allow = res.headers.get("access-control-allow-origin", "")
        assert allow == "*" or "tail46d59a" in allow
        assert "x-prompt-client-token" in res.headers.get(
            "access-control-allow-headers", ""
        ).lower()
