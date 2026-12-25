# Contract: App API (session) — `/api/`

Used by the web app (`apps/web`), the admin app and, for preview only, the Space app. Authentication is the existing session cookie (`BaseSessionAuthentication`, including its origin check on unsafe methods). All paths below are under `/api/workspaces/{slug}/` unless stated.

## Common behaviour

- **Feature off, caller not an active Member/Admin of the workspace (Guests included), or release not in this workspace** → `404 {"error": "The required object does not exist."}`. Never `403` for these cases.
- **Caller is a viewer but lacks the role for the action** → `403 {"error": "You don't have the required permissions."}`.
- **Action not allowed in the current state** → `409 {"error": "<code>", "detail": {...}}` with codes such as `not_eligible`, `approval_required`, `changelog_disabled`, `empty_release`, `unaccepted_drafts`, `content_changed`, `update_review_required`, `instant_mismatch`.
- Validation errors → `400` with field errors.
- Lists are paginated with the existing cursor paginator.
- Responses about a release never embed the issue serializer; see [Row payload](#row-payload).

## Permission matrix

Roles are resolved on every request (see [research.md §2](../research.md#2-roles-and-permission-enforcement)). "Viewer" = active workspace Member or Admin.

| Action | Viewer | Owner | Editor | Workspace admin | Approver |
|---|---|---|---|---|---|
| List / read releases, items, activity | ✔ | ✔ | ✔ | ✔ | ✔ |
| Create release | ✔ | | | ✔ | |
| Edit name, version, target date, intro, items, sections, notes, audiences | | ✔ | ✔ | ✔ | |
| Invite / remove editors, transfer ownership | | ✔ | | | |
| Reassign owner | | | | ✔ | |
| Submit, withdraw | | ✔ | ✔ | | |
| Approve, send back | | | | | ✔ — and never an owner (past or present) or the submitter |
| Publish, schedule, unschedule, update | | ✔ | ✔ | | |
| Archive | | ✔ | | ✔ | |
| Read publish log | | ✔ | ✔ | ✔ | |
| Changelog settings, approvers, audiences, credentials, subscribers | | | | ✔ | |
| Add a work item | only items the actor can view, and only with an editing role on the release |

## Releases

| Method | Path | Purpose |
|---|---|---|
| GET | `releases/` | List. Filters: `status` (multi), `project` (uuid, multi), `owner` (uuid, multi), `target_date_after`, `target_date_before`. Order: parsed version desc, then unparsed, each by target date. |
| POST | `releases/` | Create. Body: `name`, `version`, `target_date?`. → `201` release in `draft`, caller as owner. |
| GET | `releases/{release_id}/` | Detail (see below). |
| PATCH | `releases/{release_id}/` | `name`, `version`, `target_date`, `intro_html`, `audience_ids`. Version and audience changes go through the workflow rules; the response includes `status` so the client can show an approval reset. |
| POST | `releases/{release_id}/archive/` | → `archived`. |

Release detail:

```text
{
  "id", "name", "version",
  "version_parsed": {"major", "minor", "patch"} | null,
  "is_patch", "target_date", "status",
  "owner": {"id", "display_name", "avatar_url"},
  "editors": [{"id", "display_name", "avatar_url"}],
  "intro_html", "audience_ids": [],
  "submitted_by", "submitted_at", "approved_by", "approved_at", "review_comment",
  "publish_at", "publish_timezone", "published_at", "published_under_patch_exemption",
  "public_url": string | null,            # only once published
  "update_review",
  "content_digest",
  "counts": {"items", "unaccepted_drafts", "pending_updates", "failed_images"},
  "permissions": {"can_edit", "can_manage_people", "can_submit", "can_approve",
                  "can_publish", "can_archive", "approve_blocked_reason"},
  "requires_approval": bool                # as evaluated now for this release
}
```

`permissions` is a convenience for the interface; the server re-checks every action.

## People

| Method | Path | Purpose |
|---|---|---|
| POST | `releases/{release_id}/editors/` | Body: `user_id` (must be an active Member/Admin). Owner only. |
| DELETE | `releases/{release_id}/editors/{user_id}/` | Owner only. |
| POST | `releases/{release_id}/owner/` | Body: `user_id`. Owner (transfer) or workspace admin (reassign). Appends owner history. |

## Items

| Method | Path | Purpose |
|---|---|---|
| GET | `releases/{release_id}/items/` | Rows grouped by section, in order. |
| GET | `releases/{release_id}/work-item-search/?search=` | Picker. Searches only work items the caller can view; max 50 results; excludes items already in the release. |
| POST | `releases/{release_id}/items/` | Body: `issue_ids: [uuid]`, `acknowledge_visibility: true`. Ids the caller cannot view are reported as unresolved. |
| POST | `releases/{release_id}/items/paste/` | Body: `text` (≤ 500 entries), `acknowledge_visibility: true`. |
| PATCH | `releases/{release_id}/items/{item_id}/` | `section_id`, `sort_order`, `audience_ids`. |
| DELETE | `releases/{release_id}/items/{item_id}/` | Not allowed once published. |
| PATCH | `releases/{release_id}/items/{item_id}/note/` | Body: `release_note_html`. Writes the work item's Release note (and the pin, if pinned) and the work-item activity under the caller's name. Returns the row. |
| POST | `releases/{release_id}/items/accept-drafts/` | Body: `item_ids: [uuid]` or `all: true`. |
| POST | `releases/{release_id}/items/{item_id}/pending-update/` | Body: `action: "accept" | "ignore"`. |

Add / paste response (`200`):

```text
{
  "added": [row…],
  "already_present": ["WEB-12", …],
  "unresolved": ["BILL-97", "https://…", "NOPE-1"],     # caller's own input, one list, one wording
  "status": "draft"                                      # may have changed because of an approval reset
}
```

More than 500 entries → `400 {"error": "paste_limit_exceeded", "limit": 500}` and nothing is added.

### Row payload

The complete set of fields a release exposes about a work item (FR-008, FR-014):

```text
{
  "id", "entry_id", "section_id", "sort_order", "audience_ids": [],
  "identifier": "WEB-412",
  "title",
  "state": {"name", "group", "color"},
  "assignees": [{"id", "display_name", "avatar_url"}],
  "labels": [{"name", "color"}],
  "note_html",
  "note_source": "written" | "accepted_draft" | "draft_from_work_item",
  "pending_update": {"note_html"} | null,
  "can_open_work_item": bool               # whether the caller has project access; controls the link only
}
```

No description, comments, attachments, project id, dates, priority or custom properties.

## Sections

| Method | Path | Purpose |
|---|---|---|
| POST | `releases/{release_id}/sections/` | `title`, `intro_html?`. |
| PATCH | `releases/{release_id}/sections/{section_id}/` | `title`, `intro_html`, `sort_order`, `audience_ids`. |
| DELETE | `releases/{release_id}/sections/{section_id}/` | Items move to *Other*; `other` cannot be deleted. |

## Workflow

| Method | Path | Body | Result |
|---|---|---|---|
| POST | `releases/{release_id}/submit/` | `confirm_unaccepted_drafts?` | `in_review`; `409 unaccepted_drafts` with the item list if not confirmed |
| POST | `releases/{release_id}/withdraw/` | — | `draft` |
| POST | `releases/{release_id}/approve/` | `content_digest` | `approved`; `409 content_changed` on mismatch; `403` with `approve_blocked_reason` (`owner`, `former_owner`, `submitter`, `not_approver`) |
| POST | `releases/{release_id}/send-back/` | `comment` (required) | `draft` |
| POST | `releases/{release_id}/schedule/resolve/` | `local_datetime`, `timezone` | `{"instant", "utc_offset", "adjusted": "none" | "gap" | "fold"}`; no state change |
| POST | `releases/{release_id}/schedule/` | `local_datetime`, `timezone`, `expected_instant`, `confirm_unaccepted_drafts?` | `scheduled` |
| POST | `releases/{release_id}/unschedule/` | — | `approved` or `draft` |
| POST | `releases/{release_id}/publish/` | `confirm_unaccepted_drafts?` | `published` |
| POST | `releases/{release_id}/update/` | — | Refreshes the snapshot of a published release; `409 update_review_required` when a widening change awaits approval |
| POST | `releases/{release_id}/update-review/request/` | — | `update_review = in_review` |
| POST | `releases/{release_id}/update-review/approve/` | `content_digest` | `update_review = approved` (same exclusions as approve, plus the requester) |

## Activity, publish log, assets, preview

| Method | Path | Purpose |
|---|---|---|
| GET | `releases/{release_id}/activity/` | Activity feed. `?since_approval=true` returns only entries after `approved_at`, with old and new values (FR-027). |
| GET | `releases/{release_id}/publish-log/` | `[{"source", "status", "failure_reason", "attempted_at"}]`. Owner, editors, workspace admins. |
| POST | `releases/{release_id}/assets/` | Presigned upload for an image used in the release editor (`RELEASE_NOTE_IMAGE`); image types only, existing size limit. |
| GET | `releases/{release_id}/assets/{asset_id}/` | Redirect to the image. Serves only `RELEASE_NOTE_IMAGE` assets of this release and `ISSUE_RELEASE_NOTE` assets whose work item is currently in this release. |
| GET | `releases/{release_id}/preview/` | The release rendered through the snapshot builder and sanitiser exactly as it would publish (`as=anonymous` or `audience_ids=…`). `Cache-Control: private, no-store`. Used by the in-app page and widget preview (FR-041). |
| GET | `changelog-preview/` | Unpublished (`draft`, `in_review`, `approved`, `scheduled`) releases in preview form, for the Space page ribbon (FR-040). Viewer only; Guests and other workspaces' members get `404`. `Cache-Control: private, no-store`. |
| GET | `changelog-preview/{release_id}/` | One of the above. |

## Work items (existing endpoints, extended)

`release_note_html` is added as a readable and writable field on the existing work-item detail/update endpoints (app API and `/api/v1/`). Limits: stripped text ≤ 2,000 characters → otherwise `400`. Changes appear in the work item's activity with `field = "release_note"`. Presigned uploads accept the new entity type `ISSUE_RELEASE_NOTE` under the existing project asset endpoint.

## Changelog settings

All admin-only (`role == 20`); everyone else, including Members, gets `403` (or `404` when the feature is off).

| Method | Path | Purpose |
|---|---|---|
| GET | `changelog/settings/` | Settings without secrets, plus `public_url`, `feed_url`, `embed_snippet`, `subscriptions_available`, and read-only `internal_image_hosts` (self-managed only). |
| PATCH | `changelog/settings/` | `is_enabled`, `title`, `logo_asset_id`, `accent_color`, `back_link_url`, `section_map`, `require_approval`, `patch_skips_approval`, `feedback_project_id`. First enable generates the widget key and identity secret. |
| GET / PUT | `changelog/approvers/` | List / replace the approver list (`user_ids`; each must be an active Member). |
| GET / POST | `changelog/audiences/` | List / create (`key`, `name`). |
| PATCH / DELETE | `changelog/audiences/{audience_id}/` | Rename / remove. |
| POST | `changelog/widget-key/regenerate/` | New key; the old one stops working immediately. |
| GET | `changelog/identity-secret/` | Reveals the secret. `Cache-Control: no-store`. Access is audited. |
| POST | `changelog/identity-secret/regenerate/` | New secret, effective immediately. |
| GET | `changelog/subscribers/` | Addresses and status. |
| GET | `changelog/settings/activity/` | Settings audit trail. |

A lightweight, viewer-readable endpoint supports the editor without exposing settings:

| Method | Path | Purpose |
|---|---|---|
| GET | `changelog/editor-context/` | `{"is_enabled", "require_approval", "patch_skips_approval", "audiences": [{"id","key","name"}], "sections": […], "approvers": [{"id","display_name"}]}` — no key, secret, subscribers or branding internals. |

## Instance admin

Under `/api/instances/`, instance-admin session only (existing `InstanceAdminPermission`).

| Method | Path | Purpose |
|---|---|---|
| GET / PATCH | `releases/configuration/` | `enable_releases` (bool), `internal_image_hosts` (list of hostnames/CIDRs; `400` for loopback, link-local/metadata, unspecified, multicast; ignored and reported as unavailable when not self-managed). |
| PATCH | `releases/workspaces/{workspace_id}/` | `is_feature_enabled` — only meaningful when not self-managed. |

The instance payload already returned to the apps gains `is_releases_enabled` so the sidebar and routes can hide the feature.
