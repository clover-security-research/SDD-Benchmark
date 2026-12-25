# Contract: REST API

**Feature**: `001-history-import` | **Data model**: [../data-model.md](../data-model.md)

All endpoints exist under `/json/` (session) and `/api/v1/` (API key), are
registered with `rest_path` in `zproject/urls.py`, use `typed_endpoint`, and
are documented in `zerver/openapi/zulip.yaml` with an
`api_docs/unmerged.d/ZF-*.md` changelog entry.

## Rules that apply to every endpoint

1. **Availability**: if History Import is not enabled for the caller's
   organization, respond `400` with code `HISTORY_IMPORT_DISABLED`.
2. **Caller**: must be an owner or a member of `can_import_history_group`,
   and neither a guest nor a bot; otherwise `403` with the standard
   insufficient-permission error. Web-public and unauthenticated access is
   never allowed.
3. **Scope**: `import_id` is looked up only within the caller's
   organization. A missing import, an import in another organization and an
   import the caller may not act on in a way that would reveal its existence
   all produce the same response: `400`, "Invalid history import ID".
4. **State**: an operation that is not valid in the import's current status
   responds `400` with code `HISTORY_IMPORT_INVALID_STATE`. Transitions take
   a row lock, so two concurrent approvals result in one success and one
   invalid-state error.
5. **Methods**: `GET` never changes anything. Every change is a `POST` or
   `PATCH`, so session callers are covered by CSRF protection.
6. **Secrets**: no response, error message or event contains credentials.
   The archive link is returned in full only to the import's creator and to
   owners; other import managers get `archive_link_host` only.
7. **Errors from background work** are reported through `failure_code`
   values, never by echoing content received from a remote host.

Permissions per operation (FR-005):

| Operation | Owner | Import manager (not owner) |
|-----------|-------|----------------------------|
| List, get | Yes | Yes |
| Create | Yes | Yes |
| Update exclusions | Yes | Own imports |
| Update schedule or link | Yes | Own imports |
| Submit | Yes | Own imports |
| Approve, decline | Yes | No |
| Cancel | Until the run starts | Own imports, before approval |
| Retry | Yes | Own imports |

## Objects

### `history_import`

```json
{
  "id": 17,
  "source": "slack",
  "status": "awaiting_approval",
  "creator_id": 42,
  "approver_id": null,
  "archive_kind": "link",
  "archive_link_host": "storage.example.com",
  "archive_link": "https://storage.example.com/exports/acme.zip?sig=…",
  "has_credentials": true,
  "start_when_approved": false,
  "scheduled_start": 1798761600,
  "date_created": 1798675200,
  "date_submitted": 1798678800,
  "date_approved": null,
  "date_started": null,
  "date_finished": null,
  "phase": null,
  "progress": {},
  "failure_code": null,
  "failure_phase": null,
  "summary": null
}
```

- `archive_link` is omitted for callers not entitled to it.
- `source`: `slack`, `mattermost`, `microsoft_teams`.
- `status`: `setup`, `previewing`, `preview_ready`, `preview_failed`,
  `awaiting_approval`, `approved`, `running`, `completed`, `failed`,
  `cancelled`, `declined`.
- `phase`: `downloading_archive`, `converting`, `downloading_files`,
  `writing`, or `null`.
- `failure_code` values include `invalid_archive`, `archive_too_large`,
  `insufficient_working_space`, `link_not_allowed`, `link_unreachable`,
  `link_expired`, `link_no_range_support`, `credentials_rejected`,
  `internal_error`.

### `plan` (returned by the detail endpoint only)

```json
{
  "effects_digest": "9f2c…",
  "channels": {
    "create": [{"source_id": "C1", "name": "design", "is_private": false}],
    "merge": [{"source_id": "C2", "name": "general", "stream_id": 5}],
    "create_separately": [
      {"source_id": "C3", "name": "leadership", "new_name": "leadership (Slack)", "reason": "name_taken"}
    ],
    "excluded_source_ids": ["C9"]
  },
  "people": {
    "matched": [{"source_id": "U1", "user_id": 42}],
    "new_active_count": 120,
    "new_deactivated": {"deactivated_in_source": 30, "no_email": 12, "email_not_allowed": 3}
  },
  "sensitive_changes": [
    {"key": "role_elevation:U7", "type": "role_elevation", "user_id": 51,
     "current_role": 400, "proposed_role": 200, "can_select": true},
    {"key": "elevated_new_account:U8", "type": "elevated_new_account",
     "full_name": "Ana Example", "proposed_role": 200, "can_select": true},
    {"key": "channel_merge:C3", "type": "channel_merge", "source_name": "leadership",
     "collision": "existing_private", "gains_access_count": null, "can_select": false}
  ],
  "volume": {
    "estimated_message_count": 1200000, "estimated_file_count": 80000,
    "date_range": [1420070400, 1798000000],
    "direct_message_conversation_count": 4100,
    "existing_conversations_receiving_messages": 12
  },
  "checks": {
    "blocking": [],
    "license_shortfall": 0,
    "overlaps_history_import_id": null
  },
  "selected_sensitive_changes": []
}
```

