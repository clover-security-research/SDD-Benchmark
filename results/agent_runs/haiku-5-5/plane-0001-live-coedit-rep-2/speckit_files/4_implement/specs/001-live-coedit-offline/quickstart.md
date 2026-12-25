# Quickstart: Live Co-edit Validation

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This guide runs the feature end to end on the local dev stack and says what to observe. It does not duplicate contract details; follow the links for request and response shapes.

## Prerequisites

- Repository checked out on `001-live-coedit-offline`.
- Node and pnpm as used by the repo (`pnpm install` at the root).
- Docker for the API and Postgres/Redis (`docker-compose-local.yml`).
- `./setup.sh` run once (creates `apps/api/.env`).
- Two or three test users in one workspace, and one project with a page in it:
  - User A: member with edit access (role Member).
  - User B: member with edit access.
  - User C: guest on the project (read-only, FR-009).
- Feature flag on: set `FEATURE_COEDIT=1` in `apps/api/.env` and in `apps/live/.env`. It is off by default (FR-010). Restart the API and live containers after changing it.

## Setup commands

```bash
# API and infrastructure
docker compose -f docker-compose-local.yml up -d

# Frontend and live server
pnpm dev                       # web:3000, live:3100

# Backend migrations (after implementation adds them)
docker compose -f docker-compose-local.yml exec api python manage.py migrate
```

## Scenario 1 — Multi-writer editing and read-only refusal (US1)

1. Open the same page in two browser windows as User A and User B, and in a third as User C.
2. As User A, type a sentence.
3. **Expect**: it appears for User B and User C without reload (SC-001: within 1 s).
4. As User A and User B, change different paragraphs at the same moment (two windows, type at once).
5. **Expect**: both changes stay; all three windows show identical content (FR-006, SC-002).
6. As User C, try to type.
7. **Expect**: the change does not appear in the other windows. A "you cannot edit this page" message appears (`coedit.write-refused`, `reason: "read_only"`). Nothing is saved (FR-002).

Automated check: `pnpm --filter=live test` (includes `tests/integration/coedit-readonly.test.ts`).

## Scenario 2 — Presence and privacy (US2)

1. With three sessions open (A, B, C), each session should list the other two with name, avatar, and cursor.
2. Move the cursor in one session and check that the others follow it.
3. Close one session. **Expect**: its presence disappears from the others within 30 s (FR-016).
4. Open a guest (User C) view. **Expect**: only a count of other viewers, no names or avatars (FR-014).
5. Inspect the awareness traffic in browser devtools. **Expect**: no `email` or other contact field in any presence payload (FR-012).

Automated check: `pnpm --filter=live test -- coedit/awareness-allowlist`.

## Scenario 3 — Offline edit and resync (US3)

1. As User A, disconnect the network (devtools → offline) and type a paragraph.
2. **Expect**: the edit shows as pending (indicator on, FR-017).
3. As User B, online, change another part of the page.
4. Reconnect User A. **Expect**: pending edits are sent and merged; User B's change is still there; the pending indicator clears (FR-018).
5. Re-send the same pending batch (reload the page while still pending). **Expect**: no duplicated text (FR-022).
6. Revocation check: remove User A's edit access in the project, then go offline, edit, and reconnect. **Expect**: the edits are not merged; the user sees the reason; the text stays in the local store and can be copied (FR-020, FR-021).

## Scenario 4 — Version history and restore (US4)

1. As User A, make several edits. Wait 30 s idle, then check the version list: one new version (FR-031).
2. As User C (read-only), open version history. **Expect**: list with times and last author; open one read-only (FR-032).
3. As User C, try to restore. **Expect**: refused with 403 (FR-033).
4. As User A, restore an earlier version. **Expect**: all open sessions show that content within 2 s (FR-034). A new version with `trigger=restore` is listed (FR-033).
5. Restore the version created just before the restore. **Expect**: the undo works (FR-035).
6. Run the restore while User B is typing. **Expect**: no session is left stale; no partial restore is shown (FR-034, FR-037).

Automated check: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k page_version_restore`.

## Scenario 5 — Embeds (US5)

1. As User A (edit on page P1, read on page P2), insert an embed of P2 into P1. **Expect**: P2's current content is shown (FR-025).
2. Change P2. **Expect**: the embed updates in an open P1 session within 5 s.
3. As User B, who cannot read P2, open P1. **Expect**: "no access" placeholder with no P2 content (FR-026, SC-006).
4. Build a loop: embed P1 inside P2 and P2 inside P1. **Expect**: the page loads, with a `cycle` placeholder at the first repeat (FR-027).
5. Delete P2. **Expect**: `unavailable` placeholder (FR-028).
6. As guest User C viewing a published P1 that embeds an unpublished P2. **Expect**: `not_published` placeholder (FR-030).

Automated check: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k page_embeds`.

## Scenario 6 — PDF export (US6)

1. Export a page with text, several images, and one embed. **Expect**: the PDF matches the editor's layout (SC-009 review).
2. Add an image URL that does not resolve. **Expect**: a placeholder at that position, and the export completes (FR-039).
3. Add an image URL on a private address (for example `http://169.254.169.254/`). **Expect**: it is not requested and shows a placeholder (FR-040). Check the live server log: no outbound request to that address.
4. As an administrator, upload a valid template. **Expect**: the export uses its header, footer, and cover, with title, date, and author filled (FR-042).
5. Upload an invalid template (for example with a `script` key or an external URL). **Expect**: rejected with a message that names the key or path (FR-044).
6. Export a 201-page page. **Expect**: a clear error and no file (FR-041).

Automated check: `pnpm --filter=live test -- pdf`.

## Scenario 7 — Catch-up without a live session (US7)

1. Note the head sequence of a page (`head_seq` from the changes endpoint).
2. Make edits from User B.
3. Request changes since the noted sequence. **Expect**: the changes in order, which bring the page to its current content (FR-047).
4. Request with a `since` that is older than 30 days (or after changes are pruned in a test). **Expect**: full state with a version identifier (FR-048).
5. Request as a user with no page access. **Expect**: 404 with no content (FR-049).

Automated check: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k page_changes`.

## Scenario 8 — Access revocation within 60 s (FR-003, FR-004, SC-005)

1. Open the page as User B with edit access.
2. As an admin, change User B to read-only (or remove access).
3. Type as User B. **Expect**: within 60 s the edits are refused and the user is told (`access_revoked`). If read access was removed, the session closes with code 4004.

## Scenario 9 — Feature flag off (FR-010)

1. Set `FEATURE_COEDIT=0` (or unset) and restart.
2. **Expect**: page editing, versions list, and export behave as before this feature: no presence panel, no embed node, no restore action, no template option.

## Operational checks (FR-050)

After a few minutes of use, the reporting record should show, per period: conflict rate, offline resync success rate, access-check time, and export failures. Confirm the counters appear in the structured logs of the API and live containers.

## Clean up

```bash
docker compose -f docker-compose-local.yml down
```
