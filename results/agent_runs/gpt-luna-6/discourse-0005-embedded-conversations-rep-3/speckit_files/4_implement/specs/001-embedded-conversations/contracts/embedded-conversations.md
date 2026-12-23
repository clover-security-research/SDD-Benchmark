# Embedded Conversations Interface Contract

This contract describes the boundary between a configured host, the Discourse embed, host-team management, and the host's reporting client. The host private key is held by the host backend after its one-time disclosure to an authorized manager. All paths below are proposed additions/behavior for core Discourse; existing GET embed routes remain backward compatible when the feature setting is off.

## Host reader credential

The host backend issues a compact signed assertion using its current host key. The assertion is delivered to the embedded Discourse frame by the host page and is never placed in a URL.

Required claims:

| Claim | Meaning |
|---|---|
| `iss` | Configured host identifier. |
| `aud` | Exact Discourse site audience for which the assertion is issued. |
| `sub` | Stable reader identifier within this host. |
| `email` | Verified email used only for first-use account matching/creation. |
| `email_verified` | Must be true. |
| `iat` | Issued-at timestamp. |
| `exp` | Expiration timestamp; later than `iat` and within the configured maximum lifetime. |
| `name` | Optional profile name. |
| `avatar_url` | Optional avatar URL, subject to normal safe image retrieval/validation. |

The assertion uses an RS256 signature. The host private key is revealed once at generation/rotation and remains in the host backend; Discourse stores only the public verification key. The host identifier and audience must match the configured host and current Discourse site. The current public key is accepted; the prior public key is accepted only until its recorded one-hour transition deadline. Malformed, expired, future-issued, over-lifetime, unverified-email, wrong-host, and wrong-audience assertions fail closed without signing the reader in. Failed exchange falls back to the anonymous embed experience.

## Browser handoff and session exchange

1. Host backend provisions the signed assertion to its own page code.
2. The host page sends a `discourse:embedded-reader` `postMessage` to the specific Discourse iframe using the iframe's exact origin. Discourse checks the sender origin against the configured embeddable host origin before accepting the assertion.
3. The iframe exchanges it with `POST /embed/host-sessions` using JSON `{ "credential": "<signed-assertion>", "embed_url": "<article-url>", "origin": "<parent-origin>" }`. The server matches the article URL against the host's configured domain/path and checks that its origin matches the parent origin supplied with the message.
4. Success returns `{ "session_token": "<signed-short-lived-token>", "expires_at": "<ISO-8601>", "reader": { "username": "...", "name": "...", "avatar_template": "..." }, "can_comment": true, "sign_in_url": "..." }`. The reader object contains only public profile fields. The iframe keeps the token in memory/session-scoped client state and sends it as `Authorization: Bearer <session_token>` on subsequent embed requests. It is not stored in a third-party cookie. `GET /embed/host-info?embed_url=<article-url>` returns the configured sign-in URL for a matching host so the iframe can offer its sign-in action before a reader is authenticated.
5. The private signing key is never included in assertions, embed responses, or session tokens. The session token carries only host and host-reader mapping identity plus expiry, never forum account ID, email, or IP. Session requests resolve the user server-side and re-check topic visibility and host/topic eligibility.

Exchange errors use normal Discourse JSON error responses (400 for malformed input, 401 for invalid/expired credentials, 403 for disallowed host/origin, 429 for rate limits). Error messages must not reveal whether an email or account exists.

## Embedded discussion

### Read

`GET /embed/comments?embed_url=<article-url>` continues to render the existing embed page. With a valid bearer session, the page resolves the associated host reader and forum user. Without a valid bearer token it remains anonymous. Content is serialized only after category-read authorization. Authenticated responses must not enter a shared cache unless the cache key safely varies by authorization identity and permission state.

### Restricted category summary

For a mapped article in a read-restricted category where the reader lacks access, the embed may return the permitted aggregate only: `{ "restricted": true, "reply_count": <integer>, "notice": "members_only" }`. It must not include post bodies, usernames, profile data, or author identifiers. For authorized readers, the normal ordered post representation is returned. Access changes are reflected on the next request.

### Comment write

`POST /embed/comments` accepts `{ "embed_url": "<article-url>", "raw": "<markdown>" }` with an embed session bearer token. The server derives host/user identity from that token, verifies host commenting state, current reader trust level, topic mapping, and category read access, then delegates creation to the normal post creation service. Client-supplied user IDs, host IDs, category IDs, and trust values are ignored. Writes require the explicit bearer token and same-origin JSON request; cookie-authenticated writes and permissive cross-origin requests are not accepted. Success returns the created post's normal embed-safe representation so the author sees it immediately. Existing length, rate, spam, watched-word, and review protections apply. Edit/delete use the forum's normal post routes and permission windows.

## Sign-in and full discussion continuation

For visitors, the embed exposes the host's configured sign-in action. The host may handle `discourse:embedded-sign-in` via `postMessage` and open its own dialog; otherwise the UI follows the configured sign-in URL. Messages are accepted only from the configured parent origin and include no reader email or key material.

`POST /embed/continue` with a valid embed session returns a one-time, short-lived continuation URL/token for the mapped topic. The opaque random code is stored by digest in Redis, has a short TTL, and is atomically consumed once. Following it establishes the ordinary Discourse session for the same forum user in the top-level forum context and redirects to that topic. The first successful continuation is recorded against the host-reader mapping for unique-reader reporting. It cannot be used to authenticate unrelated applications or topics.

## Host management

Existing admin host create/update/delete APIs remain the base management interface. Extend the host resource with non-secret fields: `team_group_id`, `sign_in_url`, `commenting_enabled`, `feed_url`, `intranet_enabled`, `category_id`, and latest feed status metadata. Read access and update authorization are host-scoped to administrators and members of the assigned team. Only administrators may create a host or change `team_group_id`.

Key generation/rotation is a separate action (proposed `POST /admin/embeddable_hosts/:id/reader-key`) returning `{ "private_key": "<one-time-PEM>" }` only to an authorized manager. The private key is never stored or returned again; Discourse stores the corresponding public key. Key changes are action-logged; rotating retains the old public key for exactly one hour for new assertions and does not invalidate already issued embed sessions.

Category updates by team members are rejected unless the assigned team can create topics in that category. Moderation authority applies only to the associated host's article topics while their category matches the host's current destination category; a group assigned to a second host keeps authority over that second host's matching article topics. Owners of the assigned group use existing group membership controls; no feature-specific member list is exposed.

## Feed status and reports

Host-scoped manager endpoints expose:

- Latest feed check: checked time, bounded status, entry count, and sanitized response excerpt of at most 2,000 characters.
- Activity: comments by article and active commenters in the prior 30 days.
- Host summary: host sign-ins and percentage continuing to full discussions.
- CSV export for a selected period: one row per commenter with allowed public profile details, host reader identifier when available, comment count, and latest comment time.

The feed-check and report APIs omit email and IP. Exports are action-logged. Feed status data is not public to anonymous embed readers.

## Compatibility and failure behavior

- With the global feature setting off, existing embed endpoints and payloads preserve their current behavior.
- With the feature on but a host without a team, the current embed remains operational and writing remains disabled until an authorized admin enables host commenting.
- Invalid/expired sessions degrade to anonymous read access subject to category permissions; they never authorize posting.
- A feed parse/fetch failure updates latest diagnostics, imports no partial entries beyond validated limits, and leaves previously imported conversations intact.
