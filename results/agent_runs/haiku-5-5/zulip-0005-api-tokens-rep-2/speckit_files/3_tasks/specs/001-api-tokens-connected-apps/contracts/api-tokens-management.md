# Contract: Token and connection management (authenticated)

**Covers**: FR-001 to FR-006, FR-010, FR-026, FR-036, FR-039, FR-043, FR-045, FR-047 to FR-049, FR-052, FR-056
**Used by**: the web app settings panels, Zulip API clients, and the approver Requests tab.

Conventions follow the existing Zulip REST API: JSON responses with `"result": "success"` or `"result": "error"` and a `msg` field; errors use the existing error envelope. All endpoints are declared in `zproject/urls.py` with `rest_path` and document their scopes through view flags (research D4). OpenAPI entries go in `zerver/openapi/zulip.yaml` with changelog entries (`.claude/rules/api-changelog.md`).

## Authentication

- `/api/...` routes: HTTP Basic with `email:secret`, where the secret is either a Full access key (unchanged) or a `zt_` token (new). Token callers are subject to the scope flag rules below.
- `/json/...` routes: session only. Token secrets are not accepted here (research D20).

## Scope declaration

Each operation declares the scopes it needs as a `rest_path` view flag. A token caller needs every declared scope. An operation with no declared scope refuses token callers (FR-009). Full access keys bypass this check (FR-010).

| Scope | Meaning in the beta (FR-002) |
|-------|------------------------------|
| `messages:read` | Read messages, history and search; receive message events |
| `messages:send` | Send messages and webhook posts; covers channel and direct messages (spec Assumptions) |
| `messages:manage` | Edit, delete and move messages |
| `channels:read` | Read channel metadata and subscriptions |
| `channels:manage` | Create, change and archive channels |
| `users:read` | Read user profiles and presence |
| `users:manage` | Create, deactivate and change users |
| `organization:manage` | Organization settings |
| `uploads:read` | Read uploaded files |

The scope catalog is defined in the scope module (plan.md source layout) and is the only source of scope names.

## Endpoints

### `GET /api/v1/api_tokens/me`

Returns the calling token's own information, including its channel list and scopes, so client libraries can set up channel-limited event queues automatically (FR-015).

- Auth: any valid token or Full access key.
- Scopes: none required beyond authentication.
- Response `200`: `{ "result": "success", "id", "name", "kind", "scopes": [...], "channel_ids": [...] | null, "expires_at", "rotation_interval_days" }`.

### `GET /api/v1/api_tokens`

Lists tokens. Non-administrators see tokens where they are the token's user or requester. Administrators see all tokens in the organization (FR-045).

- Scopes: none beyond authentication for full access keys; tokens require `users:read`.
- Query: `kind` (optional), `include_revoked` (default false).
- Response `200`: `{ "tokens": [ { "id", "name", "kind", "user_id", "requester_id", "approver_id", "scopes", "channel_ids", "expires_at", "revoked_at", "secret_last4", "rotation_interval_days", "last_used_at" } ] }`. Never includes a secret or hash.

### `POST /api/v1/api_tokens`

Creates a personal or bot-owned token. Returns the secret exactly once (FR-006).

- Refused for guests (FR-051), when the caller is not in `can_create_api_tokens_group` (FR-047), when the user has 50 active tokens or the bot has 10 (FR-005), or when `API_TOKENS_ENABLED` is off (FR-050).
- Body: `name` (≤ 60 chars), `scopes` (non-empty subset), `channel_ids` (optional; each must be accessible to the caller, FR-013), `expires_in_days` (7, 30, 90 or 365) or `expires_at` (ISO 8601), `rotation` (optional: `interval_days` 1 to 90, `hook_url` https only), `owner_user_id` (optional, for bots the caller owns).
- Capped by `api_token_max_lifetime_days` when set (FR-040): expiry beyond the maximum is refused with a message that states the limit.
- Response `200`: `{ "id", "secret": "zt_…", "rotation_signing_secret"?: "…" (only when rotation is set, shown once), "secret_last4", … }`.
- Side effects: an `ApiTokenActivity` row `created`; an email receipt to the token's user with name, scopes, channels, expiry and a zuliprc (FR-053), never for the Full access key.

