# Contract: Scopes and Endpoints

This table is the source for the registry in `zerver/lib/api_token_scopes.py`. **An endpoint not listed as allowed is refused.** Every action also needs the token's user to have permission.

**Limited** describes a token with a channel limit: **Filtered** applies the limit, **Unrestricted** ignores it because the data is organization-wide, and **Refused** rejects the request.

## Allowed

| Endpoint | Scope | Limited |
|---|---|---|
| `GET /messages`, `GET /messages/{id}`, `GET /messages/{id}/history`, `GET /messages/{id}/read_receipts`, `GET /messages/matches_narrow` | `messages:read` | Filtered |
| `POST /register`, `GET /events`, `DELETE /events` | `messages:read` | Filtered; see [events.md](./events.md) |
| `POST /messages`, incoming webhooks, `/messages/{id}/reactions`, `/submessage`, `/typing`, `/messages/{id}/typing` | `messages:send` | Filtered; direct messages refused |
| `POST /user_uploads`, tusd uploads | `messages:send` | Allowed; file records the token |
| `POST /messages/render` | `messages:send` | Refused |
| `PATCH` and `DELETE /messages/{id}`, `POST /streams/{id}/delete_topic` | `messages:manage` | Filtered; moves need both channels |
| `/messages/flags`, `/messages/flags/narrow`, `/mark_stream_as_read`, `/mark_topic_as_read` | `messages:manage` | Filtered |
| `POST /mark_all_as_read` | `messages:manage` | Refused |
| `GET /streams`, `/streams/{id}`, `/streams/{id}/members`, `/get_stream_id`, `/users/me/subscriptions`, `/users/me/{id}/topics` | `channels:read` | Filtered |
| `GET /users/{id}/subscriptions/{stream_id}` | `channels:read` | Filtered |
| `GET /users/{id}/channels`, `GET /channel_folders` | `channels:read` | Refused |
| `PATCH` and `DELETE /streams/{id}`, `/users/me/subscriptions` (add, remove), subscription properties | `channels:manage` | Filtered; creating a channel refused |
| `/default_streams` | `channels:manage` | Filtered |
| `POST /channels/create`, default channel groups, changes to `/channel_folders` | `channels:manage` | Refused |
| `GET /users`, `/users/{id}`, `/users/{email}`, presence, status, `/user_groups` and members, `/realm/profile_fields`, avatars | `users:read` | Unrestricted |
| `DELETE /users/{id}`, `POST /users/{id}/reactivate` | `users:manage` | Unrestricted |
| `PATCH /users/{id}`, `PATCH /users/{email}` | `users:manage`; only `role` accepted | Unrestricted |
| Create, edit, deactivate and change members of user groups | `users:manage` | Unrestricted |
| `PATCH /realm` | `organization:manage`; see below | Unrestricted |
| Emoji, linkifiers, playgrounds, organization icon and logo, custom profile field changes, user setting defaults, organization domains | `organization:manage` | Unrestricted |
| `/user_uploads/…` downloads, `/thumbnail`, `/thumbnail/status/…` | `uploads:read` | Filtered |
| `GET /attachments` | `uploads:read` | Refused |
| `GET /users/me` | `users:read`, `messages:read` or `messages:send` | Unrestricted |
| `/bot_storage` | `messages:read` or `messages:send` | Unrestricted |
| `GET /tokens/me` | Any | Unrestricted |

`GET /users/{id}` and `GET /users` accept no channel data beyond what the endpoints already return.

`PATCH /realm` refuses these parameters to tokens: `authentication_methods`, `can_create_api_tokens_group`, `can_approve_app_connections_group`, `max_api_token_lifetime_days`.

Every token request to `POST /messages` also refuses `forged` and `sender`, because the action would not be attributed to the token's user.

## Refused to every token

| Area | Reason |
|---|---|
| API keys, all `/bots` endpoints | Would read or create Full access keys |
| `/tokens` other than `me`, approving, declining or listing requests | FR-014 |
| `PATCH /settings`, own avatar, profile data, alert words, muted users, topic settings, own deactivation | Personal account settings; includes passwords and email |
| `GET /streams/{id}/email_address` | Returns a separate posting credential |
| `/scheduled_messages`, `/reminders`, `/drafts`, `/saved_snippets`, `/navigation_views` | No scope; scheduled items would outlive the token |
| Creating or inviting users | No scope |
| `/export/realm`, `/realm/deactivate`, welcome bot tests | No scope; exports ignore every limit |
| Mobile push devices, video calls, `/zcommand`, message reports, message summaries, deleting attachments, setting presence or status | No scope |
| Analytics and billing endpoints, and anything added later | Not classified |

## Refusal response

HTTP 403:

```json
{
  "result": "error",
  "code": "API_TOKEN_ACCESS_DENIED",
  "msg": "This API token does not have access to this action.",
  "required_scopes": ["messages:send"]
}
```

`required_scopes` is omitted when no scope would help. A refused channel gives the same error as one that does not exist.

## Required tests

- Walk every URL pattern and fail unless each view is in the registry or in an explicit refused list.
- Call every allowed endpoint with a token holding every scope except the required ones.
- Exercise every **Filtered** row with an allowed channel, a disallowed channel and a direct message.
