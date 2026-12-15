# LOG

## 2026-12-08 — Prompt library live on Supabase (resolved)

**Status:** Done.

- After the user restored the Supabase credential path, `/prompts/api/prompts`
  moved from 503 to 500: the pooler accepted connections but the
  `prompt_library` schema had never been created in the database.
- Verified the connection with the real `PromptLibraryDB._connect()` (no
  sslmode override needed), then applied idempotent DDL (`CREATE SCHEMA IF NOT
  EXISTS`, `prompts`, `prompt_versions`, indexes) matching the column contract
  in `prompt_library_db.py`.
- Proof against the live DB through the real client: list (empty) → create →
  list versions → soft delete → purge; all passed.
- Live check: `GET https://cron-system.vercel.app/prompts/api/prompts` →
  `200 {"items":[],"next_cursor":null,"count":0}`.
- The web page is at `/prompts` (and `/prompt-library/` redirects there).
  Writes stay gated by the `ADMIN_SECRET` header already set on Vercel.

## 2026-12-07 — Production DATABASE_URL wiring (partial)

**Status:** Blocked on Supabase.

- Read `DATABASE_URL` from `/home/parth/projects/Vela/backend/.env` (Supabase
  transaction pooler, project `dkdrpdreqwfccqqsordy`) and added it to the
  `cron-system` Vercel project as a **Production secret** via Vercel CLI.
  Verified with `vercel env ls` — value hidden, secret type.
- Vercel env changes do not redeploy on their own; pushed an empty commit
  (`eb7c06c`) to trigger a build from committed `main`.
- `vercel link` linked the local repo to `parths-projects-152b9571/cron-system`
  and added `.vercel` + `.env*` to `.gitignore` so the OIDC token cannot be
  committed. No Vercel token was written into the repo.
- **Still 503:** the Supabase pooler itself rejects connections with
  `FATAL: (ECIRCUITBREAKER) failed to retrieve database credentials after
  multiple attempts, new connections are temporarily blocked`. Reproduced
  locally with `psycopg` against both the pooler and the direct `db.*` host;
  the Supabase REST/Auth endpoints respond, so the project exists but its
  Postgres credential path is down. Not fixable from this repo — needs the
  Supabase project restored / credentials rotated by the user.
- Secret file from `request_secret` was used only via env var; the temp file
  holding the DB URL was shredded after use.

## 2026-12-07 — Fix /prompt-library/ 404

**Status:** Done — deployed on `main` as `dbc7b5c`.

- User reported the hosted prompt-library link returned `404 Not Found`.
- Root cause: `static/prompt-library` is in `router_owned` in `main.py`, so it
  is deliberately excluded from auto-mount; the web client is served by
  `page_router` at `/prompts`. The folder-shaped URL `/prompt-library/` had no
  route at all. `/admin/static/prompt-library/status` reported it as mounted,
  which was misleading — the registry lists the directory but does not mount it.
- Fix: permanent 308 aliases `/prompt-library` and `/prompt-library/` →
  `/prompts` in `prompt_library_routes.py`.
- Verification: added parametrized E2E test (red before fix, green after);
  33 prompt-library E2E tests pass; `py_compile` clean; full suite 163 passed
  with 3 pre-existing timing flakes in `test_e2e_wayfinder.py` (that file passes
  alone). Live: `https://cron-system.vercel.app/prompt-library/` → 308 →
  `/prompts` → 200, 40095 bytes.
- Open limitation: `/prompts/api/prompts` returns 503 on Vercel because
  `DATABASE_URL` (Supabase) is not configured there. Needs a user-supplied
  secret; not fixable in code.
- Post-code pipeline: `code-simplifier` skipped (12-line alias, nothing to
  simplify); `ocr-review` skipped (no visual change, only a redirect); `pr`
  skipped (pushed directly to `main`, auto-deploy); `repo-quality-orchestrator`
  skipped (full suite + py_compile already run); `retro` recorded here.

## 2026-12-05 — Wayfinder ship #3 (Prompt Library Web Client), stacked PRs #4–#12

**Status:** Review / NOT MERGED. Stack (merge bottom-up):
`wf/3-PL-W-01-postgres-driver` → `-02-read-routes` → `-03-write-routes` →
`-04-prompts-page` → `-05-editor` → `-06-copy` → `-07-history-offline` →
`-08-settings-t3` → `-09-11-proof`.

