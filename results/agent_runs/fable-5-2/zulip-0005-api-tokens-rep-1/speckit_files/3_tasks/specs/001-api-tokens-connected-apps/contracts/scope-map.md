# Contract: Scope Map

Which scope each existing operation needs when the credential is an API token. Sessions and Full
access keys are unaffected. Routes are relative to `/api/v1/` unless they start with `/`.

Rules (research R3–R6):

- A route and method with no entry here is **refused for every token** (deny by default).
- "Limited: yes" means the route also carries `api_token_channel_limited`, so a channel-limited
  token may use it and the shared access helpers confine it to the token's channels. Any other
  route is refused for a channel-limited token even if the token has the scope.
- Having the scope is necessary, not sufficient: the existing permission checks for the token's
  user still run.
- The implementation keeps this table as a checked-in fixture; a test walks every URL pattern and
  fails if the routes' flags and the fixture differ. The fixture, not this document, is the final
  word on any route added to `zproject/urls.py` after this plan was written.

## `messages:read`

| Route | Methods | Limited |
|-------|---------|:---:|
| `messages` | GET | yes |
| `messages/<message_id>` | GET | yes |
| `messages/<message_id>/history` | GET | yes |
| `messages/<message_id>/read_receipts` | GET | yes |
| `messages/matches_narrow` | GET | yes |
| `messages/render` | POST | yes |
| `users/me/<stream_id>/topics` | GET | yes |
| `messages/flags`, `messages/flags/narrow` | POST | yes |
| `mark_all_as_read` | POST | no |
| `mark_stream_as_read`, `mark_topic_as_read` | POST | yes |
| `register` | POST | yes (see [events.md](./events.md)) |
| `events` | GET, DELETE | yes (see [events.md](./events.md)) |
| `messages/summary` | GET | yes |

`register` and `events` are also reachable with `channels:read`, `users:read` or
`organization:manage` alone; the scope decides which event types are available, and a token with
none of the four is refused.

## `messages:send`

| Route | Methods | Limited |
|-------|---------|:---:|
| `messages` | POST | yes — channel must be listed; direct messages refused |
| `user_uploads` | POST | yes |
| Resumable uploads (`authenticate_user` in `zerver/views/tusd.py`) | — | yes |
| `typing` | POST | yes — channel typing in listed channels only |
| `messages/<message_id>/reactions` | POST, DELETE | yes |
| `submessage` | POST | yes |
| `/api/v1/external/<integration>` (every `webhook_view`) | POST | yes — see below |
| Beanstalk, Freshdesk and Zendesk basic-auth webhooks | POST | yes |

Incoming webhook URLs used with a token: the message must go to a channel (within the list, for a
channel-limited token). A webhook that would fall back to a direct message to the bot's owner is
refused for every token.

## `messages:manage`

| Route | Methods | Limited |
|-------|---------|:---:|
| `messages/<message_id>` | PATCH, DELETE | yes — a move needs source and destination listed |
| `messages/<message_id>/typing` | POST | yes |
| `streams/<stream_id>/delete_topic` | POST | yes |
| `messages/<message_id>/report` | POST | yes |

## `uploads:read`

| Route | Methods | Limited |
|-------|---------|:---:|
| `/user_uploads/<realm_id>/<filename>` and `/user_uploads/download/…` | GET | yes — file must be shared in a listed channel |
| `/user_uploads/thumbnail/…`, `/thumbnail` | GET | yes |
| `user_uploads/<realm_id>/<filename>` (temporary URL) | GET | yes |
| `thumbnail/<…>/status` | GET | yes |
| `attachments` | GET | no |

## `channels:read`

| Route | Methods | Limited |
|-------|---------|:---:|
| `streams` | GET | yes — listed channels only |
| `streams/<stream_id>` | GET | yes |
| `streams/<stream_id>/members` | GET | yes |
| `streams/<stream_id>/email_address` | GET | yes |
| `get_stream_id` | GET | yes |
| `users/me/subscriptions` | GET | yes — listed channels only |
| `users/<user_id>/subscriptions/<stream_id>` | GET | yes |
| `users/<user_id>/channels` | GET | no |
| `channel_folders` | GET | no |

