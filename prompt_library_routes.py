"""Public read and secret-gated write proxy routes for the prompt library.

The web client never talks to Supabase directly. These routes forward the Vela
server map's ``/api/prompts`` contract to the shared ``prompt_library`` schema,
so the Expo client, this web view and the T3 bridge all see the same data.
"""

from fastapi import APIRouter, Depends, HTTPException, Query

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
