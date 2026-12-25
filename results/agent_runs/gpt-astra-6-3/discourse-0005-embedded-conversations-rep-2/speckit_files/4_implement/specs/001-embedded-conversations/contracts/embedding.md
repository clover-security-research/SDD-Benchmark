# Proposed embedding interfaces

All routes are site-relative. Use HTTPS and JSON except for HTML navigation and CSV. Filter credentials, raw feed data, tickets and private profile fields from logs. Return generic localized errors with stable codes, no stack traces or hidden resource details.

## Publisher and frame

Continue supporting DiscourseEmbed.discourseUrl, discourseEmbedUrl, topicId, className, embedHeight, embedMinHeight and embedMaxHeight. Preserve existing fullApp behavior. Managed conversations require the article URL. A supplied topicId must agree with the resolved link. Add optional readerToken and onSignIn callback. Keep signing keys on publisher servers.

Sign a JWT with HS256 using the decoded base64url host key. Require integer host_id, nonempty string sub (maximum 255 bytes), verified email with email_verified true, integer Unix seconds iat and exp, optional name and HTTPS avatar_url. Enforce iat <= now < exp and exp - iat <= configured hours × 3600. Pin algorithm, verify with current or eligible predecessor, validate all fields before lookup or account changes. Invalid credentials produce visitor behavior.

The neutral forum frame sends embed-ready with a fresh nonce. Parent replies with embed-reader carrying nonce, article URL and token. Verify exact expected origin and source window both ways, bind parent origin to the matched article, restrict frame ancestors and reject stale nonces. Never put credentials in URLs or persistent browser storage. For visitors show “Sign in to comment” where available. Send embed-sign-in to invoke onSignIn if configured, otherwise navigate to the saved publisher URL.

## Reader API under /embed/conversations

Ignore ambient login cookies. Require same-origin frame API requests with JSON and a custom header, deny cross-origin API reads and use explicit bearer credentials for authenticated actions. Keep ordinary Rails CSRF protection for cookie-backed endpoints. All responses private, no-store. Every operation rechecks enabled state, grant, host, canonical article, topic, target relation and live Guardian visibility. Never accept a client-selected user.

| Method and path | Input and result |
| --- | --- |
| POST /session | article_url, optional topic_id and reader_token. Return 200 visitor, confirmation_required or authenticated with opaque grant, expires_at and public identity. Confirmation uses a short-lived first-party challenge and verified forum login. |
| GET /discussion | article_url and optional topic_id. Return 202 pending during import, 200 readable topic, ordered visible comments and capabilities, or only count and localized teaser for excluded readers. Apply the same projection to polls and refreshes. |
| POST /comments | article_url, topic_id and raw Markdown. Return 201 with created comment and refreshed ordered list, or 202 pending ordinary review. |
| PATCH or DELETE /comments/:id | Same binding, raw for edit. Require own embedded provenance, commenting enabled and ordinary forum edit/delete permissions and windows. Return 200 updated comment or 204 deleted. |
| POST /comments/:id/flags | Article and topic binding, supported flag type and reason. Use ordinary flag rules and return 201 with receipt. |
| POST /continuations | Article and topic binding. Return 201 with one-use ticket only for readable topic. |

Render “Commenting as {username}” and enable Markdown only for an eligible account on an enabled open article meeting minimum trust. Repeat policy at submission, including sanctions, rate, length, spam and watched words. Only category reply-group eligibility may be waived. Return 401 expired grant, 403 disallowed action, 404 mismatched resource, 409 closed or changed state, 422 validation or 429 throttling. Refresh capabilities after refusal.

“Open full discussion” opens a forum tab on user gesture. Pass the ticket by origin-checked window messaging to a first-party page. Confirm account switches and required forum proof, then CSRF-protected POST /embed/continue consumes the ticket, rechecks login restrictions and read access, uses the normal forum login path and redirects only to the stored topic. No general session before this action.

## Management

Admin > Embedding controls the master switch (off), maximum lifetime (24 hours, 1–168), polling interval (15 minutes, minimum 5) and minimum trust (0, valid forum levels). Only admins create/delete hosts, assign/remove teams and approve identity trust. Off blocks all new feature actions including delegated access and polling. Preserve ordinary embeds and read restrictions.

User menu > Embedding lists current assignments. Use first-party session and CSRF for mutations under /embedding/hosts. Admins may access all hosts. Recheck every request and save against current assignment, never rely on menu visibility.

- GET collection and GET /:id return allowed hosts and safe configuration, eligible categories and latest check. PATCH /:id accepts only commenting_enabled, publisher_login_url, feed_url, intranet_enabled and category_id. For teams evaluate category create permission for that group including everyone grants, independent of the editor's extra memberships. Return 200 refreshed configuration.
- POST /:id/keys returns 201 with the new key exactly once, no-store. History contains action and field names only.
- GET /:id/reviews returns scoped cases with public comment context. POST /:id/actions accepts target type, ID and one of agree, dismiss, hide, delete, close, pin or unlist for the corresponding case, reply or topic. Return 204. Require readable ownership on each target and prohibit unrelated sanctions. Preserve independent staff rights.
- GET /:id/report returns rolling 30-day article counts, total_comments, unique_commenters, unique_readers and continuation_percent (null when denominator zero).
- GET /:id/commenters.csv?from=YYYY-MM-DD&to=YYYY-MM-DD returns UTF-8 CSV with exactly username,name,avatar,comments_count,last_commented_at. Validate ordered inclusive forum dates, use ISO 8601 timestamps, escape CSV and neutralize spreadsheet formulas. Use public values only. Audit downloads, configuration, team and key changes in staff history and moderation in both histories.

## Feed boundary

Accept one RSS 2.0 or Atom 1.0 page or sitemap urlset with lastmod. Read at most 5,000,000 decoded bytes plus an overflow probe, enforce timeouts, reject DTDs, external entities and malformed documents. Apply article host/path rules before and after redirects and canonicalization. Use bounded per-hop checks for feed, article and image fetches as described in [research](../research.md). Never forward publisher credentials. Expose checked_at, HTTP status if available, entry_count and up to the first 2,000 characters as escaped text after redaction. Withhold unsafe or unclassifiable content, including credentials, private addresses and contact fields. Record failure even without an HTTP response.
