# Contract: Embed endpoints (reader-facing)

All require `embed_conversations_enabled`, else 404. Token goes in `Authorization: Bearer <token>`, except `continue` (form body `token`). Responses with a token are `Cache-Control: private, no-store`.

| Method and path | Purpose | Success | Errors |
|---|---|---|---|
| `GET /embed/comments` (existing) | Visitor view. Adds teaser rendering for restricted topics and the Sign in button. Shared 1 minute cache keyed by audience. | 200 HTML | 400 invalid host, 404 |
| `GET /embed/reader/comments?embed_url=\|topic_id=` | Reader view. Returns the comment list, "Commenting as", whether a comment box is allowed. | 200 JSON `{ reader: {username, avatar_template} \| null, reader_state, can_comment, topic: {id, comments_count, restricted_teaser}, posts: [...] }`. `posts` is empty when the audience cannot read. | 401 invalid token (body `reader_state: "anonymous"` is also served as a visitor), 404 |
| `POST /embed/reader/posts` `{topic_id, raw}` | Create a comment. | 201 JSON `{post}` | 401, 403 (commenting off, topic not an embedded article of the host, unreadable, closed), 422 (validation, spam, watched words), 429 (rate limit) |
| `PUT /embed/reader/posts/:id` `{raw}` | Edit own comment within forum limits. | 200 JSON `{post}` | 401, 403, 422 |
| `DELETE /embed/reader/posts/:id` | Delete own comment within forum limits. | 204 | 401, 403 |
| `POST /embed/reader/continue` form `token`, `topic_id` | Verify the token, sign in as the linked account, redirect to the topic. | 302 | 401 or 403 renders an embed error |
| `GET /embed/count` (existing) | Count only. Restricted topics still return a count. | 200 JSON | |

`reader_state` values: `anonymous`, `signed_in`, `not_allowed`, `invalid_token`. Comment bodies are Markdown and are returned as cooked, sanitized HTML. Mutations by a token for host A against a topic of host B return 403.
