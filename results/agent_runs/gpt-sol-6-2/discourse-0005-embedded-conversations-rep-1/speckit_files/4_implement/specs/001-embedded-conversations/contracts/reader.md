# Reader and Publisher Contract

Endpoint names describe the planned core HTTP interface. All URLs are relative to the Discourse base URL.

| Operation | Input and result |
|---|---|
| Existing `GET /embed/comments` | Preserve `embed_url`, `topic_id` and `class_name` compatibility. For an enabled bound article, visitors see public comments or a restricted count with “Members can join this conversation.” Expose a sign-in action when configured |
| `POST /embed/conversations/session` | Article URL and publisher credential in the request body. Return private reader session, expiry and reader display data, a forum verification action for a pending link, or visitor state for invalid credentials |
| `GET /embed/conversations/comments` | Article URL and bearer in the authorization header. Return authorized comment projection in ascending post number, bounded using the existing embed limit, with capability flags and count. Restricted projection contains count and message only |
| `POST /embed/conversations/comments` | Article URL and Markdown. Return 201 with created comment, or 202 with the actor's pending moderation state |
| `PATCH /embed/conversations/comments/:id` | Article URL and revised Markdown. Return 200 with updated comment or pending revision state |
| `DELETE /embed/conversations/comments/:id` | Article URL and comment ID. Return 204 on successful deletion |
| `POST /embed/conversations/continuations` | Article URL and bearer. Return a short-lived opaque handoff for a top-level forum tab |
| First-party continuation | Load a private confirmation page, then use a CSRF-protected redemption to establish or resume the linked user's normal forum session and redirect to the current topic. Require explicit confirmation for an account switch and preserve the active account if declined |

The publisher signs server-side. Header fields are `alg=HS256` and `kid`. Claims are `aud` (the current Discourse base URL), `host_id`, `sub`, `email`, `email_verified=true`, `iat` and `exp` (integer epoch seconds), and optional `name` and `avatar_url`. Require a current lifetime of at most the admin setting (default 24 hours, maximum 168). Validate the signer, selected host, origin and canonical article association before issuing a session. Verified email can activate a new account. Existing account proof is described in [research](../research.md).

Extend `public/javascripts/embed.js` with optional publisher callbacks for fetching credentials from the publisher's same-origin backend and opening the publisher sign-in dialog. Transport credentials to the iframe in a targeted `postMessage` after readiness, checking both origin and window identity on each side. Fall back to the configured sign-in URL when a publisher callback is absent. Keep bearer state in iframe memory. Reader endpoints use explicit bearer authorization for protected operations, with same-origin calls and credential redaction. First-party account actions retain standard CSRF protection.

For mutable requests, check the current host, canonical article, topic, reader and operation permissions, including ownership for edit/delete. Return 401 for expired or missing bearer, 403 for disabled or disallowed operations, 404 for targets outside the authorized article, 422 for validation errors and 429 for rate limits. Keep draft text in memory through sign-in recovery. After submission merge the actor's accepted or pending item with a refreshed authorized list and show moderation feedback using “the moderators.”

All exchange, protected read, write and continuation responses use private no-store. Public caching applies only to eligible visitor output. Compute restricted visible counts from regular replies after excluding hidden and deleted content under the embed count rules, with no author or comment fields.
