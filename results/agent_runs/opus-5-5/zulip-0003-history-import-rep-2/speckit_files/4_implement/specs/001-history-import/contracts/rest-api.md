# Contract: REST API for history imports

**Feature**: `001-history-import` | **Covers**: FR-002, FR-004 to FR-018, FR-033, FR-034, FR-038

These endpoints will be documented in `zerver/openapi/zulip.yaml`, under a
new `history_imports` tag. They come with an `api_docs/unmerged.d/ZF-*.md`
changelog entry, and the `**Changes**: New in Zulip 13.0 (feature level
ZF-…)` notes required by `.claude/rules/api-changelog.md`. The web app
calls them under `/json/`, and API clients under `/api/v1/`, with the same
permission checks (FR-038).

## Common rules

- **Feature gate**: if `HISTORY_IMPORT_ENABLED` is off, or the realm isn't
  in `HISTORY_IMPORT_ENABLED_REALM_IDS`, every endpoint returns
  `400 {"result": "error", "code": "BAD_REQUEST", "msg": "History import is not enabled on this server."}`.
- **Who can call**: only owners and members of `can_import_history_group`.
  Others get the standard `"Insufficient permission"` error, raised as a
  `JsonableError` (HTTP 400, `code: "BAD_REQUEST"`), like
  other permission errors in Zulip. Each action's rules are in the permission matrix below
  and come from `zerver/lib/history_import/permissions.py`.
