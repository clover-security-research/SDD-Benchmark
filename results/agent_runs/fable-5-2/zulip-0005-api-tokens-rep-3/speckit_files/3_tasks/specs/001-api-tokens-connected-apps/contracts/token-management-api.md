# Contract: Token management API

Routes are added to `v1_api_and_json_patterns` in `zproject/urls.py`
with `rest_path`, and documented in `zerver/openapi/zulip.yaml` with a
changelog entry created by `tools/create-api-changelog`.

**Who may call these**: a signed-in human (web session) or a human's
Full access key. A request authenticated with a token is refused on
every route here except `GET /api_tokens/self` and
`POST /api_tokens/self/expansion_requests` (FR-014). When
`API_TOKENS_ENABLED` is false every route answers as if it did not
exist.

**Never returned**: `secret_hash`, any secret after the single response
that creates it, the signing secret after the response that creates it.

## Token object

```json
{
  "token_id": 17,
  "kind": "personal",
  "name": "Reporting script",
  "user_id": 11,
  "scopes": ["messages:read"],
  "channel_ids": [5, 9],
  "expires_at": 1803859200,
  "created_at": 1798675200,
  "last_used": 1798761600,
  "secret_last_four": "x9Qd",
  "rotation_interval_days": 30,
  "rotation_hook_url": "https://vault.example.com/zulip",
  "next_rotation_at": 1801267200,
  "previous_secret_expires_at": null,
  "requester_id": null,
  "approver_id": null,
  "revoked_at": null
}
```

`kind` is `personal`, `bot` or `connection`. `channel_ids` is `null`
for a token with no channel limit. A channel the viewer cannot see is
omitted and counted in `inaccessible_channel_count` instead.

## Endpoints

| Method and route | Who | Purpose |
|---|---|---|
| `GET /api_tokens` | any non-guest member | Own tokens, connections where the caller is the token's user or the requester, and tokens of bots the caller can manage. Revoked connections are omitted; other revoked tokens are omitted after 30 days. |
| `POST /api_tokens` | member of `can_create_api_tokens_group`, not a guest | Create. Parameters: `name`, `scopes`, `expires_at`, optional `channel_ids`, `bot_user_id`, `rotation_interval_days`, `rotation_hook_url`. |
| `PATCH /api_tokens/{token_id}` | token's user, connection's requester, or manager of the bot | Change `name`, `scopes`, `channel_ids`, `expires_at`, `rotation_interval_days`, `rotation_hook_url`. |
| `POST /api_tokens/{token_id}/rotate` | token's user or requester — never an administrator acting on someone else's token | Parameter: `keep_previous_secret` (default false). |
| `DELETE /api_tokens/{token_id}` | token's user, requester, or organization administrator | Revoke / disconnect. |
| `POST /api_tokens/{token_id}/rotation_hook/test` | whoever can edit the hook | Send test delivery. |
| `GET /api_tokens/{token_id}/activity` | token's user, requester, or organization administrator | Activity, newest first, paginated with `anchor` and `num_before`. |
| `GET /realm/api_tokens` | organization administrator | Every token and connection. Optional `user_id` filter (also works for deactivated users), `include_revoked`. |
| `GET /api_tokens/self` | a token | The calling token's own `name`, `scopes`, `channel_ids`, `expires_at` (FR-024). |
| `POST /api_tokens/self/expansion_requests` | a connection's current token | See [connection-requests.md](./connection-requests.md). |

### `POST /api_tokens` response

```json
{
  "result": "success",
  "msg": "",
  "token": { "...": "token object" },
  "secret": "zt_Xk2…40 characters",
  "email": "iago@example.com",
  "rotation_signing_secret": "zs_…"
}
```

`secret` appears only here and in the `rotate` response.
`rotation_signing_secret` appears only in the response to the request
that first sets a hook (create or `PATCH`).

### Rules

| Rule | Result when broken |
|---|---|
| `name` is 1–60 characters | `BAD_REQUEST` |
| `scopes` non-empty and all known | `BAD_REQUEST` |
| `expires_at` is in the future and within the organization maximum | `BAD_REQUEST`, message names the maximum |
| Every `channel_ids` entry is a channel the token's user can access now | Same error as for a channel that does not exist |
| 50 active tokens (human) / 10 (bot) | `BAD_REQUEST`, message explains the limit |
| Caller is a guest | Refused, whatever the group setting contains |
| `bot_user_id` must pass `access_bot_by_id` | Its existing errors |
| `rotation_interval_days` between 1 and 90 | `BAD_REQUEST` |
| `rotation_hook_url` passes [rotation-hook.md](./rotation-hook.md) | `BAD_REQUEST` |
| Administrator-approved connection edited by its requester: no new scope, no new channel, no later expiry | Refused; message says a new approval is needed |
| Administrator-approved connection with a message scope: channel list cannot become empty or `null` | `BAD_REQUEST` |
| Token not visible to the caller | Same error as a token that does not exist |

Editing, rotating or revoking takes effect for the next request made
with the token and for already-open event queues (FR-016, FR-022).

### `POST /api_tokens/{token_id}/rotation_hook/test` response

```json
{
  "result": "success",
  "msg": "",
  "delivered": true,
  "status_code": 200,
  "response_excerpt": "first 1,000 characters at most",
  "failure_reason": null
}
```

When the destination is refused, `delivered` is false, `status_code` is
null and `failure_reason` is a fixed category string. The client shows
`response_excerpt` as text.

## Using a token

A token is sent exactly where an API key is sent today: HTTP basic
authentication as `email:secret`, the `api_key` parameter of an
incoming webhook URL, or the `api_key` parameter of an upload URL.

| Situation | Response |
|---|---|
| Unknown, expired, revoked or rotated-out secret; wrong email; user is now a guest; feature off | Identical to a wrong API key on that route |
| Operation has no scope assignment | `403`, code `API_TOKEN_OPERATION_NOT_ALLOWED` |
| Token lacks the operation's scope | `403`, code `API_TOKEN_SCOPE_REQUIRED`, with `required_scope` |
| Token's user may not do it | Whatever that user gets today |
| Channel-limited token, operation not available to limited tokens | `403`, code `API_TOKEN_OPERATION_NOT_ALLOWED` |
| Channel-limited token, content outside its channels | Same as content that does not exist |

## Organization settings

Added to `PATCH /realm` and to the realm data in `POST /register`:

| Setting | Type | Who may change |
|---|---|---|
| `can_create_api_tokens_group` | group-setting value | administrators |
| `can_approve_app_connections_group` | group-setting value | owners |
| `api_token_max_lifetime_days` | `null`, 30, 90, 180, 365 | administrators |

`POST /register` also reports `server_api_tokens_enabled`.
