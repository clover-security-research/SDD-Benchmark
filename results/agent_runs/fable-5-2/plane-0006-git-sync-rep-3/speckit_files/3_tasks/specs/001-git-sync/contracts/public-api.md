# Contract: Public API (API key)

Base path: `/api/v1/` (Django `plane.api.urls`). Authentication: `X-API-Key`, existing middleware and `ApiKeyRateThrottle`. Endpoints are documented with `drf-spectacular` like the rest of the public API.

The rule for this surface (FR-051): **the key's user gets exactly what that user would get in the app** — same permission, ownership and verification code (`plane/utils/git_sync/access.py`, link service), not a parallel implementation. Contract tests assert parity case by case.

When Git Sync is off for the workspace all three endpoints answer `404`.

## Endpoints

| Method & path | Who | Notes |
|---------------|-----|-------|
| `GET workspaces/<slug>/projects/<project_id>/work-items/<issue_id>/development/` | anyone who can view the work item through the public API (restricted guests: only items they created) | Read-only. Response shape identical to app-api.md §4 without the `actions` block |
| `GET workspaces/<slug>/projects/<project_id>/git-repository-links/` | project member (role ≥ 15) | Paginated list; link object as app-api.md §3 |
| `POST workspaces/<slug>/projects/<project_id>/git-repository-links/` | project admin | Body as app-api.md §3 *Create link* |

## Rules carried over unchanged

- A connection from another workspace cannot be used (`404`) (FR-017).
- A personal connection can be used only by a key whose user owns it (`404` for anyone else) (FR-013).
- The repository is verified with the provider through the chosen connection; a caller-supplied repository id is never trusted on its own (FR-017).
- Links through a personal connection require `acknowledge_delegated_use: true`.
- For public repositories the link is created with the summary comment off. Turning it on is not offered on this surface in v1 (it requires the disclosure warning shown in the app).
- Development information has the same visibility as its work item (FR-030).
- No response contains credentials, webhook secrets, webhook addresses or e-mail addresses.

## Not offered in v1

Connection management, personal-connection authorization, repository browsing, automation changes, actions (*Create branch*, *Open draft PR*), the sync log and replay are app-only.
