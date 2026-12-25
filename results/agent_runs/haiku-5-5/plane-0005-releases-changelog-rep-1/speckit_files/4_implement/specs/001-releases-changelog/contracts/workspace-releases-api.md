# Contract: Workspace Releases API (authenticated)

**Feature**: `001-releases-changelog` | **Surface**: authenticated app API (`apps/api/plane/app`), used by `apps/web`, and the public API for automation (FR-054)

**Base path (session auth, web app)**: `/api/workspaces/{workspace_slug}/releases/`
**Base path (API key, FR-054)**: the same resources under the existing public API prefix, using the workspace API key and the key user's permissions. Routing is confirmed in tasks; the payloads below are identical.

All endpoints return 404 when the `releases` flag is off (D1). Guests receive 403 (FR-011). Errors use `{ "error": "<code>", "message": "<text>" }`.

---

## Releases

### `GET /releases/`

List releases visible to the caller (Members and Admins; Guests are refused).

**Query**: `status` (repeatable), `project` (project id; releases containing an item from it), `owner` (user id), `target_from`, `target_to` (dates), `cursor`, `limit` (max 100).

**Order**: parsed version descending, then target date (FR-008). Unparsed versions sort after parsed ones by target date (D15).

**200**:
```json
{
  "results": [
    {
      "id": "uuid",
      "name": "Web",
      "version": "3.8.0",
      "version_parts": [3, 8, 0],
      "is_patch": false,
      "duplicate_version": false,
      "slug": "3-8-0",
      "status": "draft",
      "owner": { "id": "uuid", "display_name": "…" },
      "target_date": "2027-01-15",
      "publish_at": null,
      "publish_timezone": null,
      "item_count": 46,
      "updated_at": "2026-12-24T10:00:00Z"
    }
  ],
  "next_cursor": null
}
```

### `POST /releases/`

Create a release (FR-001). The creator becomes owner (FR-004). Status is `draft`.

**Request**:
```json
{ "name": "Web", "version": "3.8.0", "target_date": "2027-01-15" }
```

**Errors**: `422 version_too_long` (> 40 characters), `422 name_required`.

**201**: the release object above.

### `GET /releases/{id}/`

Full release: fields above, plus `editors`, `sections` (with items), `approval` (`approved_by`, `approved_at`), `submitted_by`, `published_at`, `snapshot_version`, `approval_required` (from settings) and `can` (capability flags for the caller: `edit`, `submit`, `approve`, `publish`, `schedule`, `archive`, `manage_editors`, `transfer_owner`).

### `PATCH /releases/{id}/`

Edit `name`, `version`, `target_date` (FR-009 allows edits at any time). For a `published` release, a name or version change refreshes the snapshot header only and sends no email (FR-009, US4 AC7).

**Errors**: `422 version_too_long`, `403 not_permitted`.

### `DELETE /releases/{id}/`

Allowed only for `draft` releases. Published releases are archived, not deleted (FR-010).

---

## Editors and ownership

| Method & path | Who | Effect |
|---|---|---|
| `POST /releases/{id}/editors/` `{ "user_id": "uuid" }` | owner | invite a Member or Admin as editor (FR-004) |
| `DELETE /releases/{id}/editors/{user_id}/` | owner | remove editor |
| `POST /releases/{id}/owner/` `{ "user_id": "uuid" }` | owner | transfer ownership to a Member or Admin (FR-004) |

Each change is written to `ReleaseActivity`.

---

## Items

### `GET /releases/{id}/items/`

Items grouped by section. Each item:

```json
{
  "issue_id": "uuid",
  "identifier": "WEB-1412",
  "title": "Add dark mode",
  "state": { "id": "uuid", "name": "Done", "group": "completed" },
  "assignees": [{ "id": "uuid", "display_name": "…" }],
  "labels": [{ "id": "uuid", "name": "feature" }],
  "section_key": "new",
  "position": 0,
  "note": { "html": "<p>…</p>", "updated_at": "2026-12-20T09:00:00Z", "is_draft": false },
  "draft": null,
  "audiences": []
}
```

When the work item has no Release note, `note` is `null` and `draft` is `{ "label": "Draft from work item", "html": "<p>…</p>" }` (FR-013, D7). The draft is not stored.

### `POST /releases/{id}/items/search-add/`

Add items chosen from the search picker (FR-005). Only items in projects where the caller is a `ProjectMember` are listed or addable.

**Request**: `{ "issue_ids": ["uuid", "…"] }`

### `POST /releases/{id}/items/paste/`

Add items from pasted identifiers or links (FR-006).

**Request**:
```json
{ "input": "WEB-1412\nhttps://app.plane.so/acme/browse/WEB-1413/\nWEB-9999" }
```

**Rules**:
- At most 500 entries. More than 500: `422 too_many_entries`, nothing added, message states the limit (US1 AC4).
- Identifiers resolve by `Project.identifier` + `Issue.sequence_id` within the workspace. Links resolve to the item they point to.
- An entry is added only if the caller can view that item. Otherwise it is reported as unresolved and its existence is not revealed (edge case).
- Valid entries are added even when others fail (FR-006).

**200**:
```json
{
  "added": [{ "identifier": "WEB-1412", "issue_id": "uuid" }],
  "already_present": [],
  "unresolved": [{ "input": "WEB-9999", "reason": "not_found" }]
}
```

### `DELETE /releases/{id}/items/{issue_id}/`

Remove an item before publish (FR-007). Recorded as `item_removed` with the identifier (FR-028). Refused for `published` and `archived` releases.