- 11/11 tickets implemented. 43 prompt-library tests pass (31 E2E + 12 proof),
  plus a node run of the page's own substitute/extractVars.
- Full suite: 162 passed, 2 pre-existing timing flakes in
  `test_e2e_wayfinder.py` (cached response > 25 ms threshold; the file passes
  when run alone and is unrelated to the prompt-library code).
- Self-review: OCR per layer on PL-W-01/02/03 (findings fixed: connection
  closing, sentinel empty updates, LIKE escaping, None payloads,
  compare_digest, auth dependency, threadpool for blocking I/O) and a combined
  OCR pass over PL-W-04..11.
- Map #3 body updated: checkboxes ticked and per-ticket decisions with PR links.
- Checks: all 9 PRs green (GitGuardian, Vercel); CodeRabbit skipped by config.
- Environment limitation: no `DATABASE_URL`/`ADMIN_SECRET`/Expo app here, so E2E
  uses an in-memory contract double behind the same `get_db` dependency.

### Earlier entry

## 2026-12-05 — Wayfinder ship #3, PL-W-01 (Postgres client)

**Status:** Review — stacked branch `wf/3-PL-W-01-postgres-driver` off origin/main.

- Added `psycopg[binary]>=3.1,<4` and `prompt_library_db.py`: scoped client for
  the Vela `prompt_library` schema with lazy driver import, `closing()` connection
  lifecycle, parameterized SQL, append-only versions, soft delete, and a
  `get_db()` dependency for test overrides.
- Structural adaptation recorded in `docs/wayfinder/3/PLAN.md`: map #3 stores
  child tickets as inline checkboxes (no separate GitHub ticket issues), so
  resolution is written into the map body instead of per-ticket issue comments.
- Verification: `python -m py_compile` clean; `pytest tests -q` → 119 passed,
  2 pre-existing timing flakes in `test_e2e_wayfinder.py` (cached response
  35–397 ms against a 25 ms threshold; reproduced with no map-3 code loaded by
  the route under test). OCR self-review found 3 real issues (connection leak,
  empty-value clearing, LIKE wildcards) — all fixed; array-adapter findings were
  verified false via `psycopg.sql.Literal(['a','b'])`.

## 2026-10-02 — Pull Requests module + mobile PWA overhaul

**Status:** Done — merged to `main` as PR #1 (rebase, 5 commits)
https://github.com/parth5012/cron-system/pull/1

### What changed

- `pull_requests.py` (new) — GitHub PR aggregation service modeled on
  `wayfinder.py`: `GITHUB_OWNER`/`GITHUB_REPOS` config, `GITHUB_TOKEN`/`GH_TOKEN`
  auth read live from env, 120s in-memory cache keyed per `involved` flag,
  Search API primary path + per-repo pulls union, TTL-bounded diff-stat
  enrichment. Endpoints: `GET /api/pull-requests` (`{prs, total_count, cached,
  rate_limit_remaining, …}`) and `GET /pull-requests` (standalone HTML).
- `main.py` — mount the new router; exclude `static/pull-requests/` from the
  blanket static mounts (same treatment `wayfinder` already had) so the router
  owns the route.
- `static/pull-requests/index.html` (new) — standalone dashboard in the
  Wayfinder aesthetic: theme toggle, PC metrics + table + drawer, mobile
  segmented filters + repo chips + expandable cards, skeleton loaders,
  pull-to-refresh, floating refresh, bottom nav with safe-area inset.
