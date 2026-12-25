# Contract: Page Versions and Restore

**Feature**: `001-live-coedit` | **Covers**: FR-028..FR-034, User Story 4 | **Service**: `apps/api`

Base path: `/api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/`

Existing routes (`apps/api/plane/app/urls/page.py`): `versions/` and `versions/<pk>/`. This contract tightens their permission and adds restore.

## Authorization

All routes below require **edit access** to the page (FR-034). View-only users and guests receive `403`. The page must be reachable in the project; otherwise `404`.

## 1. List versions

`GET versions/`

Response `200`:

```json
[
  {
    "id": "uuid",
    "last_saved_at": "ISO-8601",
    "owned_by": { "id": "uuid", "display_name": "string" },
    "is_pre_restore": false
  }
]
```

Rules:
- Ordered by `last_saved_at` descending.
- `owned_by` is the person who made the latest change in the version (User Story 4).
- Excludes rows past one-year retention (FR-033).

## 2. Read one version

`GET versions/{pk}/`

Response `200` includes the saved state (`description_html`, `description_json`) and the metadata above. Same scoping as existing endpoint.

## 3. Restore a version

`POST versions/{pk}/restore/`

Request: empty body. Optional `Idempotency-Key` header.

Server steps (in order):
1. Save the current state as a new `PageVersion` with `is_pre_restore = true` (FR-031). The response includes its id.
2. Apply the chosen version's state as a Yjs update that replaces the document content, through `apps/live`. Concurrent edits from other editors are merged by Yjs, not discarded (FR-030).
3. Append the restore update to `PageUpdateLog` with `kind = "restore"`.
4. Broadcast so open viewers see the restored content (FR-032).

Response `202`:

```json
{
  "restored_version_id": "uuid",
  "pre_restore_version_id": "uuid",
  "status": "applied"
}
```

Errors:
- `404`: version not found for this page or not visible in the project.
- `409 restore_in_progress`: another restore for the same page is running (single restore lock per page).
- `502 live_unavailable`: the live service did not accept the update. The pre-restore snapshot is kept; the page is unchanged.

Guarantees:
- Every restore can itself be undone: the pre-restore state is listed as a version that can be restored (FR-031, SC-007).
- A restore never discards concurrent edits (FR-030).

## 4. Errors

Standard API error envelope. Requests from users without edit access always return `403`, even if the version exists (FR-034).

## 5. Snapshot policy (FR-028)

Not an endpoint. `track_page_version` (`apps/api/plane/bgtasks/page_version_task.py`) saves a version:
- at least every `PAGE_VERSION_TASK_TIMEOUT` = 600 seconds while the page is being edited;
- when the last editor leaves the page (new trigger from `apps/live` on last disconnect).
