# Contract: Public API v1 (Git Sync)

Mounted under `api/v1/` (`apps/api/plane/urls.py`), modules in `plane/api/urls/git_sync.py` and `plane/api/views/git_sync.py`. Authenticated by API key like the other public endpoints. Implements FR-056: Development information is read-only, and repository links can be listed and created so that setup can be managed as code.

Paths are relative to `/api/v1/`.

## Development information (read-only)

| Method | Path | Permission | Response |
|--------|------|------------|----------|
| GET | `workspaces/{slug}/projects/{project_id}/work-items/{work_item_id}/development/` | API key user who can view the work item | `branches[]`, `pull_requests[]`, `commits[]` (latest 20), same shape as the app endpoint |

- No write method is exposed for Development information.
- Credentials, webhook secrets and inbound payloads are never included.
- Draft PRs follow the project's `hide_draft_pull_requests` setting.

## Repository links

| Method | Path | Permission | Purpose |
|--------|------|------------|---------|
| GET | `workspaces/{slug}/projects/{project_id}/git-sync/links/` | API key user who is a project admin | List links for the project |
| POST | `workspaces/{slug}/projects/{project_id}/git-sync/links/` | API key user who is a project admin | Create a link. Body: `connection_id`, `repository` (provider repository id), `state_mappings`, `hide_draft_pull_requests`. Returns 201 with the link, or 409 `already_linked` when the project already has an active link to the repository. |

Responses use the same serializers as the app API, so `state_mappings` values are project state ids (see [app-api.md](./app-api.md)). Connection and repository must belong to the same workspace, or be an instance-visible repository already linked through a connection the caller can use; otherwise 400.

## Errors

Same shape as the other public endpoints. Codes: `connection_removed`, `already_linked`, `state_not_in_project`, `forbidden_role`.

## Versioning

Adding fields is non-breaking. Any change to the path or to the meaning of `state_mappings` requires a new contract version and a note in the public API changelog.

### Changelog

- v1 (this release): initial Git Sync endpoints: read-only Development information and repository link list/create. Changes to paths or to the meaning of `state_mappings` require a new version and an entry here.
