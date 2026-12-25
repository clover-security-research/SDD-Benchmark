# Contract: Real-Time Events

Applies to queues created with a scoped token. Queues created with a session or Full access key are unchanged.

## Queue ownership

- A queue works only with the token that created it. Any other credential gets `BAD_EVENT_QUEUE_ID`, as for a queue that does not exist.
- The new secret works on the queue after a rotation.
- Revocation, expiry, or the user becoming a guest ends the waiting request and deletes the queue. The next request returns 401.
- Reduced access applies to waiting requests and to events already in the queue.

## Categories by scope

`POST /register` requires `messages:read`. Categories the token does not cover are left out without an error, so existing clients keep working.

| Scope | Event types and initial data |
|---|---|
| `messages:read` | `message`, `update_message`, `delete_message`, `reaction`, `submessage`, `typing`, `typing_edit_message`, `update_message_flags`, `starred_messages`, `recent_private_conversations` |
| `channels:read` | `stream`, `subscription`, `default_streams`, `default_stream_groups`, `channel_folders`, `channel_folder` |
| `users:read` | `realm_user`, `realm_user_groups`, `user_group`, `presence`, `user_status`, `custom_profile_fields` |
| `organization:manage` | `realm`, `realm_domains`, `realm_emoji`, `realm_linkifiers`, `realm_filters`, `realm_playgrounds`, `realm_user_settings_defaults` |
| Any | `heartbeat`, `restart`, and server version fields |

Everything else is never sent, notably `realm_bot` (contains API keys), `user_settings`, `drafts`, `invites_changed`, `realm_export`, `device` and `api_tokens_changed`.

## With a channel limit

| Event or data | Handling |
|---|---|
| `message`, `delete_message`, `typing`, `typing_edit_message` | Sent only for a listed channel; never for direct messages |
| `update_message`, not moving channels | Sent only for a listed channel |
| `update_message`, moved between listed channels | Sent |
| `update_message`, moved out of the listed channels | Replaced by `delete_message` with the old channel and topic |
| `update_message`, moved in from another channel | Withheld |
| `reaction`, `submessage` | Checked using an internal `stream_id`, which is removed before delivery |
| `update_message_flags` | Withheld, since message IDs may belong to other channels |
| `stream`, `subscription`, `default_streams` | Trimmed to listed channels; withheld if nothing remains |
| `default_stream_groups`, `channel_folders`, `channel_folder` | Withheld |
| `users:read` and `organization:manage` categories | Sent; these are organization-wide |
| Initial `unread_msgs`, `starred_messages`, `streams`, `subscriptions` | Trimmed to listed channels |
| Initial `max_message_id` | Highest accessible message in listed channels, or -1 |
| Initial `recent_private_conversations` | Empty |

An event type missing from this table is withheld.

## Internal messages

- **Django to Tornado, creating a queue**: `/api/v1/events/internal` also takes `api_token_id`, `api_token_scopes`, `api_token_channel_ids` and `api_token_expires_at`.
- **Django to Tornado, on change**: `{"type": "api_token_update", "api_token_id": 12, "revoked": false, "scopes": […], "channel_ids": […] or null, "expires_at": …}`, published on commit to the shard holding the token user's queues.

## For the web app

`api_tokens_changed` has no other fields. It goes to the token's user, bot owner, requester, organization administrators and, for escalated requests, approvers. Open pages refetch.
