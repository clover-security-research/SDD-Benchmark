# Contract: App (session) API — Releases & Changelog settings

These endpoints are used by `apps/web`. They live under `/api/workspaces/{slug}/` with session-cookie authentication (`BaseSessionAuthentication`) and DRF JSON.

- **Feature off**: every endpoint returns **404** when `IS_RELEASES_ENABLED` is off.
- **Guests**: workspace Guests get **403** on every endpoint (FR-010).
- **Error shape**: errors use the existing `{"error": "<message>", "code": "<CODE>"}` shape.

Entity fields are defined in [data-model.md](../data-model.md).

## Releases

| Method & path | Who | Body / query | Response |
|---|---|---|---|
| `GET releases/` | Member, Admin | `status`, `project_id`, `owner_id`, `target_date_after`, `target_date_before`, `cursor`, `per_page` | paginated `Release[]`, ordered per R4 (FR-007) |
| `POST releases/` | Member, Admin | `{name, version, target_date?}` | `201 Release` (status `draft`, owner = caller); activity `created` |
| `GET releases/{id}/` | any Member/Admin | — | `Release` + `editors[]`, `permissions: {can_edit, can_approve, can_publish, can_archive}`, `approval_blockers[]` |
| `PATCH releases/{id}/` | owner, editor, Admin | `{name?, version?, target_date?}` | `200 Release`. A version change that makes the release a patch triggers auto return to draft (FR-020). On a published release it re-renders the snapshot and sends no email or webhook (FR-008). |
| `POST releases/{id}/archive/` | owner, Admin | — | `200 Release` |
| `GET releases/{id}/activity/` | Member, Admin | `cursor` | `ReleaseActivity[]` |

## Editors and ownership

| Method & path | Who | Body | Response |
|---|---|---|---|
| `POST releases/{id}/editors/` | owner | `{member_ids: uuid[]}` (must be active Members/Admins) | `201 editors[]` |
| `DELETE releases/{id}/editors/{member_id}/` | owner | — | `204` |
| `POST releases/{id}/transfer-ownership/` | owner, Admin | `{member_id}` | `200 Release` |

## Items

| Method & path | Who | Body | Response |
|---|---|---|---|
| `GET releases/{id}/items/` | owner, editor, Admin, (Members read-only) | — | `{sections: Section[], items: ReleaseItemRow[]}` (row fields per research R6) |
| `GET releases/{id}/item-search/?q=` | owner, editor | `q` (≥ 1 character) | ≤ 20 `{issue_id, identifier, name, project_id}`, drawn from accessible projects only (FR-004) |
| `POST releases/{id}/items/` | owner, editor | `{issue_ids?: uuid[], paste?: string}` | `200 {added: ReleaseItemRow[], already_in_release: string[], not_found_or_inaccessible: string[]}`. More than 500 entries returns `400 {"code":"PASTE_LIMIT","limit":500}` and nothing is added. |
| `PATCH releases/{id}/items/{item_id}/` | owner, editor | `{section_id?, sort_order?}` | `200 ReleaseItemRow` |
| `DELETE releases/{id}/items/{item_id}/` | owner, editor | — | `204`; on a published release, `409 {"code":"RELEASE_PUBLISHED"}` |
| `PATCH releases/{id}/items/{item_id}/release-note/` | owner, editor, Admin (no project membership needed) | `{note_html, note_json}` | `200 ReleaseItemRow`; over 2,000 characters gives `400 {"code":"NOTE_TOO_LONG","limit":2000}`. Writes `IssueActivity` with the caller as actor (FR-013). |

## Sections

| Method & path | Who | Body | Response |
|---|---|---|---|
| `POST releases/{id}/sections/` | owner, editor | `{name, intro_html?}` | `201 Section` |
| `PATCH releases/{id}/sections/{section_id}/` | owner, editor | `{name?, intro_html?, sort_order?}` | `200 Section` |
| `DELETE releases/{id}/sections/{section_id}/` | owner, editor | — | `204`; its items move to "Other" |

## Audiences targeting

| Method & path | Who | Body | Response |
|---|---|---|---|
| `PUT releases/{id}/audiences/` | owner, editor | `{audience_ids: uuid[]}` | `200`; removing an id while the release is approved or scheduled triggers auto return to draft |
| `PUT releases/{id}/sections/{section_id}/audiences/` | same | same | same |
| `PUT releases/{id}/items/{item_id}/audiences/` | same | same | same |

