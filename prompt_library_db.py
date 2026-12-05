"""Prompt-library database client for the cron-system web client.

The web client reads and writes the same Supabase Postgres ``prompt_library``
schema as the Vela server map.  There is deliberately no local SQLite and no
git/static rebuild between a save and the next read.

A connection is opened per operation (with a short timeout) so a serverless
cold start stays well inside the 60 s function budget and so no connection is
kept alive between invocations.  The driver is imported lazily: the rest of the
app keeps working when DATABASE_URL or psycopg is unavailable and the routes
return a clear 503 instead of crashing at import time.
"""

import os
import re
from contextlib import closing
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

SCHEMA = "prompt_library"
MAX_LIMIT = 100
DEFAULT_LIMIT = 30

PROMPT_FIELDS = (
    "id", "slug", "title", "description", "body", "tags", "variables",
    "agent_hint", "expose_as_command", "current_version", "created_at",
    "updated_at", "deleted_at",
)
VERSION_FIELDS = (
    "id", "prompt_id", "version", "body", "title", "description", "tags",
    "variables", "change_note", "created_at",
)


class DatabaseUnavailable(RuntimeError):
    """Raised when there is no usable Postgres connection."""


class PromptNotFound(LookupError):
    """Raised when a prompt slug does not resolve to a live row."""


class VersionNotFound(LookupError):
    """Raised when a version number does not exist for a prompt."""


def _database_url() -> str:
    return os.environ.get("DATABASE_URL", "").strip()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _connect():
    url = _database_url()
    if not url:
        raise DatabaseUnavailable("DATABASE_URL is not configured")
    try:
        import psycopg
        from psycopg.rows import dict_row
    except ImportError as exc:  # pragma: no cover - depends on deployment env
        raise DatabaseUnavailable("psycopg is not installed") from exc
    try:
        return psycopg.connect(
            url,
            connect_timeout=5,
            autocommit=True,
            prepare_threshold=None,
            row_factory=dict_row,
        )
    except psycopg.Error as exc:
        raise DatabaseUnavailable(f"Postgres connection failed: {exc}") from exc


def _slugify(value: str) -> str:
    slug = "".join(
        c.lower() if c.isalnum() else "-" for c in (value or "").strip()
    )
    return re.sub(r"-+", "-", slug).strip("-") or "untitled"


def _like(value: str) -> str:
    """Treat % and _ in a search term as literal characters."""
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _prompt_dict(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": str(row["id"]),
        "slug": row["slug"],
        "title": row["title"],
        "description": row.get("description") or "",
        "body": row["body"],
        "tags": list(row.get("tags") or []),
        "variables": list(row.get("variables") or []),
        "agent_hint": row.get("agent_hint") or "",
        "expose_as_command": bool(row.get("expose_as_command")),
        "current_version": row["current_version"],
        "created_at": _iso(row.get("created_at")),
        "updated_at": _iso(row.get("updated_at")),
    }


def _version_dict(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": str(row["id"]),
        "prompt_id": str(row["prompt_id"]),
        "version": row["version"],
        "title": row["title"],
        "description": row.get("description") or "",
        "body": row["body"],
        "tags": list(row.get("tags") or []),
        "variables": list(row.get("variables") or []),
        "change_note": row.get("change_note") or "",
        "created_at": _iso(row.get("created_at")),
    }


def _iso(value: Any) -> Optional[str]:
    if value is None:
        return None
    return value.isoformat() if hasattr(value, "isoformat") else str(value)


