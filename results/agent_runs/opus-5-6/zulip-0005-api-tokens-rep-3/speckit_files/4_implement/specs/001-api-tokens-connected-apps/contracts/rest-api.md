# Contract: REST API

Paths are under `/api/v1` and `/json`. Standard Zulip JSON responses, `typed_endpoint` parsing, and the documentation process in `docs/documentation/api.md` apply. Times are UNIX seconds.

**Auth** column: **S** web session only. **S/K** session or Full access key. **T** API token. **P** the request's polling secret, in the body. **—** none. Except where **T** appears, API tokens are always refused.

## Tokens

| Method and path | Auth | Who | Purpose |
|---|---|---|---|
| `GET /api_tokens` | S/K | Anyone | Own, own bots', and requested. `organization=true` (administrators) lists all. Filters: `user_id`, `include_ended`. Paginated by `before_id`, `limit`. |
| `POST /api_tokens` | S | Allowed creators, not guests | Create; returns `secret` once |
| `GET /api_tokens/current` | T | Any valid token, any scope | Own `id`, `name`, `scopes`, `channel_ids`, `expires_at` |
| `GET /api_tokens/{id}` | S/K | Involved, or administrator | Details |
| `PATCH /api_tokens/{id}` | S | See permissions | Name, scopes, channels, expiry |
| `DELETE /api_tokens/{id}` | S/K | See permissions | Revoke or disconnect |
| `POST /api_tokens/{id}/rotate` | S | See permissions | Rotate now |
| `PUT /api_tokens/{id}/rotation` | S | Token's user | Set interval and address; returns `signing_secret` when new or regenerated |
| `DELETE /api_tokens/{id}/rotation` | S | Token's user | Turn off and forget the address |
| `POST /api_tokens/{id}/rotation/test` | S | Token's user | Send a sample |
| `GET /api_tokens/{id}/activity` | S/K | Involved, or administrator | Lifecycle and usage, paginated |
| `GET /api_tokens/password_change_impact` | S | Self | Counts for the password warning |

For a bot's token, "token's user" in this table means the bot's owner. **Involved** means the token's user, the bot's owner, or the requester. Anyone else gets the same error as for an ID that does not exist.

**Create parameters**: `name`, `scopes`, `expires_at`, `channel_ids` (omit for no limit; `[]` is no access), `bot_id`, and optionally `rotation_interval_days` with `rotation_delivery_url`.

**Update parameters**: `name`, `scopes`, `channel_ids`, `expires_at`, and `remove_channel_limit=true`. Removing a limit is only ever that explicit parameter; `channel_ids: null` is an error. Added channels need content access now.

**Token object**: `id`, `kind`, `name`, `user_id`, `requester_id`, `approver_id`, `scopes`, `is_channel_limited`, `channel_ids`, `created_at`, `expires_at`, `last_used_at`, `last_four`, `ended_at`, `end_reason`, `exceeds_max_lifetime`, `rotation` (`interval_days`, `delivery_url`, `next_rotation_at`, `last_rotated_at`, `last_failure_at`) and `permitted_actions`. Channels the viewer cannot see are given as a count, `hidden_channel_count`, not by ID.

### Permissions

| Action | Token's user (or bot's owner) | Requester of an administrator-approved connection | Administrator |
|---|---|---|---|
| View, activity | ✓ | ✓ | ✓ |
| Rename; remove channels; shorten expiry | ✓ | ✓ | – |
| Add channels or scopes; remove scopes; extend expiry | ✓ | – | – |
| Remove the channel limit | ✓, unless administrator-approved | – | – |
| Rotation settings, address, test | ✓ | – | – |
| Rotate and see the secret | ✓ | – | – |
| Rotate to the approved address | ✓ | ✓, never shown the secret | – |
| Revoke | ✓ | ✓ | ✓ |

### Rotate

`keep_previous` (default false) keeps the old secret for 24 hours. `deliver` sends the new secret to the configured address instead of returning it; it is required for a requester. With `deliver`, the old secret stays valid until delivery succeeds, then ends at once unless `keep_previous`.

### Test response

`{"status_code": 200, "response_text": "…"}`, at most 1,000 characters; or `{"error": "destination_not_allowed" | "timeout" | "tls" | "connection" | "redirect_not_allowed"}`.

