# Proposed client and reader contracts

## Connected clients

Use Zulip /api/v1 routing, normal session or API-key authentication, form parameters with JSON encoding for structured values and standard success/error envelopes. Require active same-realm principals and feature availability. Return validation errors for invalid fields, permission errors for denied operations and indistinguishable missing-resource errors outside scope. No outbound request before authorization.

| Method and path | Input and result |
| --- | --- |
| GET /channel-feeds | Optional channel_id. Return feeds limited to accessible channels. A separate managed_only=true query returns authorized maintenance records with inaccessible destination details withheld. |
| POST /channel-feeds/preview | Creation fields or feed_id and overrides. Require creation permission plus maintenance for saved settings. Return messages, skipped_count and safe status. No bot, subscription or seen writes. |
| POST /channel-feeds | Require creation group and visible channel. Return feed_id and initial state. |
| PATCH /channel-feeds/{id} | Partial fields including paused. Return updated safe record. |
| DELETE /channel-feeds/{id} | Stop work and return success. |
| POST /feed-links | Accessible view path and scope personal (default) or public. Return HTTPS Atom URL. Allow guests. Public scope requires a web-public channel or topic. |
| POST /users/me/feed-links/reset | Invalidate all personal URLs for caller. Return success. |
| GET /channel-feeds/opml | Administrator or owner only. Return OPML 2.0 attachment. |
| POST /channel-feeds/opml | Administrator or owner only. Upload file, optional fallback_channel_id and dry_run. Return per-outline mapping, errors, missing settings and created IDs on commit. Revalidate on commit. |

Extend PATCH /realm with can_create_feeds_group using normal group-setting change validation, owners and administrators only. Import also requires creation permission before creating subscriptions.

Creation requires channel_id and url. Optional name and topic default independently to source title, interval_minutes defaults to 15, paused and company_network default false, auth defaults to none. Accept auth as a tagged object with basic (username, password), header (name, token) or none. Validate header syntax and exclude transport-controlled headers. Accept public_address only for verified portable URLs. Omission on edit preserves values. Explicit none clears auth. Replace private URLs as a unit. Treat scheme, host or effective port change as origin change. Drop old auth before any new-origin request. Never reuse approval for a changed company destination. Only owners and administrators can set or clear company status or approve a replacement. A subscriber may stage a changed company URL pending approval. No saved credentials in preview overrides to a different origin.

Recheck active creator, owner, administrator or current subscriber status on every maintenance operation. Require visibility for a new destination. Safe records contain id, channel_id when visible, creator_id, name, host, topic, interval_minutes, auth method, company_network, paused, setup flags, last check time/result and permitted actions. Never echo write-only fields. Distinguish connection errors from HTTP/parse errors with status and up to 2,000 safe plain-text characters. Suppress uncertain excerpts entirely.

Emit channel_feed invalidations after commit to authorized clients, with channel_id and operation only. Invalidate both old and new channel lists on move using their respective audiences. Refetch on reconnect, permission or subscription changes. Publish availability and group setting through initial state and realm events.

## Reader HTTP

GET /feeds/personal/{opaque_id}/{signature}.atom or /feeds/public/{opaque_id}.atom on the realm HTTPS host. Either suffix may be replaced with .json. Sign an unambiguous tuple of realm, owner, generation, ID and immutable original path with separate signing salt. Ignore browser sessions. Return 404 for malformed, missing, disabled, revoked or wrong-realm links and unavailable public access. Valid personal links with lost access return 200 with empty results.

Return application/atom+xml or application/feed+json (1.1), at most 50 newest matches descending, stable realm/message identifiers, rendered HTML, sender name and avatar, timestamp and Zulip permalink. Use Atom author URI/extension for avatar and JSON authors.avatar. Escape XML, avoid private query details in titles and omit bearer URLs from content. Return opaque ETag and private, no-cache. Honor If-None-Match with 304 only after fresh authority and result checks. Suppress sensitive paths in proxy, application and error logs.

## OPML 2.0

Write body outlines with text, title, type=rss, safe xmlUrl when portable and Zulip namespaced channel, topic, interval, auth and needsSetup attributes. Omit confidential URLs and mark replacements. Accept nested reader folders and default missing optional fields as on creation. Match visible channels by Zulip name semantics. Missing or unmatched names require a visible fallback before any writes. Reject malformed documents atomically. Skip invalid individual entries with indexed reasons. Ignore supplied credentials and company grants. Pause incomplete records until replacements and explicit resume. Never fetch during file parsing.
