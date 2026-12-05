"""In-memory contract double for the Postgres-backed prompt library.

Used by E2E tests through ``app.dependency_overrides[get_db]``. It deliberately
mirrors the production semantics: append-only versions, soft delete and last
write wins. No secret is accepted or stored here — that gate lives in the
HTTP layer, where the E2E tests exercise it.
"""

from copy import deepcopy
from datetime import datetime, timezone
from uuid import uuid4

from prompt_library_db import (
    DatabaseUnavailable,
    PromptNotFound,
    VersionNotFound,
    _slugify,
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _public(prompt):
    """Same public projection as the production _prompt_dict helper."""
    data = deepcopy(prompt)
    data.pop("deleted_at", None)
    return data


class FakePromptLibraryDB:
    def __init__(self, unavailable: bool = False):
        self.prompts = {}
        self.versions = {}
        self.unavailable = unavailable

    def _check(self):
        if self.unavailable:
            raise DatabaseUnavailable("Fake database is unreachable")

    def is_configured(self) -> bool:
        return not self.unavailable

    def seed(self, prompts):
        for item in prompts:
            slug = item["slug"]
            now = _now()
            record = {
                "id": str(uuid4()),
                "slug": slug,
                "title": item.get("title", slug),
                "description": item.get("description", ""),
                "body": item.get("body", ""),
                "tags": list(item.get("tags", [])),
                "variables": list(item.get("variables", [])),
                "agent_hint": item.get("agent_hint", ""),
                "expose_as_command": bool(item.get("expose_as_command", False)),
                "current_version": item.get("current_version", 1),
                "created_at": now,
                "updated_at": now,
                "deleted_at": None,
            }
            self.prompts[slug] = record
            self.versions[slug] = [
                {
                    "id": str(uuid4()),
                    "prompt_id": record["id"],
                    "version": 1,
                    "title": record["title"],
                    "description": record["description"],
                    "body": record["body"],
                    "tags": list(record["tags"]),
                    "variables": list(record["variables"]),
                    "change_note": "Initial version",
                    "created_at": now,
                }
            ]
        return self

    def list_prompts(self, q="", tag="", limit=30, cursor=0):
        self._check()
        items = [p for p in self.prompts.values() if p["deleted_at"] is None]
        if q:
            needle = q.lower()
            items = [
                p for p in items
                if needle in p["title"].lower() or needle in p["body"].lower()
            ]
        if tag:
            items = [p for p in items if tag in p["tags"]]
        items.sort(key=lambda p: (p["updated_at"], p["slug"]), reverse=True)
        offset, limit = max(0, int(cursor)), max(1, min(int(limit), 100))
        page = items[offset:offset + limit]
        next_cursor = offset + len(page) if offset + len(page) < len(items) else None
        return {
            "items": [_public(p) for p in page],
            "next_cursor": next_cursor,
            "count": len(page),
        }

    def get_prompt(self, slug):
        self._check()
        prompt = self.prompts.get(slug)
        if prompt is None or prompt["deleted_at"] is not None:
            raise PromptNotFound(slug)
        return _public(prompt)

    def _record(self, slug):
        self._check()
        prompt = self.prompts.get(slug)
        if prompt is None or prompt["deleted_at"] is not None:
            raise PromptNotFound(slug)
        return prompt

    def list_versions(self, slug):
        self._check()
        self.get_prompt(slug)
        return deepcopy(sorted(
            self.versions.get(slug, []), key=lambda v: v["version"], reverse=True
        ))

    def create_prompt(self, payload):
        self._check()
        title = (payload.get("title") or "").strip()
        if not title:
            raise ValueError("title is required")
        slug = (payload.get("slug") or "").strip() or _slugify(title)
        if slug in self.prompts and self.prompts[slug]["deleted_at"] is None:
            raise ValueError("slug already exists")
        now = _now()
        prompt = {
            "id": str(uuid4()),
            "slug": slug,
            "title": title,
            "description": payload.get("description") or "",
            "body": payload.get("body") or "",
            "tags": list(payload.get("tags") or []),
            "variables": list(payload.get("variables") or []),
            "agent_hint": payload.get("agent_hint") or "",
            "expose_as_command": bool(payload.get("expose_as_command", False)),
            "current_version": 1,
            "created_at": now,
            "updated_at": now,
            "deleted_at": None,
        }
        self.prompts[slug] = prompt
        self.versions[slug] = [{
            "id": str(uuid4()),
            "prompt_id": prompt["id"],
            "version": 1,
            "title": title,
            "description": prompt["description"],
            "body": prompt["body"],
            "tags": list(prompt["tags"]),
            "variables": list(prompt["variables"]),
            "change_note": payload.get("change_note") or "Initial version",
            "created_at": now,
        }]
        return _public(prompt)

    def update_prompt(self, slug, payload):
        prompt = self._record(slug)
        version = prompt["current_version"] + 1
        title = payload.get("title", prompt["title"])
        if not str(title or "").strip():
            raise ValueError("title is required")
        prompt.update({
            "title": title,
            "description": payload.get("description", prompt["description"]) or "",
            "body": payload.get("body", prompt["body"]) or "",
            "tags": list(payload.get("tags", prompt["tags"]) or []),
            "variables": list(payload.get("variables", prompt["variables"]) or []),
            "agent_hint": payload.get("agent_hint", prompt["agent_hint"]) or "",
            "expose_as_command": bool(
                payload.get("expose_as_command", prompt["expose_as_command"])
            ),
            "current_version": version,
            "updated_at": _now(),
        })
        self.versions[slug].append({
            "id": str(uuid4()),
            "prompt_id": prompt["id"],
            "version": version,
            "title": prompt["title"],
            "description": prompt["description"],
            "body": prompt["body"],
            "tags": list(prompt["tags"]),
            "variables": list(prompt["variables"]),
            "change_note": payload.get("change_note") or "",
            "created_at": _now(),
        })
        return _public(prompt)

    def restore_prompt(self, slug, version):
        prompt = self._record(slug)
        old = next(
            (v for v in self.versions.get(slug, []) if v["version"] == int(version)),
            None,
        )
        if old is None:
            raise VersionNotFound(str(version))
        new_version = prompt["current_version"] + 1
        prompt.update({
            "title": old["title"],
            "description": old["description"],
            "body": old["body"],
            "tags": list(old["tags"]),
            "variables": list(old["variables"]),
            "current_version": new_version,
            "updated_at": _now(),
        })
        self.versions[slug].append({
            "id": str(uuid4()),
            "prompt_id": prompt["id"],
            "version": new_version,
            "title": old["title"],
            "description": old["description"],
            "body": old["body"],
            "tags": list(old["tags"]),
            "variables": list(old["variables"]),
            "change_note": f"Restored from version {version}",
            "created_at": _now(),
        })
        return _public(prompt)

    def set_expose(self, slug, value):
        prompt = self._record(slug)
        prompt["expose_as_command"] = bool(value)
        prompt["updated_at"] = _now()
        return _public(prompt)

    def delete_prompt(self, slug):
        prompt = self._record(slug)
        prompt["deleted_at"] = _now()
        prompt["updated_at"] = prompt["deleted_at"]
