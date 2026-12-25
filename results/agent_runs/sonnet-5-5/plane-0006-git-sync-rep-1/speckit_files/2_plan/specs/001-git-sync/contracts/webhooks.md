# Contract: Inbound provider deliveries

Unauthenticated routes (CSRF-exempt, no session) mounted at `/api/git-sync/webhooks/`.

| Route | Provider | Connection resolution |
|---|---|---|
| `POST /api/git-sync/webhooks/github/` | github.com (Plane GitHub App) | `installation.id` in payload → workspace connection; signature = instance app secret |
| `POST /api/git-sync/webhooks/<connection_id>/` | GHES, GitLab (self-managed/gitlab.com) | path id; per-connection secret |

## Authentication
- GitHub: `X-Hub-Signature-256: sha256=<hmac>` over the raw body; GitLab: `X-Gitlab-Token` equals the secret.
  Comparison with `hmac.compare_digest`. GitHub App route verifies against the instance secret **before** looking up the
  connection by installation, so unknown installation and bad signature are both `401 {"detail":"Unauthorized"}`.
- Unknown connection id, malformed id, disabled connection and bad secret all return the **identical** `401` response
  body and comparable timing (dummy comparison against a fixed secret when the connection is unknown).

## Responses
| Case | Status |
|---|---|
| Verified, stored, enqueued | `202` `{}` (target < 1 s; no provider calls or DB fan-out before returning) |
| Duplicate `(connection, delivery_id)` | `200` `{}`, nothing enqueued |
| Bad/unknown auth | `401` |
| Body over 5 MiB | `413`, nothing stored as processed (logged) |
| Workspace flag off | `202`, stored as `skipped_disabled`, no processing |

## Events processed
GitHub (`X-GitHub-Event`): `push`, `create`/`delete` (branch), `pull_request`, `check_suite`/`status` (CI),
`installation`/`installation_repositories` (connection status), `ping`.
GitLab (`X-Gitlab-Event`): `Push Hook`, `Merge Request Hook`, `Pipeline Hook`, `Note Hook` (ignored), system hooks for
token revocation are not available; token expiry is discovered on the next 401.
Other events → stored with status `ignored`.

## Scoping rules (FR-014, FR-017)
Repository identity = `(connection host, payload repository id)`; for GitLab the host is the connection's, a payload
`web_url` host that differs ⇒ delivery `ignored` + logged. A repository id not reachable by a link on *this* connection ⇒
`ignored` + logged. Processing only touches links with `connection_id == delivery.connection_id`.
