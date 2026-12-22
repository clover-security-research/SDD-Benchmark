# Contract: API token REST endpoints

**Feature**: `001-api-tokens-connected-apps` | See [data-model.md](../data-model.md) for field definitions.

These endpoints are added to `zproject/urls.py` with `rest_path()` (so they exist under both `/api/v1/` and `/json/`), implemented in `zerver/views/api_tokens.py`, and documented in `zerver/openapi/zulip.yaml` with `**Changes**: New in Zulip 14.0 (feature level ZF-XXXXXX).` plus an `api_docs/unmerged.d/ZF-XXXXXX.md` entry. Response envelopes follow Zulip convention (`{"result": "success", "msg": "", ...}`; errors `{"result": "error", "msg", "code", ...}`).

When `settings.API_TOKENS_ENABLED` is `False`, every endpoint here returns `400 {"code": "BAD_REQUEST", "msg": "API tokens are disabled on this server."}`.

## Authentication rules for these endpoints

| Endpoint | Session / Full access key | API token |
|---|---|---|
| `GET /api_tokens/current` | ✗ (400, "Not authenticated with an API token") | ✓ any scope (FR-011 exception) |
| `POST /api_tokens/current/update_request` | ✗ | ✓ connection tokens only (FR-029) |
| All other endpoints below | ✓ | ✗ `403 MISSING_TOKEN_SCOPE` with `"scope": null` (credential management, FR-011) |

## Shared object: `ApiToken`

```json
{
  "id": 42,
  "kind": "personal",                     // "personal" | "bot" | "connection"
  "name": "Report script",
  "app_name": null,                        // connections: app-provided, unverified
  "user_id": 10,                           // token's user
  "requested_by_user_id": null,
  "approved_by_user_id": null,
  "created_by_user_id": 10,
  "scopes": ["read_messages"],
  "channel_ids": null,                     // null = no channel limit; else non-empty list
  "date_created": 1765530000,
  "expires_at": 1768122000,                // null = no expiry
  "last_used_at": null,                    // null = never used
  "secret_last_four": "a1B2",
  "revoked_at": null,
  "revoked_by_user_id": null,
  "revocation_reason": null,               // "user" | "admin" | "requester" | "user_deactivated" | "requester_deactivated" | "password_changed" | "unclaimed"
  "rotation": null | {
    "interval_days": 30,
    "next_rotation_at": 1768122000,
    "destination": "https://vault.example.com/v1/secret/zulip",
    "previous_secret_valid_until": null
  },
  "can_edit": true                          // false for requesters of elevated connections and admins viewing others
}
```

Never present in any response: `secret` (except as noted), `previous secret`, `rotation_signing_secret` (except as noted), poll secrets (FR-044).

## Endpoints

### `GET /api_tokens/current`

Token-authenticated only. Returns `{"api_token": {"id", "name", "scopes", "channel_ids", "expires_at"}}` for the calling token.

### `GET /api_tokens`

Lists tokens visible to the caller: tokens whose user is the caller, tokens of bots the caller owns, and connections the caller requested. Query params:

- `include_revoked` (bool, default false): include revoked tokens still in live lists (≤30 days).
- `user_id` (int, admin only): list a given user's tokens (user profile tab).
- `all` (bool, admin only): every token in the realm (organization page, US6).

Response: `{"api_tokens": [ApiToken, ...]}`.

### `POST /api_tokens`

Create a personal or bot token.

| Param | Type | Required | Validation |
|---|---|---|---|
| `name` | string | yes | 1–60 chars |
| `scopes` | JSON list of scope names | yes | non-empty, known names |
| `channel_ids` | JSON list of int | no | if present: non-empty; every channel accessible to the token's user |
| `expires_in_days` / `expires_at` | int / timestamp | one required if realm has a max lifetime | ≤ realm max; in the future |
| `user_id` | int | no | must be a bot owned by caller (FR-001) |
| `rotation_interval_days` | int | no | 1–90 |
| `rotation_destination` | string | no | https, allowed destination (research R8) |

