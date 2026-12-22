# Contract: App API (authenticated web app)

Base: `/api/workspaces/{slug}/` · Auth: Plane session (`BaseSessionAuthentication`) · Files: `apps/api/plane/app/urls/release.py`, `apps/api/plane/app/views/release/`.

These rules apply to every endpoint below:
- If the Releases feature is off (instance or workspace) or the caller is not an active workspace Member or Admin, the response is `404 {"error": "Not found"}`. Guests get the same 404 (FR-011).
- Role checks use `plane/utils/releases/permissions.py` (FR-057). A refused action returns `403 {"error": "<code>"}`, with codes `not_allowed`, `self_approval_forbidden`, `approval_required`, `invalid_transition`.
- Validation errors return `400 {"<field>": ["…"]}`.

## Releases

| Method & path | Who | Body / query | Response |
|---|---|---|---|
| `GET releases/` | Member+ | `status`, `project_id`, `owner_id`, `target_date__gte`, `target_date__lte`, `cursor` | Paginated `Release[]`, sorted per FR-008 |
| `POST releases/` | Member+ | `{name, version, target_date?}` | `201 Release` (status `draft`, owner = caller) |
| `GET releases/{id}/` | Member+ | — | `ReleaseDetail` (sections, items as `ReleaseItemRow`, editors, audiences, `can` flags) |
| `PATCH releases/{id}/` | owner, editor, ws admin | `{name?, version?, target_date?, intro_html?}` | `200 Release`. A published release updates in place (FR-009). A patch→non-patch version change follows FR-031 |
| `POST releases/{id}/archive/` | owner, ws admin | — | `200 Release` |
| `GET releases/{id}/activity/` | Member+ | `cursor`, `since_approval=true` | `ReleaseActivity[]` + publish log entries |

## Items

| Method & path | Who | Body | Response |
|---|---|---|---|
| `POST releases/{id}/items/` | owner, editor, ws admin | `{issue_ids: uuid[]}` or `{paste: string}` | `200 {added: ReleaseItemRow[], already_present: string[], not_found: string[]}`. Paste with more than 500 entries → `400 {"paste": ["You can paste at most 500 entries."]}` and nothing is added (FR-006) |
| `DELETE releases/{id}/items/{item_id}/` | owner, editor, ws admin | — | `204` |
| `PATCH releases/{id}/items/{item_id}/` | owner, editor, ws admin | `{section_id?, sort_order?}` | `200 ReleaseItemRow` |
| `PATCH releases/{id}/items/{item_id}/release-note/` | owner, editor | `{release_note_html}` | `200 ReleaseItemRow`. `400` if the text is longer than 2,000 characters (FR-012/FR-014) |
| `GET releases/{id}/item-search/?q=` | owner, editor, ws admin | — | Work items in projects the caller can access (FR-005) |

`ReleaseItemRow` has exactly these fields (FR-013/FR-015): `id, issue_id, identifier, title, state {name, group, color}, assignees [{id, display_name, avatar_url}], labels [{name, color}], release_note_html, draft_html|null, is_draft, section_id, sort_order, audiences: string[]`.

## Sections & audiences on a release

| Method & path | Who | Body |
|---|---|---|
| `POST releases/{id}/sections/` | owner, editor, ws admin | `{name, intro_html?}` |
| `PATCH releases/{id}/sections/{section_id}/` | same | `{name?, intro_html?, sort_order?}` |
| `DELETE releases/{id}/sections/{section_id}/` | same | Moves its items to "Other" |
| `PUT releases/{id}/audiences/` | same | `{release: string[], sections: {<id>: string[]}, items: {<id>: string[]}}`. Changes withdraw approval (FR-031) |

## Collaborators

| Method & path | Who | Body |
|---|---|---|
| `POST releases/{id}/editors/` | owner | `{member_id}`. Member or Admin only, so Guests get `400` |
| `DELETE releases/{id}/editors/{member_id}/` | owner | — |
| `POST releases/{id}/transfer-ownership/` | owner, ws admin | `{member_id}` |

