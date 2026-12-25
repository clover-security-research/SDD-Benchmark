# Contract: Scope Catalog

Paths are relative to `/api/v1/`. **Any operation not listed here refuses tokens**, whatever their scopes. Reasons for the exclusions are in [research.md R5](../research.md#r5-what-each-scope-means-at-the-edges).

**Channel-limited** column: *Listed only* = works, limited to listed channels. *Unaffected* = organization-wide. *Refused* = channel-limited tokens get `403`.

| Scope | Operations | Channel-limited |
|---|---|---|
| `messages:read` | `GET messages`, `GET messages/{id}`, `GET messages/{id}/history`, `GET messages/{id}/read_receipts`, `GET messages/matches_narrow`, `POST register`, `GET events`, `DELETE events` | Listed only |
| `messages:send` | `POST messages`; `POST` and `DELETE messages/{id}/reactions`; all incoming webhook URLs | Listed only; no direct messages |
| | `POST user_uploads`, resumable uploads (tusd) | Allowed; the file stays unreadable until shared in a listed channel |
| | `POST messages/render` | Listed only (channel links) |
| `messages:manage` | `PATCH messages/{id}`, `DELETE messages/{id}`, `POST streams/{id}/delete_topic` | Listed only; a move needs both channels listed |
| `channels:read` | `GET streams`, `GET streams/{id}`, `GET streams/{id}/members`, `GET get_stream_id`, `GET users/me/{id}/topics`, `GET users/me/subscriptions`, `GET users/{id}/channels`, `GET users/{id}/subscriptions/{id}` | Listed only |
| | `GET channel_folders` | Refused |
| `channels:manage` | `PATCH streams/{id}`, `DELETE streams/{id}`, `POST` and `DELETE users/me/subscriptions` | Listed only; never creates a channel |
| | `POST channels/create`; `default_streams` and `default_stream_groups` changes; `channel_folders` changes | Refused |
| `users:read` | `GET users`, `GET users/me`, `GET users/{id}`, `GET users/{email}`, `GET users/{id}/presence`, `GET realm/presence`, `GET users/{id}/status`, `GET user_groups` and its members and subgroups, `GET realm/profile_fields`, avatars | Unaffected; `max_message_id` in `GET users/me` covers listed channels only |
| `users:manage` | `PATCH users/{id}`, `PATCH users/{email}` (not `new_email`), `DELETE users/{id}`, `POST users/{id}/reactivate`, all `user_groups` changes | Unaffected |
| `organization:manage` | `PATCH realm` (not the parameters below), `PATCH realm/user_settings_defaults`, and all `realm/emoji`, `realm/linkifiers`, `realm/filters`, `realm/playgrounds`, `realm/icon`, `realm/logo` routes; changes to `realm/profile_fields` | Unaffected |
| `uploads:read` | `GET user_uploads/…` including download and thumbnail forms, `GET thumbnail`, `GET thumbnail/status/…` | Listed only |
| *(any)* | `GET tokens/me` | Unaffected |

`PATCH realm` refuses these parameters from tokens: `authentication_methods`, `can_create_api_tokens_group`, `can_approve_app_connections_group`, `max_api_token_lifetime_days`.

## Real-time data

A stream needs `messages:read`. Each scope adds event types and the matching initial data.

| Scope | Event types | When channel-limited |
|---|---|---|
| *(always)* | `heartbeat`, `restart` | Same |
| `messages:read` | `message`, `update_message`, `delete_message`, `reaction`, `submessage` | Listed channels only |
| `messages:read` | `update_message_flags`, and unread, starred and recent-conversation data | Not sent |
| `channels:read` | `stream`, `subscription` | Entries for listed channels only |
| `channels:read` | `channel_folder`, `default_streams`, `default_stream_groups` | Not sent |
| `users:read` | `realm_user`, `user_group`, `user_status`, `presence`, `custom_profile_fields` | Same |
| `organization:manage` | `realm`, `realm_emoji`, `realm_linkifiers`, `realm_playgrounds`, `realm_user_settings_defaults` | Same |

Every other type is dropped, including `realm_bot`, `typing`, `drafts` and `user_settings`. An event type the user asks for but the token can't receive is ignored rather than refused, so clients that request a standard set still work.

`POST register` always returns `queue_id`, `last_event_id`, the queue timeout and the server version fields.
