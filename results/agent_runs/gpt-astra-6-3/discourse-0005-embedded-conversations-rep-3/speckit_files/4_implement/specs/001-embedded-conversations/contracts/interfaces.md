# Proposed external interfaces

## Publisher and frame

Keep existing DiscourseEmbed configuration and embed URL. Add optional readerToken, identityProof and onSignIn callback. On frame ready exchange messages only with exact configured HTTPS origins, expected window, message type and per-frame nonce. Send assertions in memory only. On visitor sign-in invoke callback first, then trusted same-publisher HTTPS login URL if callback absent, otherwise existing forum link. Ignore unrelated messages.

Publisher backend issues HS256 JWT using the once-displayed host secret (base64url decoded 32 random bytes). Require iss (host ID string), aud (forum origin), sub (stable nonempty reader ID), article (absolute matching article URL), email, email_verified=true, integer UTC seconds iat and exp. Optional name and avatar_url. Require iat ≤ now < exp and positive lifetime within site limit. Pin algorithm and try current or immediately previous key only before rotated_at + 1 hour. Match normalized requested URL, registered host/path and persisted ownership. Do not trust client topic IDs.

Independent proof is an RS256 JWT from a separately administered issuer with pinned public key, configured issuer, forum audience, same host, subject, verified email and valid times. Cap session at earlier expiry. Alternatively bind a one-use challenge to these claims and article, require explicit first-party authenticated confirmation with matching confirmed email and existing link, then redeem in frame. No proof means visitor until confirmed. Invalid tokens never create accounts. Filter assertions, secrets, challenges and bearer headers from logs and analytics.

## Reader HTTP

Under `/embed/conversations` use same-origin frame JSON requests with omitted cookies, no CORS, no-store responses, explicit forum Origin on writes and bearer-only authorization after exchange. Never infer identity from cookies. Keep CSRF protection for all cookie-authenticated operations. Recheck host, article, feature, access and account status each time.

| Method and suffix | Request and result |
|---|---|
| POST /sessions | article, reader_token, identity_proof or confirmation receipt → 201 bearer, expiry, public username. Invalid credentials → 401 and request visitor view. |
| GET /comments | article, optional page and bearer → 200 ordered sanitized posts, public profiles, viewer and allowed actions. Denied restricted view returns only count and localized “Members can join this conversation”. No title, identifiers or links. |
| POST /comments | article, raw Markdown, submission_id → 201 published post or 202 pending reference visible only to submitter. Repeated ID returns original outcome. |
| PATCH or DELETE /comments/:id | article and raw for edit → 200 revised post or 204 deletion. Require own embedded reply, enabled comments and normal limits. |
| POST /comments/:id/flags | article, allowed flag type and optional reason → 201 flag reference under ordinary eligibility and rate limits. |
| POST /transfers | Explicit Open full discussion click → 201 single-use ticket. Open forum landing page in new tab, pass ticket by checked window message. Landing page POST /transfers/redeem with CSRF and ticket atomically consumes it, rechecks access, uses normal session creation and returns server-derived topic path. Refuse conflicting active identity with 409 and require explicit account resolution. |

Render “Commenting as {username}” and composer below flat comments only when eligible. Reject stale closure or disabled commenting. Return 401 expired, 403 denied, 404 unrelated resource, 422 invalid input or 429 throttled with localized safe errors. Preserve draft and offer sign-in again after expiry. Never echo inaccessible data.

## Desk HTTP and UI

Use normal forum session and CSRF. Extend existing admin host CRUD for team assignment. New user-menu Embedding route lists only assigned hosts for non-admins. Under `/embedding/hosts` use GET collection and GET /:id for allowed configuration and status. Reauthorize every nested request by host, then scope targets by ownership and readability. No generic user, review or admin serializers.

- PATCH /:id accepts commenting, sign_in_url, feed_url, intranet and category_id only. Require topic creation permission for team category changes. Return 200 safe configuration. POST /:id/rotate-key returns 201 secret once, no-store. Never return key material on reads.
- GET /:id/flags lists scoped open items. POST /:id/flags/:flag_id/resolve accepts agree or disagree. POST /:id/comments/:post_id/actions permits hide or delete. POST /:id/topics/:topic_id/actions permits close, pin or unlist. Return 204. Reject cross-host IDs and unsupported operations. Record decisions and actions.
- GET /:id/report returns rolling article counts, totals, distinct commenters, signed-in readers and continuation percentage or null. GET /:id/commenters.csv?from=YYYY-MM-DD&to=YYYY-MM-DD requires ordered inclusive dates. UTF-8 CSV header `username,name,avatar_url,comments_count,last_commented_at`. ISO 8601 timestamps, blank unavailable public fields, standard quoting and spreadsheet formula neutralization. Audit downloads. No email, IP or internal IDs.

## Import boundary

Only approved same-host feed paths and matched articles. Use validated HTTPS, timeouts, bounded redirects and verified connections. For intranet require host opt-in and admin mapping. Gateway accepts approved origin ID and relative path only, returns status, type and bounded bytes without following redirects. Revalidate each redirect at both layers, enforce approved names, ports and resolved IP ranges at connection time. Never use gateway for avatars. Reject malformed or oversized decoded XML above 5,000,000 bytes. Show check time, available status, count and outcome. Render at most first 2,000 characters as escaped redacted text, suppress private, unexpected or potentially sensitive bodies entirely.
