# Contract: Page Versions and Restore

**Covers**: FR-031..FR-037, FR-036, SC-007, US4
**Server**: `apps/api` — extends `PageVersionEndpoint` (`plane/app/views/page/version.py`) and its routes in `plane/app/urls/page.py`
**Base path**: `/api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/` (same shape as the existing version routes)

## Permissions

| Action | Required access | Denial |
|--------|-----------------|--------|
| List versions | read (`ProjectPagePermission`, view) | 404 for no-access (never confirms the page exists) |
| Get one version | read | 404 |
| Restore | **edit** (reuses the page edit permission; no new level) | 403 for read-only users (FR-033, US4 scenario 5) |

The existing scoping is kept: each query requires an active `ProjectPage` link for the URL project and `deleted_at` null.

## GET `.../versions/` — list (FR-032)

Response 200, ordered newest first:

```json
[
  {
    "id": "<uuid>",
    "last_saved_at": "2026-12-24T10:15:00Z",
    "owned_by": { "id": "<uuid>", "display_name": "Ana" },
    "trigger": "auto",
    "change_seq": 412
  }
]
```

- `owned_by` carries only `id` and `display_name` (no email). The existing `PageVersionSerializer` returns the full user object today; the new response must not include email (FR-012 applies to presence, and the same care is taken here).
- `trigger` is `auto` or `restore`. Each restore is a version too (FR-033).

## GET `.../versions/{pk}/` — read one version (read-only)

Response 200 adds the content for read-only viewing:

```json
{
  "id": "<uuid>",
  "last_saved_at": "...",
  "owned_by": { "id": "...", "display_name": "..." },
  "trigger": "restore",
  "change_seq": 413,
  "description_html": "<p>...</p>",
  "description_json": { }
}
```

Viewing never changes the page. Content is served from the stored version, with no live session involved.

## POST `.../versions/{pk}/restore/` — restore (FR-033..FR-037)

Request body: `{}` (no fields; the version is in the path).

Behavior:
1. Verify edit access (403 otherwise).
2. Take a forced pre-restore snapshot: create `PageVersion(trigger="auto")` of the current content, so content removed by the restore stays recoverable (FR-035).
3. Ask the live server to apply the target version inside one Yjs transaction (R-008). The API waits for the live server's acknowledgment. The request and response are defined in `live-collaboration.md`, "Restore endpoint": `POST {LIVE_URL}/restore/` with the secret header, the requester's `Cookie`, the base64 target binary, and the `restoreVersionId` the API generated before the call. The live server answers 200 `applied` with `changeSeq`, or 409 `failed`.
4. On success, record `PageVersion(trigger="restore")` and return:

Response 200:

```json
{
  "restore_version_id": "<uuid>",
  "pre_restore_version_id": "<uuid>",
  "change_seq": 414,
  "status": "applied"
}
```

Failure responses:
- 409 `restore_partial_refused` — the live server could not apply the whole restore. Nothing is applied and no version is recorded as restored (FR-037). The pre-restore snapshot stays.
- 503 `live_unavailable` — live server did not acknowledge within 10 s. Nothing is applied. Client may retry.

Target: sessions see the restored content within 2 s (FR-034) through the socket message `coedit.restore` (see `live-collaboration.md`). The API response is not the trigger for session updates.

## Retention (FR-036)

- Versions are kept for 365 days. The newest version per page is always kept.
- The existing cap of 20 versions in `cleanup_task.py` is removed.

## Cadence (FR-031)

Automatic versions are created by the snapshot task (R-007) when either:
- the page has been idle 30 s after a change, or
- 5 minutes have passed since the last recorded version while changes continue.

The existing 600 s same-owner coalescing in `track_page_version` is removed.

## Tests (per AGENTS.md)

- `apps/api/plane/tests/unit/bg_tasks/test_page_version_cadence.py`: idle 30 s, five-minute cap, no duplicate versions under the lock.
- `apps/api/plane/tests/contract/app/test_page_version_restore.py`: edit allowed, read-only refused (403), restore records a new version, pre-restore snapshot exists.
- `apps/api/plane/tests/unit/bg_tasks/test_cleanup_page_versions.py`: 365-day retention, newest kept, no 20-version cap.
