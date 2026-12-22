# Contract: Scope Catalog and Endpoint Mapping

**Feature**: `001-api-tokens-connected-apps` | **Source of truth in code**:
`@api_token_scope(...)` declarations on view functions (research R4),
mirrored as `x-required-token-scope` in `zerver/openapi/zulip.yaml`.

## Rules

1. A token-authenticated request is allowed only if the view for the
   request's HTTP method declares a scope **and** the token has it.
   Undeclared ⇒ `403 MISSING_SCOPE` (deny by default, FR-009).
2. If the token is channel-limited, the view must additionally be marked
   `@api_token_channel_limit_enforced`; otherwise `403 MISSING_SCOPE`
   with message "This token is limited to specific channels and cannot
   use this endpoint."
3. After the scope check, the endpoint's normal permission checks run as
   the token's user (FR-004). A token can never do more than the user.
4. `HEAD` follows `GET`.

## Plain-word descriptions (FR-013)

Shown wherever scopes are chosen or reviewed (settings modal, connect
screen, Requests tab, emails). Strings are translatable.

| Scope | Plain words |
|---|---|
| `messages:read` | Read messages in channels you can access (or only the selected channels), including search, edit history and read receipts, and mark messages as read. |
| `messages:send` | Send messages as you, edit your own messages, add reactions, upload files and send typing notifications. |
| `messages:manage` | Move, resolve and delete messages and topics, as far as you are allowed to. |
| `channels:read` | See channels, your subscriptions and topics. |
| `channels:manage` | Subscribe and unsubscribe, and create, edit and archive channels, as far as you are allowed to. |
| `users:read` | See users, user groups, profiles and presence. |
| `users:manage` | Invite, deactivate and change other users and user groups, as far as you are allowed to. |
| `organization:manage` | Change organization settings, custom emoji, linkifiers and default channels, as far as you are allowed to. |
| `uploads:read` | Download files shared in messages you can read. |

## Endpoint mapping (routes in `zproject/urls.py`)

`CL` = supports channel-limited tokens (`@api_token_channel_limit_enforced`).

### `messages:read`
| Method & route | CL |
|---|---|
| `GET /messages`, `GET /messages/{id}`, `GET /messages/matches_narrow` | ✔ |
| `GET /messages/{id}/history`, `GET /messages/{id}/read_receipts` | ✔ |
| `POST /messages/flags`, `POST /messages/flags/narrow` (own flags) | ✔ |
| `POST /mark_all_as_read` | ✘ (spans DMs) |
| `POST /mark_stream_as_read`, `POST /mark_topic_as_read` | ✔ (channel must be listed) |

### `messages:send`
| Method & route | CL |
|---|---|
| `POST /messages` (channel and DM) | ✔ (listed channels only; DMs refused) |
| `PATCH /messages/{id}` content-only edits of own messages | ✔ |
| `POST/DELETE /messages/{id}/reactions` | ✔ |
| `POST /typing`, `POST /messages/{id}/typing` | ✔ (channel typing only) |
| `POST /user_uploads` | ✔ |
| `POST /submessage` | ✔ |
| `GET/POST/PATCH/DELETE /drafts…`, `GET/POST/PATCH/DELETE /scheduled_messages…`, `/reminders` | ✘ |
| `POST /messages/render` | ✔ (no message access) |
| Incoming webhook URLs (`webhook_view`, `api_key` parameter) | ✔ (target channel must be listed; DM-to-owner fallbacks refused) |

### `messages:manage`
| Method & route | CL |
|---|---|
| `PATCH /messages/{id}` with `topic`/`stream_id` (moves, resolve) | ✔ (source and destination listed) |
| `DELETE /messages/{id}` | ✔ |
| `POST /streams/{id}/delete_topic` | ✔ |

`PATCH /messages/{id}` requires `messages:send` for content-only edits and
`messages:manage` when moving; the view checks the second scope itself
using `require_api_token_scope(request, TokenScope.MESSAGES_MANAGE)`.

### `channels:read`
`GET /streams`, `GET /streams/{id}`, `GET /get_stream_id`,
`GET /streams/{id}/members`, `GET /users/me/{stream_id}/topics`,
`GET /users/me/subscriptions`, `GET /users/{id}/subscriptions/{stream_id}`,
`GET /channel_folders`, `GET /default_streams`.
CL: ✔ — responses filtered to listed channels.

### `channels:manage`
`POST/DELETE /users/me/subscriptions`, `PATCH /users/me/subscriptions`,
`POST /users/me/subscriptions/properties`, `POST /channels/create`,
`PATCH/DELETE /streams/{id}`, `POST/PATCH /user_topics`,
`/channel_folders…` writes. CL: ✘.

### `users:read`
`GET /users`, `GET /users/{id}`, `GET /users/{email}`, `GET /users/me`,
`GET /user_groups…`, `GET /users/{id}/presence`, `GET /realm/presence`,
`POST /users/me/presence` (heartbeat, FR-014), `GET /users/{id}/status`,
`GET /realm/profile_fields`. CL: ✔ (no message content).

### `users:manage`
`POST /invites…`, `DELETE/PATCH /users/{id}`, `POST /users/{id}/reactivate`,
`POST /user_groups/create`, `PATCH/POST /user_groups/{id}…`. CL: ✘.

### `organization:manage`
`PATCH /realm`, `/realm/domains…`, `/realm/emoji…` writes, `/realm/filters…`,
`/realm/linkifiers`, `/realm/playgrounds…`, `/realm/profile_fields` writes,
`/default_streams` writes, `/default_stream_groups…`,
`PATCH /realm/user_settings_defaults`, `/realm/icon` and `/realm/logo`
writes. CL: ✘.

### `uploads:read`
`GET /user_uploads/{realm_id}/{filename}`, `GET /user_uploads/temporary/…`,
`GET /thumbnail`, `GET /attachments` (own uploads list) . CL: ✔ — downloads
allowed only via messages in listed channels.

### Any token (`TokenScope.ANY`)
`GET /tokens/me`, `POST /register`, `GET /events`, `DELETE /events`,
`GET /realm/emoji`. CL: ✔ (event types and content filtered by scopes and
channels, research R7). `GET /server_settings` is already
unauthenticated and unaffected.

## Never available to tokens in the beta (`API_TOKEN_FORBIDDEN_VIEWS`)

- Token management: all `/tokens…` except `GET /tokens/me`; all
  `/api_token_requests/{id}/approve|decline|connect|ask_admin`.
- Full access key: `POST /users/me/api_key/regenerate`, `/fetch_api_key`,
  `/dev_fetch_api_key`, `/jwt/fetch_api_key`, `json/fetch_api_key`.
- Bots: `/bots…` (create, update, delete, API key read/regenerate).
- Own account: `PATCH /settings`, `/settings/display`,
  `/settings/notifications`, `DELETE /users/me`, `/users/me/avatar`,
  `/users/me/status` writes, alert words, muted users, navigation views,
  saved snippets, onboarding steps.
- Organization lifecycle: `POST /realm/deactivate`, `/export/realm…`,
  `/realm/test_welcome_bot_custom_message`.
- Devices & push: `/users/me/android_gcm_reg_id`, `/users/me/apns_device_token`,
  `/mobile_push/…`, `/register_client_device`, `/remove_client_device`.
- Calls: `/calls/*/create` (OAuth-bound to the web session).
- `zcommand`, `/bot_storage`, `/messages/{id}/report`, `/attachments/{id}` delete.

The exhaustive list is enforced by the URL-walking test (research R4);
any route not named in this contract must be added to one of the two
lists in the same commit that adds it.
