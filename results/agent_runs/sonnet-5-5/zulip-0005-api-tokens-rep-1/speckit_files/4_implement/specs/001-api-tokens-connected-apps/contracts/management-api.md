# Contract: Management API (`/json`, session-authenticated only)

These endpoints are used by the web app and are **not** reachable with a token or API key (FR-009); like other `/json` settings endpoints they are not in the public OpenAPI file. All require a logged-in session and CSRF. `{id}` is `APIToken.id`.

Permission legend: **owner** = token owner or requester; **admin** = realm administrator; **creator** = member of `can_create_api_tokens_group` and not a guest; **approver** = member of `can_approve_api_token_connections_group`.

| Method & path | Who | Purpose | Notes |
|---|---|---|---|
| `POST /json/api_tokens` | creator | Create personal/bot token | Body: `name`, `scopes`, `channel_ids?`, `expiry_days?`, `bot_user_id?`, rotation fields. Returns `{id, secret}` once. 400 on limit (50/10), expiry over realm maximum is capped, channel not accessible ⇒ 400 |
| `GET /json/api_tokens` | any user | Own tokens (owned or requested); admins get `?all=true` paged list | Never returns secrets; `secret_last_four` only |
| `PATCH /json/api_tokens/{id}` | owner, admin | Rename, edit scopes/channels/expiry/rotation settings | Removing a channel applies on the next request; expiry capped (FR-036) |
| `POST /json/api_tokens/{id}/rotate` | owner, admin | Manual rotation | Returns new secret once; previous valid 24 h; older previous invalidated |
| `DELETE /json/api_tokens/{id}` | owner, admin | Revoke / disconnect | Immediate; connections vanish from lists |
| `GET /json/api_tokens/{id}/activity` | owner, admin | Activity history | Paged; includes sampled usage with IP and operation |
| `POST /json/api_tokens/{id}/rotation_destination/test` | anyone who can edit the token | Send test delivery | Synchronous; returns `{status_code, response_excerpt}` (≤ 1 KiB) |
| `POST /json/api_tokens/{id}/rotation_signing_secret` | owner, admin | Enable/reset signing secret | Returned once |
| `GET /json/users/{user_id}/api_tokens` | admin | Tokens and connections of a user (profile modal) | FR-034 |
| `GET /json/api_token_connections/{public_id}` | any logged-in user in realm | Data for the connect screen | Includes per-item `needs_approval` markers computed against the viewer's abilities (FR-018) and `version` |
| `POST /json/api_token_connections/{public_id}/connect` | viewer who can grant everything | Approve own request | Body: `version`; 409 `API_TOKEN_REQUEST_CONFLICT` if stale; 410/400 when expired (>24 h) |
| `POST /json/api_token_connections/{public_id}/ask_administrator` | any logged-in user | Notify all approvers by DM from the notification bot | Collapsed if already asked by this user |
| `GET /json/api_token_connections` | approver | Requests view (pending asks) | |
| `POST /json/api_token_connections/{public_id}/approve` | approver | Approve | Body: `version`, optional shortened `expiry_days`; token's user becomes the approver; DM to requester |
| `POST /json/api_token_connections/{public_id}/decline` | approver, requester | Decline | DM to requester |
| `PATCH /json/realm` (existing) | admin | `can_create_api_tokens_group`, `can_approve_api_token_connections_group`, `api_token_max_lifetime_days` | |

Existing endpoints whose behaviour changes (only to also revoke tokens): user deactivation and `do_change_password` paths. `/users/me/api_key/regenerate` and bot key regeneration are unchanged for sessions and are refused for tokens (FR-009, FR-043).

**Server-rendered page**: `GET /connect/{public_id}` renders the connect screen (login-required redirect, then app name, plain-language access, channels, expiry, rotation destination, **Connect** or **Ask an administrator**).

**Dev/test hook**: none; tests use the normal endpoints and `process_api_tokens` directly.
