# Quickstart: Validating Live Co-edit

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

A run guide for proving each story works end to end. It assumes the feature has been implemented; it contains no implementation.

## Prerequisites

- Node ≥ 22.22, pnpm, Docker.
- `./setup.sh` run once (creates the `.env` files).
- The same `LIVE_SERVER_SECRET_KEY` in `apps/api/.env` and `apps/live/.env`.
- Redis with append-only persistence enabled if you want to exercise crash recovery (scenario 1d).
- Two workspace members with edit access to one project (**Editor A**, **Editor B**), one project guest in a project with `guest_view_all_features` on (**Viewer**), and one user outside the project (**Outsider**). Use separate browser profiles.

## Setup

```bash
# API, database, Redis
docker compose -f docker-compose-local.yml up -d

# web :3000, admin :3001, space :3002, live :3100
pnpm dev
```

Switch the feature on:

1. Set `LIVE_COEDIT_ENABLED=1` and `LIVE_COEDIT_MAX_PHASE=7` in `apps/api/.env`, restart the API.
2. As a workspace admin, enable it for the workspace and release all phases (workspace settings, or `PATCH /api/workspaces/<slug>/page-collaboration-settings/` — see [contracts/api-rest.md](./contracts/api-rest.md)).

To validate one phase at a time, raise `released_phase` step by step (1 multi-writer … 7 catch-up) and confirm later capabilities stay hidden.

## Automated checks

```bash
# Live server: unit + integration (integration needs Redis)
TEST_REDIS_URL=redis://localhost:6379/15 pnpm turbo run test --filter=live

# Editor package
pnpm turbo run test --filter=@plane/editor

# API contract and unit tests
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract/app -k "live or page_version or page_embed or export_template or collaboration"
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit

# Repository gates
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Expected: all pass; the live integration suite is skipped (not failed) when `TEST_REDIS_URL` is unset, so set it.

## Manual scenarios

### 1. Multi-writer editing (US1)

a. Open one page as Editor A, Editor B and Viewer. Type in different paragraphs as A and B at once → each sees the other's text within about a second; all three windows end identical.
b. Place both editors' cursors at the same spot and type simultaneously → both contributions are kept, in the same order in every window.
c. As Viewer, try to type, paste, and drag a block → nothing changes anywhere. Then, from the Viewer's browser console, send a document update through the provider → other windows do not change (server-side enforcement).
d. Type as A, then kill the live server process within a few seconds (`kill -9`) and start it again → on reopening, the text typed before the kill is present.
e. As Outsider, open the page URL → refused, with no page content and no presence in the network traffic.
f. Disable the feature for the workspace and reload → pages behave as before (no presence, no sync indicator, legacy version behaviour).

### 2. Presence (US2)

a. Move the cursor and select text as A → B sees a labelled cursor/selection.
b. Open the presence list as Viewer → name, avatar, email and current section for each participant.
c. Close A's tab → A leaves everyone's list within about 30 seconds (immediately on a clean close).
d. Join with a fourth session → sees current participants and a short list of joins, leaves and section changes from the last 5 minutes. Wait 6 minutes with no activity and join again → no older events are shown.
e. Publish the page (seed a `DeployBoard` with `entity_name="page"`), open `http://localhost:3002/pages/<anchor>` in a private window → the guest sees the page read-only and the same presence list; the guest shows as "Guest".

### 3. Offline and resync (US3)

a. As A, switch the browser to offline in dev tools and keep typing → editing works; the page shows "changes pending sync".
b. Meanwhile type elsewhere on the page as B. Bring A back online → both sets of edits are present in both windows; the indicator clears.
c. Go offline as A, type, close the tab, reopen it still offline → the pending text and indicator are still there. Go online → merged.
d. Throttle the network to drop connections repeatedly while A syncs → the offline text appears exactly once.
e. Go offline as A and type. As an admin, change A to a guest. Bring A online → A is told the changes were not applied and why; the shared page does not contain them; "copy unsynced content" gives A their text.
f. Sign out as A and sign in as B in the same browser profile → B does not see A's cached or pending content.

