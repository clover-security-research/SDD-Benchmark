# Contract: Public API (`/api/v1/`)

Authentication: `X-Api-Key` personal API token, as for the rest of `plane.api`; existing API-key rate limiting applies. Documented in the OpenAPI schema through drf-spectacular like the other v1 endpoints.

**Principle (FR-020, FR-029)**: the token acts as its user. Every decision is made by the same functions in `plane/utils/git_sync/access.py` that the session API uses, so results are identical to the app for that user. The general rules in [app-api.md](./app-api.md) (feature switch, object scoping to the workspace and project in the path, no secrets, redacted errors) apply unchanged.

Only the three capabilities the specification names are exposed. Connections, credentials, the repository browser, tests, the sync log, replay and the branch/PR actions are **not** available through the public API in v1.

## Endpoints

| Method & path | Who | Notes |
|---|---|---|
| `GET /api/v1/workspaces/{slug}/projects/{project_id}/git-sync/links/` | project member (role ≥ Member) | Paginated like other v1 lists. |
| `POST /api/v1/workspaces/{slug}/projects/{project_id}/git-sync/links/` | project admin | Body: `connection_id`, `provider_repo_id`, `accept_personal_disclosure?`. |
| `GET /api/v1/workspaces/{slug}/projects/{project_id}/work-items/{work_item_id}/development/` | anyone who may view the work item | Restricted guests: only items they created; otherwise `404`, the same as a missing item. |

## Link creation rules (identical to the app)

A request is refused unless all hold:

1. the token's user is a project admin of `project_id`;
2. the connection belongs to the workspace in the path and is `active`;
3. workspace connection → the project is allowed to use it; personal connection → the token's user is its owner **and** `accept_personal_disclosure` is `true`;
4. Plane fetches `provider_repo_id` from the code host through that connection and succeeds.

`full_path`, `default_branch`, `visibility`, `web_url` and any other repository attribute sent by the client are ignored; the stored values come from the code host (FR-017).

Refusals: `403` for (1); `404` for a connection the caller may not use (2, 3) — indistinguishable from a non-existent id; `400 {"error": "Repository is not accessible through this connection"}` for (4).

## Shapes

```jsonc
// Link
{ "id": "…", "project": "…", "connection": "…", "status": "active",
  "repository": { "id": "…", "full_path": "acme/web", "default_branch": "main",
                  "visibility": "private", "web_url": "https://github.com/acme/web" },
  "mappings": { "pr_opened": "<state_id>", "pr_merged": "<state_id>" },
  "public_details_opt_in": false, "created_by": "…", "created_at": "…" }

// Development
{ "branches": [ { "name": "web-123-fix-login-redirect", "web_url": "…", "repository": "acme/web" } ],
  "pull_requests": [ { "number": 42, "title": "…", "author_login": "…", "state": "open",
                       "is_draft": false, "ci_status": "success", "web_url": "…", "repository": "acme/web" } ],
  "commits": [ { "sha": "…", "message": "…", "author_login": "…", "committed_at": "…", "web_url": "…" } ] }
```

`web_url` values always have the origin of the connection's code host.
