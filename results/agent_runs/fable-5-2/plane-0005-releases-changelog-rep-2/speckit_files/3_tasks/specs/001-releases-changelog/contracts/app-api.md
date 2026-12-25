# Contract: App API (signed-in workspace members)

Base: `/api/workspaces/{slug}/` · Authentication: existing session cookie (`BaseSessionAuthentication`, with its origin check) · Format: JSON.

**Applies to every endpoint here**

- If the `releases` feature is off for the instance or workspace → `404`.
- The caller must be an active workspace **Member or Admin**. Guests and non-members → `403` with the standard `{"error": "You don't have the required permissions."}`.
- A release id that does not exist in this workspace → `404`.
- Rules are evaluated by `plane/utils/releases/` and are the same ones the token API uses ([external-api.md](./external-api.md)).

Roles used below: **owner**, **editor**, **admin** (workspace admin), **approver** (admin or listed Member), **member** (any workspace Member or Admin).

## Releases

| Method & path | Who | Purpose | Notes |
|---|---|---|---|
| `GET releases/` | member | List | Query: `status`, `project`, `owner`, `target_date_after`, `target_date_before`, cursor pagination. Sorted by parsed version (desc, unparsed last), then target date. Archived excluded unless `status=archived`. |
| `POST releases/` | member | Create | Body: `name`, `version`, `target_date?`. Caller becomes owner. `201`. `400 {"code": "ADDRESS_TAKEN"}` if the version's address is in use. |
| `GET releases/{id}/` | member | Detail | Includes `permissions` for the caller (`can_edit`, `can_submit`, `can_approve`, `can_publish`, `can_archive`) and `edited_since_approval`. `publish_log` is present only for owner, editors, admin. |
| `PATCH releases/{id}/` | owner, editor, admin | Edit | Fields: `name`, `version`, `target_date`, `intro_html`, `audience_keys`. May change status as described in data-model (FR-027, FR-029); the response returns the resulting status. |
| `POST releases/{id}/archive/` | owner, admin | Archive | |
| `GET releases/{id}/activity/` | member | Activity feed | Paginated. |

**Release object**

```json
{
  "id": "uuid", "name": "Web", "version": "3.8.0",
  "version_parsed": {"major": 3, "minor": 8, "patch": 0},
  "is_patch": false, "slug": "3-8-0", "status": "draft",
  "target_date": "2027-01-20", "owner": "user-uuid", "editors": ["user-uuid"],
  "publish_at": null, "publish_timezone": null, "published_at": null,
  "review": {"route": null, "submitted_by": null, "approved_by": null,
             "approved_at": null, "comment": "", "edited_since_approval": false},
  "audience_keys": [], "pending_audience_change": null,
  "item_count": 46, "public_url": null,
  "permissions": {"can_edit": true, "can_submit": true, "can_approve": false,
                  "can_publish": false, "can_archive": true}
}
```

`public_url` is set only when the release is published and has public content.

## People

| Method & path | Who | Purpose | Notes |
|---|---|---|---|
| `POST releases/{id}/editors/` | owner, admin | Add editor | Body: `member_id`. Target must be an active Member or Admin, else `400 {"code": "NOT_ELIGIBLE"}`. |
| `DELETE releases/{id}/editors/{member_id}/` | owner, admin | Remove editor | |
| `POST releases/{id}/owner/` | owner, admin | Transfer ownership | Body: `member_id`. Same eligibility rule. |

## Items and notes

| Method & path | Who | Purpose | Notes |
|---|---|---|---|
| `GET releases/{id}/items/` | member | List rows | Row fields depend on the caller (below). |
| `GET releases/{id}/items/search/?q=` | owner, editor, admin | Picker | Searches only work items the **caller** may add. |
| `POST releases/{id}/items/` | owner, editor, admin | Add by id | Body: `issue_ids` (≤ 500). Each must be addable by the caller. |
| `POST releases/{id}/items/paste/` | owner, editor, admin | Add by pasted text | Body: `text`. |
| `PATCH releases/{id}/items/{item_id}/` | owner, editor, admin | Move, reorder, target | Body: `section_id`, `sort_order`, `audience_keys`. |
| `DELETE releases/{id}/items/{item_id}/` | owner, editor, admin | Remove | `400 {"code": "ITEMS_FIXED"}` once published. |
| `PUT releases/{id}/items/{item_id}/note/` | owner, editor, admin | Edit the work item's Release note | Body: `note_html`. Writes only the Release note; recorded in the work item's activity with the caller as actor. Works whether or not the caller is in the item's project. |
| `POST/PATCH/DELETE releases/{id}/sections/[{section_id}/]` | owner, editor, admin | Manage sections | `name`, `intro_html`, `sort_order`, `audience_keys`. |

**Add / paste response** — the same shape for both, and the only information returned:

```json
{ "added": ["release-item-uuid"], "not_added": ["WEB-9999", "https://…", "SEC-12"] }
```

