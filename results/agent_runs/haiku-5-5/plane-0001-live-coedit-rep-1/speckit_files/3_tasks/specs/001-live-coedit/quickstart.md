# Quickstart: Live Co-editing & Offline Sync (validation guide)

**Feature**: `001-live-coedit` | **Date**: 2026-12-24

This guide shows how to run the feature and check each user story. It points to the contracts instead of repeating them. Implementation details belong in `tasks.md`.

## Prerequisites

- Docker, pnpm, uv, and Node as used by the repository.
- One-time: `./setup.sh` (creates `apps/api/.env`).
- Set `LIVE_COEDIT_ENABLED=true` in `apps/api/.env` and in the live server environment (`apps/live/.env`, copied from `apps/live/.env.example`). Leave it `false` to check the flag-off path.
- Accounts in one workspace: two editors (`editor-a`, `editor-b`), one viewer (`viewer`), one guest (`guest`), one workspace admin (`admin`).
- One test page that both editors can edit and the viewer can view.

## Run the stack

```bash
pnpm install
docker compose -f docker-compose-local.yml up -d   # API on :8000
pnpm dev                                           # web :3000, admin :3001, space :3002, live :3100
```

## Run the checks

```bash
# Live server and editor unit tests
pnpm --filter live test
pnpm --filter=@plane/editor test

# API tests (contained)
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# Subset during development
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit

# Lint, format, types
pnpm check
```

## Scenario 1: Live co-editing and presence (User Story 1)

1. Open the test page as `editor-a` and `editor-b` in two browser windows.
2. Type a sentence in window A. Expected: window B shows it within one second (SC-001).
3. Place the cursor in a paragraph in A. Expected: B shows A's name, avatar, and cursor (FR-004). Expected: no email address appears anywhere in the presence UI (FR-005).
4. Type in both windows in different paragraphs at once. Expected: both changes remain (FR-003).
5. Open the page as `viewer`. Expected: live changes and presence are visible; typing is refused and nothing is saved (FR-007, FR-008).
6. Remove `editor-b`'s edit access while B has the page open. Expected: within 60 s B shows an access notice and can no longer change the page (FR-011, SC-005). Contract: `contracts/live-collaboration.md` section 3.

## Scenario 2: Offline sync (User Story 2)

1. As `editor-a`, disconnect the network (DevTools offline mode). Type text. Expected: text stays visible and is marked "not yet synced" (FR-015, FR-016).
2. As `editor-b`, change a different paragraph online.
3. Reconnect `editor-a`. Expected: both changes are present and nothing is overwritten (FR-017).
4. Repeat, but remove `editor-a`'s edit access before reconnecting. Expected: the queued edits are not applied, the user sees which edits were not kept, and can copy them out (FR-019).
5. Mobile catch-up: request `GET .../pages/{page_id}/updates/?since=0` and page through `next_since`. Expected: updates arrive in `seq` order (FR-020). Contract: `contracts/live-collaboration.md` section 5.

## Scenario 3: Embeds (User Story 3)

1. As `editor-a`, insert a page embed of "Architecture" and an issue embed. Expected: both show current content (FR-021, FR-022).
2. Change "Architecture" as `editor-b`. Expected: the embed updates for an open viewer within five seconds (SC-009).
3. As `viewer` without access to "Architecture": expected `no access` placeholder with no title or text (FR-023).
4. Create a cycle (A embeds B, B embeds A). Expected: `circular reference` placeholder and the page loads (FR-025).
5. Nest embeds four levels deep. Expected: the fourth shows `nesting limit reached` (FR-024).
6. Delete the target. Expected: `unavailable` placeholder (FR-027). Contract: `contracts/embeds.md`.

## Scenario 4: Versions and restore (User Story 4)

1. Edit the test page over several minutes, wait for a version (10-minute cycle or last editor leaves, FR-028).
2. As `editor-a`, open version history. Expected: list with date, time, and latest editor (FR-029).
3. Make a bad edit, then restore an earlier version. Expected: content matches that version, the viewer sees it within five seconds (FR-032).
4. Check version history: the pre-restore state is listed and can be restored (FR-031, SC-007).
5. As `viewer`, confirm version history is not visible (FR-034). Contract: `contracts/page-versions-restore.md`.

## Scenario 5: PDF export (User Story 5)

1. Export a page containing text, a table, an image by public link, a private-network image link, and one embed.
   - Expected: all content in page order (FR-036).
   - Expected: public image is scaled to page width (FR-037).
   - Expected: private-network link shows a placeholder with its text and is not fetched (FR-038).
2. As admin, set a template with header, footer, and cover (`PUT /export-template/`). Export again. Expected: template fields filled with title, date, and author (FR-040, FR-041).
3. Set a template with an invalid placeholder. Export. Expected: default layout, admin warning, and a PDF still delivered (FR-042).
4. Export a very large page. Expected: progress shown; completes or fails with a clear message within two minutes (FR-043).

## Scenario 6: Feature flag off (FR-014)

1. Set `LIVE_COEDIT_ENABLED=false` and restart both services.
2. Expected: presence UI, offline status, embed command, versions panel, and template features are hidden. Existing editing continues to work and no data is lost.

## Known gaps to confirm during tasks

- Offline change grouping (research Decision 4).
- Hocuspocus `readOnly` behaviour (research Decision 2).
- Last-editor-leaves snapshot trigger (research Decision 7).
