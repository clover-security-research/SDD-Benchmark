# Contract: In-app API (web app, session auth)

Base: `/api/workspaces/{slug}/` — `apps/api/plane/app/urls/release.py`, views in `apps/api/plane/app/views/release/`.
Auth: Plane session cookie (`BaseSessionAuthentication`). All endpoints require the `releases` feature (R16) and workspace role ≥ Member; Guests and non-members get `404`.
Errors use the existing shape `{"error": "<message>", "code": "<CODE>"}`. Pagination uses the existing cursor paginator (`per_page`, `cursor`).

Roles used below: **O** owner, **E** editor, **A** workspace admin, **M** any workspace member/admin, **R** approver (admins + listed approvers) that is not O/E of the release.

## Releases

| Method & path | Who | Body / query | Success | Notable errors |
|---|---|---|---|---|
| `GET releases/` | M | query: `status` (multi), `project_id` (multi), `owner_id` (multi), `target_date_after`, `target_date_before`, `cursor`, `per_page` | `200` list of `Release` ordered as in research R2 | — |
| `POST releases/` | M | `{name, version, target_date?}` | `201 Release` (status `draft`, owner = caller) | `400 VERSION_TOO_LONG`, `409 VERSION_SLUG_TAKEN`, `400 VERSION_SLUG_RESERVED` |
| `GET releases/{id}/` | M | — | `200 ReleaseDetail` | — |
| `PATCH releases/{id}/` | O, E, A | `{name?, version?, target_date?, intro_html?, intro_json?, audience_ids?}` | `200 ReleaseDetail` | version change may auto-unschedule (`auto_unscheduled: true` in body) |
| `POST releases/{id}/archive/` | O, A | — | `200` | — |
| `POST releases/{id}/transfer-ownership/` | O, A | `{member_id}` | `200` | `400 NOT_WORKSPACE_MEMBER` (Guests refused) |
| `GET releases/{id}/activity/` | M | `cursor` | `200 [ReleaseActivity]` | — |
| `GET releases/{id}/publish-logs/` | O, E, A, R | — | `200 [ReleasePublishLog]` | — |
| `GET releases/{id}/approval-diff/` | M | — | `200 {changed: bool, sections: [...], entries: [...]}` (R14) | — |

`Release` (list item):

```json
{
  "id": "uuid", "name": "Web", "version": "3.8.0",
  "parsed_version": {"major": 3, "minor": 8, "patch": 0} ,
  "version_slug": "3.8.0", "is_patch": false,
  "status": "draft", "target_date": "2027-03-22",
  "owner_id": "uuid", "editor_ids": ["uuid"],
  "item_count": 46, "project_ids": ["uuid"],
  "publish_at": null, "schedule_timezone": null, "published_at": null,
  "changed_since_approval": false, "published_without_approval": false,
  "audience_ids": [], "created_at": "…", "updated_at": "…"
}
```

`ReleaseDetail` adds: `intro_html`, `intro_json`, `approved_by_id`, `approved_at`, `can` (`{edit, submit, approve, send_back, publish, schedule, unschedule, archive}` booleans computed by the workflow service for the caller), `may_skip_review`, `sections` (`ReleaseSection[]`), `live_snapshot_revision`.

## Editors

| Method & path | Who | Body | Success | Errors |
|---|---|---|---|---|
| `GET releases/{id}/editors/` | M | — | `200 [{id, member_id}]` | — |
| `POST releases/{id}/editors/` | O, A | `{member_id}` | `201` | `400 NOT_WORKSPACE_MEMBER` (Guest or non-member) |
| `DELETE releases/{id}/editors/{editor_id}/` | O, A | — | `204` | — |

## Items

| Method & path | Who | Body / query | Success | Errors |
|---|---|---|---|---|
| `GET releases/{id}/items/` | M | `section_id?`, `cursor` | `200 [ReleaseItem]` | — |
| `GET releases/{id}/item-search/` | O, E, A | `q`, `project_id?` | `200 [{id, project_id, identifier, name}]` — only projects the caller is a member of, honoring guest visibility (FR-004) | — |
| `POST releases/{id}/items/` | O, E, A | `{issue_ids: [uuid, …]}` (≤ 500) | `200 {added: [ReleaseItem], already_present: [issue_id], unresolved: [issue_id]}` | `400 TOO_MANY_ENTRIES` |
| `POST releases/{id}/items/paste/` | O, E, A | `{entries: ["WEB-1412", "https://…/browse/API-388/", …]}` (≤ 500) | `200 {added: [...], already_present: [...], unresolved: [{"entry": "BILL-97", "reason": "not_found_or_not_accessible"}]}` | `400 TOO_MANY_ENTRIES` (nothing added) |
| `PATCH releases/{id}/items/{item_id}/` | O, E, A | `{section_id?, sort_order?, audience_ids?}` | `200 ReleaseItem` (sets `section_locked` on section change) | — |
| `DELETE releases/{id}/items/{item_id}/` | O, E, A | — | `204` | `409 RELEASE_PUBLISHED` |
| `PATCH releases/{id}/items/{item_id}/note/` | O, E, A | `{release_note_html, release_note_json?}` | `200 {release_note_html, release_note_stripped}` — writes only the Release note; issue activity with caller as actor (FR-013) | `400 RELEASE_NOTE_TOO_LONG` |