## Workflow

| Method & path | Who | Body | Response / errors |
|---|---|---|---|
| `POST releases/{id}/submit/` | owner, editor | — | `200` → `in_review` |
| `POST releases/{id}/approve/` | eligible approver | — | `200` → `approved`; owner or editor gets `403 {"code":"SELF_APPROVAL"}` |
| `POST releases/{id}/send-back/` | eligible approver | `{comment}` (required) | `200` → `draft` |
| `POST releases/{id}/schedule/` | owner, editor | `{local_datetime:"2027-03-22T09:00", timezone:"Europe/Oslo", dry_run?:bool}` | `200 {publish_at_utc, status}`. `dry_run` returns only `publish_at_utc`. A past time gives `400 {"code":"SCHEDULE_IN_PAST"}`; approval missing gives `409 {"code":"APPROVAL_REQUIRED"}`. |
| `POST releases/{id}/unschedule/` | owner, editor | — | `200` → `approved` or `draft` |
| `POST releases/{id}/publish/` | owner, editor | — | `202 {status:"publishing"}`. Errors: `409 APPROVAL_REQUIRED`, `409 RELEASE_EMPTY` (no items or all notes empty). |
| `GET releases/{id}/publish-log/` | owner, editor, Admin | — | `ReleaseImage[]` (url, status, http_status, failure_reason) |
| `POST releases/{id}/preview-link/` | owner, editor | — | `200 {token, expires_at}`, valid 1 hour (FR-034) |
| `POST releases/{id}/assets/` | owner, editor | `{name, type, size}` | presigned upload (entity type `RELEASE_NOTE`), same shape as the existing workspace asset endpoint |

- **Approve/publish dialog**: `GET releases/{id}/` returns `draft_note_items: [{item_id, identifier}]` so the dialog can list the remaining draft notes.

## Work-item release note (project scope)

| Method & path | Who | Body | Response |
|---|---|---|---|
| `GET /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/release-note/` | can view the issue | — | `{note_html, note_json, is_empty, draft_note_html}` |
| `PATCH` same | can edit the issue (existing issue edit permission) | `{note_html, note_json}` | `200`; same length rule |

- **Uploads**: images uploaded from the work-item note use the existing project asset endpoint with `entity_type: "ISSUE_RELEASE_NOTE"`.

## Changelog settings (workspace Admin only)

| Method & path | Body | Response |
|---|---|---|
| `GET changelog/settings/` | — | `ChangelogSettings`. `identify_secret` is never included; instead `identify_secret_set: bool`. Also `public_url`, `feed_urls`, `snippet` (HTML string with workspace slug and widget key only), `internal_image_hosts_allowed: bool`, `instance_allowed_ranges`. |
| `PATCH changelog/settings/` | any editable field from the data model | `200`; writes `ChangelogSettingsActivity`; bumps the cache generation on visible changes |
| `POST changelog/settings/regenerate-widget-key/` | — | `200 {widget_key}`; old key is rejected immediately |
| `POST changelog/settings/identify-secret/` | `{action: "regenerate" \| "reveal"}` | `200 {identify_secret}` (Admin only, response `Cache-Control: no-store`) |
| `GET/POST changelog/approvers/`, `DELETE changelog/approvers/{member_id}/` | `{member_ids}` | approver list |
| `GET/POST changelog/audiences/`, `PATCH/DELETE changelog/audiences/{id}/` | `{key, display_name}` | `ChangelogAudience` |
| `GET changelog/audiences/{id}/usage/` | — | `{release_count}` (shown as a warning before delete, US7-2) |
| `GET changelog/subscribers/` | `cursor` | read-only list with counts by status |
| `GET changelog/settings/activity/` | — | `ChangelogSettingsActivity[]` |

## Instance admin (existing endpoint)

- `PATCH /api/instances/configurations/` accepts the new keys `IS_RELEASES_ENABLED`, `ENABLE_CHANGELOG_INTERNAL_IMAGE_HOSTS`, `CHANGELOG_INTERNAL_IMAGE_ALLOWED_RANGES` and `CHANGELOG_IMAGE_MAX_BYTES`.
- `GET /api/instances/` exposes `config.is_releases_enabled`.

## Webhooks (existing endpoints)

- `Webhook` create/update accepts `release: bool`.
- Payload contract: [webhook-event.md](./webhook-event.md).
