# Contract: Web App API

Session-authenticated, under `/api/workspaces/{slug}/`. Used by `apps/web`. URL names and code follow `plane/app/urls` and `plane/app/views`.

**Common rules**

- Guests, non-members and disabled workspaces: the feature-flag check returns 404 before any other check; Guests get 403.
- Every write re-checks the current workspace and release role under the release lock.
- Fields not listed as writable are ignored, `status` in particular.
- Errors: `{"error": "<message>", "code": "<code>"}`.
- Codes besides those named at an endpoint: `invalid_input` (400), `too_many_images` (400), `not_allowed` (403), `not_found` (404), `invalid_status`, `empty_release`, `items_flagged` (with `item_ids`), `audience_in_use` and `section_not_empty` (409), `encryption_failed` (500). On the public API: `invalid_preview_code` (403) and `link_expired` (410).

| Code | Status | Meaning |
|---|---|---|
| `not_allowed` | 403 | Role does not permit this |
| `invalid_status` | 409 | Transition not allowed from the current status |
| `confirmation_required` | 409 | Includes `consequences`; repeat with `"confirm": true` |
| `content_changed` | 409 | Hash differs; includes the current content and hash |
| `drafts_pending` | 409 | Includes `item_ids` still using a generated draft |
| `images_pending` / `images_failed` | 409 | The second accepts `"confirm": true` |
| `approval_required` | 409 | Includes `reason`, e.g. no published release in the same line |
| `would_widen` | 409 | Change not allowed after publishing |
| `changelog_disabled` | 409 | |

## Releases

| Method and path | Who | Notes |
|---|---|---|
| `GET releases/` | Member | Filters `status`, `project`, `owner`, `target_date_after`, `target_date_before`; cursor pagination. A project the viewer cannot access gives the same empty result as an unknown one. `item_count` counts visible items only. |
| `POST releases/` | Member | `name`, `version`, `target_date` |
| `GET releases/{id}/` | Member | See shape below |
| `PATCH releases/{id}/` | Release editors* | `name`, `version`, `target_date`, `intro_html`, `audiences`, `confirm`. On a published release, name and version take effect at once. |
| `POST releases/{id}/transfer/` | Owner, admin | `user_id` |
| `GET`, `POST releases/{id}/editors/`, `DELETE …/editors/{user_id}/` | Read: Member. Write: owner | |
| `POST releases/{id}/archive/`, `…/restore/` | Owner, admin | |

\* Owner, editors and workspace admins.

```json
{
  "id": "uuid", "name": "Web", "version": "3.8.0", "status": "draft",
  "owner_id": "uuid", "editor_ids": ["uuid"], "target_date": "2027-03-22",
  "scheduled_at": null, "scheduled_timezone": null, "scheduled_offset": null,
  "held_reason": null, "audiences": [], "intro_html": "",
  "sections": [{ "id": "uuid", "name": "New", "intro_html": "", "audiences": [], "sort_order": 1 }],
  "items": [],
  "hidden_item_count": 3,
  "content_hash": "sha256",
  "has_unpublished_changes": false,
  "public_url": null, "preview_url": "https://…/changelog/3-8-0/?preview=uuid",
  "permissions": { "edit": true, "submit": true, "approve": false, "publish": true, "archive": true }
}
```

For viewers outside the release team, `items` holds only what FR-015 allows, `content_hash` is omitted, and an intro of an unpublished release is still shown.

## Items and notes

| Method and path | Who | Notes |
|---|---|---|
| `GET releases/{id}/item-search/?search=` | Release editors | Projects the person belongs to, with existing guest rules |
| `POST releases/{id}/items/resolve/` | Release editors | `{"lines": [...]}`, at most 500; adds nothing |
| `POST releases/{id}/items/` | Release editors | `{"issue_ids": [...], "confirm": false}`; FR-010 is applied again to each id |
| `PATCH releases/{id}/items/{item_id}/` | Release editors | `section_id`, `sort_order`, `audiences`, `keep_without_source`, `is_hidden`, `confirm` |
| `DELETE releases/{id}/items/{item_id}/` | Release editors | Not after publishing |
| `PUT releases/{id}/items/{item_id}/note/` | Release editors | `{"release_note_html": "…"}`; saves to the work item and to held text |
| `POST releases/{id}/items/accept-drafts/` | Release editors | `{"drafts": [{"item_id", "hash"}]}`; the hash proves the draft was displayed |
| `POST releases/{id}/items/{item_id}/source-note/` | Release editors | `{"action": "accept" \| "ignore", "hash": "…"}` |