Caller must be in `can_create_api_tokens_group` and not a guest (bot tokens: caller must own the bot). Limits: 50 active per human, 10 per bot (FR-005).

Response:

```json
{"result": "success", "msg": "", "api_token": ApiToken, "secret": "zt_…", "rotation_signing_secret": "…" | null}
```

Errors: `400 BAD_REQUEST` with messages such as `"Maximum token lifetime is 90 days."`, `"You can have at most 50 active API tokens."`, `"Invalid channel ID"` (used identically for nonexistent and inaccessible channels), `"Destination is not allowed."`, `"Rotation destination must use https."`; `403 UNAUTHORIZED_PRINCIPAL`-style `"Insufficient permission"` for group/guest.

### `PATCH /api_tokens/{token_id}`

| Param | Who | Notes |
|---|---|---|
| `name` | token's user, bot owner, requester | |
| `scopes` | token's user / bot owner | narrowing or widening within the user's own permissions; connections may only narrow here (widening via update request, FR-029) |
| `channel_ids` | token's user / bot owner | `[]` rejected; `null` removes limit (counts as widening) |
| `expires_at` | token's user / bot owner | ≤ realm max |
| `rotation_interval_days`, `rotation_destination` | token's user / bot owner | enabling rotation returns `rotation_signing_secret` once |

Takes effect on the next request; invalidates the token's event queues (research R5). Response `{"api_token": ApiToken, "rotation_signing_secret"?: string}`.

### `DELETE /api_tokens/{token_id}`

Revoke/disconnect. Allowed for token's user, bot owner, requester (elevated connection), and realm admins (FR-038). Immediate. Response `{}`.

### `POST /api_tokens/{token_id}/rotate`

Token's user / bot owner only. Returns `{"api_token": ApiToken, "secret": "zt_…"}`. The previous secret stays valid for 24 hours (FR-031, FR-032).

### `POST /api_tokens/{token_id}/test_delivery`

Token's user / bot owner only; rate-limited. Sends the sample payload ([rotation-delivery.md](./rotation-delivery.md)). Response:

```json
{"delivery": {"status_code": 200 | null, "result": "success" | "failure" | "not_allowed" | "redirect_not_followed" | "timeout"}}
```

### `GET /api_tokens/{token_id}/activity`

Token's user, bot owner, requester (lifecycle only, no IPs), admins. Query: `anchor`, `num_before` style pagination via `before_id` + `limit` (≤ 200). Response `{"activity": [{"id", "event_type", "acting_user_id", "event_time", "ip_address"?, "endpoint"?, "extra_data"}], "found_oldest": bool}`.

## Scope enforcement errors (all endpoints)

A token request to an endpoint whose policy requires a scope the token lacks:

```http
HTTP/1.1 403
{"result": "error", "code": "MISSING_TOKEN_SCOPE", "scope": "send_messages",
 "msg": "This API token does not have the 'Send messages' scope."}
```

Endpoint with no declared policy, forbidden credential-management endpoint, or non-channel-aware endpoint used by a channel-limited token:

```http
HTTP/1.1 403
{"result": "error", "code": "MISSING_TOKEN_SCOPE", "scope": null,
 "msg": "This endpoint is not available to API tokens."}           // or "...to channel-limited API tokens."
```

Expired, revoked, rotated-out, unknown, wrong-email or wrong-realm tokens: unchanged existing `401 {"code": "UNAUTHORIZED", "msg": "Invalid API key"}` (FR-008).

Channel-limited access to an excluded message by ID: the existing `"Invalid message(s)"` error, identical to a nonexistent message (US2 AS1). Sending outside the list: `400 "You do not have permission to post in this channel."` / `"This API token cannot send direct messages."`.

## Realm settings (existing endpoint `PATCH /realm`)

New parameters `can_create_api_tokens_group`, `can_approve_api_token_connections_group` (group-setting value format, owners only for the latter) and `max_api_token_lifetime_days` (`null` | 30 | 90 | 180 | 365). Returned in `POST /register` `realm_*` state and `realm` `update_dict` events as for other group settings. `POST /register` also returns `server_api_tokens_enabled: bool`.
