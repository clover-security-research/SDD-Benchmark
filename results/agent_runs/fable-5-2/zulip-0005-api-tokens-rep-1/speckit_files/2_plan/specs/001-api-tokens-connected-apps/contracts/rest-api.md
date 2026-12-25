# Contract: Token Management REST API

Endpoints for people managing tokens. They are available at `/api/v1/…` (Full access key) and
`/json/…` (web session). **None of them has a scope, so no API token can call them** (FR-006),
except the two routes under "For tokens themselves". All are refused with the standard
feature-disabled error when `API_TOKENS_ENABLED` is false.

The app-facing connection endpoints are in [connection-flow.md](./connection-flow.md). Final
parameter documentation is written in `zerver/openapi/zulip.yaml` during implementation, with an
`api_docs/unmerged.d/ZF-XXXXXX.md` changelog entry.

## Objects

### Token

```json
{
  "id": 17,
  "kind": "personal",
  "name": "Standup reporter",
  "user_id": 11,
  "scopes": ["messages:read"],
  "channel_ids": [4, 9],
  "unavailable_channel_count": 0,
  "expires_at": 1798761600,
  "created_at": 1790985600,
  "last_used_at": 1791000000,
  "secret_last_four": "x9Qd",
  "requested_by_user_id": null,
  "approved_by_user_id": null,
  "rotation_interval_days": null,
  "rotation_hook_url": null,
  "revoked_at": null,
  "can_edit": true,
  "can_widen": true
}
```

- `kind` is `personal`, `bot` or `connection`.
- `channel_ids` is `null` for a token with no channel limit. Channels the caller cannot see are
  left out and counted in `unavailable_channel_count`.
- No response other than the three "shown once" responses below ever contains a secret.

### Errors

| Code | HTTP | When |
|------|------|------|
| `API_TOKEN_INSUFFICIENT_ACCESS` | 403 | A valid token was used beyond its scopes or channels (FR-010). Carries no detail about what was refused. |
| `UNAUTHORIZED` / invalid API key | 401 | Unknown, expired, revoked or rotated-out token; wrong email or organization; feature off. Identical to a wrong API key. |
| `API_TOKEN_LIMIT_REACHED` | 400 | 50 active tokens for a user, or 10 for a bot. |
| `CONNECTION_REQUEST_CHANGED` | 409 | A decision named a version that is no longer current; response includes `current_version`. |
| `CONNECTION_REQUEST_ALREADY_DECIDED` | 400 | Another approver decided first, or the request expired. |
| `BAD_REQUEST` | 400 | Validation failures (name, unknown scope, expiry beyond the maximum, hook URL not `https`, channel not accessible). |

## Tokens

### `GET api_tokens`

| Parameter | Notes |
|-----------|-------|
| `scope` | `mine` (default): tokens the caller owns, tokens of bots they own, connections they requested. `organization`: every token; administrators only. |
| `user_id` | Administrators only: tokens whose user or requester is that user (used by the user profile). |
| `include_revoked` | Administrators only; includes tokens revoked within the last 90 days. |

Returns `{"api_tokens": [Token, …]}`.

### `POST api_tokens`

Creates a personal token, or a bot token when `bot_id` is given.

| Parameter | Notes |
|-----------|-------|
| `name` | 1–60 characters. |
| `scopes` | Non-empty list from the catalog. |
| `channel_ids` | Optional. When present, the token is channel-limited; an empty list is rejected. |
| `expires_in_days` or `expires_at` | Exactly one. Not beyond the organization maximum. |
| `bot_id` | Optional; the caller must own the bot. |
| `rotation_interval_days`, `rotation_hook_url` | Optional; see `PATCH`. |

Requires membership of `can_create_api_tokens_group` and a non-guest role.

Returns the Token plus, **once**: `secret`, `email` (the identity it must be used with) and, if
rotation was turned on, `rotation_signing_secret`.

### `GET api_tokens/<token_id>`

Returns one Token. Visible to the token's user, the owner of its bot, its requester and
administrators.

### `PATCH api_tokens/<token_id>`