Resolve response. Every unresolved line has the same reason, whatever the cause:

```json
{
  "resolved": [{ "issue_id": "uuid", "identifier": "WEB-12", "name": "…", "from_secret_project": true }],
  "unresolved": [{ "line": "SEC-9", "reason": "not_found_or_unavailable" }],
  "duplicate_count": 2,
  "already_added_count": 1
}
```

`items/` returns `added` and `unavailable_ids` in the same style. More than 500 lines returns 400 and adds nothing.

An item has: `id`, `issue_id`, `identifier`, `name`, `state`, `assignees`, `labels`, `section_id`, `sort_order`, `audiences`, `visible_to` (plain description of who will see it), `note_html`, `note_origin` (`release_note`, `held`, `draft`), `source_note` (when new text is available), `flag` (`deleted`, `archived` or null) and `images`. Nothing else about the work item is returned.

## Sections, images, preview

| Method and path | Who |
|---|---|
| `POST releases/{id}/sections/`, `PATCH`, `DELETE …/sections/{section_id}/` | Release editors |
| `POST releases/{id}/images/` (presigned upload), `POST …/images/{image_id}/uploaded/`, `POST …/images/{image_id}/retry/` | Release editors |
| `GET releases/{id}/images/` (publish log with address, status and reason) | Release team |
| `GET releases/{id}/images/{image_id}/` (redirect, 30 s) | Per FR-015 |
| `GET releases/{id}/content/` (rendered content with audiences, hash, image problems) | Release team |
| `GET releases/{id}/changes/` (approved or published content next to current) | Release team |
| `GET`, `POST releases/{id}/preview-codes/`, `DELETE …/preview-codes/{code_id}/` | Release team; the code is returned once |
| `GET releases/{id}/activity/` | Member, filtered per FR-015 |

Saving a note or intro returns its `images` with their status. The editor polls the images endpoint while any is `pending`.

## Lifecycle

All are `POST releases/{id}/<action>/`.

| Action | Who | Body |
|---|---|---|
| `submit` | Owner, editor | |
| `approve` | Eligible approver | `content_hash` |
| `send-back` | Eligible approver | `comment` (required) |
| `withdraw-approval` | Approver | `comment` (required) |
| `schedule` | Owner, editor | `date`, `time`, `timezone`, `content_hash`, `confirm` |
| `unschedule` | Owner, editor | |
| `publish` | Owner, editor | `content_hash`, `confirm` |
| `update-published` | Owner, editor | `content_hash`, `confirm` |

A second `publish` of a published release returns 200 with the current state and does nothing. `schedule` returns 400 for a past time or one skipped by daylight saving.

## Settings (workspace admins only)

| Method and path | Notes |
|---|---|
| `GET`, `PATCH changelog-settings/` | Secrets are never returned; `has_identity_secret` is. Includes the snippet and `internal_image_hosts_available`. |
| `POST changelog-settings/widget-key/` | Regenerates; returns the new key |
| `POST changelog-settings/identity-secret/` | Returns the secret once |
| `GET`, `PUT changelog-settings/approvers/` | |
| `GET`, `POST changelog-settings/audiences/`, `PATCH`, `DELETE …/audiences/{id}/` | `key` cannot be changed; 409 when in use |
| `GET changelog-settings/subscribers/`, `DELETE …/subscribers/{id}/` | |
| `GET changelog-settings/activity/` | |
| `GET changelog-audiences/` | Members; `id`, `key`, `name` only, needed by the editor |

## Changes to existing endpoints

- Work-item detail and `PATCH`: `release_note_html`, sanitized, 400 above 2,000 visible characters. Not included in lists.
- Project `PATCH`: `allow_in_releases` is accepted only from a project admin; otherwise 403 for the request.
- Webhooks: `release` boolean in create, update, list and detail.
- Notifications: rows with `entity_name="release"` and `data.release`.
- Instance configuration: `ENABLE_RELEASES`, `RELEASE_IMAGE_PERMITTED_INTERNAL_HOSTS`. `GET /api/instances/` adds `is_releases_enabled`.
