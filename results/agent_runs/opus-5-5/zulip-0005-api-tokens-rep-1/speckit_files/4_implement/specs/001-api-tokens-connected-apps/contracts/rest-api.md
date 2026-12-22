# Contract: REST API

**Feature**: `001-api-tokens-connected-apps` | **Plan**: [../plan.md](../plan.md)

These are the public HTTP interfaces this feature adds or changes. The normative
specification will be written in `zerver/openapi/zulip.yaml` during
implementation, with `api_docs/changelog.md` entries following
`.claude/rules/api-changelog.md`. This file is the design contract those entries
must match.

## Conventions

- **Response envelope**: all responses use Zulip's usual
  `{"result": "success"|"error", "msg": ..., "code": ...}` envelope.
- **Paths**: given without a prefix, they exist under both `/api/v1/` and
  `/json/` (`v1_api_and_json_patterns`).
- **Auth column**:
  - **Session/Full key**: a signed-in session or HTTP Basic with the user's Full
    access key. **A `zt_` token is refused** (403 `MISSING_SCOPE`), per FR-013.
  - **Token**: HTTP Basic `email:zt_…`.
  - **None**: unauthenticated and rate limited.
  - **Poll secret**: the `poll_secret` parameter.
- **Disabled feature**: when `API_TOKENS_ENABLED` is false, every endpoint below
  returns 400 `API_TOKENS_DISABLED`, and token auth fails with
  401 `INVALID_API_KEY`.

## Changed behaviour of existing interfaces

| Interface | Change |
|---|---|
| HTTP Basic auth (`/api/v1/*`) | The password field accepts `zt_` + 40 base62 characters, as well as the 32-character Full access key. Invalid, expired, revoked or rotated-out tokens, and tokens for another realm, get **401 `INVALID_API_KEY`**, the same as a wrong key (FR-007). |
| `?api_key=` on incoming webhook URLs and `/user_uploads/…` | Accepts tokens. Webhooks require `messages:send`, and the destination channel must be in the token's channel list; a DM fallback to the bot owner is refused. Uploads require `uploads:read`. |
| Every endpoint used with a token | Refused with **403 `MISSING_SCOPE`** (`{"required_scope": "<scope>" \| null}`) when the endpoint is undeclared, forbidden to tokens, or the token lacks the scope. Refused with **403 `CHANNEL_LIMITED_TOKEN_NOT_ALLOWED`** when the endpoint cannot be limited to channels and the token is channel-limited. |
| Channel-limited token on message/channel endpoints | DMs and channels outside the list behave as if inaccessible: the usual "Invalid message(s)" or "Invalid channel ID" errors, and filtered result sets. See [events.md](./events.md) for `/register` and `/events`. |
| `POST /register` | New fields: `server_api_tokens_enabled` (bool), `realm_can_create_api_tokens_group`, `realm_can_approve_api_connections_group` (group-setting values) and `realm_max_api_token_lifetime_days` (int \| null). |
| `PATCH /realm` | Accepts the three new realm settings above. `can_approve_api_connections_group` is owner-only. |
| Full access key endpoints (`fetch_api_key`, `users/me/api_key/regenerate`, bot `api_key`) | No behaviour change (FR-010). They are refused for tokens. |

## Token management (Session/Full key, except `GET /api_tokens/me`)

### `GET /api_tokens`

Lists the caller's active tokens. This includes bot tokens for bots the caller
owns, and connections where the caller is the token's user or the requester.

**Response**: `{"api_tokens": [ApiToken, ...]}`.

`ApiToken` object:

```json
{
  "id": 17,
  "kind": "personal" | "bot" | "connection",
  "name": "Report script",
  "user_id": 10,
  "requested_by_user_id": null,
  "approved_by_user_id": null,
  "created_by_user_id": 10,
  "app_name": null,
  "scopes": ["messages:read"],
  "channel_ids": [12, 15] | null,
  "date_created": 1765536000,
  "expires_at": 1768128000,
  "last_used_at": 1765540000 | null,
  "secret_last_four": "a9Fq",
  "rotation_interval_days": 30 | null,
  "next_rotation_at": 1768128000 | null,
  "rotation_hook_url": "https://vault.example.com/hook" | null,
  "can_modify": true
}
```

- `channel_ids` is `null` when the token is not channel-limited. An empty list
  means it is limited to no channels.
- `can_modify` is `false` for requesters who are not the token's user (FR-027).
- Secrets and signing secrets are **never** present.

### `POST /api_tokens`

Creates a token.

**Parameters**:

