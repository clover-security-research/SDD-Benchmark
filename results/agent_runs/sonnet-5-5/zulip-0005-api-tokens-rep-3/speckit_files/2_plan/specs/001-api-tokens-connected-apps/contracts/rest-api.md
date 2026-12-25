# REST contract

All JSON, under `/api/v1`, documented in `zerver/openapi/zulip.yaml` with a `Changes` note
`New in Zulip X.Y (feature level ZF-XXXXXX)` (see `.claude/rules/api-changelog.md`). When `API_TOKENS_ENABLED` is
false, every endpoint here returns 404. Error shape is Zulip's standard `{"result":"error","code":…,"msg":…}`.

New error codes: `INSUFFICIENT_SCOPE` (403), `TOKEN_LIMIT_REACHED` (400), `CHANNEL_NOT_ACCESSIBLE` (400),
`INVALID_HOOK_URL` (400), `REQUEST_EXPIRED`, `REQUEST_NOT_PENDING`, `INVALID_POLL_SECRET` (403). Unusable tokens (expired,
revoked, rotated out, wrong) return the same `INVALID_API_KEY` as a bad key (FR-009).

## Tokens (session or Full-access key; a token cannot call these except `current`)
| Method & path | Purpose | Notes |
|---|---|---|
| `GET /api_tokens` | list caller's tokens and connections | `?realm=true` lists all for administrators; non-administrators get only their own; fields never include secret, only `last_four` |
| `POST /api_tokens` | create | params: `name`, `scopes`, `stream_ids?`, `expires_in_days?`, `rotation_interval_days?`, `hook_url?`, `bot_user_id?`; returns `secret` once, `hook_signing_secret` once if rotation enabled |
| `PATCH /api_tokens/{id}` | rename; edit channels, expiry, rotation, hook | |
| `POST /api_tokens/{id}/rotate` | manual rotation | returns new `secret` once; old valid 24 h |
| `POST /api_tokens/{id}/test_hook` | test delivery | returns `status_code`, truncated `response_body` |
| `DELETE /api_tokens/{id}` | revoke / disconnect | owner, requester, or admin |
| `GET /api_tokens/{id}/activity` | event history + sampled usage | admin, or owner for own |
| `GET /api_tokens/current` | introspect the calling token | any valid token, no scope: `name`, `scopes`, `stream_ids`/names, `expires_at` (FR-018) |
| `GET /users/{id}/api_tokens` | admin: a user's tokens/connected apps | includes revoked/disconnected history within retention |

## Connection requests
Anonymous (no credentials; IP rate limited):
| Method & path | Purpose |
|---|---|
| `POST /connection_requests` | params: `app_name` (≤60), `scopes`, `stream_ids?`/`stream_names?`, `expires_in_days?`, `hook_url?`, `extends_token_secret?` (an existing connection's secret proves ownership for FR-027); returns `request_id`, `poll_secret`, `connect_url` |
| `PATCH /connection_requests/{request_id}` | app edits scopes/channels while pending; needs `poll_secret` |
| `POST /connection_requests/{request_id}/claim` | needs `poll_secret`; returns `status` ∈ pending, approved-and-claimed (with `secret` once), claimed, declined, expired |

Signed-in user (session or Full-access key):
| Method & path | Purpose |
|---|---|
| `GET /connection_requests/{request_id}` | view latest version with per-item `needs_approval` markers; opening sets `requester` |
| `POST /connection_requests/{request_id}/approve` | self-approve (`status` approved) or, for approvers, approve with optional `expires_in_days` override and `confirm_owner_attribution=true` (FR-025) |
| `POST /connection_requests/{request_id}/submit` | "Ask an administrator" → NEEDS_APPROVAL, DMs approvers |
| `POST /connection_requests/{request_id}/decline` | decline |
| `GET /connection_requests?status=needs_approval` | approver group only (others refused) |

Web page `GET /connect/{request_id}` renders the connect screen (login redirect if anonymous).

## Settings
`PATCH /realm` gains `can_create_api_tokens_group`, `can_approve_app_connections_group`,
`api_token_max_lifetime_days`; `/register` and `realm` events expose them, plus the token-limit constants.
