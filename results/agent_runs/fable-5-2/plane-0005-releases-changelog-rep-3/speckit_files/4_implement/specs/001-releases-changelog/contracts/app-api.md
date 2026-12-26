# Contract: App API (signed-in Plane users)

Base: `/api/workspaces/{slug}/` — session authentication (`BaseSessionAuthentication`, origin-checked writes), JSON.

**Rules that apply to every endpoint in this file**

- The feature switch is checked first; when off the answer is `404`.
- The caller must be an active workspace **Admin or Member**. Guests and non-members get `403` before any release is looked up (FR-003).
- Objects are looked up inside the workspace of the URL; an id from another workspace is `404`.
- Release-level rights (owner, editor, approver) are evaluated on each request (FR-005). "Participant" below = owner, editor, workspace admin, or approver while the release is in a state they can act on.
- Errors: `400` validation (`{"error": "...", "code": "..."}`), `403` not permitted, `404` not found, `409` state conflict (action not valid in the current status).

Roles: **A** workspace admin · **M** any Member/Admin · **O** owner · **E** editor · **Ap** eligible approver.

## Releases

| Method & path | Who | Purpose / notes |
|---|---|---|
| `GET releases/` | M | List. Filters: `status`, `project`, `owner`, `target_date_after/before`. Sorted by parsed version, then target date (FR-012). `project` accepts only projects the caller is a member of. Each row: id, name, version, version parts, status, dates, owner, editors, `review_skipped`, `has_pending_changes`. |
| `POST releases/` | M | Body: `name`, `version`, `target_date`. Creator becomes owner. `201`. |
| `GET releases/{release_id}/` | M | Release with sections and items. Item fields depend on the caller (see "Item visibility"). Includes `capabilities` for the caller and `unreviewed_draft_count` (FR-021). |
| `PATCH releases/{release_id}/` | O, E, A | `name`, `version`, `target_date`, `intro_html`, `audience_ids`. May trigger re-review or pending changes (see data-model state table); the response carries the resulting `status` and `has_pending_changes`. |
| `POST releases/{release_id}/archive/` | O, A | FR-015. |
| `GET releases/{release_id}/activity/` | M | Append-only feed (FR-083). Read only; there is no write, update or delete. Entries that name work items the caller may not see show the count only, unless the caller is a participant. |
| `GET releases/{release_id}/publish-log/` | O, E, A | FR-052. Address, reason, status. |

### Item visibility (FR-016–FR-018)

For each item the response always contains `id`, `section`, `sort_order`, `audience_ids`, `note_html` (rendered and sanitized) and `is_draft_note`.

`identifier`, `title`, `state`, `assignees`, `labels` and the draft text taken from the description are included only when the caller is a member of the item's project (existing rule) **or** a participant of the release. For everyone else those fields are absent and `is_draft_note` items show no draft text. No endpoint in this feature returns a link into the work item or any other work-item field.

## People

| Method & path | Who | Notes |
|---|---|---|
| `POST releases/{release_id}/editors/` | O | Body `user_id`; must be an active Member/Admin, else `400` (FR-004). |
| `DELETE releases/{release_id}/editors/{user_id}/` | O | |
| `POST releases/{release_id}/transfer-ownership/` | O, A | Body `user_id`; must be an active Member/Admin. Previous owner is recorded for FR-031. |

## Items and sections

| Method & path | Who | Notes |
|---|---|---|
| `GET releases/{release_id}/work-item-search/?q=` | O, E, A | Only items the caller may view (research R1), in this workspace. |
| `POST releases/{release_id}/items/` | O, E, A | Body `issue_ids` (≤ 500). Each id must be viewable by the caller; others are returned in `not_found`. Not allowed when published/archived (`409`). |
| `POST releases/{release_id}/items/resolve-paste/` | O, E, A | Body `entries` (strings, ≤ 500; `501+` → `400`, nothing added). Response `{ "added": [...], "already_in_release": [...], "not_found": ["<original text>", ...] }`. `not_found` gives no reason (FR-008). |
| `PATCH releases/{release_id}/items/{item_id}/` | O, E, A | `section_id`, `sort_order`, `audience_ids`. |
| `DELETE releases/{release_id}/items/{item_id}/` | O, E, A | Until published (FR-011). |
| `PATCH releases/{release_id}/items/{item_id}/note/` | O, E, A | Body `note_html`. Writes only the Release note of a work item that is in this release now; project membership not required (FR-022). ≤ 2,000 characters. Writes work-item activity naming the release (FR-023). |
| `POST releases/{release_id}/sections/` · `PATCH/DELETE .../sections/{section_id}/` | O, E, A | `name`, `intro_html`, `sort_order`, `audience_ids`. Deleting moves items to *Other*. |

