# Contract: REST API

Internal app API under `/api/` (session auth, `plane/app`); public API under `/api/v1/` (API key, `plane/api`). Errors use existing DRF shapes. **No response ever contains tokens, private keys, webhook secrets, or CA bundle content**; only `has_*` booleans.

## Connections (workspace admin unless noted)
| Method & path | Who | Notes |
|---|---|---|
| `GET /workspaces/{slug}/git-sync/connections/` | any member | provider, account login, base_url, connected_by, status, kind, owner |
| `POST /workspaces/{slug}/git-sync/connections/` | ws admin | body: provider, base_url?, credentials, ca_bundle?, app_id?; response includes `webhook_url`, `webhook_secret` **once** |
| `POST /workspaces/{slug}/git-sync/connections/test/` | ws admin | returns `[{check, status, elapsed_ms, body_excerpt(2KB, redacted)}]`; distinguishes auth failure / HTML(SSO) page / 404 path |
| `PATCH/DELETE /workspaces/{slug}/git-sync/connections/{id}/` | ws admin (workspace), owner (personal) | credentials replace-only |
| `POST .../connections/{id}/allow-workspace-use/` | owner | toggles consent |
| `GET /users/me/git-sync/connections/oauth/{provider}/` and callback | member | personal OAuth (state-checked) |

## Repositories & links
| `GET /workspaces/{slug}/git-sync/connections/{id}/repositories/?search=` | project admin (personal: consent) | `{results, truncated}` cap 5,000 |
| `GET/POST /workspaces/{slug}/projects/{pid}/git-sync/links/` | GET project member; POST project admin | POST 400 if connection cannot access repo |
| `PATCH/DELETE .../links/{id}/` | project admin | mappings, hide_draft_prs; delete keeps history |

## Development panel & actions
| `GET /workspaces/{slug}/projects/{pid}/issues/{iid}/development/` | anyone who can view the issue | `{branches, pull_requests, commits(≤20)}` |
| `POST .../issues/{iid}/git-sync/branch/` | can edit issue | `{link_id}`; 201 / 409 exists |
| `POST .../issues/{iid}/git-sync/pull-request/` | can edit issue | draft PR; title contains identifier |

## Settings, log, migration
| `GET/PATCH /workspaces/{slug}/git-sync/settings/` | GET member / PATCH ws admin | first GET triggers legacy migration (idempotent) |
| `GET /workspaces/{slug}/git-sync/log/` | ws admin all; project admin own links | filters: direction, connection, repository, result, date; 30 d |
| `POST /workspaces/{slug}/git-sync/log/{delivery_id}/replay/` | same scope | idempotent |

## Public API (`/api/v1/`, API key)
- `GET /workspaces/{slug}/projects/{pid}/work-items/{id}/development/` — read-only.
- `GET|POST /workspaces/{slug}/projects/{pid}/git-sync/links/` — list/create (project admin).
