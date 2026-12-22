# Contract: REST API for History Import

**Feature**: `001-history-import-existing-org` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Endpoints follow Zulip conventions: available at both `/api/v1/…` and
`/json/…` through `rest_path` in `zproject/urls.py`, use `@typed_endpoint`
parameter parsing, return `json_success(request, data=…)`, and are documented
in `zerver/openapi/zulip.yaml` with an `api_docs/unmerged.d/ZF-XXXXXX.md`
changelog entry. Each entry reads "New in Zulip 14.0 (feature level
ZF-XXXXXX)", because the repository is at `ZULIP_VERSION = "14.0-dev"`.

> **Note on target version**: The spec targets "Zulip Server 13.0", but
> `version.py` in this checkout is already `14.0-dev`, so the earliest server
> release that can ship this is 14.0. That needs PM confirmation. If the
> target really is 13.x, a backport plan would be needed, and backporting a
> feature with migrations is unusual for Zulip.

## Common rules

- **Feature switch**: If `history_import_enabled_for_realm(realm)` is false,
  every endpoint returns HTTP 400 with `code: "HISTORY_IMPORT_DISABLED"`.
- **Access**: Callers must be import managers (`user_can_manage_history_imports`).
  Everyone else gets HTTP 403 `UNAUTHORIZED_PRINCIPAL`-style
  `JsonableError` ("Insufficient permission"), following existing permission
  errors. Owner-only actions raise `OrganizationOwnerRequiredError`.
- **Imports from other realms** are never visible. Lookups use
  `HistoryImport.objects.get(id=…, realm=user.realm)`, and anything else gives
  404 `"Invalid history import ID"`.
- **State errors**: HTTP 400 `code: "HISTORY_IMPORT_INVALID_STATE"`, with a
  message naming the current status.
- **Secrets are never returned**: Credentials are never returned. `archive_url`
  (the full link) is included **only** for the import's creator and for
  owners. Everyone else gets `archive_url_redacted` only (FR-009).

## Serialized `HistoryImport` object

```json
{
  "id": 12,
  "source": "slack",
  "status": "awaiting_approval",
  "archive_type": "url",
  "archive_url_redacted": "https://bucket.s3.amazonaws.com/exports/acme.zip",
  "archive_url": "https://bucket.s3.amazonaws.com/exports/acme.zip?X-Amz-Signature=…",
  "archive_file_name": null,
  "archive_size_bytes": 126701535232,
  "created_by_user_id": 31,
  "date_created": 1765533600,
  "submitted_by_user_id": 31,
  "date_submitted": 1765534000,
  "approved_by_user_id": null,
  "date_approved": null,
  "declined_by_user_id": null,
  "cancelled_by_user_id": null,
  "start_mode": "at_time",
  "scheduled_start_time": 1765591200,
  "date_started": null,
  "date_finished": null,
  "excluded_source_channel_ids": ["C04"],
  "preview": { "…": "data-model.md §3.1" },
  "progress": null,
  "summary": null,
  "failure_code": null,
  "failure_reason": null,
  "can_edit": true,
  "can_approve": false,
  "can_cancel": true,
  "can_restart": false
}
```

- `status` slugs: `setup`, `previewing`, `preview_ready`, `awaiting_approval`,
  `approved`, `queued`, `running`, `completed`, `failed`, `cancelled`,
  `declined`.
- Timestamps are UNIX seconds, as in `realm_export` objects.
- The `can_*` booleans are computed for the requesting user, so the UI never
  repeats permission logic (FR-004).
- In events and list responses, `archive_url` is omitted (see
  events-and-notifications.md). The detail endpoint includes it for
  authorized users.

## Endpoints

### `GET /realm/history_imports`

Lists all imports in the realm, newest first (FR-039). Response:
`{"history_imports": [HistoryImport, …]}`, without `preview`, `summary`
or `archive_url`, to keep the payload small.

### `POST /realm/history_imports`

Creates an import (FR-005, FR-006).

| Param | Type | Required | Notes |
|---|---|---|---|
| `source` | `"slack" \| "mattermost" \| "microsoft_teams"` | yes | |
| `archive_type` | `"upload" \| "url"` | yes | |
| `archive_url` | string | if `url` | `https` only. Validated and probed for byte-range support through Smokescreen. |
| `credentials` | JSON object | Slack, Teams | Slack `{"slack_token": "xoxb-…"}`; Teams `{"tenant_id", "client_id", "client_secret"}`; Mattermost: must be omitted. |