### `PATCH /releases/{id}/items/{issue_id}/`

Move to another section, set `position`, or change audience tags (FR-016, FR-047). Recorded as `section_changed` or `audience_changed`. Allowed in `draft`, `in_review`, `approved` and `scheduled`, without resetting approval (FR-021).

### `POST /releases/{id}/items/{issue_id}/note/`

Write or edit the item's Release note from the release editor, including for non-project members (FR-014).

**Request**: `{ "html": "<p>…</p>", "expected_updated_at": "2026-12-20T09:00:00Z" }`

**Rules**:
- The note is saved on the work item and appears in its activity (FR-014).
- `expected_updated_at` must equal the stored `release_note_updated_at`. Otherwise `409 note_conflict` with `{ "current": { "html": "…", "updated_at": "…", "updated_by": "…" } }` (edge case).
- More than 2,000 plain-text characters: `422 note_too_long` (FR-012).
- Recorded as `note_edited` in `ReleaseActivity` (FR-021).

### Sections

| Method & path | Effect |
|---|---|
| `GET /releases/{id}/sections/` | list sections with intro and audiences |
| `PATCH /releases/{id}/sections/{key}/` | change `intro`, `title` or `audiences` (FR-016, FR-047) |
| `POST /releases/{id}/sections/reorder/` `{ "keys": ["new", "fixed", …] }` | reorder (FR-016) |

Section intros are free text (max 500 characters).

---

## Review and publishing

### `POST /releases/{id}/submit/`

`draft` → `in_review` when approval is required and the release is not a patch (FR-019).

**Errors**: `409 invalid_transition`; `409 not_required` when approval is off (use publish directly).

### `POST /releases/{id}/approve/`

`in_review` → `approved`. Refused when the caller owns the release (FR-019). Records `approved_by` and `approved_at`.

**Errors**: `403 cannot_approve_own_release`, `403 not_an_approver`, `409 invalid_transition`.

### `POST /releases/{id}/send-back/`

`in_review` → `draft`. Body: `{ "comment": "…" }`, required. Recorded in the activity feed and visible to the owner (FR-019).

### `POST /releases/{id}/publish/`

Publish now (FR-022, FR-025). Permitted from `approved`, from `draft` for patch releases, or from `draft` when approval is off. Otherwise `409 requires_approval` with a message: submit and approve first (US3 AC7).

Refused with `422 no_items` or `422 no_text` when FR-027 applies, each with a message explaining what is missing.

**202**:
```json
{ "id": "uuid", "status": "published", "snapshot_version": 4, "published_at": "2026-12-24T10:00:00Z" }
```

Publishing runs in `publish_release` (D4). Images are copied before visibility; emails and `release.published` are enqueued after commit.

### `POST /releases/{id}/schedule/`

**Request**: `{ "publish_at": "2027-01-15T09:00:00+01:00", "timezone": "Europe/Berlin" }`

Permitted from `approved`, or from `draft` for patch releases or when approval is off (FR-022). Status becomes `scheduled` (US3 AC8).

**Errors**: `422 publish_at_required`, `409 invalid_transition`.

### `POST /releases/{id}/unschedule/`

`scheduled` → `approved`, or `draft` for a patch release (FR-024).

### `POST /releases/{id}/archive/`

`published` → `archived` (FR-010). Public pages and the feed drop the release immediately on the next request (D9).

---

## Activity and publish log

| Method & path | Returns |
|---|---|
| `GET /releases/{id}/activity/` | `ReleaseActivity` entries, newest first, with actor and time (FR-028, SC-011) |
| `GET /releases/{id}/publish-log/` | failed image copies: `image_url`, `status_code`, `body_excerpt` (first 200 bytes), `error` (FR-029, US9 AC6) |

---

## Workspace changelog settings (Admin only)

Base: `/api/workspaces/{workspace_slug}/changelog/settings/`

| Method & path | Notes |
|---|---|
| `GET /` | Returns settings. Never returns `widget_identity_secret`. Non-admins receive 403 (FR-048). |
| `PATCH /` | `is_enabled`, `title`, `logo`, `accent_color`, `back_link_url`, `section_map`, `approval_required`, `approvers`, `feedback_project`, `internal_image_hosts` (FR-049) |
| `POST /widget/regenerate-key/` | Replaces `widget_key` and `widget_identity_secret` at once. Returns the new key and the secret, shown once. The old key is refused immediately (FR-040). |
| `GET /widget/snippet/` | `{ "snippet": "<script …>" }` containing the widget script location, workspace identifier and `widget_key` (FR-039) |
| `GET/POST /audiences/`, `PATCH/DELETE /audiences/{key}/` | keys unique per workspace (FR-046) |

`section_map` example: `{ "feature": "new", "improvement": "improved", "bug": "fixed" }`; unmapped labels go to `other` (FR-015).

---

## Notes outside a release

| Method & path | Who | Effect |
|---|---|---|
| `GET /projects/{project_id}/issues/{issue_id}/release-note/` | anyone who can view the work item | note, `updated_at`, draft (FR-013) |
| `PUT /projects/{project_id}/issues/{issue_id}/release-note/` | anyone who can edit the work item (FR-012) | writes `release_note_html`; same 409 and 422 rules as above |

Shown in the work item detail and peek views below the description (FR-012).

---

## Notes on errors and idempotency

- `publish`, `schedule`, `approve` and `submit` are idempotent by status: repeating a call that has already produced the target status returns `200` with the current release and does not write a second activity entry.
- Publish is additionally guarded by the row lock and `snapshot_version` (D4, FR-026).