| Parameter | Token's user | Requester of an approver-backed connection | Administrator (other) |
|-----------|:---:|:---:|:---:|
| `name` | yes | yes | no |
| `scopes` (remove only) | yes | yes | no |
| `scopes` (add) | yes, within own access | no | no |
| `channel_ids` (remove) | yes | yes | no |
| `channel_ids` (add, or remove the limit) | yes | no | no |
| `expires_at` (earlier) | yes | yes | no |
| `expires_at` (later, within maximum) | yes | no | no |
| `rotation_interval_days`, `rotation_hook_url` | yes | yes | no |

Adding scopes to an approver-backed connection is never possible through this endpoint; it goes
through an expansion request. Turning rotation on returns `rotation_signing_secret` **once**.
Every change is recorded in the token's Activity and, for scopes, channels, expiry and rotation
hook, in the audit record.

### `DELETE api_tokens/<token_id>`

Revokes (for connections: disconnects). Allowed for anyone who can see the token. Takes effect on
the next request and on open event queues.

### `POST api_tokens/<token_id>/rotate`

Manual rotation. Allowed for those who may edit. Returns `secret` **once** and
`previous_secret_valid_until`. Does not change `expires_at`. Refused for an expired or revoked
token.

### `POST api_tokens/<token_id>/rotation_hook/test`

Optional `rotation_hook_url` to test a URL before saving it. Sends the sample payload from
[rotation-hook.md](./rotation-hook.md). Returns `{"status_code": 200, "response_excerpt": "…"}`
(excerpt at most 200 characters), or an error saying the destination was refused or unreachable.
Rate-limited per user.

### `GET api_tokens/<token_id>/activity`

Returns `{"activity": [{"event_type", "timestamp", "acting_user_id", "source_address",
"operation", "details"}, …]}`, newest first, paginated with `anchor` and `num_before`. Visible to
the token's user, the requester and administrators, including for revoked tokens within the
retention period (administrators).

## Connection requests (for signed-in users)

### `GET api_tokens/connection_requests`

Requests in `needs_approval` state, for members of `can_approve_api_token_connections_group`
(the **Requests** tab).

### `GET api_tokens/connection_requests/<request_id>`

The request as the caller may see it:

```json
{
  "request_id": "…",
  "version": 3,
  "status": "pending",
  "app_name": "Meridian Reports",
  "scopes": [{"scope": "messages:read", "needs_approval": false}],
  "channels": [{"channel_id": 4, "needs_approval": false}],
  "inaccessible_channel_count": 1,
  "expires_in_days": 90,
  "rotation_hook_url": null,
  "requester_user_id": null,
  "expands_token_id": null,
  "added_scopes": null,
  "added_channel_ids": null,
  "can_connect": false,
  "can_ask_administrator": true,
  "can_approve": false,
  "expires_at": 1791072000
}
```

Channels the caller cannot access appear only in `inaccessible_channel_count` (FR-025). For an
approver, `can_approve` is false and `missing_scopes` / `missing_channel_count` are given when the
approver lacks something (FR-028).

### Decisions

All take `version` and fail with `CONNECTION_REQUEST_CHANGED` if it is not current.

| Endpoint | Who | Effect |
|----------|-----|--------|
| `POST …/<request_id>/connect` | Eligible user, everything within their access | `approved`; the caller is the token's user, requester and approver. |
| `POST …/<request_id>/ask_administrator` | Eligible user | `needs_approval`; caller recorded as requester; approvers notified once. Rate-limited per user. |
| `POST …/<request_id>/approve` | Approver, everything within their access; optional `expires_in_days` within the maximum | `approved`; the approver is the token's user. For an expansion: only the token's user. |
| `POST …/<request_id>/decline` | Approver, or the user viewing a pending request | `declined`. |

None of these returns a secret.

## Organization settings

`PATCH realm` gains `can_create_api_tokens_group` (administrators),
`can_approve_api_token_connections_group` (owners only) and `api_token_max_lifetime_days`
(`null`, 30, 90, 180, 365). All three are refused when the request is made with a token. They
are delivered in `POST /register` realm data and realm update events like other realm settings,
together with `server_api_tokens_enabled`.

## For tokens themselves

### `GET api_tokens/self`

Any valid token. Returns its own `id`, `name`, `scopes`, `channel_ids`, `expires_at` and
`user_id`.

### `POST api_tokens/self/expansion_requests`

Connection tokens only. Parameters `scopes` and `channel_ids` to add. Proves possession because
the request is authenticated with the token. Returns `request_id`, `poll_secret`, `connect_url`
and `expires_at`, as in [connection-flow.md](./connection-flow.md).