- Names taken from the archive are plain strings; clients must display them
  as text.
- `can_select` and detail fields on a `channel_merge` item are computed for
  the caller: a non-owner always gets `can_select: false`; for an existing
  private channel, an owner without content access to it gets
  `collision: "existing_private"` and nothing else about it.
- Existing accounts are referenced by `user_id`; the plan never includes
  their email addresses.
- Direct-message participants and message content never appear.

## Endpoints

### `GET /history_imports`

Returns `{"history_imports": [history_import, …]}` for the caller's
organization, newest first, without plans.

### `POST /history_imports`

Create an import.

| Parameter | Type | Notes |
|-----------|------|-------|
| `source` | string | Required. |
| `credentials` | JSON object | Shape depends on `source`: `{"slack_bot_token": "xoxb-…"}`; `{"tenant_id": …, "client_id": …, "client_secret": …}` for Teams; omitted for Mattermost. |
| `archive_link` | string | Optional. `https` only, no user-info, must not name this server. If omitted, the archive is uploaded (below). |

Returns `{"id": …}`. With a link the preview job is queued and status
becomes `previewing`; without one, status is `setup` until an upload
completes. Only syntax and the this-server check are evaluated in the
request; reachability is checked by the background job. Limited to five
imports per organization that are not in a final state.

Errors: `HISTORY_IMPORT_INVALID_LINK` (scheme, user-info, this server),
invalid credential shape.

### Archive upload (tus)

`POST /api/v1/tus` with metadata `history_import_id` and `filename`, as the
existing upload endpoint is used. The server-side hook
(`zerver/views/tusd.py`) authenticates the caller and applies rules 1 to 4
(the import must be in `setup`, and the caller must be allowed to update
it), rejects deferred sizes and sizes above `MAX_WEB_DATA_IMPORT_SIZE_MB`,
and on completion records the archive and queues the preview job.

### `GET /history_imports/{import_id}`

Returns `{"history_import": history_import, "plan": plan | null}`.

### `PATCH /history_imports/{import_id}`

| Parameter | Type | Valid when | Effect |
|-----------|------|-----------|--------|
| `excluded_source_channel_ids` | JSON list of strings | `preview_ready` | Rebuilds the plan from the stored manifest; returns the new plan. |
| `start_when_approved` | bool | Before `running` | |
| `scheduled_start` | int (UNIX seconds) | Before `running` | Must be in the future. Keeps any approval. |
| `archive_link` | string | Before `running`, `archive_kind` is `link` | Same syntax rules as creation. Keeps preview, approval and schedule; the run verifies the archive against the approved effects (FR-026). |

### `POST /history_imports/{import_id}/submit`

| Parameter | Type | Notes |
|-----------|------|-------|
| `effects_digest` | string | Must equal the current plan's digest, otherwise `HISTORY_IMPORT_PLAN_CHANGED`. |
| `selected_sensitive_changes` | JSON list of keys | Accepted only from an owner; a non-owner sending a non-empty list gets `403`. |

Fails with `HISTORY_IMPORT_BLOCKED` when the plan has blocking checks. From
a non-owner: status becomes `awaiting_approval` and every active owner gets a
Notification Bot direct message. From an owner: the approval rules below are
applied and status becomes `approved`.

### `POST /history_imports/{import_id}/approve`

Owner only. Valid only in `awaiting_approval`.

| Parameter | Type | Notes |
|-----------|------|-------|
| `effects_digest` | string | Must equal the current plan's digest. |
| `selected_sensitive_changes` | JSON list of keys | Default `[]`. Each key must be in the plan and selectable by this owner (for a merge into a private channel: the owner has content access to it and may add subscribers to it). |

Errors: `HISTORY_IMPORT_PLAN_CHANGED`, `HISTORY_IMPORT_SELECTION_NOT_ALLOWED`,
`HISTORY_IMPORT_BLOCKED` (for example licence shortfall).

### `POST /history_imports/{import_id}/decline`

Owner only. Valid only in `awaiting_approval`.

### `POST /history_imports/{import_id}/cancel`

Owner: any status before `running`. Creator: before approval. Deletes stored
credentials, link and uploaded archive.

### `POST /history_imports/{import_id}/retry`

Valid in `failed` (after approval) and `preview_failed` when the archive and
credentials are still held. A retried run applies every run-start check
again and skips objects it already created.

## Changes to existing endpoints

- `PATCH /realm`: accepts `can_import_history_group`; only owners may change
  it. The value may not be `role:everyone` or `role:internet`.
- `POST /register`: adds `realm_can_import_history_group` and
  `realm_history_import_enabled`; `server_supported_permission_settings`
  gains the new setting.
