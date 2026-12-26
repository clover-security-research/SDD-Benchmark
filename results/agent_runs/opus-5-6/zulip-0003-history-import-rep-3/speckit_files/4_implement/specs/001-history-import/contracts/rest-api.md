# Contract: History Import API

Routes are registered with `rest_path`. Every endpoint, on every call, checks that the feature is enabled, calls `can_import_history`, and looks the import up within the user's realm. An import in another realm gives the same error as a missing one. Fields are defined in [data-model.md](../data-model.md).

| Method and path | Who | Purpose |
|---|---|---|
| `GET /history_imports` | Any manager | List: ID, source, status, waiting reason, creator, approver, schedule, phase, counts |
| `POST /history_imports` | Any manager | Create |
| `GET /history_imports/{id}` | Creator, owner | Full details and current plan |
| `PATCH /history_imports/{id}` | Creator, owner | Excluded channels, schedule |
| `PUT /history_imports/{id}/archive` | Creator, owner | Supply or replace link or credentials |
| `POST /history_imports/{id}/submit` | Creator, owner | Submit |
| `POST /history_imports/{id}/approve` | Owner | Approve |
| `POST /history_imports/{id}/decline` | Owner | Decline |
| `POST /history_imports/{id}/cancel` | Owner; creator before approval | Cancel |
| `POST /history_imports/{id}/resume` | Creator, owner | Resume a failed run |
| `GET /history_imports/{id}/files` | Creator, owner | Files not imported; paginated |
| `GET /messages/{message_id}/history_import` | Owner | Provenance of a message |

Another import manager calling a "Creator, owner" endpoint is refused, including when they know the ID.

## Parameters

**Create:** `source` (`slack`, `mattermost`, `microsoft_teams`), `archive_kind` (`upload`, `link`), `archive_url` (link only, `https`), `credentials` (required for Slack and Teams, rejected for Mattermost). Returns `id`.

**Patch:** `excluded_channel_keys` (only while READY), `scheduled_start` (Unix timestamp, or null for as soon as approved; must be in the future; until the run starts). Changing exclusions returns a new plan digest.

**Archive:** `archive_url`, `credentials`. Allowed until the run starts, and while FAILED. If an approval exists, the response is immediate and verification runs in the background; the import cannot start until it finishes.

**Submit:** `plan_digest`, `confirm_duplicate` (default false).

**Approve, decline:** `plan_digest`.

Approve and submit first re-resolve the plan against current organization data. If the digest differs, nothing changes, the new plan is stored, and the client must show it.

## Errors

| Code | When |
|---|---|
| `HISTORY_IMPORT_PLAN_CHANGED` | Digest is out of date; includes the new digest |
| `HISTORY_IMPORT_INVALID_STATE` | Not allowed in the current state; includes the status |
| `HISTORY_IMPORT_DUPLICATE_SOURCE` | Workspace already imported and not confirmed |
| `BAD_REQUEST` | Invalid link, schedule, source or credentials format |

No GET request changes state. The link in owners' messages only opens the page (FR-018).

## Secrets

`archive_url` and `credentials` are write-only. Responses include only `has_credentials` and `archive_host`. Both parameters are excluded from request logging and error reports, which has its own test.

## Upload

The existing tus endpoint is used, authenticated as the user, with `history_import_id` in the metadata.

- `pre-create` checks permission, ownership, state and `MAX_WEB_DATA_IMPORT_SIZE_MB`. It does not apply the message attachment size limit or quota.
- The object is stored at `import/history/{id}/{random}/archive.zip`. No `Attachment` row exists, so `/user_uploads/` never serves it.
- `pre-finish` rechecks the same conditions, records the path, deletes any previous upload and starts the preview.

## Events

`{"type": "history_import", "op": "update", "history_import_id", "status", "revision"}`, sent to managers and owners. Clients refetch details. Progress events are limited to one every 5 seconds per import.

## Realm setting

`can_import_history_group` is accepted by `PATCH /realm`, by **owners only**, and returned as `realm_can_import_history_group`. `realm_history_import_available` reports whether the feature is enabled.
