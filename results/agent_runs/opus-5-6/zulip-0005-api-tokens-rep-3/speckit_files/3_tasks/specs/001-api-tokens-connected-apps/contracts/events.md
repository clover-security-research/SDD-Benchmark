# Contract: Real-time Events

A token queue receives an event only if its type is below, the token has the scope, the token is live, and, if channel-limited, the event concerns a listed channel. **Any type not listed is never delivered to a token**, including types added later until they are classified here. The same table limits the data in the `/register` response.

| Event type | Scope | Channel-limited token |
|---|---|---|
| `message` | `messages:read` | Listed channels; never direct messages |
| `update_message` | `messages:read` | See moves, below |
| `delete_message`, `typing`, `typing_edit_message` | `messages:read` | By the event's channel |
| `reaction`, `submessage` | `messages:read` | By internal channel information |
| `update_message_flags` | `messages:read` | Message IDs outside listed channels removed; dropped if none remain. `all: true` is dropped |
| `drafts`, `scheduled_messages`, `reminders` | `messages:read` | Items for listed channels |
| `realm_emoji`, `realm_linkifiers` | `messages:read` or `organization:manage` (needed to display messages) | Delivered |
| `stream`, `subscription` | `channels:read` | Listed channels only, item by item |
| `default_streams`, `default_stream_groups`, `channel_folder` | `channels:read` | Not delivered |
| `realm_user`, `user_status`, `presence`, `user_group`, `custom_profile_fields` | `users:read` | Delivered |
| `realm`, `realm_user_settings_defaults`, `realm_playgrounds` | `organization:manage` | Delivered |
| `attachment` | `uploads:read` | Files shared in a listed channel; `upload_space_used` omitted |
| `heartbeat`, `restart` | any | Delivered |

All other current types are withheld, notably `realm_bot`, `user_settings`, `user_topic`, `device`, `realm_export`, `invites_changed`, `realm_domains`, `api_tokens_changed` and `app_connection_requests_changed`.

## `/register`

- Needs `messages:read`. `event_types` and `fetch_event_types` are intersected with the table; asking for more is not an error, and `event_types: null` means everything allowed.
- `all_public_streams` stays limited to listed channels.
- For channel-limited tokens: `raw_unread_msgs`, `starred_messages`, `max_message_id`, `drafts`, `scheduled_messages`, `reminders`, `subscriptions`, `unsubscribed`, `never_subscribed` and `streams` cover listed channels only. `raw_recent_private_conversations` is empty.
- `raw_users` and other user data need `users:read`. Message events still include sender name, email and avatar, which are needed to display a message.

## Moves, for channel-limited tokens

| From → to | Delivered |
|---|---|
| Listed → listed | `update_message` |
| Listed → unlisted | `delete_message` for the moved messages |
| Unlisted → listed | Nothing; the messages appear in the next fetch |

## Queue rules

- A queue works only with the credential that opened it. Another credential of the same user gets the existing `BAD_EVENT_QUEUE_ID` error. Rotating a token does not affect its queues.
- Narrowing a token applies to undelivered events. Widening applies to later events.
- When a token ends, its queues are deleted and waiting requests return at once; the next request gets a 401. A token that expires receives nothing afterwards.
- Token queues do not make their user appear online and do not suppress notifications.

## New events for the web app

`api_tokens_changed` goes to the token's user, bot's owner, requester and administrators. `app_connection_requests_changed` goes to approvers and the requester. Neither has any content; clients refetch what they are showing.
