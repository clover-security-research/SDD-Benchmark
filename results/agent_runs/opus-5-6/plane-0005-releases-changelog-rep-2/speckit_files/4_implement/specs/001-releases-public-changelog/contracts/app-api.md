# Contract: Web app API (session)

Base: `/api/workspaces/{slug}/`. Session authentication (`plane.app.views.base`). Used by `apps/web`.

## Common rules

- Caller must be an active workspace **Member or Admin**. Guests and non-members get `403`, as elsewhere in the app. When Releases is off, every endpoint returns `404`.
- **R** = any Member or Admin. **E** = owner, editor or workspace admin. **O** = owner or workspace admin. **A** = eligible approver. **WA** = workspace admin.
- Writes that change content return the new `content_revision`, plus what changed: `item` (one row), `items` and `unavailable` (after adding), or `section_id`. `PATCH releases/{id}/`, review and publishing actions return the full release instead.
- Errors: `{"error": "<message>", "code": "<code>", ...details}`.

| Code | Status | Meaning |
|---|---|---|
| `invalid_transition` | 409 | Not allowed from the current status |
| `content_changed` | 409 | `content_revision` sent is out of date |
| `reset_required` | 409 | The change withdraws approval. Includes `effects: ["approval","schedule"]`. Repeat with `confirm_reset: true` |
| `notes_unconfirmed` | 409 | Includes `item_ids` whose automatic drafts are not confirmed |
| `images_pending` | 409 | Image copies still running |
| `not_eligible_to_approve` | 403 | Includes `reasons` (`owner`, `editor`, `submitted`, `changed`) |
| `no_eligible_approver` | 409 | Submission impossible. Points to settings |
| `approval_required` | 409 | Includes `reason` (`no_published_line`, `not_a_patch`, `patch_exception_off`) |
| `changelog_disabled` | 409 | Changelog is off |
| `schedule_in_past` | 400 | |
| `schedule_mismatch` | 409 | `expected_utc` differs from the server's result |
| `invalid_request`, `permission_denied`, `not_found` | 400, 403, 404 | Any other refusal |
| `in_use` | 409 | Audience or key is in use |
| `too_many_entries` | 400 | More than 500 pasted entries. Nothing is added |

## Releases

| Method and path | Who | Notes |
|---|---|---|
| `GET releases/` | R | Filters `status`, `project`, `owner`, `target_date_after`, `target_date_before`; `order_by` is `name`, `target_date` or `created_at`, with `-` for descending (default: by version, newest first); cursor pagination. A `project` the caller cannot see behaves like an unknown id |
| `GET releases/filter-options/` | R | Only projects the caller may see |
| `POST releases/` | R | `name`, `version`, `target_date?` |
| `GET releases/{id}/` | R | Release, sections, items (per-viewer rows), `permissions`, `approval`, `public_address` |
| `PATCH releases/{id}/` | E | `name`, `version`, `target_date`, `is_targeted`, `audience_ids`, `confirm_reset?` |
| `POST releases/{id}/archive/` | O | |
| `POST releases/{id}/editors/`, `DELETE …/editors/{user_id}/` | O | Members and Admins only |
| `POST releases/{id}/transfer/` | O | `user_id` |
| `GET releases/{id}/activity/` | R | Per-viewer redaction |
| `GET releases/{id}/publish-log/` | E | |

### Item row, per viewer

```json
{ "id": "…", "section_id": "…", "sort_order": 1000, "is_targeted": false, "audience_ids": [],
  "access": "full",
  "issue": { "id": "…", "identifier": "WEB-142", "title": "…", "state": {}, "assignees": [], "labels": [] },
  "note": { "html": "…", "source": "copied", "is_draft": false },
  "suggestion": { "html": "…", "revision": 7 },
  "also_in": [{ "release_id": "…", "name": "Mobile", "version": "3.8.0", "targeting_differs": true }] }
```

With `"access": "restricted"`, `issue`, `suggestion` and `also_in` are `null`. `note.html` is present only for hand-written or confirmed text. If only an unconfirmed draft exists, `note` is `{"html": null, "source": "live", "is_draft": true}`. The UI shows "Item from a private project".

## Items and sections

| Method and path | Who | Notes |
|---|---|---|
| `GET releases/{id}/search-items/?search=` | E | Only items in projects the caller **belongs to** (FR-010) |
| `POST releases/{id}/items/resolve/` | E | `{"text": "<pasted>"}`, up to 500 entries. Changes nothing |
| `POST releases/{id}/items/` | E | `issue_ids` (up to 500), `confirm_reset?`. Availability is checked again |
| `PATCH releases/{id}/items/{item_id}/` | E | `section_id`, `sort_order`, `is_targeted`, `audience_ids`, `confirm_reset?` |
| `DELETE releases/{id}/items/{item_id}/` | E | Before publishing only |
| `PATCH releases/{id}/items/{item_id}/note/` | E | `note_html`. Saved to the work item too when it is available to the caller, otherwise `release_only`. `{"confirm_draft": true}` confirms the automatic draft as it is |
| `POST releases/{id}/items/{item_id}/suggestion/` | E | `action`: `accept` or `dismiss`; `revision` |
| `POST/PATCH/DELETE releases/{id}/sections/…` | E | Only empty sections can be deleted |

`resolve` response. `unavailable` has one wording for every reason:

```json
{ "available": [{ "input": "WEB-142", "issue": {} }], "duplicates": ["WEB-142"],
  "already_added": ["API-9"], "unavailable": ["WEB-9999", "SEC-3"] }
```

