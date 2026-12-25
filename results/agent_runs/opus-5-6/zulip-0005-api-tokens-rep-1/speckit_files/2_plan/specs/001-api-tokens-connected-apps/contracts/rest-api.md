# Contract: REST API

Standard Zulip conventions apply: form-encoded parameters, JSON-encoded where not strings, `{"result", "msg", …}` responses, UNIX timestamps in seconds. Everything under `/api/v1/tokens` is also available under `/json/tokens` to the web app. All of it is documented in `zerver/openapi/zulip.yaml`.

## Using a token

A token is accepted wherever an API key is: as the HTTP Basic password with the user's email, or as `api_key` in the URL where that is supported today.

| Case | HTTP | `code` | Extra fields |
|---|---|---|---|
| Unknown, expired, revoked, rotated out, wrong organization, or tokens turned off | 401 | `INVALID_API_KEY` | |
| Missing scope | 403 | `API_TOKEN_SCOPE_REQUIRED` | `required_scope` |
| Operation not available to any token, or a refused parameter | 403 | `API_TOKEN_NOT_ALLOWED` | |
| Channel, message or file outside the channel list, or nonexistent (channel-limited tokens only) | 403 | `API_TOKEN_CHANNEL_NOT_ALLOWED` | |
| Allowed by the token but not by the user's permissions | As today | As today | |

Responses to Full access keys don't change.

## Token object

```json
{
  "id": 42,
  "name": "Standup reporter",
  "kind": "personal",
  "user_id": 10,
  "created_by_user_id": 10,
  "requester_id": null,
  "approver_id": null,
  "scopes": ["messages:read"],
  "allowed_channel_ids": [7, 9],
  "last_four": "x9Qa",
  "created_at": 1798156800,
  "expires_at": 1805932800,
  "last_used_at": null,
  "revoked_at": null,
  "exceeds_max_lifetime": false,
  "rotation": {
    "interval_days": 30,
    "hook_url": "https://secrets.example.com/zulip",
    "next_rotation_at": 1800748800,
    "status": "ok"
  }
}
```

`allowed_channel_ids` is `null` for no limit and `[]` for no channels. `rotation` is `null` when off; `status` is `ok`, `delivering` or `failing`. `kind` is `personal`, `bot` or `connection`. Channels in the list that the viewer can't access are omitted and counted in `hidden_channel_count`. The object never contains a secret.

## Tokens

These routes accept a session or a Full access key, never a token, except `GET /tokens/me`.

### `GET /tokens`

| Parameter | Notes |
|---|---|
| `scope` | `own` (default: the caller's tokens, their bots', and connections they requested) or `organization` (administrators) |
| `user_id` | Administrators; tokens belonging to or requested by that user |
| `include_history` | Administrators; adds revoked tokens past the live-list window |

Returns `tokens`. Revoked personal and bot tokens stay for 30 days; disconnected apps leave at once.

### `POST /tokens`

| Parameter | Required | Notes |
|---|---|---|
| `name`, `scopes` | Yes | |
| `bot_user_id` | No | A bot the caller owns |
| `channel_ids` | No | Omit for no limit |
| `expires_in_days` or `expires_at` | No | Not both. Default 90 days or the maximum. Above the maximum is an error |
| `rotation_interval_days`, `hook_url` | No | |

Returns `token` (object), `secret`, and `signing_secret` if a hook is set.

### `PATCH /tokens/{id}`

Accepts `name`, `channel_ids`, `expires_in_days`/`expires_at`, `rotation_interval_days` (`null` turns it off), `hook_url`, and `remove_channel_limit=true`, which can't be combined with `channel_ids`. Permissions follow the [table in the data model](../data-model.md#who-can-do-what-to-a-token). Returns `token`, plus `signing_secret` if the hook changed. `scopes` can't be changed.

### `POST /tokens/{id}/rotate`

`end_previous` (default false). Returns `previous_valid_until` and, for the token's user or bot owner only, `secret`. A requester gets `delivery: "pending"`, or an error if there is no hook.

### `POST /tokens/{id}/test_delivery`