## Workflow (FR-024–FR-033)

| Method & path | Who | Body | Success |
|---|---|---|---|
| `POST releases/{id}/submit/` | owner, editor | — | `in_review` |
| `POST releases/{id}/approve/` | approver ∉ {owner, editors, submitter} | — | `approved` (or `revision_status=approved`) |
| `POST releases/{id}/send-back/` | approver | `{comment}` (required) | `draft` |
| `POST releases/{id}/publish/` | owner, editor | — | `published` (or a new snapshot for a published release whose `revision_status ∈ {null, approved}`) |
| `POST releases/{id}/schedule/` | owner, editor | `{publish_at_local: "2027-03-22T09:00", timezone: "Europe/Oslo"}` | `scheduled`. `400` if the time is in the past or the zone is unknown |
| `POST releases/{id}/unschedule/` | owner, editor | — | `approved` or `draft` |

Any action that the current status doesn't allow returns `409 {"error": "invalid_transition", "status": "<current>"}`.

## Assets (draft images, FR-018)

`POST /api/assets/v2/workspaces/{slug}/releases/{id}/` (presigned upload, `entity_type=RELEASE_DESCRIPTION`) and `GET …/{asset_id}/` (authenticated, `can_view_release`). These are the same flow as the existing v2 asset endpoints.

## Changelog settings (workspace admins only, FR-057; Members get `403`)

| Method & path | Body |
|---|---|
| `GET/PATCH changelog/settings/` | `{is_enabled, title, logo_asset_id, accent_color, back_link_url, require_approval, patch_skips_approval, section_map, feedback_project_id}`. The response includes `widget_key`, `embed_snippet`, `feedback_project_warning`, and `internal_image_hosts_available: bool` |
| `GET changelog/settings/identify-secret/` | `{identify_secret}`. Writes an audit log row |
| `POST changelog/settings/regenerate-widget-key/` | `{widget_key}` |
| `POST changelog/settings/regenerate-identify-secret/` | `{identify_secret}` |
| `GET/PUT changelog/settings/approvers/` | `{member_ids: uuid[]}`. Members or Admins only |
| `GET/POST changelog/audiences/`, `PATCH/DELETE changelog/audiences/{id}/` | `{key, name}`. Deleting an audience that is in use without `?confirm=true` → `409 {"error":"audience_in_use","usage":n}` |
| `GET/PUT changelog/settings/internal-image-hosts/` | `{hosts: string[]}`. `404` unless the instance allows it (FR-039). `400` for a CIDR outside the instance ranges or for a loopback/link-local entry |

## Instance admin (`/api/instances/`)

| Method & path | Who | Body |
|---|---|---|
| Existing `PATCH configurations/` | instance admin | Keys `IS_RELEASES_ENABLED`, `CHANGELOG_ALLOW_INTERNAL_IMAGE_HOSTS`, `CHANGELOG_INTERNAL_IMAGE_CIDRS`, `CHANGELOG_IMAGE_MAX_BYTES` |
| `PATCH workspaces/{slug}/features/releases/` | instance admin | `{is_releases_enabled: bool}` (Cloud beta, FR-059) |

## Work-item field

The existing `PATCH /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/` (and `/api/v1/...work-items/{id}/`) accepts `release_note_html`. Responses include `release_note_html`. The 2,000-character limit is checked on the stripped text.

## Webhooks

The existing webhook CRUD accepts and returns the boolean `release`. Event `release.published` payload:
```json
{"event": "release", "action": "published", "webhook_id": "…", "workspace_id": "…",
 "data": {"id": "…", "name": "Web", "version": "3.8.0", "slug": "web-3-8-0",
          "url": "https://<space>/<slug>/changelog/web-3-8-0", "published_at": "…",
          "sections": [{"name": "New", "intro_html": "…", "entries": [{"key": "…", "title": "…", "html": "…"}]}]}}
```
Only public (untargeted) content is included. The event is sent once, for snapshot version 1.
