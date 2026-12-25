# Contract: Real-time Events for Tokens

Applies to `POST /api/v1/register`, `GET /api/v1/events` and `DELETE /api/v1/events` when the
credential is an API token (research R7; FR-007, FR-015–FR-017). Sessions and Full access keys
behave as today.

## Event types by scope

The allowed set is the union over the token's scopes. `event_types` and `fetch_event_types` sent
by the client are intersected with it; omitting them means "everything allowed". If the result is
empty, the request fails with `API_TOKEN_INSUFFICIENT_ACCESS`.

| Scope | Event types (and matching initial data) |
|-------|------------------------------------------|
| `messages:read` | `message`, `update_message`, `delete_message`, `reaction`, `submessage`, `update_message_flags`, `typing`, `recent_private_conversations`, `starred_messages`, `realm_emoji`, `realm_linkifiers` |
| `channels:read` | `stream`, `subscription`, `channel_folders`, `default_streams` |
| `users:read` | `realm_user`, `presence`, `user_status`, `realm_user_groups`, `custom_profile_fields` |
| `organization:manage` | `realm`, `realm_domains`, `realm_playgrounds`, `realm_user_settings_defaults` |
| every token | `heartbeat` |

`realm_emoji` and `realm_linkifiers` are included with `messages:read` because message content
cannot be rendered or interpreted without them.

Never available to a token, whatever its scopes: `realm_bot` (contains API keys), `user_settings`,
`drafts`, `scheduled_messages`, `reminders`, `saved_snippets`, `navigation_views`, `alert_words`,
`muted_users`, `muted_topics`, `user_topic`, `onboarding_steps`, `device`, `realm_billing`,
`video_calls`, `giphy`, `tenor`, `klipy`, `realm_embedded_bots`, `realm_incoming_webhook_bots`, and
any event type added later until it is assigned here.

The fixed fields of the `register` response (`queue_id`, `last_event_id`, server version and
feature level) are always returned.

## Channel-limited tokens

| Aspect | Behaviour |
|--------|-----------|
| Event types delivered | Only `message`, `update_message`, `delete_message` and `heartbeat`, and only with `messages:read`. |
| `message` | Delivered only when the message's channel is listed. Direct messages are never delivered. |
| `update_message` | Delivered when the message's channel before and after the edit are both listed. |
| Message moved out of the list | Delivered as `delete_message` for those message ids, with no destination. |
| Message moved into the list | Not announced; the client finds it on its next fetch. |
| `delete_message` | Delivered when the channel is listed. |
| Initial data | `stream` and `subscription` data (with `channels:read`) contain only listed channels. No unread summary, no `recent_private_conversations`, no `starred_messages`. |
| Client-supplied `narrow` and `all_public_streams` | Applied in addition to the limit, never instead of it. |

The limit is applied by the server from the token's record; nothing the client sends can widen it.

## Queue ownership

- A queue created with a token records that token's id. Only a request authenticated with the
  same token can read or delete it. A token cannot read a queue created by a session, by a Full
  access key, or by another token. A mismatch returns the same `BAD_EVENT_QUEUE_ID` error as an
  unknown queue.
- A queue created with either secret of a token during a rotation overlap can be read with the
  other, because both are the same token.

## When access changes

| Change | Effect on open queues |
|--------|------------------------|
| Token revoked, disconnected, or its user deactivated | The token's queues are destroyed immediately, ending any waiting long-poll; later requests fail authentication like an invalid key. |
| Token expires | The queue stops accepting events at the expiry time; the next request fails authentication. |
| Scopes or channels changed | The token's queues are destroyed; the client gets `BAD_EVENT_QUEUE_ID`, registers again, and receives data for its new access. |
| Token's user loses access to a listed channel | Events for that channel stop, because event recipients are already computed from the user's access. |
| Feature turned off by the server operator | Next request fails authentication. |

## Client libraries

Client libraries may still pass a `narrow` for efficiency. Nothing in this contract depends on
them doing so.
