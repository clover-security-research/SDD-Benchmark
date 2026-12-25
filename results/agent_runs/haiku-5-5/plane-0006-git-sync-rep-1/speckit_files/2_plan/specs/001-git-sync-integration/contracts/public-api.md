# Contract: Public API (read-only development info and repository links)

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md)

Public API with API-key auth (`APIToken`, existing). Base path: `/api/v1/workspaces/<slug>/...`. Uses the same permission rules as the application (FR-049). No response includes any credential or secret (FR-050).

## Endpoints

| Method | Path | Permission | Response |
|---|---|---|---|
| GET | `projects/<project_id>/work-items/<issue_id>/development/` | Read access to the work item (restricted-guest rule applies) | Same shape as internal development endpoint, without internal-only fields |
| GET | `projects/<project_id>/git-sync/links/` | Project member | Active links: repository `full_path`, `web_url`, `provider`, `host_key`, `connection_id`, `connection_account_login` (no credentials) |
| POST | `projects/<project_id>/git-sync/links/` | Project admin (edit access) | Body `{connection_id, repository_ref}`. Creates link; appears in UI and log (US10 AS2) |

## Examples

Read development info:

```http
GET /api/v1/workspaces/acme/projects/9f0c.../work-items/3b1e.../development/
X-API-Key: <redacted>
```

```json
{
  "branches": [{"name": "web-123-fix-login", "web_url": "https://github.com/acme/web/tree/web-123-fix-login", "ci_status": "success"}],
  "pull_requests": [{
    "number": 482,
    "title": "Fix login redirect (WEB-123)",
    "state": "open",
    "is_draft": true,
    "author_login": "jdoe",
    "ci_status": "pending",
    "sources": ["branch_name", "title"],
    "is_closing": false,
    "web_url": "https://github.com/acme/web/pull/482"
  }],
  "commits": [{"sha": "a1b2c3d", "message": "WEB-123 redirect fix", "web_url": "https://github.com/acme/web/commit/a1b2c3d"}]
}
```

Create a link without edit access returns `403` (US10 AS3).

## Errors

Same as the internal API error shape. `401` for missing or invalid API key; `403` for insufficient access; `404` for work items not visible to the caller.
