# Internal HTTP Contract: History Imports

This is a proposed contract between Zulip's authenticated web client and Django endpoints. It is not part of the public REST API and must not be added to `zerver/openapi/zulip.yaml` without a separate product decision.

## Common rules

- Use Zulip's authenticated, CSRF-protected internal JSON request conventions.
- Check the realm-level `HISTORY_IMPORTS_ENABLED` setting and actor authorization on every request. Owners always have import-management access; non-owners require membership in the configured history-import group.
- Scope every import lookup to the requesting user's realm. Return the standard not-found response for IDs from another realm.
- Only owners may approve or decline a non-owner's import. Owners may cancel any approved import before it starts. A manager may cancel their own import before approval and may edit its pre-start schedule or refresh its archive link. Owners may edit any not-yet-started import.
- Never return archive credentials, encrypted values, signed URLs, local paths, or raw exception details.
- Represent all timestamps as ISO 8601 UTC values. Treat archive, credential, authorization, and state-transition errors as structured safe errors in Zulip's standard JSON envelope.

## Page and status routes

| Method and route | Purpose | Authorization |
|---|---|---|
| `GET /history-import/` | Render the organization import page. Include current-user permissions and route bootstrap data only. | Owner or configured import group member. |
| `GET /json/history_imports` | List past and active imports, with status, source, manager, schedule, phase, progress counts, preview, and summary where available. | Owner or configured import group member. |
| `GET /json/history_imports/{id}` | Return one authorized import's preview, current state, progress, and outcome. | Owner or configured import group member. |

The list and detail responses may omit preview or summary fields that are not yet available. Status polling or the existing client event mechanism may refresh the page; neither can change authorization.

## Create and prepare

### Create

`POST /json/history_imports`

Accepted fields:

```json
{
  "source": "slack | mattermost | microsoft_teams",
  "archive_kind": "upload | https_url",
  "upload_id": "opaque tus upload identifier",
  "archive_url": "https://source.example/archive.zip",
  "credentials": {"provider-specific fields": "input only"}
}
```

Exactly one of `upload_id` and `archive_url` is supplied. Mattermost bulk-export input may omit `credentials`. Uploads must be complete, owned by this import flow, and within `MAX_WEB_DATA_IMPORT_SIZE_MB`. Archive URLs must be HTTPS and pass remote destination checks; redirects receive the same checks. Credentials are encrypted before persistence and never echoed.

Response:

```json
{
  "result": "success",
  "data": {"id": 123, "status": "preparing"}
}
```

Creation queues asynchronous validation/conversion. The import record becomes `preview_ready` when conversion and preview counts are complete, or `failed` with a safe reason when preparation fails. The manager is notified when the preview is ready.

### Preview and submit

`POST /json/history_imports/{id}/submit`

Accepted fields:

```json
{
  "excluded_source_channel_ids": ["source-channel-id"],
  "start_immediately": false,
  "scheduled_start": "2027-01-15T17:00:00Z"
}
```

Choose exactly one start mode. Channel IDs must be present in the current prepared preview. A manager who is not an owner transitions to `pending_approval`; notify every owner with the preview summary and a link to the authenticated approval page. An owner-started import skips the separate approval state and becomes eligible to start at the requested time.

## Approval view and transitions

| Method and route | Body | Result |
|---|---|---|
| `GET /history-import/{id}/approval/` | None | Render a browser approval page usable at mobile widths. GET is read-only. |
| `POST /json/history_imports/{id}/approve` | None | Owner transitions `pending_approval` to approved/scheduled and queues immediately if due. |
| `POST /json/history_imports/{id}/decline` | Optional safe `reason` | Owner transitions `pending_approval` to `declined`; never queues apply work. |
| `POST /json/history_imports/{id}/cancel` | None | Authorized manager cancels before approval, or owner cancels an approved import before it starts. |

Approval and decline must be POST actions requiring an authenticated owner and CSRF token. A notification link must open the page, not execute an action from a GET request.

## Pre-start edits

| Method and route | Accepted fields | Invariants |
|---|---|---|
| `POST /json/history_imports/{id}/schedule` | `start_immediately` or `scheduled_start` | Only before `running`. Changing time does not erase preview or approval. |
| `POST /json/history_imports/{id}/refresh_archive` | `archive_url` | Only for URL-backed imports before `running`. Fetch and verify the refreshed archive digest; keep preview, exclusions, approval, and schedule if the digest matches. Reject a mismatch with a safe `archive_changed` error requiring fresh preparation. |

An expired URL may be refreshed without changing the import identity. The replacement URL is encrypted and is never returned in detail/list responses.

## Explicit welcome action

`POST /json/history_imports/{id}/send_welcome`

Available after successful completion when new accounts were created. This is an explicit manager action. It sends a welcome announcement to the created users and is never triggered by import completion itself.

## Asynchronous progress and completion

The import resource exposes `status`, `current_phase`, `progress_counts`, `completion_summary`, and safe failure details. Phases are archive retrieval, conversion, file retrieval, and message writing. Terminal states are completed, failed, declined, and cancelled. The application sends completion direct messages to the manager and all owners; failed files are listed in the summary and do not change the whole import to failed by themselves.

## Important error conditions

- `feature_disabled`: deployment has not enabled existing-organization imports.
- `permission_denied`: actor is not owner or configured manager; approval actions remain owner-only.
- `invalid_state`: requested action is not allowed from the current state.
- `upload_too_large`: archive upload exceeds the configured web import limit; the client can instead submit an HTTPS link.
- `unsafe_archive_url`: URL scheme or resolved/redirect destination is not permitted.
- `archive_changed`: refreshed link does not yield the prepared archive digest.
- `archive_invalid`: source archive does not match the selected source or cannot be parsed.
- `channel_name_conflict`: preview found source channels that collide case-insensitively and require exclusion to resolve.
- `import_not_found`: import ID does not exist in the requester's realm.