Paste/ID resolution never distinguishes "does not exist" from "not accessible": both produce `reason: "not_found_or_not_accessible"` with identical timing characteristics (one batched query, no early exit).

`ReleaseItem`:

```json
{
  "id": "uuid", "issue_id": "uuid", "section_id": "uuid|null", "sort_order": 65535,
  "audience_ids": [], "available": true, "limited": true,
  "identifier": "API-388", "name": "Rate limit headers",
  "state": {"name": "Done", "group": "completed", "color": "#26b5ce"},
  "assignees": [{"display_name": "…", "avatar_url": "…"}],
  "labels": [{"name": "improvement", "color": "#…"}],
  "release_note_html": "", "draft_html": "<p><strong>Rate limit headers</strong></p><p>…</p>",
  "is_draft": true
}
```

`limited: true` when the caller is not a member of the item's project — then exactly the fields above are returned (FR-012/FR-013); otherwise `project_id` and `sequence_id` are added.

## Sections

| Method & path | Who | Body | Success |
|---|---|---|---|
| `GET releases/{id}/sections/` | M | — | `200 [ReleaseSection]` |
| `POST releases/{id}/sections/` | O, E, A | `{name, intro_html?, sort_order?, audience_ids?}` | `201` |
| `PATCH releases/{id}/sections/{section_id}/` | O, E, A | same fields | `200` |
| `DELETE releases/{id}/sections/{section_id}/` | O, E, A | — | `204` (items move to Other) |

## Workflow actions

All return `200 ReleaseDetail` or `409 {"code": "TRANSITION_NOT_ALLOWED", "error": "…"}` / `403 {"code": "SELF_REVIEW_NOT_ALLOWED"}`.

| Method & path | Who | Body | Effect |
|---|---|---|---|
| `POST releases/{id}/submit/` | O, E | — | `draft → in_review` |
| `POST releases/{id}/approve/` | R | — | `in_review → approved` |
| `POST releases/{id}/send-back/` | R | `{comment}` (required, 1–2,000 chars) | `in_review → draft` |
| `POST releases/{id}/publish/` | O, E | — | publish now (exactly once, R4); `409 APPROVAL_REQUIRED` if not allowed |
| `POST releases/{id}/schedule/` | O, E | `{local_datetime: "2027-03-22T09:00", timezone: "Europe/Oslo", fold?: 0\|1}` | `→ scheduled`; `400 SCHEDULE_TIME_IN_PAST` / `SCHEDULE_TIME_NONEXISTENT` / `SCHEDULE_TIME_AMBIGUOUS` (`options`) |
| `POST releases/{id}/unschedule/` | O, E | — | `scheduled → approved` or `draft` |

## Assets for release intros

Uses the existing asset upload flow (`apps/api/plane/app/views/asset/v2.py`, presigned POST) with `entity_type = RELEASE_DESCRIPTION` and `entity_identifier = release_id`; Release-note images on work items use `RELEASE_NOTE_DESCRIPTION` through the project asset endpoint.

## Changelog settings (workspace admins; Members read-only subset)

Base: `/api/workspaces/{slug}/changelog/`

| Method & path | Who | Body | Success |
|---|---|---|---|
| `GET settings/` | M (admins get all fields; Members get `is_enabled`, `title`, `approval_required`, `allow_patch_without_approval`, `section_map`, approver IDs) | — | `200 ChangelogSettings` (never contains the identify secret) |
| `PATCH settings/` | A | `{is_enabled?, title?, logo_asset_id?, accent_color?, back_link_url?, show_reaction_counts?, widget_theme?, approval_required?, allow_patch_without_approval?, section_map?, feedback_project_id?}` | `200`; first enable generates `widget_key`; `400 FEEDBACK_PROJECT_NOT_MEMBER` |
| `POST settings/widget-key/regenerate/` | A | — | `200 {widget_key}` |
| `POST settings/identify-secret/reveal/` | A | — | `200 {identify_secret}` (`Cache-Control: no-store`; logged in settings activity as `revealed`) |
| `POST settings/identify-secret/rotate/` | A | — | `200 {identify_secret}` (old secret invalid immediately) |
| `GET/POST approvers/`, `DELETE approvers/{id}/` | GET M; write A | `{member_id}` | Members only (Guests refused) |
| `GET/POST audiences/`, `PATCH/DELETE audiences/{id}/` | GET M; write A | `{key, name}` | `409 AUDIENCE_KEY_TAKEN` |
| `GET/POST internal-image-hosts/`, `DELETE internal-image-hosts/{id}/` | A | `{value}` | `400 HOST_NOT_ALLOWED` for loopback/link-local/metadata; `403 INTERNAL_HOSTS_DISABLED` when the instance turns them off |
| `GET settings/activity/` | A | — | `200 [ChangelogSettingsActivity]` |
| `GET subscribers/` | A | `status?`, `cursor` | `200 [{email, status, confirmed_at}]` |
| `GET snippet/` | A | — | `200 {snippet: "<script>…</script>"}` (contains slug + widget key only) |

Every write to settings writes `ChangelogSettingsActivity` and bumps `content_version` when it affects public output.

## Work-item fields (existing endpoints, extended)

`GET/PATCH /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/` and the issue detail/list serializers gain `release_note_html`, `release_note_json` (writable by anyone who can edit the work item) and `release_note_stripped` (read-only). Activity field: `release_note`.
