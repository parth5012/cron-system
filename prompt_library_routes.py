"""Public read and secret-gated write proxy routes for the prompt library.

The web client never talks to Supabase directly. These routes forward the Vela
server map's ``/api/prompts`` contract to the shared ``prompt_library`` schema,
so the Expo client, this web view and the T3 bridge all see the same data.
"""

import os
import secrets
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel

from prompt_library_db import (
    DatabaseUnavailable,
    PromptNotFound,
    PromptLibraryDB,
    VersionNotFound,
    get_db,
)

router = APIRouter(prefix="/prompts/api", tags=["prompt-library"])
page_router = APIRouter(tags=["prompt-library"])
PROMPTS_HTML_PATH = Path(__file__).parent / "static" / "prompt-library" / "index.html"

UNAVAILABLE_DETAIL = (
    "Prompt library is unreachable. Check the network and try again."
)


def _db_failure(exc: DatabaseUnavailable) -> HTTPException:
    return HTTPException(status_code=503, detail=UNAVAILABLE_DETAIL)


@page_router.get("/prompts", response_class=HTMLResponse)
def prompts_page():
    """Serve the prompt-library web client shell."""
    if PROMPTS_HTML_PATH.exists() and PROMPTS_HTML_PATH.is_file():
        return HTMLResponse(PROMPTS_HTML_PATH.read_text(encoding="utf-8"))
    return HTMLResponse(
        "<h1>Prompt Library</h1><p>The web UI is not installed.</p>",
        status_code=503,
    )


@page_router.get("/prompt-library")
@page_router.get("/prompt-library/")
def prompt_library_alias():
    """Redirect the static-slug URL to the canonical /prompts route.

    The static directory is deliberately not mounted (it is router-owned), so
    /prompt-library/ would otherwise 404 even though the library is live.
    """
    return RedirectResponse(url="/prompts", status_code=308)


def _verify_write(
    x_admin_secret: Optional[str] = Header(None),
    x_prompt_client_token: Optional[str] = Header(None),
) -> None:
    """Accept either the full admin secret or a scoped client token.

    Both are read at request time and only ever accepted as headers on edit
    requests. A client token grants prompt-library writes only; it never
    unlocks any other admin route. Neither secret is read from a query string,
    cookie, or response body.
    """
    admin_secret = os.environ.get("ADMIN_SECRET", "")
    if admin_secret and x_admin_secret and secrets.compare_digest(
        x_admin_secret, admin_secret
    ):
        return

    client_token = os.environ.get("PROMPT_CLIENT_TOKEN", "")
    if client_token and x_prompt_client_token and secrets.compare_digest(
        x_prompt_client_token, client_token
    ):
        return

    raise HTTPException(status_code=401, detail="Invalid write credentials")


class PromptWrite(BaseModel):
    title: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    body: Optional[str] = None
    tags: Optional[List[str]] = None
    variables: Optional[List[str]] = None
    agent_hint: Optional[str] = None
    expose_as_command: Optional[bool] = None
    change_note: Optional[str] = None


class PromptCreate(PromptWrite):
    title: str


class PromptMetadata(BaseModel):
    expose_as_command: bool


@router.get("/prompts")
def list_prompts(
    q: str = "",
    tag: str = "",
    limit: int = Query(30, ge=1, le=100),
    cursor: int = Query(0, ge=0),
    db: PromptLibraryDB = Depends(get_db),
):
    try:
        return db.list_prompts(q=q, tag=tag, limit=limit, cursor=cursor)
    except DatabaseUnavailable as exc:
        raise _db_failure(exc) from exc


@router.get("/prompts/{slug}")
def get_prompt(slug: str, db: PromptLibraryDB = Depends(get_db)):
    try:
        return db.get_prompt(slug)
    except PromptNotFound as exc:
        raise HTTPException(status_code=404, detail="Prompt not found") from exc
    except DatabaseUnavailable as exc:
        raise _db_failure(exc) from exc


@router.get("/prompts/{slug}/versions")
def list_versions(slug: str, db: PromptLibraryDB = Depends(get_db)):
    try:
        return db.list_versions(slug)
    except PromptNotFound as exc:
        raise HTTPException(status_code=404, detail="Prompt not found") from exc
    except DatabaseUnavailable as exc:
        raise _db_failure(exc) from exc


@router.post("/prompts", status_code=201)
def create_prompt(
    payload: PromptCreate,
    _auth: None = Depends(_verify_write),
    db: PromptLibraryDB = Depends(get_db),
):
    try:
        return db.create_prompt(payload.model_dump(exclude_unset=True))
    except DatabaseUnavailable as exc:
        raise _db_failure(exc) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/prompts/{slug}")
def update_prompt(
    slug: str,
    payload: PromptWrite,
    _auth: None = Depends(_verify_write),
    db: PromptLibraryDB = Depends(get_db),
):
    try:
        return db.update_prompt(slug, payload.model_dump(exclude_unset=True))
    except PromptNotFound as exc:
        raise HTTPException(status_code=404, detail="Prompt not found") from exc
    except DatabaseUnavailable as exc:
        raise _db_failure(exc) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/prompts/{slug}/metadata")
def update_metadata(
    slug: str,
    payload: PromptMetadata,
    _auth: None = Depends(_verify_write),
    db: PromptLibraryDB = Depends(get_db),
):
    """Toggle non-versioned metadata (expose as T3/OpenCode command)."""
    try:
        return db.set_expose(slug, payload.expose_as_command)
    except PromptNotFound as exc:
        raise HTTPException(status_code=404, detail="Prompt not found") from exc
    except DatabaseUnavailable as exc:
        raise _db_failure(exc) from exc


@router.post("/prompts/{slug}/restore/{version}")
def restore_prompt(
    slug: str,
    version: int,
    _auth: None = Depends(_verify_write),
    db: PromptLibraryDB = Depends(get_db),
):
    try:
        return db.restore_prompt(slug, version)
    except PromptNotFound as exc:
        raise HTTPException(status_code=404, detail="Prompt not found") from exc
    except VersionNotFound as exc:
        raise HTTPException(status_code=404, detail="Version not found") from exc
    except DatabaseUnavailable as exc:
        raise _db_failure(exc) from exc


@router.delete("/prompts/{slug}")
def delete_prompt(
    slug: str,
    _auth: None = Depends(_verify_write),
    db: PromptLibraryDB = Depends(get_db),
):
    try:
        db.delete_prompt(slug)
    except PromptNotFound as exc:
        raise HTTPException(status_code=404, detail="Prompt not found") from exc
    except DatabaseUnavailable as exc:
        raise _db_failure(exc) from exc
    return {"deleted": slug, "status": "ok"}
