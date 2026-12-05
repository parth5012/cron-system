"""Public read and secret-gated write proxy routes for the prompt library.

The web client never talks to Supabase directly. These routes forward the Vela
server map's ``/api/prompts`` contract to the shared ``prompt_library`` schema,
so the Expo client, this web view and the T3 bridge all see the same data.
"""

import os
from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel

from prompt_library_db import (
    DatabaseUnavailable,
    PromptNotFound,
    PromptLibraryDB,
    VersionNotFound,
    get_db,
)

router = APIRouter(prefix="/prompts/api", tags=["prompt-library"])

UNAVAILABLE_DETAIL = (
    "Prompt library is unreachable. Check the network and try again."
)


def _db_failure(exc: DatabaseUnavailable) -> HTTPException:
    return HTTPException(status_code=503, detail=UNAVAILABLE_DETAIL)


def _verify_admin(x_admin_secret: Optional[str] = Header(None)) -> None:
    """Same ADMIN_SECRET pattern as main.py, read at request time.

    The secret is only ever accepted as a header on an edit request. It is
    never read from a query string, cookie, or browser storage by this app.
    """
    secret = os.environ.get("ADMIN_SECRET", "")
    if not secret or x_admin_secret != secret:
        raise HTTPException(status_code=401, detail="Invalid admin secret")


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


@router.get("/prompts")
async def list_prompts(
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
async def get_prompt(slug: str, db: PromptLibraryDB = Depends(get_db)):
    try:
        return db.get_prompt(slug)
    except PromptNotFound as exc:
        raise HTTPException(status_code=404, detail="Prompt not found") from exc
    except DatabaseUnavailable as exc:
        raise _db_failure(exc) from exc


@router.post("/prompts", status_code=201)
async def create_prompt(
    payload: PromptCreate,
    x_admin_secret: Optional[str] = Header(None),
    db: PromptLibraryDB = Depends(get_db),
):
    _verify_admin(x_admin_secret)
    try:
        return db.create_prompt(payload.model_dump(exclude_unset=True))
    except DatabaseUnavailable as exc:
        raise _db_failure(exc) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/prompts/{slug}")
async def update_prompt(
    slug: str,
    payload: PromptWrite,
    x_admin_secret: Optional[str] = Header(None),
    db: PromptLibraryDB = Depends(get_db),
):
    _verify_admin(x_admin_secret)
    try:
        return db.update_prompt(slug, payload.model_dump(exclude_unset=True))
    except PromptNotFound as exc:
        raise HTTPException(status_code=404, detail="Prompt not found") from exc
    except DatabaseUnavailable as exc:
        raise _db_failure(exc) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/prompts/{slug}/restore/{version}")
async def restore_prompt(
    slug: str,
    version: int,
    x_admin_secret: Optional[str] = Header(None),
    db: PromptLibraryDB = Depends(get_db),
):
    _verify_admin(x_admin_secret)
    try:
        return db.restore_prompt(slug, version)
    except PromptNotFound as exc:
        raise HTTPException(status_code=404, detail="Prompt not found") from exc
    except VersionNotFound as exc:
        raise HTTPException(status_code=404, detail="Version not found") from exc
    except DatabaseUnavailable as exc:
        raise _db_failure(exc) from exc


@router.delete("/prompts/{slug}")
async def delete_prompt(
    slug: str,
    x_admin_secret: Optional[str] = Header(None),
    db: PromptLibraryDB = Depends(get_db),
):
    _verify_admin(x_admin_secret)
    try:
        db.delete_prompt(slug)
    except PromptNotFound as exc:
        raise HTTPException(status_code=404, detail="Prompt not found") from exc
    except DatabaseUnavailable as exc:
        raise _db_failure(exc) from exc
    return {"deleted": slug, "status": "ok"}
