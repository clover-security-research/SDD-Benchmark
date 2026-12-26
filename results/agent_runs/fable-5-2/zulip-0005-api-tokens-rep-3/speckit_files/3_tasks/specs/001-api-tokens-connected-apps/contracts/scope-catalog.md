# Contract: Scope catalog and endpoint policy

The catalog is implemented as one table,
`TOKEN_POLICY_FOR_ENDPOINT` in `zerver/lib/api_token_scopes.py`, keyed
by `(HTTP method, route)` as the route is written in `rest_path`. This
document fixes the rules the table must follow and the assignments of
the main operations. The table itself, completed for every route, is
the implementation deliverable; the completeness test is what makes it
authoritative.

Route spellings below were written from the API documentation's naming
and must be checked against `zproject/urls.py` when the table is
written; where they differ, `zproject/urls.py` wins and the scope
assignment carries over.

## Rules

1. A route and method with no entry is refused for every token.
2. Each entry names exactly one scope and one channel-limit mode:
   - `ENFORCED` — the operation reads or changes message content and
     applies the token's channel list;
   - `NOT_MESSAGE_CONTENT` — the channel list is irrelevant;
   - `REFUSED_WHEN_LIMITED` — allowed only for tokens with no channel
     list.
3. A scope never widens what the token's user can do; the view's
   existing permission checks still run.
4. Read operations needed to display messages (custom emoji,
   linkifiers) are under `messages:read`. Reading other organization
   configuration is under `organization:manage`.
5. Operations that return or change credentials or sign-in settings,
   and everything in this feature's own management API, have no entry.
6. A test walks `v1_api_and_json_patterns`, the mobile patterns, the
   Tornado patterns and the upload/avatar/thumbnail routes; every
   `(method, route)` must be in the table or in `REFUSED_FOR_TOKENS`,
   and neither may name a route that does not exist.

## Assignments of the main operations

| Scope | Operations | Channel-limit mode |
|---|---|---|
| `messages:read` | `GET /messages`, `GET /messages/{id}`, `GET /messages/matches_narrow`, `GET /messages/{id}/history`, `GET /messages/{id}/read_receipts`, `GET /users/me/{stream_id}/topics`, `POST /messages/render` | `ENFORCED` |
| `messages:read` | `POST /register`, `GET /events`, `DELETE /events` | `ENFORCED` (see live events below) |
| `messages:read` | `POST /messages/flags`, `POST /messages/flags/narrow`, `POST /mark_all_as_read` and the per-channel/topic variants | `ENFORCED`; `mark_all_as_read` is `REFUSED_WHEN_LIMITED` |
| `messages:read` | `GET /realm/emoji`, `GET /realm/linkifiers` | `NOT_MESSAGE_CONTENT` |
| `messages:send` | `POST /messages`, `POST /messages/{id}/reactions`, `DELETE /messages/{id}/reactions`, `POST /user_uploads`, tusd uploads, `POST /typing`, every incoming webhook address | `ENFORCED` (uploads create no message content and are `NOT_MESSAGE_CONTENT`) |
| `messages:manage` | `PATCH /messages/{id}`, `DELETE /messages/{id}`, `POST /streams/{id}/delete_topic` | `ENFORCED`; a move needs source and destination both listed |
| `channels:read` | `GET /streams`, `GET /streams/{id}`, `GET /get_stream_id`, `GET /users/me/subscriptions`, `GET /streams/{id}/members`, `GET /users/{id}/subscriptions/{stream_id}` | `NOT_MESSAGE_CONTENT` |
| `channels:manage` | `POST`/`PATCH`/`DELETE /users/me/subscriptions`, `PATCH /streams/{id}`, `DELETE /streams/{id}`, `PATCH /users/me/subscriptions/properties`, channel folder and default-channel changes | `NOT_MESSAGE_CONTENT` |
| `users:read` | `GET /users`, `GET /users/{id}`, `GET /users/{email}`, `GET /users/me`, `GET /users/{id}/presence`, `GET /realm/presence`, `GET /users/{id}/status`, `GET /user_groups` and membership reads | `NOT_MESSAGE_CONTENT` |
| `users:manage` | `DELETE /users/{id}`, `POST /users/{id}/reactivate`, `PATCH /users/{id}`, `POST /users`, user group create/update/membership/deactivate | `NOT_MESSAGE_CONTENT` |
| `organization:manage` | `PATCH /realm` (except this feature's three settings, which are refused), `POST`/`DELETE /realm/emoji/{name}`, linkifier and playground changes, `GET /realm/playgrounds`-style configuration reads | `NOT_MESSAGE_CONTENT` |
| `uploads:read` | `GET /user_uploads/{realm}/{path}` and its download, thumbnail and temporary-URL variants | `ENFORCED`: the file must be attached to a message in a listed channel |
| any token | `GET /api_tokens/self`, `POST /api_tokens/self/expansion_requests` | `NOT_MESSAGE_CONTENT` |

### Refused for all tokens (examples; the list in code is complete)

`/api_tokens*` and `/realm/api_tokens`, `/app_connections/*`,
`POST /users/me/api_key/regenerate`, `GET /bots/{id}/api_key`,
`POST /bots/{id}/api_key/regenerate`, `POST /bots`, `PATCH /bots/{id}`,
`GET /bots`, `PATCH /settings`, `DELETE /users/me`, drafts, scheduled
messages, reminders, saved snippets, navigation views, data exports,
invitations, push-notification and device registration, billing.

`PATCH /realm` with a token is refused if the request changes
`can_create_api_tokens_group`, `can_approve_app_connections_group` or
`api_token_max_lifetime_days`.

### Incoming webhooks

Every `/api/v1/external/<integration>` address requires
`messages:send`. For a channel-limited token the destination must be a
listed channel; with no `stream` parameter (which means a direct
message to the bot's owner) nothing is sent. Dialogflow and TeamCity,
which send by their own paths, refuse channel-limited tokens.

## Live events

| Scope | Event types delivered |
|---|---|
| any token | `heartbeat` |
| `messages:read` | `message`, `update_message`, `delete_message`, `typing`; for tokens with no channel list also `reaction`, `submessage`, `update_message_flags`; `realm_emoji`, `realm_linkifiers` |
| `channels:read` | `stream`, `subscription`, `default_streams`, `channel_folder` |
| `users:read` | `realm_user`, `presence`, `user_status`, `user_group` |
| `organization:manage` | `realm`, `realm_domains`, `realm_playgrounds` |

Every other event type — including `realm_bot`, `drafts`,
`scheduled_messages`, `user_settings`, `user_topic`, `muted_users`,
`alert_words`, `attachment` — is never delivered to a token and is
never part of a token's `POST /register` response.

For a channel-limited token, a message-related event is delivered only
when its channel can be read from the event and is in the token's
current list; a move is delivered only when both channels are listed.
Direct-message events are never delivered. A queue can be read or
deleted only by the token that opened it, and stops when that token is
revoked, expires, or — for a queue opened with a secret that has since
been rotated — when that secret stops working.

## Error codes added

| Code | Status | When |
|---|---|---|
| `API_TOKEN_SCOPE_REQUIRED` | 403 | The token lacks the scope; `required_scope` is included |
| `API_TOKEN_OPERATION_NOT_ALLOWED` | 403 | The operation is not available to tokens, or not to channel-limited tokens |