## App connections: for apps

| Method and path | Auth | Purpose |
|---|---|---|
| `POST /app_connections/requests` | — | Start |
| `POST /app_connections/requests/{id}/update` | P | Replace all requested terms |
| `POST /app_connections/requests/{id}/claim` | P | Poll, and receive the token once |
| `POST /app_connections/expansion_requests` | T, current secret of a connection | Ask for more on the same token |

Start and update take `app_name`, `scopes`, `channels` (IDs or names; omit for no limit), `expires_at`, `rotation_delivery_url`, `rotation_interval_days`. Start returns:

```json
{"request_id": "…", "polling_secret": "…", "connect_url": "https://zulip.example.com/connect/app/…",
 "verification_code": "K7QM2XRT", "expires_at": 1798300000, "poll_interval_seconds": 5}
```

A successful response says nothing about whether the channels exist. A wrong polling secret and an unknown ID give the same error. An expansion takes `add_scopes` and `add_channels` and returns the same fields as start; if the token's user lacks the access it fails with `APP_CONNECTION_NEW_REQUEST_REQUIRED`, which for channels does not distinguish missing from inaccessible.

Claim returns 200 with `status` whenever the ID and polling secret are right:

| `status` | Also returned |
|---|---|
| `pending` | `version`, `expires_at` (also used while awaiting an administrator) |
| `approved` | First claim only: `token` (`secret`, `email`, `site`, name, scopes, channels, expiry) and `signing_secret` if the app supplied an address |
| `claimed` | Nothing secret. Also the result of an approved expansion |
| `declined`, `expired` | — |

## App connections: for people

| Method and path | Auth | Who |
|---|---|---|
| `GET /connect/app/{id}` | S, or sign in | Page |
| `GET /app_connections/requests` | S | Approvers: requests awaiting them |
| `GET /app_connections/requests/{id}` | S | Anyone eligible while untied; then its requester and approvers |
| `POST …/{id}/connect` | S | A user holding all the access |
| `POST …/{id}/ask` | S | A user who lacks some; requires a channel list for content scopes |
| `POST …/{id}/approve` | S | A current approver holding all the access |
| `POST …/{id}/decline` | S | Requester or approver |

Connect, ask and approve require `version` and `reviewed_channel_ids`; connect and approve also accept `expires_at`. Results:

- 409 `APP_CONNECTION_REQUEST_CHANGED`, with the current request: something reviewed has changed.
- 409 `APP_CONNECTION_REQUEST_DECIDED`, with the outcome: someone else decided first.
- 403 `APP_CONNECTION_MISSING_ACCESS`, with what the viewer lacks: the request stays open.

Viewing never changes a request. The first connect or ask ties it to that user. Only the token's user can view or decide an expansion.

## Errors

| HTTP | Code | When |
|---|---|---|
| 401 | `INVALID_API_KEY` | Unknown, expired, revoked or rotated-out `zt_` secret; feature off |
| 403 | `API_TOKEN_MISSING_SCOPE` | Includes `missing_scope` |
| 403 | `API_TOKEN_NOT_ALLOWED` | Operation or parameter closed to tokens; the user is a guest |
| 403 | `API_TOKEN_CHANNEL_NOT_ALLOWED` | Channel not usable with this token, whether or not it exists |
| 403 | `WEB_SESSION_REQUIRED` | An **S** operation called with a Full access key |
| 400 | `API_TOKEN_LIMIT_REACHED` | Includes `limit` |
| 400 | `API_TOKEN_LIFETIME_EXCEEDED` | Includes `max_lifetime_days` |

## Rate limits

New rules in `DEFAULT_RATE_LIMITING_RULES`, in addition to `api_by_user` for signed-in and token requests: `app_connection_create_by_ip` (10 per hour), `app_connection_poll_by_request` (30 per minute), `api_token_test_delivery_by_user` (5 per 10 minutes). Unauthenticated update and claim also count toward `api_by_ip`.

## Organization settings

`PATCH /realm` gains `can_create_api_tokens_group`, `can_approve_app_connections_group` (owners) and `max_api_token_lifetime_days`. They also appear in `/register` and `realm` events with the `realm_` prefix. `/register` gains `server_api_tokens_enabled`.