- `static/pwa/index.html` — new **PRs** tab (search, repo select, All/Ready/
  Draft/Review-me chips, Open/Draft/Review badges, branch + diff lines, "View on
  GitHub"); fixed bottom nav (Wayfinder/PRs/Content/Jobs) replacing the
  horizontal scroller under 768px; 48px touch targets, 16px inputs, single-row
  header, skeleton loaders, pull-to-refresh + FAB, upload reachable from a
  header button on mobile.
- `static/wayfinder/index.html` — bottom nav, skeleton loaders, 48px targets,
  16px controls, `viewport-fit=cover`.
- `static/pwa/manifest.webmanifest` + PWA meta description now mention PRs.
- Tests: `tests/test_pull_requests.py` (new, 25 tests) and 2 UI regressions in
  `tests/test_pwa_api.py`.

### Bug found and fixed during verification

Unioning Search API results with per-repo pulls listings listed **every PR
twice**: the two endpoints report different ids for the same PR (issue id vs
pull id). Fixed by de-duplicating on `(owner/repo, number)` and merging field
values instead of keeping the first hit. Regression tests:
`test_search_and_repo_listing_are_deduplicated`,
`test_repo_listing_does_not_mask_reviewer_role`.

### Verification

- `python -m pytest tests -q` → 55 passed. The 2 `tests/test_e2e_wayfinder.py`
  latency assertions (`< 25ms` cached) failed on a loaded machine earlier in
  the session and pass on an idle one — load-sensitive, see TECH_DEBT.md.
- `uvx ruff check --select F,E9,B,SIM,RET` on new/changed Python → clean. The
  `UP006/UP045` typing-modernization findings the new module shares with
  `wayfinder.py` were left alone to match the existing house style.
- Live API against real GitHub: 6 unique PRs with diff stats and branches;
  graceful degradation confirmed when the unauthenticated search budget is
  exhausted (search 403 → repo sweep still returns everything).
- Playwright at 360/390/430×844: bottom nav 48–52px targets, 48px FAB,
  16px inputs, no horizontal overflow, filters and search narrowing correctly,
  empty state rendered, zero JS errors, desktop layout unregressed.

### Not done (deliberate)

- Service-worker scope left at `/pwa/`, so `/pull-requests` and `/wayfinder`
  are not offline-capable. Widening it needs `Service-Worker-Allowed` plus a
  re-audit of the cache-first navigation handler.
- No commit made — changes left in the working tree for review.

### Post-merge

- CodeRabbit review (manually triggered, the repo is under 10 stars so it does
  not auto-review) raised 5 findings. Four were fixed with failing tests first
  in `6846a0d` / `d5b3d40`: a partial search failure no longer clears the
  reported error, `rate_limit_remaining` now reports the most constrained
  budget rather than the latest reading, a vanished repo filter resets to
  "All", and the bottom-nav Jobs entry deep-links `/pwa/?tab=jobs` instead of
  landing on the Content tab. The fifth (move the Wayfinder bottom-nav
  breakpoint from 900px to 767px) is parked by design and the reason is in the
  commit body.
- Full suite went 57/57 green, then 55/57, then 54/57 across three runs minutes
  apart **with no code change in between**. Cause is upstream, not the merge:
  GitHub's search resource started answering this IP in ~29s (pulls endpoint
  still 0.76s) after sustained unauthenticated use, which blows the hard-coded
  15s/25ms wall-clock bounds in `tests/test_e2e_wayfinder.py`. Recorded in
  `TECH_DEBT.md`.

- wayfinder: pull latest remote; update WayfinderService to fetch issues tagged `wayfinder` in addition to `wayfinder:map` (search + per-repo fallback), dedup by id, filter to wayfinder-tagged issues. Unit tests green (13 passed). E2E wall-clock latency failures are pre-existing flaky (TECH_DEBT.md).

## 2026-11-11 02:49 UTC
- Updated static/wayfinder/index.html: added Projects view (lowest-numbered map per project) + drill-down to project maps list.

## 2026-12-15 UI redesign variants (cron-system hub)
- Pulled latest main (already at d3662c0; pre-existing local edit in static/bid-review/index.html left untouched).
- Delegated 6 free-model design prototypes to .tmp/ui-variants/ (01 Linear precision — Muse Ember 1.1 Free; 02 Swiss editorial — Flint 1.1 Free; 03 Command center — Hy4 hit free limit after writing complete file; 04 Bento glass — MiMo/DeepSeek hit free limit, file complete on disk; 05 Warm notebook — Iceman Free; 06 Neo-brutalist — Nemotron 3.5 Lightning Free). Ciglass Alpha / Muse Amber 1.1 Free are not in the model catalog.
- All variants: pinned Prompt Library (/prompts) + Twitter Posts (/twitter-drafts) first; no Ad Grab / Cobalt pins; working search/tabs/copy; responsive verified via headless Chromium screenshots at 1280 and 390. Fixed post-hoc: 03 mobile pinned-card overlap, 06 JS syntax errors + missing #dropzone id + tab 'all' case + box-sizing/header overflow.
- Variant 06 delegate overwrote LOG.md/LEARNINGS.md wholesale; restored via git checkout. Delegates must write only their assigned file.
- Status: Review — awaiting user pick of 01-06 before implementing into homepage.py.