Optional `hook_url` tests an address before saving it. Returns `delivered`, `status_code`, `error`, and `response_body` for administrators only. Limited to 5 a minute and 30 an hour per user.

### `DELETE /tokens/{id}`

Revokes or disconnects. Repeating it succeeds.

### `GET /tokens/me`

Any valid token. Returns `name`, `scopes`, `allowed_channel_ids`, `expires_at`. Listed channels the user can no longer access are left out.

### `GET /tokens/{id}/activity`

An addition to the spec's table, needed for the **Activity** tab. Parameters `before` and `limit` (at most 100). Returns `activity`: `event_type`, `acting_user_id`, `event_time`, `ip_address`, `endpoint`, `details`.

### Unknown tokens

A token the caller may not see gives the same error as one that doesn't exist: `400`, "Invalid token ID".

## Connection requests: app side

No account is needed. The organization comes from the host name. The poll secret goes in `poll_secret`, in the request body.

### `POST /token_requests`

| Parameter | Required | Notes |
|---|---|---|
| `app_name`, `scopes` | Yes | |
| `channels` | No | Names or IDs; stored as given and never validated in the response |
| `expires_in_days` or `expires_at` | No | Default 365 days. Reduced to the maximum rather than refused |
| `rotation_interval_days`, `hook_url` | No | |
| `connection_id` | No | Extends that connection. Requires HTTP Basic with its current token; only `scopes` and `channels` are then accepted |

Returns `request_id`, `poll_secret`, `connect_url`, `expires_at`, `version`.

A wrong or missing token, an unknown `connection_id`, or one belonging to another token all give the same `401` `INVALID_API_KEY`.

### `PATCH /token_requests/{id}`

Any of the parameters above except `connection_id`, which can't change. Returns the new `version`. Fails with `TOKEN_REQUEST_CLOSED` unless pending or awaiting an administrator.

### `POST /token_requests/{id}/claim`

| `status` | When | Also returned |
|---|---|---|
| `pending` | No decision yet, including while awaiting an administrator | |
| `approved` | The one successful claim | `secret`, `email`, `user_id`, `token` (object), `signing_secret` if a hook is set |
| `claimed` | Any later claim; also the result of an approved extension | |
| `declined`, `expired` | | |

A wrong poll secret and an unknown request give the same `404`.

### Limits

New rules in `DEFAULT_RATE_LIMITING_RULES`: creation 10 an hour per IP, updates 30 a minute per IP, claims 60 a minute per IP. Open requests are capped at 20 per IP and 500 per organization; only requests no signed-in user has acted on count toward the organization cap, so a flood can't block requests in progress.

## Connection requests: reviewer side

Session only; there is no `/api/v1` form.

### `POST /json/token_requests/{id}/approve`

| Parameter | Notes |
|---|---|
| `version` | Required; the version displayed |
| `action` | `connect`, `ask_administrator` or `approve_as_administrator` |
| `channel_ids` | The channels shown, or an approver's narrower choice |
| `expires_at` | Optional; may only shorten |

| Error `code` | Meaning |
|---|---|
| `TOKEN_REQUEST_CHANGED` | The version is out of date; `current_version` is included and the page reloads |
| `TOKEN_REQUEST_CLOSED` | Already decided or expired; includes who decided |
| `TOKEN_REQUEST_ACCESS_REQUIRED` | The reviewer lacks some of the access |
| `TOKEN_LIMIT_REACHED` | The request stays open |

`ask_administrator` is part of this route because the spec defines no other; it approves nothing.

### `POST /json/token_requests/{id}/decline`

Allowed for the requester and approvers, and for any eligible signed-in viewer of a request nobody has submitted.

### `GET /json/token_requests`

Approvers. Returns requests awaiting an administrator, latest version, each with `changes_since_submitted`.

## Changes to existing endpoints

| Endpoint | Change |
|---|---|
| `PATCH /realm`, `POST /register`, `realm` events | The three organization settings |
| `DELETE /users/{id}` | New optional `keep_connection_ids`. Anything not listed is revoked, so existing callers get the safe default |
