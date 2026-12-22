# Contract: History Import REST API

**Feature**: `001-history-import` | Source of truth at implementation time: `zerver/openapi/zulip.yaml`
(with `api_docs/changelog.md` entry and `API_FEATURE_LEVEL` bump, per `.claude/rules/api-changelog.md`).

All endpoints are available at `/api/v1/...` and `/json/...` and use the standard
Zulip success/error envelope (`{"result": "success", "msg": "", ...}`).
**Changes: New in Zulip 14.0 (feature level 527).**

## Common rules

- If `is_history_import_enabled(realm)` is false, every endpoint returns
  `400 {"code": "BAD_REQUEST", "msg": "History import is not enabled for this organization."}`
  and the settings section isn't shown.
- **Access** (FR-002): the caller must be an organization owner or a member of
  `can_import_history_group`. Otherwise `400 "Insufficient permission"`, the
  standard `OrganizationOwnerRequiredError`/`UnauthorizedError` style used by
  `/export/realm`.
- **Ownership** (FR-003): non-owners may only change, cancel or resume imports
  where `created_by` is themselves.
- Imports in another realm return `404 "Invalid import ID"`.
- Credentials are **write-only**. No response contains them. `archive_url` is
  never returned in full (query strings of pre-signed URLs are secret).

## `HistoryImport` object (response)

```json
{
  "id": 7,
  "source": "slack",                       // "slack" | "mattermost" | "microsoft_teams"
  "status": "awaiting_approval",           // see data-model.md §2.1
  "failure_reason": null,                  // see data-model.md §2.3, string code
  "failure_details": "",
  "archive": {"type": "url", "host": "s3.amazonaws.com", "path": "/bucket/export.zip",
              "filename": "export.zip", "size": 118000000000},
  "has_credentials": true,
  "created_by": 12, "date_created": 1765526400,
  "submitted_by": 12, "date_submitted": 1765530000,
  "approved_by": null, "date_approved": null,
  "declined_by": null, "cancelled_by": null,
  "start_as_soon_as_approved": false,
  "scheduled_start_time": 1765612800,
  "date_started": null, "date_ended": null,
  "excluded_source_channel_ids": ["C5"],
  "preview": { ... },                       // data-model.md §3, with private-channel redaction
  "progress": { "phase": null, "counts": {} },
  "summary": null,
  "can_resume": false
}
```

Timestamps are UNIX seconds, as in other Zulip APIs.

## Endpoints

### `GET /realm/history_imports`

List the realm's imports, newest first (FR-042).
**200**: `{"history_imports": [HistoryImport, ...]}`.
For list responses, `preview` contains only top-level counts. Fetch the import
for the full preview.

### `GET /realm/history_imports/{import_id}`

**200**: `{"history_import": HistoryImport}`. Owners use this for the approval page.

### `POST /realm/history_imports`

Create an import and start the preview (US1, US2).

| Param | Type | Required | Notes |
|-------|------|----------|-------|
| `source` | string enum | yes | `slack`, `mattermost`, `microsoft_teams` |
| `archive_url` | string | one of | Must be `https://`. Max 4096 chars. |
| `uploaded_archive_id` | string | one of | ID returned by the tusd upload (below). |
| `credentials` | JSON object | source-dependent | Slack: `{"slack_bot_token": "xoxb-..."}`; Teams: `{"tenant_id", "client_id", "client_secret"}`; Mattermost: omitted. Validated with the existing token checks (`slack.check_token_access`, Graph token fetch) **before** saving. Invalid credentials return `400` and no import is created. |

**200**: `{"id": 7}`. Status `previewing`.
**Errors**: `400` unsupported scheme or host (not `https`), missing or extra
credentials, invalid token, missing scopes (lists them, as the realm-creation
Slack flow does).

### `PATCH /realm/history_imports/{import_id}`

Edit before the run (FR-012, FR-014, FR-015, US5).

| Param | Type | Allowed statuses |
|-------|------|------------------|
| `excluded_source_channel_ids` | JSON list[str] | `ready` |
| `start_as_soon_as_approved` | bool | `ready`, `awaiting_approval`, `approved` |
| `scheduled_start_time` | int (UNIX s) | same. Must be in the future. |
| `archive_url` | string | same, link imports only. The new link must serve the same archive (fingerprint check, research R4). |

**Errors**: `400 "This import can no longer be changed."` (running/terminal,
US3-AS7); `400 "This link serves a different archive than the one that was previewed."`;
`400 "The archive link is not valid: <reason>"`; `400 "Unknown channel: C99"`.
Schedule and link changes keep the approval.

### `POST /realm/history_imports/{import_id}/submit`

`ready` → `awaiting_approval` (non-owner) or `approved` (owner, FR-013).
**200**: `{"status": "awaiting_approval" | "approved"}`.

### `POST /realm/history_imports/{import_id}/approve`  — owners only (FR-004)
### `POST /realm/history_imports/{import_id}/decline` — owners only

Only from `awaiting_approval`. Otherwise `400 "This import is not awaiting approval."`.
A non-owner gets `400 "Must be an organization owner"`.

### `POST /realm/history_imports/{import_id}/cancel`

Creator: from `previewing`, `ready`, `awaiting_approval`. Owner: also from
`approved`. From `running` or terminal: `400 "This import can no longer be cancelled."`.

### `POST /realm/history_imports/{import_id}/resume`

Only from `failed` with `can_resume` true (research R10). Creator or owner.

## Archive upload (tusd)

Reuses the existing `/api/v1/tus/` endpoint (`zerver/views/tusd.py`). Client
metadata adds `history_import: "1"`. The pre-create hook:
- requires an authenticated user who can import history;
- rejects `Upload-Length > MAX_WEB_DATA_IMPORT_SIZE_MB` with
  "Uploaded file exceeds the maximum file size for imports ({max_file_size} MiB).
  For larger exports, provide a link to the archive instead." (Edge case);
- assigns `path_id = history-import/<realm_id>/<random>/archive.zip`.

The finish hook returns an opaque `uploaded_archive_id` (signed with the
user and realm, valid 24 h) for `POST /realm/history_imports`. Uploads that are
never attached to an import are deleted by the existing upload cleanup cron
after 24 h. Add the prefix to the cleanup pass if needed.

## Realm setting

`PATCH /realm` gains `can_import_history_group` (group-setting value format,
like `can_manage_billing_group`). Only owners can change it. It's included in
`register` (`realm_can_import_history_group`) and `realm op: update_dict`
events. `register` also gains `realm_history_import_enabled: bool` (server/realm
gate) so clients can hide the section.

## Events

`{"type": "history_import", "op": "add" | "update", "history_import": HistoryImport}`
sent to owners and members of `can_import_history_group` with the same redaction
rules as `GET`. Sent on every status change and at most once every 30 s for
progress updates. Documented in `zulip.yaml` and covered by `test_events.py`.