Response: `{"id": 12, "status": "setup" | "previewing"}`. For `url`, the
preview job is queued immediately (`previewing`). For `upload`, the client
then uploads through tus with `metadata.history_import_id = 12`. The
`pre-finish` hook moves the import to `previewing`.

Errors:

- `BAD_REQUEST` "Archive links must use https."
- "Zulip can't reach this archive link." (blocked by Smokescreen, DNS
  failure, non-2xx)
- "This archive link doesn't support partial downloads."
- "Invalid Slack token." / "Slack token is missing the following required
  scopes: …" (existing `SlackTokenValidationError` messages)
- "Zulip couldn't sign in to Microsoft Graph with these credentials."

### tus upload (existing `/api/v1/tus/` endpoint)

Uses Uppy's tus metadata: `{"filename": "...", "history_import_id": "12"}`.

- `pre-create`: rejects (401/403) when the user can't edit import 12, the
  import isn't in `setup`, or the size is deferred. Rejects with 413 and
  "Uploaded file exceeds the maximum file size for imports ({max} MiB). Use
  an archive link for larger exports." when the size is over
  `MAX_WEB_DATA_IMPORT_SIZE_MB` (US6 scenario 5). Not charged to the upload
  quota.
- `pre-finish`: records `archive_upload_path_id` and file name, then
  transitions to `previewing`.

### `GET /realm/history_imports/{history_import_id}`

Full object, including `preview`, `progress`, `summary`, and `archive_url`
for the creator and owners. This is what the approval page loads.

### `PATCH /realm/history_imports/{history_import_id}`

| Param | Allowed in status | Who |
|---|---|---|
| `excluded_source_channel_ids` (JSON list[str]) | `preview_ready` | owner or creator |
| `start_mode` + `scheduled_start_time` (int, UNIX) | `preview_ready`, `awaiting_approval`, `approved` | owner or creator |
| `archive_url` | `preview_ready`, `awaiting_approval`, `approved` (link imports only) | owner or creator |

When `archive_url` changes, the fingerprint is recomputed synchronously with
range reads (bounded to 60 s). The response's `status` shows the result:
unchanged, or `previewing` if the archive differs (FR-012, US6 scenarios
2–3). If the new link isn't reachable, the request fails and the old link is
kept.

### `POST /realm/history_imports/{history_import_id}/submit`

| Param | Type | Notes |
|---|---|---|
| `start_mode` | `"when_approved" \| "at_time"` | required (FR-016) |
| `scheduled_start_time` | int (UNIX) | required if `at_time` |

Allowed from `preview_ready`, by the creator or an owner. Result:
`awaiting_approval` (non-owner) or `approved` (owner). The DMs are described
in events-and-notifications.md.

### `POST /realm/history_imports/{history_import_id}/approve`
### `POST /realm/history_imports/{history_import_id}/decline`

Owner only (FR-015). Allowed from `awaiting_approval`. Session or API-key
authentication as usual. The approval link in DMs is only a web-app URL and
carries no token.

### `POST /realm/history_imports/{history_import_id}/cancel`

Owners: from `preview_ready`, `awaiting_approval` or `approved`. Creator:
from `preview_ready` or `awaiting_approval` only (FR-018).

### `POST /realm/history_imports/{history_import_id}/restart`

Owner only. Allowed from `failed` when the failure happened after the run
started. Optional `credentials` (required for Slack and Teams, because
credentials are wiped on failure; research R10). Result: `approved` with
`start_mode="when_approved"`.

## `POST /register` / `GET /events` additions

| Field | Type | Notes |
|---|---|---|
| `realm_history_import_enabled` | bool | `realm` fetch_event_type. `history_import_enabled_for_realm(realm)`. |
| `realm_can_import_history_group` | `GroupSettingValue` | Standard group-setting shape. Changes arrive through `realm/update_dict` like other group settings. |

`PATCH /realm` gains `can_import_history_group` (`GroupSettingChangeRequest`).
It is owner-only (`OrganizationOwnerRequiredError`) and is listed in
`api_docs/roles-and-permissions.md` / `api_docs/group-setting-values.md`
where group settings are enumerated.
