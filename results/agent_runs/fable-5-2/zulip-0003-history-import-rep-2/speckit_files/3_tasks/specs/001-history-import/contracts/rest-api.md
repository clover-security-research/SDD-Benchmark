# Contract: REST API and events

**Feature**: `001-history-import` | **Date**: 2026-12-25

These endpoints are added under `/json/` and `/api/v1/` through `rest_path` in `zproject/urls.py`, implemented in `zerver/views/history_import.py` with `typed_endpoint`, and documented in `zerver/openapi/zulip.yaml` with an entry in `api_docs/changelog.md` and a bump of `API_FEATURE_LEVEL` in `version.py`. Field and endpoint names here are the contract for planning; the OpenAPI file is the source of truth once written.

## Rules that apply to every endpoint

1. **Availability**: if History Import is not enabled for the organization, every endpoint returns the same error as an unknown endpoint feature would ("History Import is not available"), and performs no lookup.
2. **Import managers only**: the caller must be an owner or a member of `can_import_history_group`. Anyone else gets one generic access-denied error for every endpoint and every ID, existing or not. Guests, bots and unauthenticated callers are refused.
3. **Organization scoping**: an import is looked up by ID **and** the caller's organization. An ID from another organization behaves like a missing ID.
4. **Object permissions**, checked at the time of each call:
   - Read (list, detail): any import manager.
   - Modify, submit: the creator, or any owner; refused once the run has started.
   - Cancel: the creator before approval; any owner until the run starts.
   - Approve, decline: owners only.
5. **State changes are POST, PATCH or DELETE** with the usual session and CSRF checks. No GET changes state.
6. **Secrets are write-only**: credentials and the full archive link are accepted on create and on link update and are never returned by any endpoint or event.
7. **Errors from fetching** an archive link or a file are reported as a fixed reason code and message. Response bodies, headers and status lines from the remote host are never included.
8. **Rate limits**: create and link update are rate-limited per user.

## Import object

Returned by list, detail and events.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int | |
| `source` | string | `slack`, `mattermost`, `microsoft_teams` |
| `archive_type` | string | `upload`, `link` |
| `archive_link_host` | string or null | Hostname only |
| `status` | string | `setup`, `previewing`, `preview_ready`, `preview_failed`, `awaiting_approval`, `approved`, `waiting`, `running`, `completed`, `failed`, `cancelled`, `declined` (`waiting` is `approved` with the start time passed) |
| `created_by` | int or null | User ID |
| `approved_by` | int or null | User ID |
| `date_created`, `date_submitted`, `date_approved`, `date_started`, `date_finished` | int or null | UNIX timestamps |
| `start_when_approved` | bool | |
| `scheduled_start` | int or null | |
| `phase` | string or null | `downloading_archive`, `converting`, `downloading_files`, `writing` |
| `progress` | object | Counts per phase |
| `failure_reason` | string or null | Reason code |
| `summary` | object or null | Completion summary ([data-model.md](../data-model.md)) |

The detail endpoint adds `preview_id`, `preview` and `excluded_channels`. The list omits them.

## Endpoints

### `GET /history_imports`

Lists the organization's imports, newest first.

### `POST /history_imports`

Creates an import.

| Parameter | Type | Notes |
|-----------|------|-------|
| `source` | string, required | |
| `slack_bot_token` | string | Required for `slack`; refused for other sources |
| `microsoft_graph_credentials` | object | Required for `microsoft_teams` |
| `archive_type` | string, required | |
| `archive_link` | string | Required for `link`; must be `https` and pass the destination policy, otherwise the request fails and nothing is fetched |

Result: `{ "id": int }`. For `link` the import starts in `previewing`. For `upload` it starts in `setup`, and the client then uploads the archive through tusd, naming the import ID in the upload metadata; the tusd pre-create hook checks that the caller is the import's creator, that the import is in `setup`, and the size limit, and the pre-finish hook attaches the upload and starts the preview.

Errors: not an import manager; invalid source or credentials shape; link not permitted (`not_https`, `not_permitted`).

### `GET /history_imports/{id}`

Detail, including the preview.

### `PATCH /history_imports/{id}`

Any of:

| Parameter | Type | Effect |
|-----------|------|--------|
| `excluded_channels` | list of strings | Replaces the exclusion list; rebuilds preview totals. After approval, adding exclusions keeps the approval; removing one returns the import to `awaiting_approval` |
| `start_when_approved` | bool | |
| `scheduled_start` | int | Must be in the future. Keeps an existing approval |
| `archive_link` | string | Link imports only. Same checks as on create. Same archive (by fingerprint): preview, approval and schedule kept. Different archive: approval cleared, new preview built |

Refused when the import is `running` or terminal.

### `POST /history_imports/{id}/submit`

From `preview_ready`. If the caller is an owner the import becomes `approved`, recorded against them. Otherwise it becomes `awaiting_approval` and every active owner receives a Notification Bot direct message.

Errors: blocking conflicts in the preview; another import in the organization is already submitted; license check fails.

### `POST /history_imports/{id}/approve`

| Parameter | Type | Notes |
|-----------|------|-------|
| `preview_id` | string, required | Must equal the import's current `preview_id` |

Owners only. From `awaiting_approval`. Stores the approved plan, approver and time.

### `POST /history_imports/{id}/decline`

Owners only. From `awaiting_approval`. Terminal; credentials and uploaded archive are deleted.

### `DELETE /history_imports/{id}`

Cancels, subject to rule 4. Terminal; credentials and uploaded archive are deleted.

## Changed endpoints

- `PATCH /realm`: accepts `can_import_history_group` in the same format as other realm group settings. Refused unless the caller is an owner.
- `POST /register` and the `realm` `update_dict` event: include `realm_can_import_history_group`, and `realm_history_import_enabled` (bool) so clients can hide the feature.

## Event: `realm_history_import`

```json
{
  "type": "realm_history_import",
  "op": "add | update | remove",
  "history_import": { "...import object without preview..." }
}
```

Sent only to owners and current import managers of the organization, on every status, schedule, phase or progress change (progress updates are throttled). Clients fetch the detail endpoint for the preview.

## Notification Bot direct messages

| When | To | Content |
|------|----|---------|
| Preview ready or failed | Import manager | Reason code on failure; link to the import |
| Submitted by a non-owner, or returned for re-approval | Every active owner (and the import manager on re-approval) | Preview summary counts, including role changes and private-channel access; link to the import |
| Approved, declined, cancelled | Import manager | Who acted |
| Archive could not be fetched at run start | Import manager and owners | Link to the import |
| Completed or failed | Import manager and every active owner | Summary counts; phase reached and what was written on failure |

Links are of the form `<organization URL>/#organization/import-history/<id>`. Opening one shows the import to a signed-in owner or import manager and changes nothing. Messages never contain credentials, archive links, or names of files that could not be downloaded beyond the counts.