| Name | Type | Required | Notes |
|---|---|---|---|
| `name` | string ≤ 60 | yes | |
| `scopes` | JSON list of scope strings | yes | Non-empty; see [scopes.md](./scopes.md) |
| `channel_ids` | JSON list of int | no | Omitted means not channel-limited |
| `expires_in_days` | int ∈ {7, 30, 90, 365} | one of these two | |
| `expires_at` | int (UNIX time) | one of these two | Must be in the future |
| `bot_id` | int | no | Create a token for an owned bot (US7) |
| `rotation_interval_days` | int 1–90 | no | |
| `rotation_hook_url` | https URL | no | Only with `rotation_interval_days` |

**Response**:

```json
{"api_token": ApiToken, "secret": "zt_…", "rotation_signing_secret": "…" | null}
```

The secret is returned **only here**, at rotation and at claim (FR-006).

**Errors**:
- 400 `TOKEN_LIMIT_REACHED`: 50 per user, 10 per bot.
- 400 `EXPIRY_EXCEEDS_REALM_MAXIMUM`, with `max_lifetime_days`.
- 400 "Invalid channel ID" for channels the user can't access.
- 400 invalid scope.
- 400 non-https hook URL.
- 403 when the caller isn't in `can_create_api_tokens_group`, is a guest, or
  doesn't own the bot.

### `PATCH /api_tokens/{token_id}`

Updates a token. Takes `name`, `scopes`, `channel_ids` (JSON list or `null` to
remove the limit), `expires_at`/`expires_in_days`, `rotation_interval_days`
(int or `null`) and `rotation_hook_url` (string or `null`), with the same
validation as `POST`.

**Response**: `{"api_token": ApiToken, "rotation_signing_secret": "…" | null}`.
The signing secret is present only when rotation-with-hook was just enabled or
the hook URL changed (FR-032).

Requesters of approver-backed connections get 403 (FR-027).

Changes take effect on the next request, and the token's event queues are
discarded (FR-018).

### `DELETE /api_tokens/{token_id}`

Revokes a token, or disconnects it when the caller is a requester. Allowed for
the token's user, the requester and realm admins (FR-037).

### `POST /api_tokens/{token_id}/rotate`

Rotates manually. Not allowed for a requester who is not the token's user.

**Response**: `{"secret": "zt_…", "previous_secret_valid_until": 1765622400}`.

### `POST /api_tokens/{token_id}/test_delivery`

Sends a sample signed payload to the hook (FR-035). Takes an optional
`rotation_hook_url` to test an unsaved URL.

**Response**: `{"delivered": bool, "status_code": int | null, "error": "timeout" | "refused" | "redirect_not_allowed" | null}`.
The response body is never returned.

Rate limited (`api_token_test_delivery_by_user`).

### `POST /api_tokens/test_delivery`

Sends a sample payload to a hook URL that hasn't been saved to a token yet,
e.g. while creating a token (D7). Requires `rotation_hook_url` and permission to
create tokens. The payload has `"test": true`, `"token_id": null` and the
`zt_TEST…` placeholder secret, and is signed with a throwaway key.

**Response**: the same as `POST /api_tokens/{token_id}/test_delivery`.

Rate limited (`api_token_test_delivery_by_user`, shared with the endpoint above).

### `GET /api_tokens/{token_id}/activity`

**Response**:

```json
{"events": [{"event_type": "created", "acting_user_id": 10 | null, "ip_address": "…" | null, "endpoint": "GET /api/v1/messages" | null, "timestamp": 1765536000, "extra_data": {}}]}
```

Visible to the token's user, the requester and admins. Admins can also see it for
revoked tokens within the 90-day retention (FR-040).

### `GET /api_tokens/me` (Token only)

**Response**:

```json
{"api_token": {"id": 17, "name": "…", "scopes": [...], "channel_ids": [...] | null, "expires_at": 1768128000}}
```

This is the only token-management endpoint usable with a token (FR-014). With a
Full access key or a session it returns 400 `NOT_AUTHENTICATED_WITH_TOKEN`.

## Administration (Session/Full key, realm administrators)

| Endpoint | Purpose |
|---|---|
| `GET /realm/api_tokens` | Every active token and connection in the realm (FR-041). Takes optional `user_id` and `include_revoked` (revoked within 90 days). Returns `ApiToken` objects |
| `GET /users/{user_id}/api_tokens` | A user's tokens and connections, including for deactivated users (US5-4) |
| `DELETE /api_tokens/{token_id}` | As above; administrators may revoke any token in the realm |

## Connection requests

### App-facing (`/api/v1/` only, no session, CSRF-exempt)

#### `POST /api/v1/connection_requests` (None, or Token for extension)

**Parameters**:
- `app_name` (≤ 60)
- `scopes` (JSON list)
- `channel_ids` (JSON list, optional)
- `expires_in_days` (optional)
- `rotation_hook_url` (optional, https)