class PromptLibraryDB:
    """Scoped Postgres client for the ``prompt_library`` schema."""

    def is_configured(self) -> bool:
        return bool(_database_url())

    def list_prompts(
        self,
        q: str = "",
        tag: str = "",
        limit: int = DEFAULT_LIMIT,
        cursor: int = 0,
    ) -> Dict[str, Any]:
        limit = max(1, min(int(limit), MAX_LIMIT))
        offset = max(0, int(cursor))
        where = ["deleted_at IS NULL"]
        params: List[Any] = []
        if q:
            where.append("(title ILIKE %s ESCAPE '\\' OR body ILIKE %s ESCAPE '\\')")
            like = _like(q)
            params.extend([like, like])
        if tag:
            where.append("tags @> ARRAY[%s]::text[]")
            params.append(tag)
        sql = (
            f"SELECT {', '.join(PROMPT_FIELDS)} FROM {SCHEMA}.prompts "
            f"WHERE {' AND '.join(where)} "
            "ORDER BY updated_at DESC, slug ASC LIMIT %s OFFSET %s"
        )
        params.extend([limit + 1, offset])
        with closing(_connect()) as conn:
            rows = conn.execute(sql, params).fetchall()
        items = [_prompt_dict(r) for r in rows[:limit]]
        next_cursor = offset + len(items) if len(rows) > len(items) else None
        return {"items": items, "next_cursor": next_cursor, "count": len(items)}

    def get_prompt(self, slug: str) -> Dict[str, Any]:
        sql = (
            f"SELECT {', '.join(PROMPT_FIELDS)} FROM {SCHEMA}.prompts "
            "WHERE slug = %s AND deleted_at IS NULL"
        )
        with closing(_connect()) as conn:
            row = conn.execute(sql, [slug]).fetchone()
        if row is None:
            raise PromptNotFound(slug)
        return _prompt_dict(row)

    def list_versions(self, slug: str) -> List[Dict[str, Any]]:
        prompt = self.get_prompt(slug)
        sql = (
            f"SELECT {', '.join(VERSION_FIELDS)} FROM {SCHEMA}.prompt_versions "
            "WHERE prompt_id = %s ORDER BY version DESC"
        )
        with closing(_connect()) as conn:
            rows = conn.execute(sql, [prompt["id"]]).fetchall()
        return [_version_dict(r) for r in rows]

    def create_prompt(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        title = (payload.get("title") or "").strip()
        if not title:
            raise ValueError("title is required")
        slug = (payload.get("slug") or "").strip() or _slugify(title)
        body = payload.get("body") or ""
        tags = list(payload.get("tags") or [])
        variables = list(payload.get("variables") or [])
        description = payload.get("description") or ""
        agent_hint = payload.get("agent_hint") or ""
        now = _utcnow()
        with closing(_connect()) as conn:
            with conn.transaction():
                row = conn.execute(
                    f"INSERT INTO {SCHEMA}.prompts "
                    "(slug, title, description, body, tags, variables, agent_hint, "
                    "expose_as_command, current_version, created_at, updated_at) "
                    "VALUES (%s, %s, %s, %s, %s::text[], %s::text[], %s, %s, 1, %s, %s) "
                    "RETURNING " + ", ".join(PROMPT_FIELDS),
                    [slug, title, description, body, tags, variables, agent_hint,
                     bool(payload.get("expose_as_command", False)), now, now],
                ).fetchone()
                conn.execute(
                    f"INSERT INTO {SCHEMA}.prompt_versions "
                    "(prompt_id, version, title, description, body, tags, variables, "
                    "change_note, created_at) "
                    "VALUES (%s, 1, %s, %s, %s, %s::text[], %s::text[], %s, %s)",
                    [row["id"], title, description, body, tags, variables,
                     payload.get("change_note") or "Initial version", now],
                )
        return _prompt_dict(row)

    def update_prompt(
        self, slug: str, payload: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _utcnow()
        with closing(_connect()) as conn:
            with conn.transaction():
                current = conn.execute(
                    f"SELECT {', '.join(PROMPT_FIELDS)} FROM {SCHEMA}.prompts "
                    "WHERE slug = %s AND deleted_at IS NULL FOR UPDATE",
                    [slug],
                ).fetchone()
                if current is None:
                    raise PromptNotFound(slug)
                version = int(current["current_version"]) + 1
                missing = object()
                title = payload.get("title", missing)
                if title is missing:
                    title = current["title"]
                description = payload.get("description", missing)
                if description is missing:
                    description = current["description"] or ""
                body = payload.get("body", missing)
                if body is missing:
                    body = current["body"]
                tags = payload.get("tags", missing)
                if tags is missing:
                    tags = current["tags"] or []
                variables = payload.get("variables", missing)
                if variables is missing:
                    variables = current["variables"] or []
                agent_hint = payload.get("agent_hint", missing)
                if agent_hint is missing:
                    agent_hint = current["agent_hint"] or ""
                tags = list(tags or [])
                variables = list(variables or [])
                agent_hint = agent_hint or ""
                if not str(title or "").strip():
                    raise ValueError("title is required")
                expose = payload.get(
                    "expose_as_command", current["expose_as_command"]
                )
                conn.execute(
                    f"UPDATE {SCHEMA}.prompts SET title=%s, description=%s, body=%s, "
                    "tags=%s::text[], variables=%s::text[], agent_hint=%s, "
                    "expose_as_command=%s, current_version=%s, updated_at=%s WHERE id=%s",
                    [title, description, body, tags, variables, agent_hint,
                     bool(expose), version, now, current["id"]],
                )
                conn.execute(
                    f"INSERT INTO {SCHEMA}.prompt_versions "
                    "(prompt_id, version, title, description, body, tags, variables, "
                    "change_note, created_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s::text[], %s::text[], %s, %s)",
                    [current["id"], version, title, description, body, tags,
                     variables, payload.get("change_note") or "", now],
                )
                updated = conn.execute(
                    f"SELECT {', '.join(PROMPT_FIELDS)} FROM {SCHEMA}.prompts WHERE id=%s",
                    [current["id"]],
                ).fetchone()
        return _prompt_dict(updated)

    def restore_prompt(self, slug: str, version: int) -> Dict[str, Any]:
        now = _utcnow()
        with closing(_connect()) as conn:
            with conn.transaction():
                current = conn.execute(
                    f"SELECT {', '.join(PROMPT_FIELDS)} FROM {SCHEMA}.prompts "
                    "WHERE slug = %s AND deleted_at IS NULL FOR UPDATE",
                    [slug],
                ).fetchone()
                if current is None:
                    raise PromptNotFound(slug)
                old = conn.execute(
                    f"SELECT {', '.join(VERSION_FIELDS)} FROM {SCHEMA}.prompt_versions "
                    "WHERE prompt_id=%s AND version=%s",
                    [current["id"], int(version)],
                ).fetchone()
                if old is None:
                    raise VersionNotFound(str(version))
                new_version = int(current["current_version"]) + 1
                conn.execute(
                    f"UPDATE {SCHEMA}.prompts SET title=%s, description=%s, body=%s, "
                    "tags=%s::text[], variables=%s::text[], current_version=%s, "
                    "updated_at=%s WHERE id=%s",
                    [old["title"], old["description"] or "", old["body"],
                     list(old["tags"] or []), list(old["variables"] or []),
                     new_version, now, current["id"]],
                )
                conn.execute(
                    f"INSERT INTO {SCHEMA}.prompt_versions "
                    "(prompt_id, version, title, description, body, tags, variables, "
                    "change_note, created_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s::text[], %s::text[], %s, %s)",
                    [current["id"], new_version, old["title"],
                     old["description"] or "", old["body"],
                     list(old["tags"] or []), list(old["variables"] or []),
                     f"Restored from version {version}", now],
                )
                restored = conn.execute(
                    f"SELECT {', '.join(PROMPT_FIELDS)} FROM {SCHEMA}.prompts WHERE id=%s",
                    [current["id"]],
                ).fetchone()
        return _prompt_dict(restored)

    def delete_prompt(self, slug: str) -> None:
        now = _utcnow()
        with closing(_connect()) as conn:
            with conn.transaction():
                cursor = conn.execute(
                    f"UPDATE {SCHEMA}.prompts SET deleted_at=%s, updated_at=%s "
                    "WHERE slug=%s AND deleted_at IS NULL",
                    [now, now, slug],
                )
                if cursor.rowcount == 0:
                    raise PromptNotFound(slug)

    def set_expose(self, slug: str, value: bool) -> Dict[str, Any]:
        """Toggle expose_as_command. Metadata only: no version is created."""
        with closing(_connect()) as conn:
            row = conn.execute(
                f"UPDATE {SCHEMA}.prompts SET expose_as_command=%s, updated_at=%s "
                "WHERE slug=%s AND deleted_at IS NULL RETURNING "
                + ", ".join(PROMPT_FIELDS),
                [bool(value), _utcnow(), slug],
            ).fetchone()
        if row is None:
            raise PromptNotFound(slug)
        return _prompt_dict(row)


_db: Optional[PromptLibraryDB] = None


def get_db() -> PromptLibraryDB:
    """FastAPI dependency. Override in tests with an in-memory implementation."""
    global _db
    if _db is None:
        _db = PromptLibraryDB()
    return _db