- **Status conflicts**: calling an action in a status that doesn't allow
  it (see [data-model.md](../data-model.md#state-machine)) returns `400`
  with a specific message, for example
  `"This import has already started."`.
- **Credentials are write-only**: no response ever contains them. Import
  objects carry `has_credentials: boolean`.
- **Times** are UNIX timestamps in seconds (UTC), as elsewhere in the
  Zulip API.

## Permission matrix (FR-033)

| Endpoint | Owner | Import manager (not owner) |
|----------|-------|----------------------------|
| `GET /realm/history_imports`, `GET /realm/history_imports/{id}` | all imports | all imports (view) |
| `POST /realm/history_imports` | ✓ | ✓ |
| `PATCH /realm/history_imports/{id}` (link, schedule, exclusions) | ✓ | own imports |
| `POST /realm/history_imports/{id}/submit` | ✓ | own imports |
| `POST /realm/history_imports/{id}/approve`, `/decline` | ✓ | — |
| `POST /realm/history_imports/{id}/cancel` | ✓ until the run starts | own imports, before approval |
| `GET /realm/history_imports/{id}/file_failures` | ✓ | ✓ |

Members not in the group, and guests, get the "Insufficient permission" error on every endpoint.

---

## `GET /realm/history_imports`

Lists the realm's imports, newest first (FR-034).

**Response** `200`

```json
{"result": "success", "msg": "", "history_imports": [HistoryImportObject, ...]}
```

## `GET /realm/history_imports/{history_import_id}`

**Response** `200`: `{"history_import": HistoryImportObject}`, including
the full `preview` and `summary`.

## `POST /realm/history_imports`

Creates an import in status `setup` (US1).

| Parameter | Type | Required | Notes |
|-----------|------|----------|-------|
| `source` | string, `"slack"` \| `"mattermost"` \| `"microsoft_teams"` | yes | |
| `credentials` | JSON object | depends on source | Slack: `{"slack_bot_token": "xoxb-…"}`. Teams: `{"microsoft_graph_token": "…"}`. Mattermost: omit. The Slack token is checked against `SLACK_IMPORT_TOKEN_SCOPES`. |
| `archive_url` | string (https URL) | no | If given, setup checks reachability, range support and the https redirect chain synchronously, then starts the preview. |

If `archive_url` is omitted, the client uploads the archive through tus,
with `meta_data.history_import_id = <id>`. When the upload finishes, the
tusd pre-finish hook starts the preview.

**Errors**

- `"Invalid source."`
- `"Slack bot token is missing required scopes: …"`
- `"Archive links must use https."`
- `"Couldn't reach the archive link."`
- `"The archive link doesn't support range requests."`
- `"The archive link redirects to a non-https address."`
- `"File uploads are disabled on this server; provide an archive link instead."`

**Response** `200`:
`{"history_import": HistoryImportObject, "upload_url": "/api/v1/tus/" | null}`.

## `PATCH /realm/history_imports/{history_import_id}`

Each parameter is optional and independent. Each one is checked against
the allowed statuses table in [data-model.md](../data-model.md).

| Parameter | Type | Notes |
|-----------|------|-------|
| `archive_url` | string | **Update link** (FR-016, US7). If the fingerprint matches, the response has `"archive_unchanged": true` and the status is kept. Otherwise the status becomes `previewing`, approval is cleared, and the response has `"archive_unchanged": false`. |
| `scheduled_start` | integer \| null | `null` means start as soon as approved. Approval is kept (FR-015). |
| `excluded_source_channel_ids` | JSON array of strings | Allowed only in `preview_ready` (FR-017). After that, it fails with `"Excluded channels can't be changed after submission."` |

## `POST /realm/history_imports/{history_import_id}/submit`

Allowed only from `preview_ready`. It also needs: no `seat_limit_exceeded`
warning, and no preview error.

| Parameter | Type | Notes |
|-----------|------|-------|
| `scheduled_start` | integer \| null | Optional. Sets the schedule at submission. |

What happens:

- **Owner**: the status becomes `approved`, `approved_by = creator`, and
  no DM is sent (FR-012, US3 scenario 6).
- **Non-owner**: the status becomes `awaiting_approval`, and every active
  owner gets the approval DM (see
  [events-and-notifications.md](./events-and-notifications.md)).

## `POST /realm/history_imports/{history_import_id}/approve`

Owners only. Allowed only from `awaiting_approval`. Sets `approved_by` and
`approved_at` (FR-013). The import starts at `scheduled_start`, or at the
next scheduler pass if that time is null or has passed.

## `POST /realm/history_imports/{history_import_id}/decline`

Owners only. Allowed only from `awaiting_approval`. The status becomes
`declined` (final), and the creator gets a DM (US3 scenario 2).

## `POST /realm/history_imports/{history_import_id}/cancel`

Follows the permission matrix. The status becomes `cancelled` (final), and
the creator and owners get a DM (US3 scenario 5). Once the status is
`queued` or `running`, it fails with `"This import has already started."`
(Cancelling a run in progress is out of scope.)

## `GET /realm/history_imports/{history_import_id}/file_failures`

Paginated with `anchor`/`num` (default 1000). Returns
`{"file_failures": [{"url": str, "reason": str, "message_id": int | null}], "found_newest": bool}`.
This is the full list behind `summary.files_failed_count` (FR-031, FR-035).

---

## HistoryImportObject

```json
{
  "id": 17,
  "source": "slack",
  "status": "awaiting_approval",
  "archive_kind": "link",
  "archive_url": "https://…",
  "archive_size": 118000000000,
  "has_credentials": true,
  "created_by": 8,
  "date_created": 1781222400,
  "submitted_at": 1781226000,
  "approved_by": null,
  "approved_at": null,
  "scheduled_start": 1806804000,
  "started_at": null,
  "ended_at": null,
  "excluded_source_channel_ids": ["C0123"],
  "failure_reason": null,
  "progress": {"phase": null, "counts": {}},
  "preview": PreviewObject | null,
  "summary": SummaryObject | null
}
```

- `archive_url` is `null` after a final status, and for upload-mode
  imports.
- `status` is one of: `setup`, `previewing`, `preview_ready`,
  `preview_failed`, `awaiting_approval`, `approved`, `queued`, `running`,
  `completed`, `failed`, `cancelled`, `declined`.
- `progress.phase` is one of: `downloading_archive`, `converting`,
  `downloading_files`, `writing`, or `null`.
- `progress.counts` holds phase-specific integers, such as
  `bytes_downloaded`/`bytes_total`, `files_done`/`files_total`, and
  `messages_written`/`messages_total`.

## Preview object

This has the structure of the preview document in
[data-model.md](../data-model.md#preview-document-historyimportpreview).
Role values are API role names (`"administrator"`, `"moderator"`,
`"member"`, `"guest"`). `"owner"` never appears as a resulting role.

## Summary object

This has the structure of the summary document in
[data-model.md](../data-model.md#summary-document-historyimportsummary).

---

## Changes to existing endpoints

- `POST /register`:
  - new `realm_can_import_history_group` (group-setting value), present
    for every client;
  - new `realm_history_import_enabled: boolean`;
  - new `history_imports` list in the initial state, only if
    `history_import` is in `fetch_event_types`, the user can view
    imports, and the feature is enabled.
- `PATCH /realm`: new `can_import_history_group` parameter
  (`GroupSettingChangeRequest`). Only owners can change it (FR-001).
  Others get `"Must be an organization owner"`.
- `GET /server_settings`: no change.
- Internal `POST /api/internal/tusd`: a new upload kind, identified by the
  `history_import_id` metadata key (research R12). This isn't part of the
  public API.
