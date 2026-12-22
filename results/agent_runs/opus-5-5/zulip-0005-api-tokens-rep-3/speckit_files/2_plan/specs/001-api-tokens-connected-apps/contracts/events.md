# Contract: Real-time events and `/register` for tokens

**Feature**: `001-api-tokens-connected-apps` | Requirements FR-014, FR-017, FR-018 | Research R5

## Behavior of existing endpoints when called with an API token

### `POST /register`

- Allowed for any scope. `event_types` (requested or default "all") is intersected with the token's allow-list:

| Scope | Event types / initial-state keys enabled |
|---|---|
| always | `heartbeat`, `restart`, `web_reload_client`, `api_token` (own token only), `realm` (server/realm basics needed by clients: `realm_name`, `realm_url`, feature level) |
| `read_messages` | `message`, `update_message`, `delete_message`, `reaction`, `submessage`, `typing`, `update_message_flags`, `message` initial state (`max_message_id`), `unread_msgs` |
| `read_channels` | `subscription`, `stream`, `channel_folder` |
| `read_users` | `realm_user`, `presence`, `user_status`, `custom_profile_fields`, `user_group` |
| `manage_organization` | `realm_emoji`, `realm_linkifiers`, `realm_playgrounds`, `realm_filters` |

  Anything not listed (drafts, scheduled messages, alert words, muted users, saved snippets, user settings, onboarding, push devices, navigation views, …) is never returned to tokens.
- For channel-limited tokens: `subscriptions`, `unsubscribed`, `never_subscribed`, `streams`, `unread_msgs` (stream part), `recent_private_conversations` (omitted), `unread_msgs.pms`/`huddles` (empty), `max_message_id` (computed over allowed channels only), and stream-scoped user-topic state contain only the listed channels the user can access.
- The `narrow` parameter still works and is applied *in addition to* the token's channel limit.

### `GET /events` / `DELETE /events`

- Authenticated per poll; revoked/expired tokens get `401 Invalid API key`.
- Server-side filtering in Tornado (`ClientDescriptor.accepts_event` / `process_message_event`) uses the limits captured at registration, regardless of narrow (FR-017):
  - DM events are never delivered to channel-limited tokens.
  - Message and per-stream events are delivered only for streams in the token's channel list.
- When a token's scopes, channels, expiry or rotation change, or it is revoked, all its queues are deleted; the next poll returns the existing `400 BAD_EVENT_QUEUE_ID` error and clients re-register.

## New event: `api_token`

Sent to the token's user, the requester (if any) and realm administrators (who get `can_edit: false` versions for other users' tokens). Never contains secrets.

```json
{"type": "api_token", "op": "add",    "api_token": ApiToken}
{"type": "api_token", "op": "update", "api_token_id": 42, "property": "name", "value": "New name"}
{"type": "api_token", "op": "remove", "api_token_id": 42}
```

`op: remove` is sent when a token leaves live lists (revoked connection, or 30-day cleanup). Revocation of a non-connection token is an `update` of `revoked_at`, `revoked_by_user_id` and `revocation_reason`.

## New event: `api_token_request`

Sent to members of the approver group when a request needs approval, changes, or is resolved, so the Requests tab is live.

```json
{"type": "api_token_request", "op": "add" | "update" | "remove", "request": {…as in GET /api_token_requests…}}
```

Both events are documented in `zerver/openapi/zulip.yaml` with `**Changes**: New in Zulip 14.0 (feature level ZF-XXXXXX).` and get `zerver/lib/event_types.py` models and `zerver/lib/event_schema.py` checkers and `zerver/tests/test_events.py` coverage, and are applied in `web/src/server_events_dispatch.js`.