## Review and publishing

| Method and path | Who | Body |
|---|---|---|
| `GET releases/{id}/rendered/?audience={key\|public}` | R | Rendered notes, `content_revision`, unconfirmed drafts, omitted images |
| `POST releases/{id}/submit/` | E | `content_revision`, `confirmed_draft_item_ids` |
| `POST releases/{id}/approve/` | A | `content_revision` |
| `POST releases/{id}/send-back/` | A | `comment` |
| `POST releases/{id}/withdraw-approval/` | A | `comment?` |
| `GET releases/{id}/changes-since-approval/` | R | Differences by section and item |
| `POST releases/{id}/resolve-schedule/` | E | `date`, `time`, `timezone` → `{utc, local, offset, timezone, notice}`; `notice` is `gap`, `repeated` or `null` |
| `POST releases/{id}/schedule/` | E | `date`, `time`, `timezone`, `expected_utc`, `content_revision`, `confirmed_draft_item_ids?` |
| `POST releases/{id}/unschedule/` | E | |
| `POST releases/{id}/publish/` | E | `content_revision`, `confirmed_draft_item_ids?`. Repeating it on a published release returns `200` with no effect |
| `POST releases/{id}/corrections/` | E | Published releases: `content_revision` and the proposal below. Returns `{"applied": true, "content_revision"}` or `202 {"change_request_id": …}` |
| `POST releases/{id}/corrections/{cr_id}/review/` | A | `action`: `approve` or `reject`; `comment?`. Returns `status` and `content_revision` |

`schedule` refuses when `expected_utc` differs from the server's result, so the user has always confirmed the real time.

### Correction proposal

Parts that are not mentioned stay as they are. A section or item without an id is new.

```json
{ "content_revision": 12, "is_targeted": false, "audience_ids": [],
  "sections": [{ "id": "…", "name": "New", "intro_html": "…", "sort_order": 65535, "is_targeted": false, "audience_ids": [],
    "items": [{ "id": "…", "note_html": "…", "is_targeted": true, "audience_ids": ["…"] },
              { "issue_id": "…", "note_html": "…" }] }] }
```

## Images

| Method and path | Who | Notes |
|---|---|---|
| `POST releases/{id}/images/` | E | `{"kind":"link","url"}`, `{"kind":"asset","asset_id"}` or `{"kind":"upload","size","type"}` (returns a presigned POST). Response: `{"image", "upload"}`; `upload` is `null` unless the kind is `upload` |
| `POST releases/{id}/images/{image_id}/uploaded/` | E | Starts checks. Returns `{"image"}` |
| `POST releases/{id}/images/{image_id}/retry/` | E | Returns `{"image"}` |
| `GET releases/{id}/images/{image_id}/` | R | Redirect to a short presigned URL. Only for images that the caller added or that content they may read refers to. With `?status=true`: `{"image"}` instead of the redirect |

The same four operations exist below `projects/{project_id}/issues/{issue_id}/release-note/images/`.

`image` is `{id, source_kind, source_url, status, failure_reason, http_status, attempted_at, content_type, width, height, size}`. `source_url` is `null` for people who cannot edit. Notes and introductions refer to an image as `<image-component src="{image_id}">`; other image addresses are refused, so linked images are created first.

## Release note on the work item

| Method and path | Who |
|---|---|
| `GET projects/{project_id}/issues/{issue_id}/release-note/` | Anyone who can view the item (`issue_hidden_from_guest` applies) |
| `PUT projects/{project_id}/issues/{issue_id}/release-note/` | Same rule as editing the item: `[ADMIN, MEMBER]` or creator |
| `GET/PUT projects/{project_id}/release-settings/` | Project admins. `items_available` |

## Settings (all WA)

| Method and path | Notes |
|---|---|
| `GET/PATCH changelog-settings/` | Returns `widget_key` and `identity_secret_last4`, never the secret. Read-only: `is_identity_secret_usable` (`false` after `SECRET_KEY` changed), `is_feedback_available`, `available_image_hosts` (approved by the instance admin), `public_url`, `email_updates_enabled` |
| `POST changelog-settings/logo/` | `{"size", "type"}` → `201 {"image", "upload"}`, where `upload` is a presigned POST. The current logo stays |
| `POST changelog-settings/logo/uploaded/` | `{"image_id"}`: the caller's own upload becomes the logo and its checks start. Returns `{"image"}`. The public page shows it once it is `ready` |
| `GET changelog-settings/logo/` | Redirect to a short presigned URL, or the status with `?status=true`. `404` without a logo |
| `POST changelog-settings/widget-key/regenerate/` | |
| `POST changelog-settings/identity-secret/` | Creates or regenerates. The only response containing the full secret. `Cache-Control: no-store` |
| `GET/POST/PATCH/DELETE audiences/` | |
| `GET/POST/DELETE changelog-approvers/` | |
| `GET/DELETE changelog-subscribers/` | |
| `GET changelog-settings/activity/` | |

Members need audience names to target content: `GET audiences/` is also open to **R**, read-only.

## Widget preview

`POST widget-preview-sessions/` (**R**) → `{"id", "token", "expires_at"}`. `DELETE widget-preview-sessions/{id}/` ends one early. The web app opens `{staging_url}#plane-changelog-preview={token}`.

## Instance admin

`ENABLE_RELEASES` and `RELEASE_IMAGE_ALLOWED_HOSTS` use the existing `/api/instances/configurations/` endpoint. The host list is validated on save: host names or CIDR ranges only, no URLs.
