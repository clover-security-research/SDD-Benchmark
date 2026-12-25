# Quickstart: Live Co-edit Validation

**Feature**: `001-live-coedit` | **Plan**: [plan.md](./plan.md) | **Contracts**: [realtime.md](./contracts/realtime.md), [http-api.md](./contracts/http-api.md)

This guide lists the runnable checks that show the feature works end to end. It does not contain implementation code; implementation steps belong to `tasks.md`.

## Prerequisites

- Node `>=22.22.0` and pnpm (see the `engines` field and `packageManager` in the root `package.json`).
- Python 3.12 and `uv`, at the version pinned in `apps/api/pyproject.toml`.
- Docker, for the API and its services (`docker-compose-local.yml`) and the test stack (`docker-compose-test.yml`).
- A local `apps/api/.env`, created once by `./setup.sh`.

## 1. Environment flags

Set both gates before validating the feature:

- `LIVE_COEDIT_ENABLED=1` in `apps/api/.env` and `apps/live/.env`.
- Enable the workspace flag `live_coedit` for the test workspace (through the Django admin or a management command added by the feature).

With the environment flag unset, check that the existing single-writer editor still opens and saves a page. This is the rollback path (FR-039).

## 2. Start the stack

```bash
pnpm install
docker compose -f docker-compose-local.yml up -d   # API on :8000
pnpm dev                                           # web:3000, admin:3001, space:3002, live:3100
```

## 3. Scenario checks

Each check maps to a user story. Run them in the order of the spec's priorities.

### US1: Simultaneous editing (P1)

1. Open one page as two editors (A and B) and one viewer (C) in three browser sessions.
2. A types a sentence. Expected: B sees it within 1 second (FR-001, SC-001).
3. A and B type in the same paragraph at the same time. Expected: all three sessions show identical content after a few seconds (FR-002, SC-002).
4. C tries to type. Expected: the edit is refused with a message (FR-004).
5. Downgrade B to view-only in the membership settings. Expected: within 5 minutes, B's edits are refused and B sees the "access changed" message (FR-010, SC-006).

Automated equivalent: two `@hocuspocus/provider` clients against a test server in `apps/live/tests/integration/`, asserting identical `Y.Doc` state.

### US2: Presence (P1)

1. Open the page as A and B. Expected: A sees B's name, avatar, and section within 2 seconds (SC-008).
2. B moves the cursor. Expected: A sees it within 1 second.
3. A third user C joins. Expected: C sees current participants and the recent activity list (FR-016).
4. B closes the tab. Expected: B disappears from A's view within 30 seconds (FR-015).
5. Check the awareness payload in devtools: no email field appears (FR-015).

### US3: Offline editing (P2)

1. Put device B offline. Type several sentences. Expected: text appears immediately and the page shows "changes waiting to sync" (FR-012).
2. Have A edit a different paragraph. Restore B's network. Expected: B's edits merge automatically, and all sessions show both (FR-013, SC-004).
3. Repeat with a local storage entry older than 7 days (simulate by setting the recorded time back in the test fixture). Expected: sync succeeds (SC-005).
4. Remove B's access while B is offline, then reconnect. Expected: B's edits are not applied; B sees the blocked message; the local edits remain on the device (FR-014).
5. Reload B during unsynced edits. Expected: the edits are still there and are sent after reconnection (US3 scenario 6).

### US4: Version history and restore (P2)

1. Edit a page across several intervals so there are at least three versions. Expected: versions appear with time and author (FR-023).
2. Preview an older version. Expected: the page does not change.
3. Restore it as an editor. Expected: every open session shows the restored content within 5 seconds (SC-009).
4. Restore while another person types. Expected: both are kept and all sessions converge.
5. Open history afterwards. Expected: the replaced version is listed and can itself be restored (FR-025, SC-009).
6. As a viewer, check that restore is refused and preview is allowed (US4 scenario 5).

### US5: Embeds (P3)

1. Create page A with an embed of page B. Edit B. Expected: A's embed shows the change within a few seconds (US5 scenario 1).
2. Create a cycle (A embeds B, B embeds A). Expected: a "already shown above" marker, and the page loads (FR-020).
3. Nest three levels. Expected: all three are shown; the fourth shows "nested content not shown" (FR-019).
4. As a user who cannot see B, view A. Expected: a restricted placeholder with no title, text, or image of B (FR-007, SC-007).
5. Delete B. Expected: "source unavailable" in A, and the rest of A loads (FR-021).

### US6: PDF export (P3)

1. Export a page with text, a table, two external images, and one embed. Expected: the PDF contains everything in order (FR-027).
2. Make one image URL unreachable and export again. Expected: a labeled placeholder, and the report lists the image (FR-028).
3. Upload an invalid template (an unsupported field). Expected: refused with a message naming the field; no partial application (FR-030).
4. Upload a valid template with header, footer, cover, and `page_title`/`export_date`/`author`. Export. Expected: all applied (FR-029).
5. Export a 20-page document with images. Expected: complete within 30 seconds (SC-011) and never beyond 60 seconds (FR-031).

### US7: Catch-up (P3)

1. Note the current `seq` for a page. Make changes from another session.
2. Request `GET .../updates/?since_seq=<noted>`. Expected: all later changes, in order, none before (FR-033).
3. Request with a `since_seq` older than retention. Expected: `410` with `fetch_full_page` (FR-034).
4. Apply the returned updates to an empty `Y.Doc`. Expected: the rebuilt content equals the page (SC-012).
5. Request as a user without access. Expected: refused with no content (US7 scenario 3).

