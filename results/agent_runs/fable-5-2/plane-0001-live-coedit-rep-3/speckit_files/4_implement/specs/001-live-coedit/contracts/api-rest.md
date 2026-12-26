# Contract: Django API Endpoints

**Service**: `apps/api` | **Conventions**: as the rest of `plane/app` — session authentication, DRF serializers, a denial that must not confirm existence is a 404.

## App API (`/api/`, signed-in users)

### GET `/api/workspaces/<slug>/pages/<page_id>/live-access/?action=view|edit` (existing, extended)

Called by the live server with the user's own cookie on every connection. Reads the primary database.

Response 200 for `action=view`:

```json
{
  "project_id": "<uuid>",
  "read_only": false,
  "user": { "id": "<uuid>", "display_name": "Asha", "avatar_url": "", "email": "asha@example.com" },
  "capabilities": ["multi_writer", "presence", "offline", "embeds", "versions", "export", "catch_up", "export_templates"]
}
```

- `project_id` and `read_only` keep their current meaning; `user` and `capabilities` are additions, so an older live server keeps working.
- `capabilities` is empty when the feature is off for the workspace.
- `action=edit` keeps returning `{ "project_id": … }` only for a user who may change the page.
- 404 for any denial; 400 for a bad `action`.
- The decision is computed by `resolve_page_access` (the Grants stand-in) and its duration is exposed in a `Server-Timing: access;dur=<ms>` header (SC-005).

### GET / PATCH `/api/workspaces/<slug>/page-collaboration-settings/`

- GET: any workspace member. Response: `{ "is_enabled", "released_phase", "export_templates_enabled", "version_interval_seconds", "capabilities": [...] }`.
- PATCH: workspace admin. Body may set `is_enabled`, `export_templates_enabled`, `version_interval_seconds` (≥ 60). `released_phase` is capped by the instance setting `LIVE_COEDIT_MAX_PHASE`. 403 for non-admins.

### Embeds

`POST /api/workspaces/<slug>/projects/<project_id>/pages/<page_id>/embeds/`

Registers an embed so the server will resolve it. Capability `embeds`.

Request: `{ "source_type": "page" | "issue", "source_identifier": "<uuid>", "block_id": "<node id>" }`

Rules: caller has edit access to the containing page; caller has view access to the source; both belong to the workspace; a page cannot embed itself. Idempotent on the same tuple.

Responses: 201 (or 200 when it already exists) with the registry row; 400 validation; 404 when the containing page or the source is not visible to the caller (same response for "does not exist" and "not allowed").

`GET …/pages/<page_id>/embeds/` — list the page's registered embeds (view access).

`DELETE …/pages/<page_id>/embeds/<pk>/` — remove (edit access) → 204.

### Versions

`GET …/pages/<page_id>/versions/` and `GET …/versions/<pk>/` (existing): view access. The list adds `kind`, `restored_from`, `restored_by`, `contributors`; the detail adds `embeds_data`.

`POST /api/workspaces/<slug>/projects/<project_id>/pages/<page_id>/versions/<pk>/restore/` (new)

- Requires edit access to the page, checked at request time (not session-held). Guests and view-only members receive 403; a page the caller cannot see is 404.
- 400 with `PAGE_LOCKED` / `PAGE_ARCHIVED` error codes when the page is locked or archived.
- Feature on: delegates to the live server's internal restore and returns `{ "restore_version_id", "pre_restore_version_id" }`. Feature off: 404 (as today — the route does not exist).
- 503 when the live server cannot be reached; nothing is changed in that case.

### Export templates

`/api/workspaces/<slug>/page-export-templates/` and `…/<pk>/`

| Method | Who | Notes |
|--------|-----|-------|
| GET list / detail | workspace members | names and ids for the export dialog; definition in detail |
| POST / PATCH / DELETE | workspace admins | capability `export_templates` required, otherwise 403 |

Body: `{ "name", "definition", "is_default" }`. `definition` is validated against [export-template.md](./export-template.md); a rejection is a 400 whose body lists each failing path and rule. At most one default per workspace.

## Public API (`/api/public/`, no session)

### GET `/api/public/anchor/<anchor>/pages/live-access/`

Resolves a publish anchor to a page for guest sessions and guest downloads.

Response 200: `{ "page_id", "workspace_slug", "project_id", "read_only": true, "capabilities": [...] }`. 404 when the anchor is unknown, disabled, not a page anchor, or the page is deleted/archived. Throttled like the other public endpoints.

## Internal API (`/api/internal/live/`, live server only)

Auth: header `live-server-secret-key` compared in constant time with `settings.LIVE_SERVER_SECRET_KEY`; missing or wrong → 401. No session, no CSRF. These routes should additionally be blocked at the public proxy.

| Method and path | Purpose | Notes |
|-----------------|---------|-------|
| GET `pages/<page_id>/description/` | Load the stored Yjs state | binary body; 404 if deleted |
| PATCH `pages/<page_id>/description/` | Store the merged document | body: `description_binary` (base64), `description_html`, `description_json`, `contributors` (user ids); locks the page row; 409 if the page is archived or deleted; 413 if too large |
| GET `pages/<page_id>/` | Page details needed for load, title sync and export (name, owner, workspace, project, archived/locked) | |
| POST `pages/<page_id>/versions/` | Create a version | body: `kind`, `save_key`, content fields, `embeds_data`, `contributors`, optional `restored_from`, `restored_by`; idempotent on `save_key` (200 with the existing row) |
| GET `pages/<page_id>/versions/<pk>/` | Fetch a version's content for restore | |
| GET `pages/<page_id>/embeds/` | Registered embeds of a page | used by the resolver |
| GET `embed-sources/<source_type>/<source_identifier>/` | Current content of a source | pages: title + stored document; issues: identifier, name, state, description; 404 if deleted or archived |
| GET `embed-sources/<source_type>/<source_identifier>/embedders/` | Pages that embed a source | for live refresh |
| GET `export-templates/<pk>/?workspace=<slug>` | Template definition for an export | 404 if it does not belong to the workspace |

Store and version writes record the acting people from `contributors`, never from client-supplied document metadata (FR-018).

## Signals from Django to the live server

Sent from Celery tasks to the endpoints in [live-http.md](./live-http.md): issue description/name/state changed → `source-changed`; page deleted or archived → `unavailable`.