- `not_added` echoes the caller's own input. It never says why and never includes anything about the work item. Entries that do not exist, entries in projects the caller cannot add from, entries from other workspaces and malformed entries are indistinguishable.
- More than 500 distinct entries → `400 {"code": "TOO_MANY_ENTRIES", "limit": 500}` and nothing is added.
- Adding to or removing from an approved or scheduled release may return it to review; the response includes `"release_status"`.

**Item row**

| Caller | Fields |
|---|---|
| owner, editor, admin, or a member with access to the item's project | `id`, `issue_id`, `identifier`, `title`, `state {name, group, color}`, `assignees [{id, display_name, avatar_url}]`, `labels [{name, color}]`, `note_html`, `note_is_draft`, `section_id`, `sort_order`, `audience_keys`, `can_open_work_item` |
| any other member | `id`, `identifier`, `note_html`, `note_is_draft`, `section_id`, `sort_order` |

No other work-item field is ever returned by these endpoints.

## Review and publishing

| Method & path | Who | Result | Refusals |
|---|---|---|---|
| `POST releases/{id}/submit/` | owner, editor | `in_review` | `409 INVALID_STATE` |
| `POST releases/{id}/approve/` | approver | `approved`; or applies a pending audience change on a published release | `403 {"code": "SELF_APPROVAL"}` when blocked by FR-024 |
| `POST releases/{id}/send-back/` | approver | `draft` | Body: `comment` (required) |
| `POST releases/{id}/withdraw-approval/` | approver | `in_review` | |
| `GET releases/{id}/publish-check/` | owner, editor, admin | Starts or returns the pre-publish check | Returns `{status: "running"\|"done", images: [{url, ok, reason?}], warnings: [...]}` |
| `POST releases/{id}/publish/` | owner, editor | `published` | `403 {"code": "APPROVAL_REQUIRED"}` |
| `POST releases/{id}/schedule/` | owner, editor | `scheduled` | Body: `local_datetime` (`YYYY-MM-DDTHH:MM`), `timezone` (IANA). `400 SCHEDULE_IN_PAST`, `400 INVALID_TIMEZONE`, `400 NONEXISTENT_LOCAL_TIME`, `403 APPROVAL_REQUIRED` |
| `POST releases/{id}/unschedule/` | owner, editor | `approved` or `draft` | |

Publishing twice is safe: the second call returns the already-published release.

Workspace admins acting as editors are still subject to the approval rules.

## Work-item Release note

| Method & path | Who | Notes |
|---|---|---|
| `GET projects/{project_id}/issues/{issue_id}/release-note/` | anyone who can view the work item | `{note_html, updated_at, updated_by}` |
| `PUT projects/{project_id}/issues/{issue_id}/release-note/` | anyone who can edit the work item | Body: `note_html`. `400 {"code": "NOTE_TOO_LONG", "limit": 2000}`. |

Existing guest-visibility rules for work items apply unchanged.

## Images for notes

Uploads use the existing workspace asset flow (`/api/assets/v2/workspaces/{slug}/`) with entity type `RELEASE_NOTE_IMAGE` and an `entity_identifier` of the work-item id or release id. The existing binding check is extended so the caller must be able to edit that work item's note or that release.

## Changelog settings (workspace admins only)

Every endpoint in this section returns `403` to non-admins, including Members.

| Method & path | Purpose | Notes |
|---|---|---|
| `GET changelog/settings/` | Read settings | Includes `widget_key`, `embed_snippet`, `public_url`, `feed_url`. Does **not** include the identity signing secret. |
| `PATCH changelog/settings/` | Update | `is_enabled`, `title`, `logo_asset`, `accent_color`, `back_link_url`, `back_link_label`, `require_approval`, `patch_skips_review`, `section_map`, `feedback_project`. `400` for a non-`http(s)` link, bad color, or a feedback project without Intake. |
| `POST changelog/settings/widget-key/regenerate/` | New widget key | Old key stops working at once. |
| `GET changelog/settings/identity-secret/` | Reveal the identity signing secret | `Cache-Control: no-store`. |
| `POST changelog/settings/identity-secret/regenerate/` | New secret | Returns the new secret once. Tokens signed with the old one stop verifying. |
| `GET/POST changelog/approvers/`, `DELETE changelog/approvers/{member_id}/` | Manage approvers | Target must be an active Member. |
| `GET/POST changelog/audiences/`, `PATCH/DELETE changelog/audiences/{id}/` | Manage audiences | `DELETE` returns `{"in_use": n}` as a warning; targeted content stays hidden. |
| `GET changelog/subscribers/` | List subscribers | Paginated. |
| `DELETE changelog/subscribers/{id}/` | Remove a subscriber | For data-removal requests. |
| `GET changelog/settings/activity/` | Settings audit trail | |
| `GET changelog/stats/` | Adoption, quality and reach figures | |

## Widget preview token

| Method & path | Who | Notes |
|---|---|---|
| `POST changelog/widget-preview/` | member | Returns `{token, expires_at}` valid 15 minutes, bound to the caller and workspace. See [public-api.md](./public-api.md). |

## Workspace feature exposure

The existing workspace payload gains `releases_enabled: boolean`, and the instance configuration payload gains `is_releases_enabled`, so the web app can hide navigation when the feature is off.
