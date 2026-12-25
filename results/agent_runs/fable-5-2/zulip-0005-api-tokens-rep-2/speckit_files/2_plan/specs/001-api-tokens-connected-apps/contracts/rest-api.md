# Contract: REST API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Conventions follow the existing Zulip API: form-encoded parameters with JSON
values for non-strings, JSON responses with `result` and `msg`, errors with a
`code`. Every endpoint here is documented in `zerver/openapi/zulip.yaml` with
`**Changes**: New in Zulip 14.0 (feature level ZF-XXXXXX)` and an
`api_docs/unmerged.d/` changelog entry.

Authentication column:

- **session/key**: web session, or the Full access key over `/api/v1`. Never
  a token. Human users only.
- **session**: web session with CSRF token only (`/json/...` route).
- **none**: unauthenticated; organization taken from the request's subdomain.
- **token-self**: a token, acting on itself.

When `API_TOKENS_ENABLED` is false every endpoint here returns 404-equivalent
"feature not available" and token authentication fails as an invalid key.

## Using a token

A token secret is accepted wherever an API key is: HTTP basic auth as
`email:zt_…`, the `api_key` parameter of incoming webhook URLs, and the
`api_key` query parameter on upload URLs. Enforcement is identical on each.

### Errors

| Situation | HTTP | `code` | Notes |
|---|---|---|---|
| Unknown, expired, revoked or rotated-out secret; wrong email; wrong organization; deactivated user; feature off | 401 | `INVALID_API_KEY` | Byte-for-byte the response a wrong API key gets today. |
| Token lacks the scope the endpoint needs, or the endpoint is not available to tokens | 403 | `API_TOKEN_SCOPE_REQUIRED` | `msg`: "This token lacks the required scope." Includes `required_scope` when the endpoint has one. |
| Channel-limited token on an endpoint that cannot honour the limit, or a send/modify outside the list | 403 | `API_TOKEN_CHANNEL_NOT_ALLOWED` | `msg`: "This token is not allowed to do this." No detail about the target. |
| Reading something outside the channel list by id | 400 | existing `BAD_REQUEST` | Same message as a nonexistent message or channel. |

## Token self-description

### `GET /api/v1/api_tokens/me` — token-self

```json
{
  "result": "success", "msg": "",
  "name": "Acme reporting",
  "scopes": ["messages:read"],
  "allowed_channel_ids": [12, 15],
  "expires_at": 1814313600
}
```

`allowed_channel_ids` is `null` for a token without a channel list.

## Managing tokens

### Token object

```json
{
  "id": 41,
  "kind": "personal",
  "name": "Acme reporting",
  "user_id": 9,
  "scopes": ["messages:read"],
  "channel_ids": [12, 15],
  "expires_at": 1814313600,
  "created_at": 1798243200,
  "created_by_id": 9,
  "last_used_at": null,
  "secret_last_four": "x9Qd",
  "rotation_interval_days": null,
  "rotation_hook_url": null,
  "next_rotation_at": null,
  "previous_secret_valid_until": null,
  "requester_id": null,
  "approver_id": null,
  "app_name": null,
  "claimed": true,
  "can_edit": true
}
```

`kind` is `personal`, `bot` or `connection`. `channel_ids` is `null` when
there is no channel list. No field ever contains a secret, a hash or the hook
signing secret. For a requester viewing an elevated connection,
`rotation_hook_url` is reduced to its host and `can_edit` is false.

### `GET api_tokens` — session/key

Tokens the caller manages or can see: their own, those of bots they own, and
connections they requested. Returns `{"api_tokens": [Token, ...]}`.

### `POST api_tokens` — session/key

| Parameter | Required | Notes |
|---|---|---|
| `name` | yes | 1–60 characters. |
| `scopes` | yes | Non-empty list from the catalog. |
| `expires_at` or `expires_in_days` | yes | Within the organization maximum. |
| `channel_ids` | no | Omitted: no channel list. Present, even empty: channel-limited. |
| `bot_id` | no | Create for a bot the caller owns. |
| `rotation_interval_days` | no | 1–90. |
| `rotation_hook_url` | no | `https` only. |

Response: `{"api_token": Token, "secret": "zt_…", "rotation_hook_signing_secret": "…" | null}`.
`secret` appears only in this response. Errors: not permitted to create
tokens; a channel the token's user cannot access; limit of
50 (10 for a bot) reached; expiry beyond the maximum (the message states the
maximum).

Any catalog scope may be chosen. A scope whose actions the token's user is
not permitted to perform grants nothing, because every request is also
checked against that user's permissions at the time it is made (FR-004).

### `PATCH api_tokens/{id}` — session/key

`name`, `channel_ids`, `expires_at`, `rotation_interval_days`,
`rotation_hook_url` (each optional; `null` clears the last two). There is no
`scopes` parameter. Who may change what:

| Caller | Allowed |
|---|---|
| Token's user; owner of the token's bot | Everything above. |
| Requester of an elevated connection | `name` only. |
| Anyone else, including administrators | Nothing. |

Setting a new `rotation_hook_url` returns
`rotation_hook_signing_secret` once. Added channels must be accessible to the
token's user.

### `POST api_tokens/{id}/rotate` — session/key

Token's user or bot owner only. Parameter `keep_previous` (bool, default
false). Response `{"secret": "zt_…", "previous_secret_valid_until": … | null}`.
Refused for expired or revoked tokens. Does not change `expires_at`.

### `DELETE api_tokens/{id}` — session/key