## `channels:manage`

| Route | Methods | Limited |
|-------|---------|:---:|
| `streams/<stream_id>` | PATCH, DELETE | yes |
| `users/me/subscriptions` | POST, DELETE | yes — every named channel must be listed; creating a channel is refused |
| `users/me/subscriptions/<stream_id>`, `users/me/subscriptions/properties` | PATCH, POST | yes |
| `channels/create` | POST | no |
| `channel_folders/create`, `channel_folders`, `channel_folders/<id>` | POST, PATCH | no |
| `default_streams`, `default_stream_groups/…` | all | no |

## `users:read`

| Route | Methods |
|-------|---------|
| `users`, `users/<user_id>`, `users/<email>`, `users/me` | GET |
| `users/<user_id_or_email>/presence`, `realm/presence` | GET |
| `users/<user_id>/status` | GET |
| `user_groups`, `user_groups/<id>/members`, `…/members/<user_id>`, `…/subgroups` | GET |
| `/avatar/<user_id>`, `/avatar/<email>` and their `/medium` forms | GET |

## `users:manage`

| Route | Methods |
|-------|---------|
| `users` | POST |
| `users/<user_id>`, `users/<email>` | PATCH |
| `users/<user_id>` | DELETE |
| `users/<user_id>/reactivate` | POST |
| `users/<user_id>/status` | POST |
| `user_groups/create`, `user_groups/<id>`, `…/members`, `…/subgroups`, `…/deactivate` | POST, PATCH |

## `organization:manage`

| Route | Methods |
|-------|---------|
| `realm` | PATCH — except the three token-governance settings, refused for tokens |
| `realm/user_settings_defaults` | PATCH |
| `realm/domains`, `realm/domains/<domain>` | GET, POST, PATCH, DELETE |
| `realm/emoji`, `realm/emoji/<name>` | GET, POST, DELETE |
| `realm/icon`, `realm/logo` | GET, POST, DELETE |
| `realm/linkifiers`, `realm/filters`, `realm/filters/<id>` | GET, POST, PATCH, DELETE |
| `realm/playgrounds`, `realm/playgrounds/<id>` | POST, DELETE |
| `realm/profile_fields`, `realm/profile_fields/<id>` | GET, POST, PATCH, DELETE |

## Any valid token (`api_token_self`)

| Route | Methods | Purpose |
|-------|---------|---------|
| `api_tokens/self` | GET | The token's own name, scopes, channels and expiry (FR-006). |
| `api_tokens/self/expansion_requests` | POST | A connection asks for more access (FR-035). |

## Refused for every token (no scope; listed so the omission is visibly deliberate)

- Keys: `fetch_api_key`, `dev_fetch_api_key`, `jwt/fetch_api_key`, `/json/fetch_api_key`,
  `users/me/api_key/regenerate`, `bots/<id>/api_key`, `bots/<id>/api_key/regenerate`.
- Bots: `bots` (GET, POST), `bots/<id>` (PATCH, DELETE) — responses contain API keys.
- Tokens: every `api_tokens/…` route except the two above.
- Account: `settings` (PATCH, including the `display` and `notifications` aliases),
  `users/me` (DELETE), `users/me/avatar`, `users/me/profile_data`, `users/me/status`,
  `users/me/presence`, `users/me/alert_words`, `users/me/muted_users/…`, `user_topics`,
  `users/me/subscriptions/muted_topics`.
- Personal data: `drafts`, `scheduled_messages`, `reminders`, `saved_snippets`,
  `navigation_views`, `bot_storage`.
- Organization actions outside the catalog: `realm/deactivate`, `export/realm…`, `invites…`,
  `realm/test_welcome_bot_custom_message`, `zcommand`.
- Devices and calls: `users/me/apns_device_token`, `users/me/android_gcm_reg_id`,
  `mobile_push/…`, `register_client_device`, `remove_client_device`, `calls/…`.
- `attachments/<id>` (DELETE).

Several of these (own status and presence, user topics, deleting one's own uploads) are plausible
later additions to a scope. They start refused because the catalog's meanings do not clearly cover
them, and widening later is compatible while narrowing is not.