If an `Authorization: Basic email:zt_…` header is present, the request
**extends** that token's connection (FR-026). The token must be an active
`kind=connection` token in this realm; otherwise the response is
401 `INVALID_API_KEY`.

**Response**:

```json
{"request_id": "<32 base62>", "poll_secret": "zp_<40 base62>", "connect_url": "https://<realm>/connect/<request_id>", "expires_at": 1765622400}
```

**Rate limits**: `api_connection_request_by_ip` and
`api_connection_request_by_realm` return 429 `RATE_LIMIT_HIT`.

#### `PATCH /api/v1/connection_requests/{request_id}` (Poll secret)

Takes `poll_secret` plus any of `scopes`, `channel_ids`, `expires_in_days` and
`rotation_hook_url`.

Only allowed while the status is `pending` or `needs_approval`. It increments the
`version`, and `needs_approval` returns to `pending` (FR-020).

**Response**: `{"status": "pending", "version": 3}`.

#### `POST /api/v1/connection_requests/{request_id}/claim` (Poll secret)

**Response**, one of:

```json
{"status": "pending" | "needs_approval" | "declined" | "expired" | "claimed"}
{"status": "approved", "secret": "zt_…", "email": "<token user's API email>", "token_id": 17, "site": "https://…"}
```

- The `approved` response is returned **exactly once**. That transition
  atomically moves the request to `claimed` (FR-025).
- An extension claim returns
  `{"status": "claimed", "token_id": 17, "extended": true}` with no secret.
- An unknown `request_id` and a wrong `poll_secret` get an identical
  404 `BAD_CONNECTION_REQUEST`.
- Rate limited by `api_connection_claim_by_ip`.

### User-facing (Session/Full key)

| Endpoint | Who | Behaviour |
|---|---|---|
| `GET /connection_requests/{request_id}` | Any non-guest member of the realm | Returns the request with `version`, `app_name`, `scopes`, `channels` (`{id, name}` only for channels the viewer can see), `rotation_hook_url`, `expires_at`, `status`, `ungrantable: {scopes:[…], channel_ids:[…]}` and `can_connect: bool` |
| `POST /connection_requests/{request_id}/connect` | Requesting member | Takes `version`. Requires an empty ungrantable set, otherwise 400 `NEEDS_APPROVAL`. Then `approved`, with the member as the token's user |
| `POST /connection_requests/{request_id}/ask_admin` | Requesting member | Takes `version`. Then `needs_approval`, and the approver group gets Notification Bot DMs |
| `GET /connection_requests` | Members of `can_approve_api_connections_group` | Lists `needs_approval` requests for the **Requests** tab |
| `POST /connection_requests/{request_id}/approve` | Approver | Takes `version` and optional `expires_at` (earlier only, ≤ realm maximum). The approver must be able to grant every item. Then `approved`, with the approver as the token's user and the member as `requested_by` |
| `POST /connection_requests/{request_id}/decline` | Approver | Takes `version`. Then `declined`, and the requester is notified |

**Errors**:
- 409 `CONNECTION_REQUEST_CHANGED` when the version is stale. It includes the
  current request object, so the UI can re-render (US4-5).
- 409 `CONNECTION_REQUEST_ALREADY_DECIDED` for a concurrent decision.
- 400 `CONNECTION_REQUEST_EXPIRED`.
- 403 for guests (FR-029) and non-approvers.

## Web pages (non-API)

| Path | Behaviour |
|---|---|
| `GET /connect/{request_id}` | Login-required page; the user is redirected to login with `next=`. Renders the connect screen: app name with an unverified-name notice, plain-language scopes, channels, expiry, hook URL, **Needs approval** badges, and a **Connect** or **Ask an administrator** button. The form posts to the `/json/connection_requests/{id}/connect` or `ask_admin` endpoints with the `version`. Unknown or expired requests show a generic "This connection request is invalid or has expired" message. |

## New error codes (`zerver/lib/exceptions.py:ErrorCode`)

- `MISSING_SCOPE`
- `CHANNEL_LIMITED_TOKEN_NOT_ALLOWED`
- `TOKEN_LIMIT_REACHED`
- `EXPIRY_EXCEEDS_REALM_MAXIMUM`
- `API_TOKENS_DISABLED`
- `NOT_AUTHENTICATED_WITH_TOKEN`
- `BAD_CONNECTION_REQUEST`
- `CONNECTION_REQUEST_CHANGED`
- `CONNECTION_REQUEST_ALREADY_DECIDED`
- `CONNECTION_REQUEST_EXPIRED`
- `NEEDS_APPROVAL`
