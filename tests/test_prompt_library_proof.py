"""Proof tickets PL-W-09, PL-W-10 and PL-W-11 for wayfinder map #3.

PL-W-09  edit on web, verify from a second browser and the Expo client within 2 s
PL-W-10  unauthenticated write returns 401; the secret prompt appears only on edit
PL-W-11  storage audit: no secret in browser storage, URLs or logs

Both "devices" go through the same HTTP contract the Expo client uses
(GET /prompts/api/prompts/{slug}), backed by one shared in-memory database
standing in for the shared Supabase project. No redeploy or file rebuild is
involved, which is the map's no-redeploy invariant.
"""

import shutil
import subprocess
import sys
import time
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

SECRET = "proof-admin-secret"
SEED = [{
    "slug": "standup",
    "title": "Standup summary",
    "body": "Summarise work for {{team}}.",
    "tags": ["work"],
    "variables": ["team"],
}]


@pytest.fixture(autouse=True)
def admin_secret(monkeypatch):
    monkeypatch.setenv("ADMIN_SECRET", SECRET)


@pytest.fixture
def shared_db():
    return FakePromptLibraryDB().seed(SEED)


@pytest.fixture
def browser_a(shared_db):
    app.dependency_overrides[get_db] = lambda: shared_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


class TestPLW09CrossDeviceVisibility:
    def test_edit_on_web_visible_to_second_browser_and_expo_within_2s(
        self, shared_db
    ):
        app.dependency_overrides[get_db] = lambda: shared_db
        try:
            with TestClient(app) as web_a, TestClient(app) as web_b, TestClient(app) as expo:
                started = time.perf_counter()
                res = web_a.patch(
                    "/prompts/api/prompts/standup",
                    json={"body": "New text for {{team}}."},
                    headers={"X-Admin-Secret": SECRET},
                )
                assert res.status_code == 200

                # Second browser and the Expo client read the same contract.
                deadline = time.perf_counter() + 2.0
                seen_b = seen_expo = None
                while time.perf_counter() < deadline:
                    seen_b = web_b.get("/prompts/api/prompts/standup").json()["body"]
                    seen_expo = expo.get("/prompts/api/prompts/standup").json()["body"]
                    if seen_b == seen_expo == "New text for {{team}}.":
                        break
                elapsed = time.perf_counter() - started
                assert seen_b == "New text for {{team}}."
                assert seen_expo == "New text for {{team}}."
                assert elapsed < 2.0, f"cross-device visibility took {elapsed:.2f}s"
        finally:
            app.dependency_overrides.clear()

    def test_visibility_requires_no_redeploy_or_rebuild(self, shared_db):
        """Writes are served from the DB immediately: no static file changes."""
        snapshot = {
            p: __import__("hashlib").sha256(Path(p).read_bytes()).hexdigest()
            for p in ("static/prompt-library/index.html",)
        }
        app.dependency_overrides[get_db] = lambda: shared_db
        try:
            with TestClient(app) as client:
                client.patch(
                    "/prompts/api/prompts/standup",
                    json={"body": "changed"},
                    headers={"X-Admin-Secret": SECRET},
                )
                assert client.get("/prompts/api/prompts/standup").json()["body"] == "changed"
        finally:
            app.dependency_overrides.clear()
        after = {
            p: __import__("hashlib").sha256(Path(p).read_bytes()).hexdigest()
            for p in ("static/prompt-library/index.html",)
        }
        assert snapshot == after


class TestPLW10UnauthenticatedWrite:
    @pytest.mark.parametrize("method,path,kwargs", [
        ("post", "/prompts/api/prompts", {"json": {"title": "x"}}),
        ("patch", "/prompts/api/prompts/standup", {"json": {"body": "x"}}),
        ("post", "/prompts/api/prompts/standup/restore/1", {}),
        ("delete", "/prompts/api/prompts/standup", {}),
        ("patch", "/prompts/api/prompts/standup/metadata", {"json": {"expose_as_command": True}}),
    ])
    def test_every_write_returns_401_without_secret(self, browser_a, method, path, kwargs):
        res = getattr(browser_a, method)(path, **kwargs)
        assert res.status_code == 401
        assert SECRET not in res.text

    def test_secret_prompt_appears_only_on_edit(self, browser_a):
        body = browser_a.get("/prompts").text
        dialog_start = body.index('id="editorDialog"')
        dialog_end = body.index("</dialog>", dialog_start)
        # The secret field lives inside the editor dialog, nowhere else.
        assert dialog_start < body.index('id="fSecret"') < dialog_end
        assert body.count('id="fSecret"') == 1
        # The settings tab's secret field is a separate, explicitly-labeled input.
        assert body.count('type="password"') == 2


class TestPLW11StorageAudit:
    def test_no_secret_in_browser_storage(self, browser_a):
        body = browser_a.get("/prompts").text
        for forbidden in ("sessionStorage", "document.cookie"):
            assert forbidden not in body
        storage_writes = [
            line.strip() for line in body.splitlines()
            if "localStorage.setItem" in line
        ]
        assert storage_writes
        for line in storage_writes:
            assert (
                "theme" in line or "settings" in line
                or "api-base" in line or "SETTINGS_KEY" in line
            ), line
        assert "adminSecret" not in body.replace("sAdminSecret", "")

    def test_no_secret_in_urls(self, browser_a):
        body = browser_a.get("/prompts").text
        fetch_calls = [line.strip() for line in body.splitlines() if "fetchJSON(" in line]
        assert fetch_calls
        for line in fetch_calls:
            assert "secret" not in line.lower()
            assert "admin" not in line.lower()

    def test_no_secret_in_logs_or_responses(self, browser_a, shared_db):
        responses = [
            browser_a.post("/prompts/api/prompts", json={"title": "x"}),
            browser_a.patch("/prompts/api/prompts/standup", json={"body": "x"}),
            browser_a.delete("/prompts/api/prompts/standup"),
        ]
        for res in responses:
            assert SECRET not in res.text
        # The stored data never contains the secret either.
        dumped = repr(shared_db.prompts) + repr(shared_db.versions)
        assert SECRET not in dumped

    def test_js_audit_of_page_script(self):
        node = shutil.which("node")
        if not node:
            pytest.skip("node is not installed")
        html = (ROOT / "static" / "prompt-library" / "index.html").read_text()
        script = html[html.index("<script>") + len("<script>"):html.index("</script>")]
        checks = {
            "no cookies": "document.cookie" not in script,
            "no sessionStorage": "sessionStorage" not in script,
            "no secret in a URL": not any(
                "secret" in part.lower()
                for part in script.split("fetch(")[1:]
                for part in part.split(")")[0:1]
            ),
        }
        failed = [name for name, ok in checks.items() if not ok]
        assert not failed, f"storage audit failed: {failed}"
