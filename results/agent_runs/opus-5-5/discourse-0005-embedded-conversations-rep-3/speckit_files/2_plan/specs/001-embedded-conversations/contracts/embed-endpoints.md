# Contract: Iframe-facing endpoints (`EmbedController`)

Common rules:

- Every new endpoint returns `404` when `embed_conversations_enabled` is off.
- **Session header**: `Discourse-Embed-Session: <opaque token>`. A request that carries it is never served from or stored in the anonymous cache. Its response has `Cache-Control: private, no-store` and `Vary: Discourse-Embed-Session`.
- These endpoints have no CSRF token check (the controller already skips it). Authentication comes only from the explicit header, never from ambient cookies, so cross-site requests carry no credentials.
- The **article host** is `topic_embeds.embeddable_host_id` of the topic. It is checked against `session.embeddable_host_id` on every call. A mismatch answers `403 { "error": "wrong_host" }`.
- Error bodies use the standard `render_json_error` shape: `{ "errors": [<translated message>], "error_type": "<key>" }`.

## `POST /embed/reader-session`

Swaps a reader token for an embed session.

Request (JSON): `{ "token": "<jwt>", "embed_url": "<article url>" }` or `{ "token": "…", "topic_id": 123 }`

Responses (`200`, the `status` field always present):

```json
{ "status": "signed_in", "session": "<opaque>", "expires_at": "2026-12-12T18:00:00Z",
  "user": { "username": "ana_k", "avatar_template": "…" },
  "can_comment": true, "cannot_comment_reason": null }
```

```json
{ "status": "pending_confirmation" }
```

```json
{ "status": "visitor" }
```

- `cannot_comment_reason` ∈ `null | commenting_disabled | trust_level | silenced | not_approved | topic_closed | no_access`.
- `429` when rate-limited.

## `DELETE /embed/reader-session`

Ends the current session (header required). Responds `204`.

## `GET /embed/comments` (existing, extended)

- **Without the header**: unchanged visitor HTML, cached for 1 minute.
  - Restricted category → members teaser (count + "Members can join this conversation"), with no content, usernames or avatars.
  - When the flag is on and the host has commenting or a sign-in URL configured, the page also has `data-embed-conversations` attributes: `topic-id`, `signin-url` and the translated UI strings.
- **With the header and `fragment=1`**: returns the `#embed-comments` container HTML rendered for the reader (teaser or list, plus the comment box when allowed, plus edit/delete controls on the reader's own posts). Never cached. An expired or unknown session → `401`.

## `POST /embed/comments`

Request: `{ "topic_id": 123, "raw": "Markdown" }`

- `201 { "post_id": 456, "post_number": 7 }`. The client then re-fetches the fragment.
- `202 { "pending_review": true }`: the post was queued by review/approval rules.
- `403`: no session, wrong host, commenting off, trust level too low, silenced/suspended, not an article of the host, cannot see the topic. The message is a translated reason.
- `422`: validation (length, watched words, spam), with the post validator messages.
- `429`: rate limit.
- `404`: closed, archived or deleted topic, or not an article topic.

## `PUT /embed/comments/:post_id`

Request: `{ "raw": "…" }` → `200 { "post_id": 456 }`, `403` (not the reader's own post, edit window passed, wrong host), or `422`.

## `DELETE /embed/comments/:post_id`

`204`, or `403` under the same rules as the forum (`can_delete?`).

## `POST /embed/handoff`

Request: `{ "topic_id": 123 }` with the header → `200 { "url": "https://forum.example/embed/handoff/<nonce>" }`. `403` if the topic is not the host's article or not visible.

## `GET /embed/handoff/:nonce` (first-party, top-level)

Consumes the nonce once (60 s TTL).

- It signs the user in only if they are not staff, have no 2FA or security keys, are active and not suspended, and no different user is already signed in.
- It always ends with `302` to the topic URL.
- An unknown or expired nonce → `302` to the topic when the topic can still be resolved from the nonce, otherwise to `/`.

## `GET /embed/link/confirm/:token` and `POST /embed/link/confirm/:token`

- The GET renders a first-party page: "Allow *host* to post as **username**?" with **Confirm** and **Cancel**.
- The POST (CSRF-protected) sets the link to `confirmed` and responds `302` to a success page.
- An invalid or expired token → an error page with `410`.

## Preferences: `GET /u/:username/embed-reader-links.json`, `PUT …/:id/confirm`, `DELETE …/:id`

- Only the user themselves (`guardian.is_me?`) may call these.
- They list the links (host, status, created_at), approve pending links, or remove links. Removing a link deletes its sessions.
- Responses: `200` with the list, `204` for confirm/delete, `404` otherwise.
