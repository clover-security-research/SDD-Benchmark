# Contract: App API (JWT authenticated)

Base: `/api/v1/app`. Auth: `Authorization: Bearer <JWT>`. The JWT is RS256, header `kid` = key fingerprint, claims `iss` = App ID, `iat`, `exp` (at most 10 min after `iat`, 60 s skew). Any other API route rejects it with 401. A suspended app, or an unknown, deleted or mismatched key, gives 401.

| Method | Path | Purpose | Success |
|--------|------|---------|---------|
| GET | `/app` | The authenticated app | 200 `App` |
| GET | `/app/installations` | Own installations (paginated) | 200 `[Installation]` |
| GET | `/app/installations/{id}` | One own installation | 200, 404 for others' |
| POST | `/app/installations/{id}/access_tokens` | Issue an installation token | 201 |
| POST | `/app/manifests/{code}/conversions` | Exchange a manifest code (no JWT, single use) | 200, 404 when used or expired |

**Token request** body (all optional): `{"repositories": ["name"], "permissions": {"contents": "read"}}`. Narrowing only. Names outside the selection, permissions above the computed ones, or a request that leaves nothing usable return 422 and issue nothing.

**Token response**: `{"token": "gia_…", "expires_at": "…", "permissions": {…}, "repository_selection": "all|selected", "repositories": [...]}`. A suspended installation returns 403.

## Installation-token endpoints (normal API)
An installation token works wherever a personal token works, limited to its repositories and permissions (REST, Git over HTTP, LFS, packages) and acts as the bot. Additionally:
- `GET /api/v1/installation/repositories` lists the repositories the token reaches.
- `DELETE /api/v1/installation/token` revokes the token at once.

Out-of-selection repositories answer 404. A suspended, uninstalled or app-suspended token gets 401 on the next request.
