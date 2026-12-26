# Contract: Scope Map

What each scope permits. **Anything not listed is refused to every token.** A test compares this to the URL configuration.

**Limited** column, for channel-limited tokens: **filtered** — works, within the listed channels; **unaffected** — works, not channel data; **refused**.

| Scope | Operation | Limited |
|---|---|---|
| any | `GET /api_tokens/current` | unaffected |
| any (connections) | `POST /app_connections/expansion_requests` | unaffected |
| `messages:read` | `GET /messages`, `GET /messages/{id}`, `GET /messages/{id}/history`, `GET /messages/{id}/read_receipts`, `GET /messages/matches_narrow` | filtered |
| `messages:read` | `POST /register`, `GET /events`, `DELETE /events` ([events.md](events.md)) | filtered |
| `messages:read` | `GET /drafts`, `GET /scheduled_messages`, `GET /reminders` | filtered |
| `messages:send` | `POST /messages`, incoming webhook URLs, `POST` and `DELETE /messages/{id}/reactions`, `POST /submessage`, `POST /typing`, `POST /messages/{id}/typing`, `POST /messages/render` | filtered |
| `messages:send` | `POST`, `PATCH`, `DELETE` for `/drafts`, `/scheduled_messages`, `/reminders` | filtered |
| `messages:send` | `POST /user_uploads`, resumable uploads (tusd) | unaffected |
| `messages:manage` | `PATCH /messages/{id}`, `DELETE /messages/{id}` | filtered |
| `messages:manage` | `POST /streams/{id}/delete_topic` | filtered |
| `messages:manage` | `POST /messages/flags`, `POST /messages/flags/narrow`, `POST /mark_stream_as_read`, `POST /mark_topic_as_read` | filtered |
| `messages:manage` | `POST /mark_all_as_read` | refused |
| `channels:read` | `GET /streams`, `GET /streams/{id}`, `GET /streams/{id}/members`, `GET /get_stream_id`, `GET /users/me/subscriptions`, `GET /users/me/{stream_id}/topics`, `GET /users/{id}/channels`, `GET /users/{id}/subscriptions/{stream_id}` | filtered |
| `channels:read` | `GET /channel_folders` | refused |
| `channels:manage` | `PATCH /streams/{id}`, `DELETE /streams/{id}`, `DELETE /users/me/subscriptions`, `POST /users/me/subscriptions/properties`, `PATCH /users/me/subscriptions/{id}` | filtered |
| `channels:manage` | `POST /users/me/subscriptions` | filtered; never creates a channel |
| `channels:manage` | `POST /channels/create`, `default_streams`, `default_stream_groups` and `channel_folders` changes | refused |
| `users:read` | `GET /users`, `GET /users/me`, `GET /users/{id}`, `GET /users/{email}`, presence, `GET /users/{id}/status`, `GET /realm/profile_fields`, avatars | unaffected |
| `users:read` | `GET /user_groups` and members, subgroups, membership | unaffected |
| `users:manage` | `DELETE /users/{id}`: **without `actions`**, `POST /users/{id}/reactivate` | unaffected |
| `users:manage` | `PATCH /users/{id}` and by email: **`role` only** | unaffected |
| `users:manage` | `POST /user_groups/create`, `PATCH /user_groups/{id}`, members, subgroups, deactivate | unaffected |
| `organization:manage` | `PATCH /realm`, except this feature's three settings; `PATCH /realm/user_settings_defaults` | unaffected |
| `organization:manage` | Custom emoji, linkifiers, playgrounds, icon, logo: read and change | unaffected |
| `uploads:read` | `GET /user_uploads/…` in every form, thumbnails and thumbnail status | filtered |
| `uploads:read` | `GET /attachments` | filtered |

Setting a channel's private/public status, folder or permission groups through `PATCH /streams/{id}` is channel settings and is allowed within the user's own rights.

## Deliberately refused

- **Credentials and accounts**: Full access key fetch and regeneration (own and bots'), all token and connection management, password, email, own settings, creating users, `invites`, `bots`, device and `mobile_push` registration, channel email address, realm domains.
- **Bulk or destructive**: exports, deactivating oneself or the organization, deleting uploaded files.
- **Personal state no scope describes**: own presence, status, profile and avatar, alert words, muted users and topics, `saved_snippets`, `navigation_views`, onboarding steps, bot storage, `zcommand`.
- **Other**: video calls, message summaries, message reports, custom profile field changes, SCIM, and analytics and billing endpoints.

## Existing restrictions that still apply

Incoming webhook bots can use tokens only for webhook URLs and `POST /messages`. Webhooks that send a direct message when no channel is given are refused for channel-limited tokens, with an error, not silently.
