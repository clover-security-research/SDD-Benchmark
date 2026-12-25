# Contract: Embed endpoints (iframe → Discourse)

All are inactive (behave as today) while `embed_conversations_enabled` is false. The embed session token is sent as `Authorization: Embed <token>`. No cookies are set or read.

| Method and path | Auth | Request | Success | Failure |
|---|---|---|---|---|
| `POST /embed/session` | proof in body | `{ proof, embed_url \| topic_id }` | 200 `{ token, expires_at, username, can_comment, comment_box }` | 200 `{ signed_in: false }` for every invalid proof (no reasons) |
| `GET /embed/reader/topics/:id` | embed token or none | – | 200 `{ restricted, count, teaser?, posts?[] , can_comment, username }`. `Cache-Control: private, no-store`. Restricted without access: count and teaser only. | 404 for a missing, foreign or unreadable topic (no existence leak) |
| `POST /embed/comments` | embed token | `{ topic_id, raw }` | 201 `{ post }` (cooked, author, avatar) | 403 `{ errors[] }` (not signed in, host disabled, topic not host's, unreadable); 422 `{ errors[] }` (length, spam, watched words); 429 rate limited. `raw` is never cleared by the client on error. |
| `PUT /embed/comments/:id` | embed token | `{ raw }` | 200 `{ post }` | 403 outside the edit window or not the author |
| `DELETE /embed/comments/:id` | embed token | – | 204 | 403 outside the delete window or not the author |
| `POST /embed/continue` | embed token | `{ topic_id }` | 200 `{ url }` (single use, 60 s) | 403 for staff or ineligible accounts, or no valid token |
| `GET /embed/continue/:nonce` | nonce | – | 302 to topic, forum login created | 404 expired or used |
| `GET /embed/comments` (existing) | – | unchanged | HTML shell, shared cache 1 min for visitors and unrestricted topics. Restricted topics render count and teaser only. | unchanged |

Response bodies for `session` never include email. `posts[]` items carry public profile fields only.
