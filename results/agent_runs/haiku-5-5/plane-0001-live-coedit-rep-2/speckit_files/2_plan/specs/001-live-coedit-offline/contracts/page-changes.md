# Contract: Page Change Catch-up

**Covers**: FR-007, FR-047, FR-048, FR-049, US7
**Server**: `apps/api` (new `plane/app/views/page/changes.py`), reads the `PageChange` log (data-model.md)
**Base path**: `/api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/changes/`
**Clients**: any client with page access that cannot hold a live session (for example the native mobile client, research R-011)

## GET `.../changes/?since=<seq>&limit=<n>`

Returns every change after `since`, in the order made (FR-047).

| Query | Required | Rules |
|-------|----------|-------|
| `since` | yes | Non-negative integer: the last `seq` the client has. `0` means "from the beginning". |
| `limit` | no | Default 200, max 500 per response. |

### Access (FR-049)

Same rule as a live session: the caller needs read access (`ProjectPagePermission`). A request without read access returns 404 and no content, not even the head sequence (SC-010).

### Response: incremental (200)

```json
{
  "mode": "changes",
  "page_id": "<uuid>",
  "head_seq": 418,
  "changes": [
    {
      "seq": 413,
      "kind": "edit",
      "author": { "id": "<uuid>", "display_name": "Ana" },
      "created_at": "2026-12-24T10:14:31Z",
      "update": "<base64 Yjs update>"
    }
  ],
  "next_since": 413,
  "has_more": true
}
```

- `changes` is ordered by `seq` ascending. Each `update` is applied with `Y.applyUpdate` in that order.
- `author` carries `id` and `display_name` only.
- `has_more` is true while more changes exist beyond `next_since`.

### Response: too old to replay (200) — FR-048

When `since` is older than the earliest retained change (30-day retention, R-006), the server does not replay. It returns full state with its version identifier:

```json
{
  "mode": "full",
  "page_id": "<uuid>",
  "head_seq": 418,
  "version_id": "<uuid of the newest PageVersion, or null>",
  "state": "<base64 Yjs state>"
}
```

The client replaces its local document state with `state` and continues from `head_seq`.

### Edge cases

- `since` greater than `head_seq`: 400 `since_ahead_of_head`. The client should request full state.
- The page is archived or deleted: 404.
- Empty change set (`since == head_seq`): 200 with `changes: []`, `has_more: false`.

## Error responses

| Status | Code | When |
|--------|------|------|
| 400 | `invalid_since` | `since` missing or not a non-negative integer |
| 400 | `since_ahead_of_head` | `since` greater than the head sequence |
| 404 | `page_not_found` | No read access, or page missing (no content returned) |

## Tests (per AGENTS.md)

- `apps/api/plane/tests/contract/app/test_page_changes_catchup.py`: ordered replay (US7 scenario 1), full state when too old (scenario 2), 404 without access (scenario 3).
- `apps/api/plane/tests/unit/bg_tasks/test_page_change_task.py`: `seq` allocation under lock, duplicate `update_hash` ignored (FR-022).