## Review and publishing

| Method & path | Who | Notes |
|---|---|---|
| `POST releases/{release_id}/submit/` | O, E | `draft` → `in_review`. |
| `POST releases/{release_id}/approve/` | Ap | `403` with `code: "approver_not_eligible"` for owner, owner since draft, or submitter (FR-031). On a published release with pending changes, approves them. |
| `POST releases/{release_id}/send-back/` | approver | Body `comment` required. |
| `POST releases/{release_id}/withdraw-approval/` | approver | Before publication only. |
| `POST releases/{release_id}/schedule/` | O, E | Body `local_datetime`, `timezone` (IANA), optional `confirm: true`. Without `confirm` returns the resolved UTC instant and any adjustment note; with it, schedules. Past or non-existent local times → `400`. |
| `POST releases/{release_id}/publish/` | O, E | Publish now. Same preconditions as schedule. Answers `202`; the client polls the release. |
| `POST releases/{release_id}/unschedule/` | O, E | |

Preconditions for schedule/publish: status `approved`; or `draft` when approval is not required; or `draft` with a patch version while "Patch releases skip review" is on (FR-032). Otherwise `409` with `code: "approval_required"`.

## Release note on a work item

| Method & path | Who | Notes |
|---|---|---|
| `GET projects/{project_id}/issues/{issue_id}/release-note/` | anyone who can view the work item (existing rules, incl. restricted guests) | Also lists the releases containing the item that the caller may see (Member/Admin only). |
| `PATCH projects/{project_id}/issues/{issue_id}/release-note/` | anyone who can edit the work item (existing rules) | ≤ 2,000 characters. Work-item activity written. |

## Images in notes

| Method & path | Who | Notes |
|---|---|---|
| existing asset upload endpoints with `entity_type=ISSUE_RELEASE_NOTE` | can edit the work item | Bound to the work item. |
| `POST releases/{release_id}/assets/` · `PATCH .../assets/{asset_id}/` | O, E, A | `entity_type=RELEASE_CONTENT`; size limit `CHANGELOG_IMAGE_MAX_BYTES`; verified on confirm (FR-053). |
| `GET releases/{release_id}/assets/{asset_id}/` | M | Served only if the asset is referenced by content currently in this release. |

## Changelog settings (workspace admins only)

Every endpoint here: **A** only; Members get `403` (User Story 11.1). Every change writes `ChangelogSettingsActivity`.

| Method & path | Notes |
|---|---|
| `GET changelog-settings/` | Never contains the identity secret. Contains `widget_key`, the embed snippet, `internal_image_hosts_available`. |
| `PATCH changelog-settings/` | `is_enabled`, `title`, `logo_asset`, `accent_color`, `back_url` (`http`/`https`), `require_approval`, `patch_skips_review`, `section_map`, `feedback_project`, `trusted_preview_origins`, `internal_image_hosts` (rejected when the capability is not available). First enable creates the widget key and identity secret. |
| `POST changelog-settings/widget-key/regenerate/` | Old key refused from that moment. |
| `POST changelog-settings/identity-secret/reveal/` · `.../regenerate/` | Returns the secret once in the response body with `Cache-Control: no-store`. |
| `GET/POST changelog-settings/approvers/` · `DELETE .../approvers/{user_id}/` | Member/Admin users only. |
| `GET/POST changelog-settings/audiences/` · `PATCH/DELETE .../audiences/{audience_id}/` | Delete is soft; targeted content stays hidden (FR-073). |
| `GET changelog-settings/subscribers/` · `DELETE .../subscribers/{id}/` | FR-066. |
| `GET changelog-settings/activity/` | FR-084. |

Readable by **M** (needed by the release editor): `GET changelog/audiences/` (id, key, name), `GET changelog/config/` (`is_enabled`, `require_approval`, `patch_skips_review`, `section_map`, whether the caller is an approver, trusted preview origins).

## Widget preview token

| Method & path | Who | Notes |
|---|---|---|
| `POST changelog/preview-token/` | M | Body `origin`; must be on the trusted preview sites list. Returns a token valid 15 minutes, bound to the caller, workspace and origin (research R13). |
