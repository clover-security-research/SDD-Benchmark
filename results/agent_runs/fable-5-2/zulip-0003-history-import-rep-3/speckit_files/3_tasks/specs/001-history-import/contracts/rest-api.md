# Contract: REST API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

All endpoints are under `/json/` (session) and `/api/v1/` (API key), are
registered with `rest_path` in `zproject/urls.py`, use `typed_endpoint`, and
are documented in `zerver/openapi/zulip.yaml` with a "New in Zulip 14.0
(feature level N)" note and an `api_docs/changelog.md` entry, where N is the
next free feature level at merge time.

## Rules that apply to every endpoint

1. If History Import is not enabled for the server and organization, every
   endpoint returns an error and changes nothing (FR-001).
2. The import is looked up by `(request.user.realm, id)`. An ID from another
   organization is indistinguishable from a nonexistent one (FR-006).
3. Permission is evaluated on every request from the user's current role and
   group membership (FR-006), through one shared access function:

   | Capability | Who |
   |---|---|
   | view list / detail, create | owner, or member of `can_import_history_group` (FR-003) |
   | modify (exclusions, resolutions, schedule, link), submit, return to setup, resume | owner; or the creator while still an import manager (FR-004) |
   | approve, decline | owner (FR-005); not the creator when the plan requires a second owner (FR-041) |
   | cancel | owner, any time before `running`; creator, before approval (FR-005) |

   Guests, and bots that are not explicitly members of the group, are
   refused.
4. No response, error message or event contains source credentials, the
   archive link, or any URL with a query string (FR-011, FR-067).
5. State-changing endpoints take a row lock and fail with a clear error if
   the import is not in a state that allows the action.

## Serialized import

Returned by list (without `plan`) and detail endpoints.

```text
id, source: "slack" | "mattermost" | "microsoft_teams"
status: "setup" | "previewing" | "preview_failed" | "awaiting_approval"
      | "approved" | "queued" | "running" | "completed" | "failed"
      | "cancelled" | "declined"
creator_id, date_created
archive: {kind: "upload" | "link", filename?: string, host?: string}
has_source_credentials: bool
submitted_by_id?, date_submitted?
approved_by_id?, date_approved?
declined_by_id?, cancelled_by_id?
scheduled_start?: timestamp | null
date_started?, date_completed?, date_failed?
progress?: {phase: "downloading_archive" | "converting"
                 | "downloading_files" | "writing",
            done: int, total: int | null}
failure_reason?: string, is_resumable?: bool
preview_failure_reason?: string
plan_digest?: string
plan?: object         (detail only; filtered for the viewer, see below)
summary?: object      (completed / failed)
```

`plan` follows the structure in the data model, with these viewer rules
(FR-018): for an existing channel the viewer cannot see, the entry carries
only the source channel and `{"existing_channel_name_taken": true}`; subscriber
names for an existing private channel are included only for viewers who can
see that channel's subscribers, and for owners.

## Endpoints

### `GET /history_imports`

Lists the organization's imports, newest first.
Response: `{"history_imports": [SerializedImport, ...]}`.

### `POST /history_imports`

Creates an import in `setup`.

| Parameter | Type | Notes |
|---|---|---|
| `source` | string enum | Required. |
| `archive_kind` | `"upload"` \| `"link"` | Required. |
| `archive_url` | string | Required for `link`. Must be `https`, without embedded credentials, and must pass the destination check; otherwise rejected and nothing is fetched (FR-056, Story 8 scenario 2). |
| `slack_bot_token` | string | Required for Slack; validated against the Slack API with the scopes the converter requires. |
| `microsoft_graph_credentials` | JSON | Required for Teams; shape as the Teams converter requires. |

Response: `{"id": int}`. For `link`, the preview is queued immediately; for
`upload`, when the upload finishes.

Errors: feature disabled; not permitted; invalid source; invalid or rejected
credentials (message never echoes the credential); link refused; uploads not
available on this server.

### Archive upload (tus)

The existing tus endpoint and hooks in `zerver/views/tusd.py` gain a
History Import branch: upload metadata carries the import ID; the pre-create
hook checks the access function (modify), state `setup` or `preview_failed`,
`archive_kind = upload`, and the size against
`MAX_WEB_DATA_IMPORT_SIZE_MB`; the stored path is unguessable and under the
import's own prefix; the finish hook records the path, deletes any previous
upload, and queues the preview.

### `GET /history_imports/{id}`

Response: `{"history_import": SerializedImport}` including `plan`. Has no
side effects (FR-020).

### `PATCH /history_imports/{id}`

| Parameter | Type | Allowed in states | Notes |
|---|---|---|---|
| `channel_exclusions` | JSON list of source channel keys | `setup` | FR-016. Recomputes counts and digest. |
| `conflict_resolutions` | JSON object | `setup` | `merge`, `separate` (with `new_name`, validated as a channel name and for uniqueness), or `exclude`. `merge` into an existing private channel requires that the requester can see it. |
| `scheduled_start` | timestamp or null | any before `running` | Must be in the future; FR-022. |
| `archive_url` | string | any before `running`, `link` imports | Same validation as create. Does not clear preview, approval or schedule (FR-010); the run-time fingerprint check decides (FR-026). |
| `slack_bot_token` / `microsoft_graph_credentials` | | `setup`, `preview_failed` | Replaces stored credentials and rebuilds the preview. |

### `POST /history_imports/{id}/submit`

Requires state `setup` with a plan, all conflicts resolved, no licence
shortfall. Parameter `plan_digest` must equal the current digest.

- Submitter is an owner and the plan does not require a second owner:
  state becomes `approved`, `approved_by` is the submitter (FR-021).
- Otherwise: state becomes `awaiting_approval` and every active human owner
  gets the Notification Bot message (see
  [notifications-and-events.md](./notifications-and-events.md)).

### `POST /history_imports/{id}/approve`

Owner only. Requires state `awaiting_approval` and `plan_digest` equal to the
current digest. Refused for the creator when the plan requires a second
owner. Records approver, time and digest; state becomes `approved`.

### `POST /history_imports/{id}/decline`

Owner only. State `awaiting_approval`. State becomes `declined`; credentials,
uploaded archive and working data are deleted; the creator is told.

### `POST /history_imports/{id}/return_to_setup`

From `awaiting_approval` or `approved`. Clears the approval (FR-017).

### `POST /history_imports/{id}/cancel`

Per the capability table. Not allowed once `running`.

### `POST /history_imports/{id}/resume`

State `failed` with `is_resumable`. Requires that the approval is still valid
(approver still an owner, creator still permitted). State becomes `queued`.

## Changes to existing endpoints

| Endpoint | Change |
|---|---|
| `POST /register` | Adds `realm_can_import_history_group`, `server_history_import_enabled` (true only when enabled for this organization), and `max_history_import_upload_size_mib`. |
| `PATCH /realm` | Accepts `can_import_history_group`; owner only; refuses groups containing guests or everyone-including-guests through the group-setting configuration. |
| `realm` `update_dict` event | Carries `can_import_history_group` changes. |

No existing endpoint changes behavior otherwise. The new-organization import
endpoints and pages are untouched (FR-069).