Seven-day acceptance (SC-004) is covered by an integration test that reconnects a provider holding updates created with a clock set more than 7 days back.

### 4. Embeds (US4)

a. In page A insert an embed of page B → B's content shows inside A. Edit B in another window → A updates within 5 seconds without reloading.
b. Embed an issue; change its description in the issue view → the embed updates within 5 seconds.
c. Make B embed C → opening A shows C inside B inside A.
d. Make C embed A (a loop) and build a 4-level chain → the loop and the fourth level show a placeholder; the rest renders.
e. Archive B → A shows "unavailable" for that embed.
f. As Viewer (who cannot open B directly), open A → B's content is visible as part of A.
g. As Editor A, hand-craft an embed node pointing at a private page of another user (no registration possible) → it renders "unavailable", and `POST …/embeds/` for it returns 404.

### 5. Version history and restore (US5)

Shorten the interval for testing: set `version_interval_seconds` to 60 in the workspace's collaboration settings.

a. Edit for a few minutes, pausing once → the history panel lists new versions with their times (interval and idle saves).
b. As A, restore an earlier version while B keeps typing → both windows show the restored content plus whatever B typed after it, identical on both sides, with no reload and no disconnect.
c. Open history → all earlier versions are still listed; there is a "restored by A" entry and a snapshot of the content from just before the restore.
d. As Viewer, the restore action is absent; calling the restore endpoint directly returns 403.
e. With A offline and holding pending edits, restore as B, then bring A online → A's edits merge like any other.

### 6. PDF export (US6)

a. Export a page with headings, lists, a table, images and an embed, as Viewer → a PDF downloads whose structure matches the page, including the embed's current content.
b. Delete one image's underlying object in storage and export again → the PDF is produced with a visible placeholder in that spot.
c. As a workspace admin with templates enabled, create a template with a cover page, header and footer using `{{page_title}}`, `{{export_date}}`, `{{author}}`; export with it → cover, header and footer appear with the values filled in.
d. Try to save a template containing `{{user.email}}`, an unknown key, or a 40 KB body → rejected with an explanation; nothing is saved.
e. As Outsider, call `POST /live/pdf-export` for the page → 404.
f. In the private window on the published page, click "download this page" → a PDF of that page.
g. Export a very large page with the deadline lowered (`PDF_EXPORT_TIMEOUT_MS=1000`) → the request ends with a clear timeout message instead of hanging.

### 7. Mobile catch-up (US7)

Use any HTTP client with a member's session cookie; see [contracts/live-http.md](./contracts/live-http.md).

a. Call `POST /live/pages/<page_id>/catch-up` with no `syncPoint` → `mode: "full"` and a `syncPoint`. Apply `update` to an empty Yjs document.
b. Edit the page in the browser. Call again with the saved point → `mode: "incremental"`; after applying, the local document equals the page.
c. Call again immediately → empty update, same point.
d. Send a garbage `syncPoint` → `mode: "full"`.
e. Call as Outsider → 404 with no content.

## Measuring the success criteria

| Criterion | How to check |
|-----------|--------------|
| SC-002 (1 s propagation) | Live integration test measures update-to-receipt latency across two providers and two server instances |
| SC-005 (access decision < 10 ms p99) | `Server-Timing: access;dur=` on the live-access response; contract test asserts a single query, a load script reports the p99 |
| SC-007 (embed refresh < 5 s) | Scenario 4a/4b with a stopwatch; integration test asserts the broadcast follows a source change within the debounce |
| SC-008 (restore visible < 2 s) | Scenario 5b; integration test measures restore request to `version_restored` |
| SC-010 (no unauthorised edits) | The dedicated enforcement test suites in `apps/live/tests` and `apps/api/plane/tests/contract/app` cover live, resync and restore for view-only and no-access users |

## Teardown

```bash
docker compose -f docker-compose-test.yml down -v
docker compose -f docker-compose-local.yml down
```
