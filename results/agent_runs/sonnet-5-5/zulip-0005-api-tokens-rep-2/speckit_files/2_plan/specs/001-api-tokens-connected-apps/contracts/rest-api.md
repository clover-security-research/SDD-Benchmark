# REST contract (summary; formal definition goes into `zerver/openapi/zulip.yaml`)

All authenticated endpoints accept a token as basic-auth password (email as user name). Errors for
bad tokens are identical to `INVALID_API_KEY`. New endpoints each declare their scope or are marked
session-only (not usable with tokens).

## Tokens (session or full-access key only; tokens cannot manage tokens)
| Method & path | Purpose |
|---|---|
| `GET /api/v1/api_tokens` | List caller's (or `?user_id=` for owned bot / admin) tokens; no secrets |
| `POST /api/v1/api_tokens` | `name, scopes[], channel_ids[]?, expires_in_days \| expires_at, rotation_interval_days?, hook_url?`; returns secret once, `hook_signing_secret` once |
| `PATCH /api/v1/api_tokens/{id}` | rename; edit channels, expiry, rotation, hook |
| `POST /api/v1/api_tokens/{id}/rotate` | new secret once; old valid 24h |
| `DELETE /api/v1/api_tokens/{id}` | revoke / disconnect |
| `POST /api/v1/api_tokens/{id}/test_hook` | test delivery; returns status code and truncated body |
| `GET /api/v1/api_tokens/{id}/events` | Activity (admins, owner) |
| `GET /api/v1/users/me` | extended with `api_token: {id, name, scopes, channel_ids, expires_at}` when called with a token |

## Connection requests
| Method & path | Auth | Purpose |
|---|---|---|
| `POST /api/v1/api_token_requests` | none, IP rate-limited | `app_name, scopes, channel_ids?, expires_in_days?, hook_url?, connection_id?` → `request_id, polling_secret, connect_url` |
| `PATCH /api/v1/api_token_requests/{id}` | polling secret | update scopes/channels while pending |
| `POST /api/v1/api_token_requests/{id}/poll` | polling secret | `status: pending\|needs_approval\|declined\|expired\|claimed\|approved` + `api_key` exactly once |
| `GET /connect/{id}` | session | Connect screen (HTML) |
| `POST /json/api_token_requests/{id}/approve` | session | `version`, optional shortened expiry; self-approval or ask |
| `POST /json/api_token_requests/{id}/ask_admin` | session | notify approvers |
| `POST /json/api_token_requests/{id}/decline` | session | approver/requester |
| `GET /json/api_token_requests` | session, approvers | Requests tab |

## Admin
`GET /json/api_tokens/all` (organization page and user profile, `?user_id=`), revoke via `DELETE`.

## Realm settings
`PATCH /api/v1/realm` accepts `can_create_api_tokens_group`, `can_approve_api_token_connections_group`,
`api_token_max_lifetime_days`.

Changes require an `API_FEATURE_LEVEL` bump and `api_docs/changelog.md` entry.