### `GET /api/v1/api_tokens/{token_id}`

Returns one token's details. The secret is never shown again; only `secret_last4` is returned (FR-006).

- Visible to the token's user, its requester, and administrators. Others receive `404`, not `403`, so the token cannot be discovered (FR-052, User Story 6 scenario 7).

### `PATCH /api/v1/api_tokens/{token_id}`

Renames, changes channels and expiry, and changes or turns off rotation settings (FR-052, FR-028).

- Visible to the same people as above.
- Changes to scopes are not allowed here; use the connection extension flow (FR-025) for connections, and create a new token for personal tokens.
- Channel additions are checked as in creation (FR-013). Removals take effect on the next request (FR-014).
- Activity: `scopes_changed` for scope or channel changes.

### `POST /api/v1/api_tokens/{token_id}/rotate`

Rotates now. Creates a new secret, keeps the previous one valid for 24 hours, and triggers hook delivery if a hook is set (FR-029, FR-030).

- Returns `200` with `{ "secret": "zt_…" }` only when no hook is set; with a hook set, the secret is delivered to the hook and the response is `202` with `{ "delivery": "queued" }`. The secret is never returned to the caller when a hook exists, to keep one delivery path.
- Refused for revoked or expired tokens (edge case: no rotation).

### `POST /api/v1/api_tokens/{token_id}/rotation/test`

Sends a test delivery to the hook. Does not rotate and does not change the secret (FR-034).

- Response `200`: `{ "status_code": 200, "response_body": "…" (truncated to 1 KB), "redirected": true|false }`. Sent through the same function as real deliveries (FR-035, research D10).

### `POST /api/v1/api_tokens/{token_id}/revoke`

Revokes immediately (FR-036). Activity: `revoked`.

### `DELETE /api/v1/api_tokens/{token_id}`

Same as revoke for personal and bot tokens. For connections use the disconnect endpoint below.

### `POST /api/v1/api_tokens/{token_id}/disconnect`

For connections: revokes the token and removes the connection from every list immediately (FR-037, FR-042).

- Visible to the token's user, requester and administrators (FR-036). Other members get `404`.

### `GET /api/v1/api_tokens/{token_id}/activity`

Returns activity events and sampled endpoint usage for the last 90 days (FR-043, FR-044).

- Response `200`: `{ "events": [ { "event_type", "actor_id", "ip_address", "details", "created_at" } ], "endpoints": [ { "endpoint", "hour", "count", "last_ip_address" } ] }`.

## Organization and user pages (web app, `/json` session)

These are used by the web app and are not part of the public API. They are listed so the Requests tab can be tested.

| Method and path | Purpose | Who |
|-----------------|---------|-----|
| `GET /json/app_connection_requests` | List requests for the Requests tab | Approvers (`can_approve_app_connections_group`), FR-021 |
| `POST /json/app_connection_requests/{id}/decision` | Body `decision`: `approve` or `decline`. First decision wins; later ones return `409` | Approvers; the requester may decline their own (FR-021, User Story 4 scenario 6) |
| `GET /json/user_profile/{user_id}/api_tokens` | Tokens and connections for a user's profile | Administrators (FR-045, User Story 6 scenario 4) |

## Errors

| Situation | Response |
|-----------|----------|
| Token lacks the operation's scope | `403` with the existing authorization error shape, and a message that names the missing scope |
| Token expired, revoked, rotated out or unknown | `401` with the same error a wrong API key gets today (FR-008) |
| Operation declares no scope | Token refused as `403` (FR-009) |
| Channel outside the token's list | Refused as an authorization error (SC-002) |
| Feature disabled | `403` with a message that the feature is disabled on this server (FR-050) |
