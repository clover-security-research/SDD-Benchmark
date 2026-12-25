# Contract: REST API

Paths are under `/api/v1` and `/json` unless shown with a prefix. Full schemas belong in `zerver/openapi/zulip.yaml`. All responses use Zulip's standard envelope. Times are UNIX timestamps.

When `API_TOKENS_ENABLED` is false, every endpoint here returns "API tokens are disabled on this server."

A token the caller may not see is reported as `Invalid token ID`, exactly like one that does not exist.

## Token object

```json
{
  "id": 12,
  "kind": "connection",
  "name": "Fleet Dashboard",
  "user_id": 10,
  "requester_id": 31,
  "approver_id": 10,
  "scopes": ["messages:read", "users:read"],
  "channel_ids": [4, 9],
  "last_four": "x7Qa",
  "date_created": 1798156800,
  "expires_at": 1814313600,
  "exceeds_max_lifetime": false,
  "last_used_at": 1798160000,
  "rotation": {"hook_url": "https://…", "interval_days": 30, "next_at": 1800748800},
  "is_active": true,
  "revoked_at": null,
  "revoked_reason": null
}
```

`channel_ids: null` means no channel limit and `[]` means no channels. Channels the viewer cannot access are left out and counted in `hidden_channel_count`. Hook URLs are shown only to those who can edit them, the requester and administrators.

## Tokens

### `GET /tokens`

Parameters: `scope` = `own` (default) or `organization` (administrators); `include_revoked` (administrators); `user_id` (administrators, for user profiles). Returns `tokens`.

### `POST /tokens`

| Parameter | Notes |
|---|---|
| `name`, `scopes` | Required |
| `bot_id` | Creates the token for a bot the caller owns |
| `channel_ids` | Omit for no limit |
| `expires_in_days` or `expires_at` | Exactly one |
| `rotation_hook_url`, `rotation_interval_days` | Given together |

Returns the token object, `secret`, and `signing_secret` if rotation is on.

### `PATCH /tokens/{id}`

Accepts `name`, `channel_ids`, `remove_channel_limit`, `expires_at`, `rotation_hook_url` and `rotation_interval_days`. `scopes` is rejected. Turning rotation on returns `signing_secret`. The requester of an elevated connection can send only `name`.

### `POST /tokens/{id}/rotate`

Parameter `end_previous_immediately`. Returns `secret` and `previous_valid_until`. For the requester of an elevated connection, the response has no secret, the new one goes to the approved hook, and the call fails if there is none. They cannot end the previous secret immediately, since that could cut off the app before delivery. For the same reason, they cannot rotate again until the previous secret has stopped working.

### `POST /tokens/{id}/test_delivery`

Returns `status_code` or `error`. `response_body` (plain text, at most 1,000 characters) is included only for administrators.

### `DELETE /tokens/{id}`

Revokes or disconnects. Repeating it succeeds.

### `GET /tokens/me`

Scoped tokens only. Returns `id`, `name`, `scopes`, `channel_ids` and `expires_at`.

### `GET /json/tokens/{id}/activity`

Added to the PRD's list to support FR-090. Returns lifecycle events, usage samples, and audit log actions made with the token, newest first, in pages. For the requester of an elevated connection, IP addresses are included for the app's own requests and the requester's own actions only.

## Requests: app side

No sign-in. The organization comes from the subdomain. The polling secret goes in the request body.

### `POST /api/v1/token_requests`

| Parameter | Notes |
|---|---|
| `app_name`, `scopes` | Required |
| `channels` | Names or IDs |
| `expires_in_days` | |
| `rotation_hook_url`, `rotation_interval_days` | Interval defaults to 30 |
| `add_to_connection` | A token ID. The caller must authenticate with that connection's current token |

```json
{
  "request_id": "…",
  "polling_secret": "…",
  "connect_url": "https://chat.example.com/connect/…",
  "expires_at": 1798243200
}
```

An addition contains only the new scopes and channels; expiry and hook parameters are rejected. Unknown channels are accepted without comment.

### `PATCH /api/v1/token_requests/{id}`

`polling_secret`, plus any of `add_scopes`, `remove_scopes`, `add_channels` and `remove_channels`. A channel is removed by the name or ID it was added with, so that the app cannot learn which name belongs to which ID. Returns `version`. Fails once decided, and if no scope would remain.

### `POST /api/v1/token_requests/{id}/claim`

`polling_secret`. Returns `status`: `pending`, `declined`, `expired` or `claimed`. The one successful claim returns:

```json
{
  "status": "approved",
  "token": "zt_…",
  "token_id": 12,
  "email": "leo@example.com",
  "site": "https://chat.example.com",
  "expires_at": 1814313600,
  "signing_secret": "…"
}
```

An approved addition returns `claimed` and no secret. A wrong ID or polling secret returns the same error. Apps should poll no more than every five seconds.

## Requests: people's side

Session only.

| Endpoint | Purpose |
|---|---|
| `GET /json/token_requests/{id}` | The connection screen. Added to the PRD's list |
| `POST /json/token_requests/{id}/escalate` | **Ask an administrator**, with `version`. Added to the PRD's list |
| `POST /json/token_requests/{id}/approve` | `version`, optional `expires_at` |
| `POST /json/token_requests/{id}/decline` | |
| `GET /json/token_requests` | Escalated requests, for approvers |

The request object marks each scope and channel `available` or `needs_approval`. An inaccessible or unknown channel appears only as `{"hidden": true}`. It also gives `version`, `status`, `requester_id`, and the identity the app will act as.

## Errors

| Code | HTTP | When |
|---|---|---|
| `INVALID_API_KEY` | 401 | Any unusable token |
| `API_TOKEN_ACCESS_DENIED` | 403 | Scope, channel or parameter not allowed |
| `API_TOKEN_LIMIT_REACHED` | 400 | 50 per person or 10 per bot; includes `limit` |
| `API_TOKEN_EXPIRY_TOO_LATE` | 400 | Includes `max_lifetime_days` |
| `API_TOKEN_REQUEST_CHANGED` | 409 | `version` is out of date; includes the current request |
| `API_TOKEN_REQUEST_DECIDED` | 409 | Someone else took or decided it; includes the outcome |

## Rate limits

New domains in `DEFAULT_RATE_LIMITING_RULES`:

| Domain | Limit |
|---|---|
| `api_token_request_by_ip` (propose, update) | 20 per hour |
| `api_token_claim_by_ip` | 60 per minute |
| `api_token_escalation_by_user` | 10 per day |
| `api_token_test_delivery_by_user` | 10 per hour |

## Organization settings

`PATCH /realm` and `POST /register` gain `can_create_api_tokens_group`, `can_approve_app_connections_group` and `max_api_token_lifetime_days`. `POST /register` also gains `server_api_tokens_enabled`.
