# Contract: History Import REST API

Endpoints live under `/api/v1/history_imports` (documented in `zerver/openapi/zulip.yaml`, changelog via `api_docs/unmerged.d/ZF-XXXXXX.md`, "New in Zulip 13.0"). The web app uses the same endpoints at `/json/history_imports`. Handlers are in `zerver/views/history_imports.py` using `typed_endpoint`; logic in `zerver/actions/history_imports.py`.

**Common rules**
- Unavailable (feature disabled for server/realm) → `400`-class `JsonableError` with `code: HISTORY_IMPORT_DISABLED`. Callers who are neither owner nor in `can_import_history_group` → `403 UNAUTHORIZED`-style error (same as other permission failures). Guests and deactivated users never qualify.
- Mutations by non-owner managers only on their **own** imports and only until the run starts (permission matrix); owner-only actions return `403`.
- Credential and archive-url fields are write-only. Responses carry `archive_url_masked` (userinfo/query removed) and `has_credentials`.
- All timestamps are Unix seconds; `scheduled_start` is accepted/returned as a timestamp.

## Import object (response element)

```json
{
  "id": 12,
  "source": "slack | mattermost | microsoft_teams",
  "status": "setup|previewing|ready|awaiting_approval|approved|running|completed|failed|cancelled|declined",
  "created_by_id": 8, "approved_by_id": null,
  "date_created": 0, "date_submitted": null, "decision_time": null,
  "scheduled_start": null, "start_when_approved": true, "needs_new_schedule": false,
  "date_started": null, "date_completed": null,
  "archive_kind": "upload|link", "archive_url_masked": "https://host/path/…",
  "excluded_channels": [], "preview": null,
  "phase": null, "progress": {"downloading_archive": {"done": 0, "total": 0}},
  "queue_position": null, "summary": null, "failure_reason": null,
  "error": null
}
```
`error` carries an actionable setup/preview error (bad archive, wrong source format, invalid credentials) so the manager can correct and retry on the same import (US2-5).

## Endpoints

| Method & path | Who | Purpose |
|---|---|---|
| `GET /history_imports` | owner, group member | List the realm's imports (all visible; only own are changeable by managers). |
| `POST /history_imports` | owner, group member | Create an import: `source`, exactly one of `archive_upload_path` (tusd upload within `MAX_WEB_DATA_IMPORT_SIZE_MB`) or `archive_url` (https), `credentials` (JSON, per source; validated now). → `status: previewing`; preview built in the background. |
| `GET /history_imports/{id}` | owner, group member | Fetch one (the approval link target). |
| `PATCH /history_imports/{id}` | creator (until run starts) or owner | Update `excluded_channels`, `scheduled_start`/`start_when_approved`, `archive_url` (**Update link**), `credentials` (fix invalid credentials). Link update semantics per spec FR-005/US3-5,6; returns the new status. |
| `POST /history_imports/{id}/submit` | creator or owner | `ready` → `approved` (owner-created) or `awaiting_approval` (non-owner; DMs all active owners). Body: `confirm_duplicate` (bool, required true when `preview.duplicate_of` set). |
| `POST /history_imports/{id}/approve` | owner only | `awaiting_approval` → `approved`. First decision wins; otherwise `409` with the existing decision (`decided_by_id`, `decision_time`, `decision`). |
| `POST /history_imports/{id}/decline` | owner only | `awaiting_approval` → `declined`; same conflict rule. |
| `POST /history_imports/{id}/cancel` | owner (until run starts); creator (before approval) | → `cancelled`; cleans up archive and credentials. `400` once `running`. |
| `POST /history_imports/{id}/retry` | creator or owner | `failed` → `approved` resuming at `batches_completed`. |
| `POST /history_imports/{id}/announce` | creator or owner | After `completed`: sends the "Welcome to your history" message. Body: `channel_id`, `topic`, optional `content` (defaults to a template). Never invoked automatically. |

`GET` payloads are also pushed through the `history_import` event (see events-and-messages.md); the page needs no polling.

## Error codes (non-exhaustive)

`HISTORY_IMPORT_DISABLED`, `HISTORY_IMPORT_ARCHIVE_UNREADABLE`, `HISTORY_IMPORT_WRONG_SOURCE_FORMAT`, `HISTORY_IMPORT_INVALID_CREDENTIALS`, `HISTORY_IMPORT_LINK_NOT_ALLOWED` (non-https or blocked host), `HISTORY_IMPORT_LINK_EXPIRED`, `HISTORY_IMPORT_INVALID_STATE` (action not valid in current status), `HISTORY_IMPORT_ALREADY_DECIDED`, `HISTORY_IMPORT_SCHEDULE_IN_PAST`, `HISTORY_IMPORT_DUPLICATE_NOT_CONFIRMED`, `HISTORY_IMPORT_UPLOAD_TOO_LARGE`.

## Realm setting contract

`can_import_history_group` is a standard group-permission realm property: returned by `/register` under `realm_can_import_history_group`, updated via `PATCH /realm` (owners only; others get an authorization error), emitted via the `realm update_dict` event, listed in the OpenAPI `realm` property docs. It also gates availability of the endpoints above (owners always pass).

## Authorization checklist (to be covered by tests)

owner / group-member admin / group-member non-admin / non-member member / guest / deactivated; feature disabled; own vs other's import; approve by non-owner (denied); second decision (conflict); cancel after run starts (denied); realm isolation (id from another realm → 404).
