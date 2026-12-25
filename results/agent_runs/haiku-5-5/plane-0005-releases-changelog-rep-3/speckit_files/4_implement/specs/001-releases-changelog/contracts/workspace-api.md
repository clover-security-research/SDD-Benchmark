# Contract: Workspace Releases API

**Used by**: the session-authenticated app (`apps/web`) and, under `/api/v1/`, the API-key CI clients (US10, FR-066)
**Implementation**: `apps/api/plane/app/views/release/` and `apps/api/plane/app/urls/release.py` for session auth; `apps/api/plane/api/views/release.py` for `/api/v1/` with `APIKeyAuthentication`. Both call the same services in `apps/api/plane/utils/release/`.
**Conventions**: JSON, snake_case, paginated lists with `next_cursor`, errors as `{ "error_code": str, "error_message": str }` (repo's existing shape).

Base paths:
- App: `/api/workspaces/{slug}/releases/`
- CI: `/api/v1/workspaces/{slug}/releases/`

Permissions (FR-003, FR-062, FR-063, FR-064):
- Members and Admins can create and read releases. Guests get 403 on every route here (FR-003).
- Owner, editors and workspace admins may edit a release (FR-062).
- Owner and workspace admins may archive (FR-063).
- Approvers (admins plus `ChangelogSettings.approvers`) may approve or send back (FR-020, FR-021).
- Settings routes (see below) are admin-only (FR-064).

---

## Releases

### `GET {base}`

Query: `status` (repeatable), `project` (UUID, releases containing an item from that project), `owner` (UUID), `target_from`, `target_to` (ISO date), `cursor`, `limit` (default 25, max 100).
Sorted by parsed version descending, then target date (FR-010).

200:
```json
{
  "results": [
    {
      "id": "uuid",
      "name": "Web 3.8.0",
      "version": "3.8.0",
      "version_parsed": { "major": 3, "minor": 8, "patch": 0 },
      "is_patch_release": false,
      "version_slug": "3-8-0",
      "status": "draft",
      "target_date": "2027-03-22",
      "owner": { "id": "uuid", "display_name": "..." },
      "editors": [ { "id": "uuid", "display_name": "..." } ],
      "publish_at": null,
      "publish_timezone": null,
      "published_at": null,
      "item_count": 46
    }
  ],
  "next_cursor": null
}
```

### `POST {base}`

Request: `{ "name": str, "version": str (≤40), "target_date": "YYYY-MM-DD" | null }`
Creates the release with the caller as owner (FR-003). Writes `created` activity.
- 201 returns the detail object.
- 400 for invalid name or version length.
- 403 for Guests.

### `GET {base}/{release_id}/`

200 returns the detail object: list fields above plus `sections`, `audiences`, `submitted_by`, `approved_by`, `approved_at`, `archived_at`, `require_approval` (effective value), `can_edit`, `can_approve`, `can_archive`, `is_preview_only` (for the caller's rights).

### `PATCH {base}/{release_id}/`

Request: any of `name`, `version`, `target_date`, `audiences` (list of audience ids). Allowed in every status except `archived` (FR-011, FR-025).
- Renames of a published release take effect immediately and write no email (FR-011, US3 AS11). Writes `renamed` or `version_changed` activity.
- 403 if the caller is not owner, editor or admin.
- 409 if archived.

### `POST {base}/{release_id}/archive/`

Owner or admin only (FR-063). Cancels any schedule and removes the release from public surfaces (FR-012, Edge Cases).
- 200 with the detail object.
- 403 otherwise.

### `POST {base}/{release_id}/editors/`
Request: `{ "user_id": uuid }`. Adds a Member or Admin as editor (FR-004). Owner only. 201.

### `DELETE {base}/{release_id}/editors/{user_id}/`
Owner only. 204.

### `POST {base}/{release_id}/transfer/`
Request: `{ "user_id": uuid }`. Owner or admin. Target must be a Member or Admin (FR-004). 200.

---

## Transitions

### `POST {base}/{release_id}/transitions/`

Request is a discriminated union on `action`:

| `action` | Extra fields | Allowed from | Result status | Who |
|----------|--------------|--------------|---------------|-----|
| `submit` | none | `draft` | `in_review` | owner, editor (major or minor, approval on) |
| `approve` | none | `in_review` | `approved` | approver, not owner (FR-022) |
| `send_back` | `comment` (required, ≤2,000) | `in_review` | `draft` | approver |
| `schedule` | `publish_at` (ISO 8601 with offset), `timezone` (IANA) | `draft` (patch or approval off), `approved` | `scheduled` | owner, editor |
| `unschedule` | none | `scheduled` | `approved` or `draft` (patch) | owner, editor |
| `publish` | none | `draft` (patch or approval off), `approved`, `scheduled` | `published` | owner, editor |

Rules:
- A past `publish_at` publishes immediately (Edge Cases).
- Transitions lock the release row (R-06). A second concurrent approve returns 200 with the current state and records nothing new (Edge Cases).
- Responses:
  - 200 with the detail object.
  - 403 when the caller lacks the role for the action or is the owner approving their own release (FR-022).
  - 409 `invalid_transition` with the current status.
  - 422 `approval_required` when a major or minor release is published from `draft` with approval on (FR-024).

---

## Items

### `POST {base}/{release_id}/items/resolve/`

Resolves pasted values without adding them. Used by the paste dialog to show the preview list.

Request: `{ "values": [str] }`. Each value is an identifier (`WEB-1412`) or a work-item URL.
- More than 500 values: 400 `too_many_values`, body includes `received` count. Nothing is looked up (Edge Cases, US10 AS3).
- Duplicates are collapsed; `duplicates` lists them.

200:
```json
{
  "resolved": [
    { "value": "WEB-1412", "issue_id": "uuid", "identifier": "WEB-1412", "title": "...", "project_id": "uuid", "already_in_release": false }
  ],
  "unresolved": [
    { "value": "API-9999", "reason": "not_found" }
  ],
  "duplicates": ["WEB-1412"]
}
```
Reasons: `not_found`, `deleted`, `project_archived`, `invalid_format`, `invalid_link`.
The response reveals only identifier, title and project id (R-03).

### `POST {base}/{release_id}/items/`

Request: `{ "issue_ids": [uuid] }`, max 500 (400 `too_many_values` above that, checked before any lookup).
Adds resolved items, grouped by section map (FR-017). Already-present items are skipped. Writes one `item_added` activity per item. Each item's draft note is built at read time (R-05).
- 201 with `{ "added": [...], "skipped": [...], "rejected": [...] }`.
  - `added`: `{ "item_id", "issue_id", "identifier", "section_key", "sort_order" }` for each item written.
  - `skipped`: `{ "issue_id", "reason" }` where `reason` is `duplicate` (repeated in this request) or `already_in_release`.
  - `rejected`: `{ "issue_id", "reason" }` for ids that are malformed (`invalid_format`), unknown (`not_found`), deleted (`deleted`) or in an archived project (`project_archived`). This field is an addition to the original shape.
- Unknown ids are rejected per item, never blocking others (FR-007).
- 409 `published`, `in_review` or `archived` when the release does not accept item changes.

### `DELETE {base}/{release_id}/items/{issue_id}/`
Removes the item from this release only (FR-008, FR-009). Blocked when the release is published (FR-009): 409 `published`. 409 `in_review` and 409 `archived` also apply. 204. Writes `item_removed` with the identifier.

### `GET {base}/{release_id}/items/search/?q=`
Picker search (FR-005). Searches work items in projects the caller is an active member of, by title or by identifier (`WEB-1412`). Not limited to the release's own projects. Requires the edit right (owner, editor or admin); 403 otherwise.

200:
```json
{
  "results": [
    { "issue_id": "uuid", "identifier": "WEB-1412", "title": "...", "project_id": "uuid", "already_in_release": false }
  ]
}
```
- At most 25 rows, most recently updated first. Archived and deleted projects are excluded.
- `q` matches the title (case-insensitive) or an identifier. An empty or missing `q` returns the 25 most recently updated items the caller can see, not an error.

### `PATCH {base}/{release_id}/items/{issue_id}/`
Request: `{ "section_key": str, "sort_order": int, "audiences": [uuid] }`.
Move, reorder and target items (FR-018, FR-060). Allowed in `draft`, `in_review` (send-back only), `approved`, `scheduled`. Each change writes `section_changed` or `audiences_changed`.

### `PATCH {base}/{release_id}/items/{issue_id}/note/`

Writes the Release note of a work item from the release editor, with no project membership required (FR-016, R-04).

Request: `{ "release_note_html": str }`
- Sanitized with nh3 server side.
- 400 `note_too_long` when the plain text exceeds 2,000 characters (US2 AS4).
- 403 if the caller is not owner or editor of this release.
- 404 if the item is not in this release.
- 200 returns `{ "issue_id", "release_note_html", "release_note_stripped", "draft": false }`.
- Side effect: `IssueActivity(field="release_note")` and `ReleaseActivity(verb="note_edited")` (FR-016, FR-025).

### `GET {base}/{release_id}/items/`

Returns the rows the editor shows (FR-014): identifier, title, state, assignees, labels, `release_note_html` or the draft with `"draft": true` and `"draft_source": "title" | "title_and_description"`, section, sort order, `is_unavailable`, audiences.
Draft rule: title plus first paragraph of description (FR-015, US2 AS1–2).

---

## Sections

### `PATCH {base}/{release_id}/sections/{section_key}/`
Request: `{ "display_name"?, "intro"?, "sort_order"?, "audiences"? }`. Editors. Writes `section_changed`.

### `POST {base}/{release_id}/sections/reorder/`
Request: `{ "section_keys": [str] }`. Editors. Allowed in all non-archived states.

---

## Images

### `POST {base}/{release_id}/assets/`

Multipart upload or paste of an image for a note (FR-019). Creates a `FileAsset` with `entity_type="release_note"`. Accepted types are the four raster formats, detected by magic bytes (R-08). Max size is `RELEASE_IMAGE_MAX_BYTES` (default 10 MB).
- 201 returns `{ "asset_url": str }`.
- 415 when the type is not accepted.

Image links are not fetched at save time. They are copied at publish (R-08, FR-032).

### `GET {workspace_base}/releases/assets/{asset_id}/`

Member or Admin. Redirects (302) to a presigned URL for a release-note image uploaded above (FR-019). Only uploaded `release_note` assets of this workspace resolve. 404 `not_found` otherwise. Not scoped to a release, so the release rights check does not apply.

---

## Activity and publish log

### `GET {base}/{release_id}/activity/`
Cursor-paginated. Visible to anyone who can read the release. Fields: `id`, `verb`, `actor` (null for scheduler), `via_api_key`, `payload`, `created_at` (FR-065).

### `GET {base}/{release_id}/publish-log/`
Owner, editors and workspace admins only (FR-036). Returns the latest publication's `ReleasePublishLog` rows, including `source_url`, `http_status`, `response_preview`.
- 403 for others.

---

## Settings (admin only, FR-064)

### `GET {workspace_base}/changelog/settings/`
Readable by all Members and Admins (view-only for Members, US7 AS2). Guests get 403.
Returns every field of `ChangelogSettings` except `identity_secret`, plus `widget_key`, `feedback_project_warning` (true when `is_enabled` and no feedback project, FR-058).

### `PATCH {workspace_base}/changelog/settings/`
Admin only. Fields: `is_enabled`, `title`, `logo_url`, `accent_color`, `back_link_url`, `section_map`, `require_approval`, `approver_ids`, `feedback_project_id`, `internal_image_hosts`.
- 403 for Members.
- 400 for invalid accent color or hosts.
- Enabling generates `widget_key` and `identity_secret` on first enable (US7 AS1).
- Changing `section_map` bumps the changelog version (R-10).

### `POST {workspace_base}/changelog/widget-key/regenerate/`
Admin only. Returns `{ "widget_key": "pcw_..." }`. Old key stops working immediately (FR-050).

### `GET {workspace_base}/changelog/identity-secret/`
Admin only (FR-054). Returns `{ "identity_secret": str }`. Marked `Cache-Control: no-store`.

### `POST {workspace_base}/changelog/identity-secret/regenerate/`
Admin only. Returns the new secret. Old tokens are invalid at once (FR-054).

### `GET|POST {workspace_base}/changelog/audiences/`, `PATCH|DELETE .../audiences/{audience_id}/`
Admin only (FR-059). Key is unique per workspace. A deleted audience is removed from all targets.

### `GET {workspace_base}/changelog/subscribers/`, `DELETE .../subscribers/{subscriber_id}/`
Admin only. Used to delete a reader's email on request (Assumptions).

### `GET {base}/instance/`
Returns `{ "releases_enabled": bool, "workspace_releases_enabled": bool }` (R-09). Used by the UI to hide the feature.

---

## CI routes under `/api/v1/` (API key)

Implemented in `apps/api/plane/api/urls/release.py` and `apps/api/plane/api/views/release.py`. They reuse the session endpoints above with `APIKeyAuthentication` and `ApiKeyRateThrottle` (rate `API_KEY_RATE_LIMIT`, default `60/minute`; exceeding it returns 429). Requests are recorded with `via_api_key` (FR-066). Same request and response shapes and the same error codes as the session routes.

| Method and path (`/api/v1/workspaces/{slug}/releases/...`) | Session equivalent |
|---|---|
| `GET`, `POST` `releases/` | list, create |
| `GET`, `PATCH` `releases/{release_id}/` | detail, patch |
| `POST` `releases/{release_id}/items/resolve/` | items resolve |
| `GET`, `POST` `releases/{release_id}/items/` | items list, add |
| `PATCH`, `DELETE` `releases/{release_id}/items/{issue_id}/` | item patch, remove |
| `POST` `releases/{release_id}/transitions/` | transitions |
| `POST` `releases/{release_id}/archive/` | archive |
| `GET` `releases/{release_id}/activity/` | activity |

Not exposed to CI keys: picker search, note edits, sections, editors, transfer, images, publish log, settings, subscribers and audiences. A Guest key gets 403 (US10 AS2).

## Error codes

| HTTP | `error_code` | When |
|------|--------------|------|
| 400 | `too_many_values` | More than 500 paste values or ids (includes `received`) |
| 400 | `note_too_long` | Note above 2,000 characters |
| 400 | `invalid_schedule` | Missing or invalid `publish_at` or `timezone`, or a publish time without a UTC offset |
| 400 | `comment_required` | `send_back` without a comment |
| 400 | `invalid_member` | Editor or owner target is not an active Member or Admin, or is already the owner (FR-004). Added |
| 400 | `invalid_section` | Unknown section key in reorder, or a key listed twice. Added |
| 400 | `invalid_request` | Body or query validation failed, including an unknown `action` or `status` filter. Added |
| 403 | `forbidden` | Role or ownership check failed |
| 404 | `not_found` | Release, item, section or editor missing, or feature off (FR-067) |
| 409 | `invalid_transition` | Action not allowed in current status. Includes `current_status`. Also used for archive of an archived release |
| 409 | `archived` | Edits to archived release |
| 409 | `published` | Item added or removed on a published release (FR-009). Added (T037) |
| 409 | `in_review` | Content change (items, notes, sections, images) while the release is in review. Send it back to edit. Added |
| 413 | `file_too_large` | Image above `RELEASE_IMAGE_MAX_BYTES`. Added |
| 415 | `unsupported_image_type` | Image type not accepted |
| 422 | `approval_required` | Major or minor publish without approval |
| 429 | (throttle response) | CI routes only: the per-API-key rate limit is exceeded. Added |
| 503 | `storage_unavailable` | The image could not be stored. Added |
