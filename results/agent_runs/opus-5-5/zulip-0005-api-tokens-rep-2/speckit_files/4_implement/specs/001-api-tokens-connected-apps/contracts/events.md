# Contract: Real-time Events and Notifications

**Feature**: `001-api-tokens-connected-apps` | Design rationale:
[research.md](../research.md) R7, R15.

## Event queues registered with a token

`POST /register` with a token behaves as today except:

1. `event_types` / `fetch_event_types` are intersected with the types the
   token's scopes allow (`EVENT_TYPE_REQUIRED_SCOPE`). Requesting `null`
   (all) yields only the allowed types. Types with no mapping are never
   delivered.

   | Scope | Event types (examples) |
   |---|---|
   | `messages:read` | `message`, `update_message`, `delete_message`, `reaction`, `submessage`, `update_message_flags`, `typing` |
   | `channels:read` | `stream`, `subscription`, `user_topic`, `channel_folder`, `default_streams` |
   | `users:read` | `realm_user`, `user_group`, `presence`, `user_status`, `custom_profile_fields` |
   | any token | `heartbeat`, `restart`, `web_reload_client`, `realm` (public organization settings), `realm_emoji` |

2. Channel-limited tokens additionally:
   - Receive `message` events only for stream messages in
     `allowed_channel_ids`; never DMs.
   - Receive `update_message`, `delete_message`, `typing` only when the
     event's `stream_id` is listed; `reaction`, `submessage`,
     `update_message_flags` (events without `stream_id`) are dropped.
   - Receive `stream`/`subscription` events only for listed channels.
   - Initial state: `unread_msgs` contains only listed channels' streams
     section (DM sections empty); `recent_private_conversations`,
     `drafts`, `scheduled_messages`, `starred_messages` empty;
     `subscriptions`/`unsubscribed`/`never_subscribed` filtered.
   - Channel removed from the list or token revoked: Tornado receives an
     internal `api_token_update` notice; descriptors update their list
     immediately (next event already filtered) or are deleted (next poll
     returns `BAD_EVENT_QUEUE_ID`; the re-register then fails with
     `INVALID_API_KEY`).

No new client-visible event types are added in the beta; token settings
UIs fetch lists over REST when opened and after each action.

## Notification Bot direct messages (FR-051)

App-supplied text is wrapped by an escaping helper so that it renders as
plain text (no markdown, mentions, links or emoji). Messages (translatable,
English shown):

| Trigger | Recipients | Text |
|---|---|---|
| `ask_admin` | each member of `can_approve_app_connections_group` (once per request) | `@_**Requester** asked to connect the app `<app name>`, which needs access they don't have. [Review the request](/#settings/api-tokens/requests).` |
| approved | requester | `Your request to connect `<app name>` was approved by @_**Approver**.` |
| declined | requester | `Your request to connect `<app name>` was declined.` |
| rotation failed | token's user | `Zulip could not deliver a new secret for the token `<name>` to its rotation hook after 6 attempts. The token still works with its current secret. [Manage token](/#settings/api-tokens).` |

## Emails (FR-049, FR-050)

| Template (`templates/zerver/emails/`) | Recipient | Contents |
|---|---|---|
| `api_token_receipt` | token's user | name, scopes (plain words), channels, expiry, last four, manage link, `zuliprc` template with `key=<paste your token here>` — never the secret |
| `api_token_expiry_reminder` | token's user; requester for connections | sent 7 days and 1 day before `expires_at` (not for rotations) |
| `api_token_lifetime_shortened` | token's user | when an organization lowers the maximum lifetime |
