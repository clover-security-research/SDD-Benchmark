# Contract: Inbound webhooks

| Endpoint | Auth |
|---|---|
| `POST /api/git-sync/webhooks/github/` | `X-Hub-Signature-256` HMAC with instance GitHub App secret |
| `POST /api/git-sync/webhooks/{connection_token}/` | GHES: `X-Hub-Signature-256` with connection secret; GitLab: `X-Gitlab-Token` equals secret (constant-time) |

Behaviour: bad/missing signature or unknown token → identical `401`, empty body, nothing stored. Valid → dedupe on `(connection, delivery-id)` (`X-GitHub-Delivery` / `X-Gitlab-Event-UUID`), store, enqueue, `202` within 1 s. Duplicate → `200`.

Handled events: GitHub `push`, `create`, `delete`, `pull_request`, `check_run`/`status`, `installation`, `repository`; GitLab `Push Hook`, `Merge Request Hook`, `Pipeline Hook`, `Note` not required. Others → `ignored`.
