# Contract: History import endpoints

These endpoints serve the organization settings page. They use Zulip's internal `/json/`
prefix, so they are not part of the public REST API and are not added to
`zerver/openapi/zulip.yaml`. The one public change is the realm setting in the last section.

All endpoints require an authenticated session. Each returns a `result` of `success` or
`error` in Zulip's standard JSON shape. A missing or forbidden history import returns the same
error, so the response does not reveal imports in other organizations.

## Permissions

| Action | Who may do it |
|--------|---------------|
| View the page, create and edit own import | Organization owners, and members of `can_import_history_group` (FR-001) |
| Change `can_import_history_group` | Organization owners only (FR-002) |
| Approve or decline | Organization owners only (FR-018) |
| Cancel | Import manager before approval; owners after approval, not while running (FR-016) |
| Restart a failed run | Organization owners (FR-044) |

An import started by an owner needs no approval (FR-013).

## Endpoints

### `POST /json/history_imports`

Create an import and start the preview.

Request parameters:

| Name | Type | Notes |
|------|------|-------|
| `source` | string | `slack`, `mattermost` or `microsoft_teams` |
| `archive_upload` | file | Optional. Must be within `MAX_WEB_DATA_IMPORT_SIZE_MB` (FR-004). |
| `archive_link` | string | Optional. https only. Must not be combined with `archive_upload`. Not subject to the upload limit. |
| `source_credentials` | object | Required by the converter for the chosen source. Encrypted on receipt (FR-007). |
| `scheduled_start` | ISO 8601 datetime, optional | Omitted means "as soon as approved" (FR-014). |

Response: `{"result": "success", "history_import_id": <int>, "status": "previewing"}`.

Errors: `archive_link` not https or without Range support (research R2); both archive fields
given; `source` not one of the three values; feature not enabled for this organization.

### `GET /json/history_imports/{history_import_id}`

Returns the status, the preview (once built), the progress by phase, and the completion
summary (FR-040, FR-009).

Response fields:

- `status`, `source`, `created_by`, `approved_by`, `approved_at`, `scheduled_start`
- `preview`: channels to create; channels to merge with target and privacy; people matched and
  new; estimated message count; files to download; date range; `previous_import_id` if any
  (FR-011); conflicts from ambiguous email matches.
- `progress`: `{"phase": "downloading_archive" | "converting" | "downloading_files" | "writing", "counts": {...}}`
- `completion_summary` (when completed or failed).

### `PATCH /json/history_imports/{history_import_id}/exclusions`

Body: `excluded_source_channel_ids` (array of source channel ids). Allowed before approval only
(FR-010, FR-016). Returns the updated preview.

### `PATCH /json/history_imports/{history_import_id}/schedule`

Body: `scheduled_start` (ISO 8601 datetime, or null for "as soon as approved"). Allowed until the
run starts (FR-016).

### `POST /json/history_imports/{history_import_id}/archive_link`

Body: `archive_link`. Replaces the link before the run starts (FR-006). The preview, approval
and schedule are kept. The replacement is not checked against the approved preview, which the
spec's Assumptions records as a review item.

Errors: import already running (spec User Story 6, scenario 3); link refused for lack of Range
support.

### `POST /json/history_imports/{history_import_id}/approve`
### `POST /json/history_imports/{history_import_id}/decline`

Owners only. A decision is final (FR-018). Approve moves the import to `approved` and enqueues it
(or leaves it `approved` with a `scheduled_start`). Decline moves it to `declined` (FR-017).

The Approve and Decline links in the approval notification are GET URLs. Opening one shows a
confirmation page on the settings site, with no state change. The decision is made by a
CSRF-protected POST from that page, for an authenticated owner. A chat client or link
prefetcher that follows the GET therefore cannot approve or decline an import.

### `POST /json/history_imports/{history_import_id}/cancel`

Moves the import to `cancelled` and removes its source credentials (FR-007, FR-017). Refused
while `running`.

### `POST /json/history_imports/{history_import_id}/restart`

Owners only, for `failed` imports. Resumes from the checkpoint without a new approval (FR-044).

## Realm setting (public API)

`can_import_history_group` is added to the realm settings that the API exposes. This is a
backend API change, so it needs:

- the field added to `zerver/openapi/zulip.yaml` and to the realm settings endpoint;
- a double-entry entry in the API changelog, following `.claude/rules/api-changelog.md`;
- an `api_fields` or equivalent test that the field is present and that only owners can change it.

Value: a user group ID, as for the other `can_*_group` settings.
