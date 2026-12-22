# Contract: Real-time events and `/register` behaviour

**Feature**: `001-api-tokens-connected-apps` | **Plan**: [../plan.md](../plan.md)

## New event types

Sent to the token's user, to the requester (for connections) and to the realm
administrators. Secrets are never included.

```json
{"type": "api_token", "op": "add" | "update", "api_token": ApiToken}
{"type": "api_token", "op": "remove", "api_token_id": 17}
{"type": "api_connection_request", "op": "add" | "update", "connection_request": {...}}
{"type": "api_connection_request", "op": "remove", "request_id": "…"}
```

- The `ApiToken` object is defined in [rest-api.md](./rest-api.md).
- `api_connection_request` events go to members of
  `can_approve_api_connections_group` (for `needs_approval`) and to the
  requester.
- Realm setting changes use the existing `realm`/`update_dict` events for the
  three new properties.
- `server_api_tokens_enabled` is static for the server's lifetime.

## `/register` with a token

- It requires `messages:read`.
- `queue_id` binds to the token: only requests made with that same token can poll
  or delete the queue. Sessions and other credentials can't, and the token can't
  poll queues created by other credentials. A mismatch gets
  `BAD_EVENT_QUEUE_ID`.
- When the token is channel-limited, the server applies these rules whatever
  `narrow` or `event_types` the client sends (FR-015):

| State key | Channel-limited token |
|---|---|
| `unread_msgs` | `pms`, `huddles` empty; `streams` and `mentions` only for allowed channels; counts recomputed |
| `recent_private_conversations` | `[]` |
| `starred_messages` | only messages in allowed channels |
| `drafts`, `scheduled_messages`, `reminders` | `[]` |
| `subscriptions`, `unsubscribed`, `never_subscribed`, `streams` | only allowed channels |
| `user_topics` | only allowed channels |
| `max_message_id` | max over allowed channels |

## Event delivery to a channel-limited queue

| Event type | Delivered when |
|---|---|
| `message` | `type == "stream"` and `stream_id` is in the allowed list (plus any client narrow) |
| `update_message`, `delete_message` | `stream_id` is in the allowed list |
| `typing` (stream), `typing_edit_message` (channel) | channel is in the allowed list |
| `subscription`, `stream` | the affected channel IDs are in the allowed list; other IDs are stripped or the event is dropped |
| `reaction`, `submessage`, `update_message_flags`, `drafts`, `scheduled_messages`, `reminders`, DM `typing` | **never** in the beta |
| realm, user, user-group, presence, custom-profile-field, emoji, linkifier events | delivered (allowlist) |
| anything else | dropped (default deny) |

## Changes take effect on the next request

When a token's scopes, channels or expiry change, it is revoked, or its user is
deactivated, the server tells Tornado (internal notice
`api_token_queues_invalidated`) to discard every queue bound to that token. The
client's next poll returns `BAD_EVENT_QUEUE_ID` and it must re-register; that
re-authenticates the token and applies the new restriction.
