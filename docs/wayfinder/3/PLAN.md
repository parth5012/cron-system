# Wayfinder Ship Plan — Map #3 (Prompt Library Web Client)

Source: https://github.com/parth5012/cron-system/issues/3
Destination: public `/prompts` web view backed by Vela's Supabase `prompt_library` schema.

## Structural adaptation

This repo's map encodes child tickets as inline checkboxes in the issue body
(there are no separate `wayfinder:ticket` issues and no `wayfinder:map` label).
The ship workflow therefore maps as follows:

- "claim" → note the ticket in this plan / worktree branch
- "comment ## Answer" → append the full answer to `## Decisions so far` in the map
- "close" → tick the checkbox in the map body
- "frontier" → the unchecked boxes in the map, in listed order

API contract source: Vela map #1199 (`/api/prompts` list/detail/versions,
`X-Admin-Secret` writes, append-only versions, soft delete, LWW).
UI parity source: Vela map #1200 (Settings → T3: bridge config, sync/device,
orchestration).

## Mode

8 code-changing AFK tickets (PL-W-01…PL-W-08) ≥ 5 → stacked-PR mode.
PL-W-09/10 (E2E proof) and PL-W-11 (storage audit) are verification/proof and
ride in the relevant PRs as artifacts rather than code PRs of their own.

`DATABASE_URL` and `ADMIN_SECRET` are not present in this environment, so live
Supabase E2E is replaced with an in-memory contract double behind the same
`get_db` dependency. Deployment uses the real driver; no secret is ever stored
client-side.

## Ticket order

1. PL-W-01 — psycopg driver + scoped `prompt_library_db.py`
2. PL-W-02 — public read proxy routes
3. PL-W-03 — secret-gated write proxy routes
4. PL-W-04 — `/prompts` page: list, search, tag filter, detail
5. PL-W-05 — editor + inline variable form + at-edit-time secret
6. PL-W-06 — one-click copy of filled text
7. PL-W-07 — version history/restore + unreachable banner
8. PL-W-08 — Settings → T3 tab
9. PL-W-09/10/11 — E2E proof + storage audit artifacts

## Verification

Each ticket: `python -m py_compile` on changed Python, full `pytest` suite, and
self-review (code review + `ocr review`) on the ticket diff. Final E2E:
`pytest tests/test_prompt_library_e2e.py` with a `TestClient` and in-memory DB.