## 2026-12-15 Homepage redesign implemented (variant 01 + all themes)
- User picked variant 01 (Linear precision) layout, asked for colour work, then: "add em all with theme choosing option".
- homepage.py rewritten: PINNED_PAGES (Prompt Library /prompts, Twitter Posts /twitter-drafts) rendered first; Main Pages cards, static rows with real counts, category pills, search ('/' + Esc), view tabs + mobile bottom nav, real upload (/admin/upload) + recent uploads — all in variant-01 layout.
- Five themes via CSS tokens + <html data-theme>: mono, sky (default dark), emerald, amber, light; boot script applies saved localStorage 'cronTheme' before paint, else prefers-color-scheme. Theme <select> in page head.
- Verified: py_compile OK; TestClient render checks (pins order, themes, search, recent, PPT hint); JS node --check OK; headless Chromium screenshots at 1280 + 390 for sky (forced) and light — clean, no overflow; pytest tests/test_homepage_share.py 25 passed; full suite excl. test_e2e_wayfinder.py 167 passed.
- Not committed (awaiting user review). static/bid-review/index.html local edit untouched throughout.

## 2026-12-15 Hosted cleanup (tiers 1-3, user-approved all)
- Inventory: 83 dirs / 29.2 MB in static/ (.tmp/hosted-inventory.md). Deleted via git rm (staged, recoverable from history):
  - Tier 1 exact duplicates: se-course-notes.bak (byte-identical), 2 md5-identical UUID copies in agent-harness/.
  - Tier 2 superseded variants: tree-pricing, tree-pricing-lowbudget, freelance-projects, job-applications, content-langgraph-checkpointing-2026-11-25, polybar-workspaces/-v2/-emoji.
  - Tier 3: sih-prompter, findings, orca, sih-arch, sih26176-report, sih-deck, interior-design-judgment, video-demo, monica-demo, se-course-notes-zip; demo.mp4 from texure-pr424/465 demos (pages+posters kept, dead <source> removed); ml-paradigms PDFs/pptx/gen script (all 3 HTML theme variants kept, ~5.2 MB of PDFs removed).
- Result: 64 dirs (59 on homepage grid + 5 router-owned), static/ 29.2 MB -> 6.5 MB. Homepage verified (counts + kept slugs present, deleted slugs absent); test_homepage_share.py 25 passed. Empty leftover dirs pruned (incl. empty se-course-notes/reports).
- Not committed yet, same as homepage redesign.

## 2026-12-15 Prompt Library + Twitter Posts moved into Main Pages
- User: no separate pinned section; both belong in the applications grid like the others.
- Removed PINNED_PAGES + pinned section markup/CSS from homepage.py; added Prompt Library (/prompts) and Twitter Posts (/twitter-drafts) as first two MAIN_PAGES cards (badge "Pinned"). Main Pages count 6 -> 8. Verified via TestClient (order/no pinned markup) + screenshots; homepage tests still pass.

## 2026-12-15 Removed PR / Antigravity / PWA cards from homepage Main Pages
- User request: remove Pull Requests + Antigravity Limits from the homepage, PWA needs no dedicated listing.
- Removed the three entries from MAIN_PAGES in homepage.py (Main Pages 8 -> 5: Prompt Library, Twitter Posts, Wayfinder, Email Triage, Engine & Cron Jobs). The /pull-requests, /antigravity, /pwa/ routes themselves still exist, just unlisted. Verified via TestClient + homepage tests (25 passed).

## 2026-12-15 Deleted Pull Requests / Antigravity / PWA pages (user-confirmed "delete")
- git rm: static/pull-requests, static/antigravity, static/pwa, pull_requests.py, antigravity.py, tests/test_pull_requests.py, tests/test_antigravity.py, tests/test_pwa_api.py.
- main.py: removed router imports/includes, /pwa/manifest.webmanifest + /pwa/sw.js routes, router_owned entries. homepage.py ROUTER_OWNED_SLUGS cleaned.
- Verified: TestClient /pull-requests /antigravity /pwa/ /pwa/sw.js -> 404; /, /wayfinder, /email-triage, /prompts -> 200. Kept tests have no references to deleted modules.

