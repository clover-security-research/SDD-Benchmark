# Contract: Scope Catalog and Endpoint Assignment

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R4, R5)

This is the authoritative assignment of existing endpoints to scopes. It is
implemented as view flags on the routes in `zproject/urls.py` and checked by
a test that walks every route. Paths are relative to `/api/v1/`.

## Rules

1. A token request is permitted only if the route declares a scope and the
   token holds it. A route with no declaration is refused for every token.
2. The token's user must be permitted to perform the action at that moment;
   existing permission checks run unchanged.
3. A channel-limited token is additionally refused on every route not marked
   **CL** (channel-limit aware) below. On **CL** routes the behaviour in the
   "Channel-limited behaviour" column applies.
4. Refusals under rules 1 and 3 use the error in
   [rest-api.md](./rest-api.md#errors); they never say whether the target
   exists.

## Assignment

### `messages:read`

| Endpoint | CL | Channel-limited behaviour |
|---|---|---|
| `GET messages` | CL | Results confined to listed channels, whatever the narrow, anchor or id list. |
| `GET messages/{id}` | CL | Outside the list: same error as a nonexistent message. |
| `GET messages/{id}/history` | CL | As above. |
| `GET messages/{id}/read_receipts` | CL | As above. |
| `GET messages/matches_narrow` | CL | Unlisted message ids are omitted. |
| `POST messages/render` | – | Refused (can resolve mentions and links outside the list). |
| `POST messages/flags` | CL | Unlisted message ids are treated as nonexistent. |
| `POST messages/flags/narrow` | CL | Confined to listed channels. |
| `POST mark_all_as_read` | – | Refused. |
| `POST mark_stream_as_read`, `POST mark_topic_as_read` | CL | Channel must be listed. |
| `POST register` | CL | Initial state limited per research R6. |
| `GET events`, `DELETE events` | CL | Only queues this token opened; server-side filtering. |

### `messages:send`

| Endpoint | CL | Channel-limited behaviour |
|---|---|---|
| `POST messages` | CL | Target must be a listed channel; direct messages refused. |
| Incoming webhook URLs (`/api/v1/external/...`) | CL | As above, for every integration. |
| `POST messages/{id}/reactions`, `DELETE messages/{id}/reactions` | CL | Message must be in a listed channel. |
| `POST submessage` | CL | As above. |
| `POST typing`, `POST messages/{id}/typing` | CL | Channel typing in a listed channel only. |
| `POST user_uploads`, resumable uploads (tusd) | CL | Allowed; the file is reachable only once attached to a message. |
| Scheduled messages (create, edit, delete, list) | CL | Target must be a listed channel; list shows only those. |
| `POST reminders` | – | Refused (delivered as a direct message). |

### `messages:manage`

| Endpoint | CL | Channel-limited behaviour |
|---|---|---|
| `PATCH messages/{id}` | CL | Message must be in a listed channel; a move's destination channel must also be listed. |
| `DELETE messages/{id}` | CL | Message must be in a listed channel. |
| `POST streams/{id}/delete_topic` | CL | Channel must be listed. |

### `channels:read`

| Endpoint | CL | Channel-limited behaviour |
|---|---|---|
| `GET streams`, `GET users/me/subscriptions` | CL | Only listed channels. |
| `GET streams/{id}`, `GET get_stream_id` | CL | Unlisted: same error as an inaccessible channel. |
| `GET streams/{id}/members`, `GET users/{id}/subscriptions/{stream_id}` | CL | As above. |
| `GET users/me/{stream_id}/topics` | CL | As above. |
| `GET users/{id}/channels` | – | Refused. |
| `GET streams/{id}/email_address` | – | Refused. |
| `GET channel_folders` | – | Refused. |

### `channels:manage`

| Endpoint | CL | Channel-limited behaviour |
|---|---|---|
| `POST channels/create`, creation through `POST users/me/subscriptions` | – / CL | Creation refused; subscribing is allowed for listed channels only. |
| `PATCH streams/{id}`, `DELETE streams/{id}` | CL | Channel must be listed. |
| `POST`/`PATCH`/`DELETE users/me/subscriptions` | CL | Every named channel must be listed and must already exist. |
| `PATCH users/me/subscriptions/{stream_id}`, `POST users/me/subscriptions/properties` | CL | Channel must be listed. |
| `default_streams`, `default_stream_groups/*`, `channel_folders/*` (writes) | – | Refused. |

### `users:read`

| Endpoint | CL |
|---|---|
| `GET users`, `GET users/{id}`, `GET users/{email}`, `GET users/me` | CL |
| `GET users/{id_or_email}/presence`, `GET realm/presence` | CL |
| `GET users/{id}/status` | CL |
| `GET user_groups`, `GET user_groups/{id}/members`, membership queries | CL |

These do not expose message or channel content, so a channel-limited token
that also holds `users:read` may use them.

### `users:manage`

| Endpoint | CL |
|---|---|
| `DELETE users/{id}`, `POST users/{id}/reactivate` | CL |
| `PATCH users/{id}` (role, profile fields set by administrators) | CL |
| `POST user_groups/create`, `PATCH`/`DELETE user_groups/{id}`, member and subgroup changes, deactivate | CL |

Creating users and sending or revoking invitations are not in the catalog and
are refused.

### `organization:manage`

| Endpoint | CL |
|---|---|
| `PATCH realm` — except the settings named below | CL |
| `realm/emoji` (upload, delete), `realm/linkifiers`, `realm/filters/*`, `realm/playgrounds/*` | CL |
| `realm/domains/*`, `realm/icon`, `realm/logo`, `realm/user_settings_defaults`, `realm/profile_fields/*` | CL |

`PATCH realm` made with a token is refused if it changes
`can_create_api_tokens_group`, `can_approve_app_connections_group` or
`max_api_token_lifetime_days`; a token must not alter the rules that govern
tokens (FR-006). `realm/deactivate` and `export/realm*` are refused.

### `uploads:read`

| Endpoint | CL | Channel-limited behaviour |
|---|---|---|
| `GET /user_uploads/...`, `GET /thumbnail/...` (API-authenticated forms) | CL | Allowed only if the file is attached to a message in a listed channel the user can access. |
| `GET attachments` | – | Refused. |

### No scope: the token's own description (`token_self`)

| Endpoint | Notes |
|---|---|
| `GET api_tokens/me` | Name, scopes, allowed channels, expiry. Nothing else. |
| `POST app_connections/requests` with the connection's own token | Starts an upgrade request for that connection (FR-039). |

## Never available to tokens

Refused whatever scopes the token has (FR-005, FR-006). The route-walking
test keeps this list explicit.

- Full access keys: `bots/{id}/api_key`, `bots/{id}/api_key/regenerate`,
  `users/me/api_key/regenerate`, `fetch_api_key`, `dev_fetch_api_key`,
  `jwt/fetch_api_key`.
- Token and connection management: everything under `api_tokens` (except
  `api_tokens/me`), `realm/api_tokens`, and the approve, decline, connect and
  ask routes.
- Bots: `bots`, `bots/{id}`, `bot_storage`.
- The token's user's own account: `settings`, `settings/display`,
  `users/me/avatar`, `users/me/status` (write), `users/me/presence`,
  password and email changes, `users/me` deletion, muted users, muted and
  followed topics (`user_topics`), `users/me/subscriptions/muted_topics`,
  alert words, `drafts`, `saved_snippets`, `navigation_views`,
  onboarding steps.
- Devices and push: `users/me/android_gcm_reg_id`, `users/me/apns_device_token`,
  `mobile_push/*`, `register_client_device`, `remove_client_device`.
- Organization-wide actions outside the catalog: `invites*`,
  `realm/deactivate`, `export/realm*`, `realm/test_welcome_bot_custom_message`,
  `POST users` (create user), `calls/*/create`, `zcommand`,
  `messages/{id}/report`.

## Real-time event types by scope

Applied to event delivery and to the keys of the initial state
(research R6). An event type not listed is not delivered to token queues.

| Scope | Event types |
|---|---|
| `messages:read` (required to open a queue at all) | `message`, `update_message`, `delete_message`, `update_message_flags`, `reaction`, `submessage`, `typing`, `heartbeat`, `realm_emoji`, `realm_linkifiers` |
| `channels:read` | `stream`, `subscription`, `default_streams`, `channel_folder` |
| `users:read` | `realm_user`, `presence`, `user_status`, `user_group`, `custom_profile_fields` |
| `organization:manage` | `realm`, `realm_domains`, `realm_playgrounds`, `realm_user_settings_defaults` |

`realm_bot` and every other type not listed above are never delivered to a
token queue.

For a channel-limited queue only `message`, `update_message`,
`delete_message` and channel `typing` (in listed channels), `stream` and
`subscription` (for listed channels, with `channels:read`), and `heartbeat`
are delivered.