Revoke or disconnect. Allowed for the token's user, the bot's owner, the
requester of the connection, and organization administrators.

### `POST api_tokens/{id}/rotation_hook/test` — session/key

Those who may edit the hook. Rate limited
(`rotation_hook_test_by_user`). Response:

```json
{"result": "success", "msg": "", "outcome": "delivered", "status_code": 200, "response_excerpt": "ok"}
```

`outcome` is `delivered`, `failed` or `destination_not_allowed`. In the last
case `status_code` and `response_excerpt` are absent. `response_excerpt` is
at most 1024 characters of text with control characters removed; clients
must render it as plain text.

### `GET api_tokens/{id}/activity` — session/key

Token's user, bot owner, requester, administrators. Returns
`{"activity": [{"event_type", "event_time", "acting_user_id", "capability", "ip_address", "details"}]}`,
newest first, paginated with `before` and `limit`.

### `GET realm/api_tokens` — session/key, administrators

Every token and connection in the organization. Parameters: `user_id`
(filter to tokens belonging to or requested by one user),
`include_revoked` (bool; revoked tokens retained for 30 days, with
`revoked_at`, `revoked_by_id`, `revocation_reason`).

### Organization settings

`PATCH realm` accepts `can_create_api_tokens_group` (administrators),
`can_approve_app_connections_group` (owners) and
`max_api_token_lifetime_days` (administrators; `null`, 30, 90, 180, 365).
When the last is lowered the response includes
`api_tokens_shortened_count`. The three values are added to the `realm`
section of `POST /register` and to `realm` update events.

## Connection requests: app-facing

All rate limited by IP. Poll secrets travel in the request body.

### `POST /api/v1/app_connections/requests` — none (or token-self for an upgrade)

| Parameter | Required | Notes |
|---|---|---|
| `app_name` | yes | 1–60 characters. Ignored for upgrades. |
| `scopes` | yes | Non-empty list from the catalog. |
| `channel_ids` | no | Present means channel-limited. |
| `expires_in_days` | no | Default 90, capped by the organization maximum at approval. |
| `rotation_hook_url` | no | `https` only. |

Response:

```json
{
  "result": "success", "msg": "",
  "request_id": "k3…32 chars",
  "poll_secret": "…",
  "connect_url": "https://example.zulipchat.com/connect/k3…",
  "expires_at": 1798329600
}
```

When called with a connection's own token over basic auth, the request is an
upgrade of that connection; `scopes` and `channel_ids` are what to add.

### `POST /api/v1/app_connections/requests/{request_id}/poll` — none

Parameter `poll_secret`. Responses (`status` field):

| `status` | Extra fields |
|---|---|
| `pending` | – (covers both "nobody has acted" and "awaiting approval") |
| `approved` | First poll after approval only: `secret`, `email`, `realm_url`, `api_token_id`, `scopes`, `allowed_channel_ids`, `expires_at`, `rotation_hook_signing_secret` (if a hook was approved). For an upgrade: no `secret`. |
| `claimed` | – |
| `declined` | – |
| `expired` | – |

Unknown `request_id` and wrong `poll_secret` both return 400 with the same
body.

### `PATCH /api/v1/app_connections/requests/{request_id}` — none

Parameter `poll_secret` plus any of the create parameters. Allowed only while
no token has been issued and the request is not declined, claimed or
expired. Returns the new `version`. Discards every confirmation already
given.

## Connection requests: people

### `GET /connect/{request_id}` — session (HTML page)

Signed-out visitors are sent to sign in and returned here. Shows the request
as described in FR-026. Guests and people outside
`can_create_api_tokens_group` see an explanation and no actions.

### Request object (for people)

```json
{
  "request_id": "k3…",
  "version": 3,
  "status": "awaiting_approval",
  "app_name": "Fleet Dashboard",
  "scopes": ["messages:read"],
  "channels": [{"id": 12, "name": "proj-acme", "needs_approval": false},
               {"id": 31, "name": null, "needs_approval": true}],
  "scopes_needing_approval": [],
  "expires_at": 1806019200,
  "rotation_hook_host": "hooks.example.com",
  "requester_id": 9,
  "upgrade_of_api_token_id": null,
  "can_connect": false,
  "can_ask": true
}
```

A channel the viewer cannot access has `name: null`. `needs_approval` and
`can_connect` are computed for the viewer.

### `GET /json/app_connections/requests/{request_id}` — session

Viewer must be eligible (FR-025).

### `POST /json/app_connections/requests/{request_id}/connect` — session

Parameter `version`. Succeeds only if nothing needs approval for the caller;
issues the token with the caller as its user. Version mismatch: 400 with
code `APP_CONNECTION_REQUEST_CHANGED` and the current request object.

### `POST /json/app_connections/requests/{request_id}/ask` — session

Parameter `version`. Binds the caller as requester, moves the request to
awaiting approval and notifies approvers. Refused if a message scope is
requested without a channel list (FR-031). Rate limited
(`app_connection_ask_admin_by_user`); asking again for an unchanged version
does not notify again.

### `GET /json/app_connections/requests` — session, approvers

Requests awaiting approval, each with `ungrantable_by_me` listing the scopes
and channels the caller could not grant.

### `POST /json/app_connections/requests/{request_id}/approve` — session, approvers

Parameters `version`, optional `expires_at` (may only shorten). Refused,
naming the items, if the caller cannot grant everything; refused if the
requester has not confirmed this version. For upgrades only the connection's
token's user may approve.

### `POST /json/app_connections/requests/{request_id}/decline` — session

Requester or approver.