## 2026-12-15 Static page deletion round 2 (user-marked keep-list)
- User marked items from the 50-page keep-list. Deleted 39 dirs via git rm -rf: content posts #1-20, Marine x3, orca-rea-report, oss-research, freelance-projects-v2, job-applications-v2, mcp-probe, ml-paradigms, scratch-courses, sql-subqueries-presentation (+ its /download route in main.py), texure-pr424-demo, texure-pr465-demo, texure-state-machines, tree-pricing-interactive, video-ideas, jetbrains-glyphs, polybar-ghost-pacman, polybar-workspaces-v4.
- Kept pages: content-youtube2x, pi-durable-research, bid-review, chat-design-patterns, comics-guide, comics-library, lint-masterclass, perfgym-lint-flow, prod-agents, system-design-plan, twitter-drafts. Non-page folders untouched (icons, uploads, JSON feeds, se-course-notes, agent-harness, vela-709-demo, fleet-new-profiles-setup) plus router apps.
- Result: 22 dirs in static/ (19 on homepage grid), 3.1 MB. Verified: TestClient home 200, kept slugs present/deleted absent, sql download 404; pytest excl. e2e-wayfinder 98 passed.

## 2026-12-15 Deletion round 3 (user-listed)
- Deleted via git rm -rf: vela-709-demo, wiki-digest, se-course-notes, content-youtube2x, daily-digest, chat-design-patterns, comics-library, agent-harness.
- twitter-drafts removed from the Static Files grid listing (added to ROUTER_OWNED_SLUGS in homepage.py); the page itself stays live behind the Twitter Posts Main Pages card.
- Result: 14 dirs in static/ (1.1 MB), homepage grid 10 rows. Verified TestClient: deleted URLs 404, kept URLs redirect/200, homepage tests 25 passed. Not yet committed.

## 2026-12-15 Mobile app-shell overhaul (homepage, <=760px)
- Replaced squeezed-desktop mobile CSS with an app shell: fixed-height compact header (Engine only), compact page head (stats line hidden, theme select kept), search-only sticky pill bar under header, top tab row hidden on mobile (floating dock nav replaces it), Main Pages rendered as one grouped list (44px icon tile left, title / one-line-clamped desc / Copy+Open, hairline dividers, press states), static rows tightened to the same grouped language, category pills become a horizontal chip scroller, dropzone padding reduced, floating rounded dock bottom nav with accent-selected tab + safe-area insets, tap-highlight transparent, theme-color/apple-mobile-web-app meta.
- Desktop layout untouched. Verified headless Chromium screenshots at 390/360 (sky + light) and 1280 desktop: no horizontal overflow, no JS errors; tests/test_homepage_share.py 25 passed. Not yet committed.

## 2026-12-15 Mobile app rows compacted
- User: Main Pages cards take too much vertical space on mobile. Correct — title+desc+button-row made each app ~110px tall.
- Mobile cards are now single 64px rows: 44px icon, title, one-line truncated description, chevron; Copy/Open foot hidden on mobile. Card titles are now links with a stretched-link overlay (whole row tappable); desktop keeps visible Copy/Open (card-foot z-index above overlay).
- Verified headless screenshots at 390px (all 5 apps + Static header in first viewport) and 1280px desktop unchanged; homepage tests 25 passed. Uncommitted with the mobile shell.

## 2026-12-15 Static files sort (date-first default)
- extract_dir_meta now returns newest_mtime; homepage renders static rows newest-first and adds data-mtime/data-size/data-title.
- New Sort select in the Static Files header: Newest first (default), Oldest first, Name A-Z, Largest first, Smallest first. Choice persisted in localStorage (cronSort) and applied on load; sorting reorders DOM rows in place (composes with search + category filters).
- Verified: HTML row order newest-first (bid-review, perfgym-lint-flow, lint-masterclass, ...), JS node --check OK, screenshots 390/1280 show control, homepage tests 25 passed. Uncommitted with mobile shell.