## 4. Automated checks

Run the checks that match the package you changed:

```bash
# Realtime server (vitest)
pnpm turbo run test --filter=live
pnpm turbo run check:types --filter=live

# Editor package (embed node, offline state, presence)
pnpm turbo run test --filter=@plane/editor

# API (Django and pytest, in Docker)
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# Repository checks
pnpm check
```

Teardown after the test stack:

```bash
docker compose -f docker-compose-test.yml down -v
```

If a Python dependency changes, follow the uv rules in `AGENTS.md` (`uv add`, `uv lock`, and commit `apps/api/uv.lock`). If a migration is added, run `uv run python manage.py makemigrations <app> -n <name>` and commit `apps/api/migrations_lockfile.txt` with it.

## 5. Expected outcome

- Every checklist item above passes, and each success criterion in `spec.md` (SC-001 to SC-012) has at least one passing automated or manual check.
- With `LIVE_COEDIT_ENABLED` unset, the existing editor passes its own tests unchanged.

## 6. Automated coverage / status (T112)

No browser was available when this was recorded, so sections 3 (scenario checks) and 4 (automated checks) were not walked through with two browsers. The status below is what the automated suites show. "Partly" means the test exercises the behaviour but not the measured target. "Not verified" means no automated check covers it, and it needs a rollout run.

| Criterion | Status | Automated coverage | Gap |
|-----------|--------|--------------------|-----|
| SC-001 (1 second for 95% of changes, 2 to 5 editors) | Partly | `apps/live/tests/integration/coedit-convergence.test.ts` (two clients converge) | Latency and the 2 to 5 editor count are not measured. Needs a rollout run with two browsers. |
| SC-002 (identical content after simultaneous edits) | Partly | `apps/live/tests/integration/coedit-convergence.test.ts` (same paragraph, different paragraphs); `apps/live/tests/lib/restore.test.ts` (typing and restore converge) | Two clients only. The "no change lost, kept in history" part is not tested end to end. |
| SC-003 (under 0.1% of sessions need manual conflict resolution) | Not verified | None | A production rate. Needs rollout metrics. |
| SC-004 (99.5% of offline sessions merge on return) | Partly | `apps/live/tests/integration/offline-reconnect.test.ts` (one client, one waiting edit) | The rate needs rollout data. |
| SC-005 (offline more than 7 days still syncs) | Not verified | None. No test sets a local record older than 7 days. | Add a fixture for an edit older than 7 days, or run the rollout check in quickstart section 3 US3 step 3. |
| SC-006 (edits refused within 5 minutes of access removal) | Partly | `apps/live/tests/lib/access-recheck.test.ts` (4-minute re-check, 404 closes, 5xx window, fake timers); `apps/live/tests/extensions/edit-guard.test.ts` (refusal on read-only) | The real 5-minute bound with a database and two sessions is not run. |
| SC-007 (no source text, title, or image for a viewer who cannot open it) | Verified | `apps/api/plane/tests/contract/app/test_embeds_resolve.py` (`test_restricted_result_has_no_content_key`); `apps/live/tests/services/pdf-export/embed-resolution.test.ts` (restricted placeholder); `apps/api/plane/tests/contract/app/test_page_updates.py` (`test_no_access_returns_404_with_no_content`) | None for the covered surfaces. |
| SC-008 (participants visible within 2 seconds, 95%) | Partly | `apps/live/tests/extensions/presence.test.ts` (join and leave recorded, roster sent, no email) | The 2-second timing is not measured. |
| SC-009 (restore visible within 5 seconds, 95%; restore can be undone) | Partly | `apps/live/tests/lib/restore.test.ts` (applied to every open session, converges with typing); `apps/api/plane/tests/contract/app/test_page_version_restore.py` (replaced version is listed and can be restored) | The 5-second timing is not measured. Restores made when no session is open are written by the API (see R7 in research.md), so they are not a Yjs replacement. |
| SC-010 (export keeps text, tables, and at least five images) | Partly | `apps/live/tests/lib/pdf/pdf-rendering.test.ts` (text, lists, tables, marks); `apps/live/tests/services/pdf-export/image-normalize.test.ts` (resize, missing image placeholder) | No automated export with five retrievable images end to end. |
| SC-011 (20-page document with images exports in under 30 seconds, 95%) | Not verified | `apps/live/tests/services/pdf-export/export-deadline.test.ts` (60-second deadline and timeout path) | The 20-page timing is not measured. Needs a measured environment. |
| SC-012 (rebuilt page matches the current page, 100%) | Partly | `apps/live/tests/integration/update-log-rebuild.test.ts` (rebuild from the log, concurrent sessions); `apps/api/plane/tests/contract/app/test_page_updates.py` (`since_seq` order, 410 for stale positions) | Holds for updates the live server writes. Direct restores (no open session) log the version's own Yjs state, so a rebuilt client merges it rather than replacing content. The rebuild test does not cover that path. |

Automated runs behind this table (with `LIVE_COEDIT_ENABLED` unset): `pnpm turbo run test --filter=live` (205 passed, 5 skipped), `--filter=@plane/editor` (81 passed), the API unit suite in the Docker stack (730 passed, 1157 deselected by the marker), the eight listed contract files (99 passed), and the full API suite (1887 passed).
