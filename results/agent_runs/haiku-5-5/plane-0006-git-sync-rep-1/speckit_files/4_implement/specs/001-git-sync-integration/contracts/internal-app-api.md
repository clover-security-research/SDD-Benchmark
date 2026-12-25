# Contract: Internal App API (web → API)

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md) | **Plan**: [plan.md](../plan.md)

Session-authenticated endpoints used by `apps/web`. Base path: `/api/workspaces/<slug>/git-sync/` (workspace and project scope) and `/api/users/me/git-sync/connections/` (personal). Shapes are JSON, snake_case, matching existing app endpoints. Secrets are never returned: credential fields appear only as `credential_set: boolean`.

## Connections (workspace admin unless noted)

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `connections/` | workspace member (scope-filtered) | Lists workspace connections and the caller's personal connections (FR-009) |
| POST | `connections/test/` | workspace admin | Body: `{provider, base_url, auth_kind, credentials, ca_bundle?}`. Runs provider checks without saving. Returns per-check `{check, http_status, elapsed_ms, body_excerpt (≤2 KB, redacted), category}` (FR-004) |
| POST | `connections/` | workspace admin | Creates connection; body as above; response includes `webhook` (address, secret shown once) when webhook is manual, plus `auto_registered: boolean` (FR-005, FR-007) |
| PATCH | `connections/<id>/` | workspace admin or owner (personal) | Updates non-secret fields; `credentials` accepted as write-only replacement |
| POST | `connections/<id>/regenerate-webhook-secret/` | workspace admin or owner | Returns new secret once (FR-005) |
| POST | `connections/<id>/test/` | owner (personal) or workspace admin | Re-run checks |
| DELETE | `connections/<id>/` | owner (personal) or workspace admin | Soft delete; refuses while links exist unless `?force=true`, which flags links instead |

Error categories for `test`: `auth`, `sso_interstitial`, `proxy_error`, `wrong_path`, `tls`, `timeout`, `unexpected`.

## Personal connections (any workspace member)

| Method | Path | Notes |
|---|---|---|
| POST | `users/me/git-sync/connections/oauth/start/` | Returns provider authorize URL with `state` (FR-008, US7) |
| GET | `users/me/git-sync/connections/oauth/callback/` | Exchanges code, creates `GitConnection(scope=personal)`; on denial redirects with `error=access_denied` and creates nothing (US7 AS3) |
| GET | `users/me/git-sync/connections/` | Caller's personal connections |
| PATCH / DELETE | `users/me/git-sync/connections/<id>/` | Owner only; others `403` (US7 AS4) |

## Repositories and links (project admin)

| Method | Path | Notes |
|---|---|---|
| GET | `projects/<project_id>/git-sync/connections/<connection_id>/repositories/?search=` | Searchable list through the connection (FR-011); includes owner of connection in response (US7 AS2) |
| GET | `projects/<project_id>/git-sync/links/` | Active links (and removed ones with `?include_removed=true`) |
| POST | `projects/<project_id>/git-sync/links/` | Body: `{connection_id, repository_ref}`. Creates or reactivates link (FR-011, FR-012, FR-013) |
| DELETE | `projects/<project_id>/git-sync/links/<link_id>/` | Sets `removed_at`; history kept (FR-014) |

## Automation settings (project admin)

| Method | Path | Notes |
|---|---|---|
| GET | `projects/<project_id>/git-sync/settings/` | Mappings and `hide_draft_prs` (FR-021, Q2) |
| PATCH | `projects/<project_id>/git-sync/settings/` | Each mapping optional; state must belong to project (data-model validation) |

## Development panel (read, work-item scope)

| Method | Path | Notes |
|---|---|---|
| GET | `workspaces/<slug>/projects/<project_id>/work-items/<issue_id>/development/` | Returns `{branches[], pull_requests[], commits[≤20]}`. Each PR lists `sources[]` (branch_name/title/description/commit_message), `is_closing`, `state`, `is_draft`, `ci_status`, `author_login`, `web_url` (FR-018, FR-020). Restricted-guest rule applies: the endpoint uses the same `issue_hidden_from_guest` permission as the work-item endpoint (FR-019, US3 AS5) |

## Actions from Plane (member who can edit the work item)

| Method | Path | Notes |
|---|---|---|
| POST | `workspaces/<slug>/projects/<project_id>/work-items/<issue_id>/git-sync/branches/` | Body `{repository_id?}`. Creates `<identifier>-<slug-of-title>` from default branch (FR-034). `409` with `reason=branch_exists` when the branch already exists (US6 AS4) |
| POST | `workspaces/<slug>/projects/<project_id>/work-items/<issue_id>/git-sync/draft-pull-requests/` | Body `{branch}`. Opens draft PR with identifier in title (FR-035). Provider failures → `502` with `{reason}` and no record is stored as success (FR-036) |

## Sync log (workspace admin: all; project admin: scoped to their project links)

| Method | Path | Notes |
|---|---|---|
| GET | `git-sync/log/?direction=&result=&project_id=&cursor=` | Paginated; 30-day window (FR-042, FR-045) |
| GET | `git-sync/log/<entry_id>/` | Full redacted entry (headers redacted; excerpt ≤2 KB) (FR-043) |
| POST | `git-sync/deliveries/<delivery_id>/replay/` | Re-runs processing; records a `replayed` log entry (FR-044) |

## Settings and migration

| Method | Path | Notes |
|---|---|---|
| GET / PATCH | `git-sync/settings/` | `summary_comment_enabled` (workspace admin, FR-032); `enabled` is read-only to clients and set by the instance/operator |
| POST | `git-sync/migration/` | Triggers or resumes legacy migration (FR-047); idempotent; returns `{status, migrated, skipped}` |

## Legacy integration page

| Method | Path | Notes |
|---|---|---|
| GET | `workspaces/<slug>/integrations/github/` (existing) | Adds `migrated_to_git_sync: boolean` and `git_sync_url`; for migrated workspaces the page is read-only with a banner (FR-048, US9 AS2) |

## Common error shape

```json
{ "error": { "code": "string", "message": "string", "reason": "optional string" } }
```

Status codes: `400` validation, `401` unauthenticated, `403` role or ownership, `404` not found or not visible, `409` conflict (e.g. branch exists), `429` rate limited (retry after), `502` provider failure.
