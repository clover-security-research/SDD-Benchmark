# Phase 0 Research: Embedded Conversations

No `NEEDS CLARIFICATION` remained in the spec. These are the technical decisions, with the choices made in place of asking the team.

## R1. Cookie-less reader session

- **Decision**: The parent page relays the proof to the iframe by `postMessage` (`embed.js`). The iframe script POSTs it to `POST /embed/session`. The response is an opaque embed session token, signed with `Rails.application.message_verifier`-style HMAC and scoped `embed`. Its expiry is the proof's `exp`, capped at 24 h. The iframe holds it in memory only and sends it as `Authorization: Embed <token>` on the embed's own endpoints.
- **Rationale**: Third-party cookies are blocked in Safari and Firefox by default. A bearer token in memory needs no cookie (FR-008) and keeps the proof out of the URL, logs and `Referer`.
- **Alternatives**:
  - Proof in iframe query string: rejected (leaks to logs and caches).
  - Storage Access API: rejected (needs a user prompt, which breaks SC-001).
  - Forum session cookie: rejected by FR-008.

## R2. Recognising the embed session without a forum login

- **Decision**: Add `EmbedController#current_embed_reader`. It is only consulted by embed endpoints that opt in. `current_user` stays nil in `ApplicationController`, so no other route can see the reader, and no `_t` cookie or session is set.
- **Rationale**: FR-008. The token is useless against `/session`, `/posts` and similar.
- **Alternatives**: Treating the token as a user API key: rejected (API keys have a wide surface and are not scoped to embed).

## R3. Key storage and proof verification

- **Decision**:
  - The key is 32 random bytes shown once as base64url. It is stored encrypted with `ActiveSupport::MessageEncryptor` derived from `secret_key_base`, in `embeddable_hosts.signing_key_ciphertext` and `previous_signing_key_ciphertext`. HMAC verification needs the plaintext, so a hash is not possible. Encryption means a database copy alone does not reveal it (FR-027).
  - Verification uses the `jwt` gem with `algorithms: ["HS256"]` only (rejects `none` and algorithm confusion), `exp`/`iat` checks with zero leeway beyond 30 s of clock skew, and a lifetime cap (`exp - iat <= embed_proof_max_age_hours`, default 24, max 168).
  - Required claims: `host`, `sub` (host reader id, string ≤ 255), `email`, `iat`, `exp`. Optional: `name`, `avatar_url`.
  - Rotation keeps the old ciphertext in `previous_*` with `previous_key_expires_at = now + 1 hour`.
  - Keys and proofs are excluded from logs through `filter_parameters` and never serialized.
- **Alternatives**: Per-host asymmetric keys: rejected (spec fixes HMAC SHA-256 and the sample code targets shared secrets).

## R4. Account linking

- **Decision**: `embeddable_host_reader_links (embeddable_host_id, reader_id) UNIQUE → user_id`, also `UNIQUE(embeddable_host_id, user_id)`.
  - Linked: resolve the user, ignore the email in the proof (FR-004).
  - Unlinked: find the user by verified email through `UserEmail`. Refuse if staff, inactive, suspended or unverified, or if a different reader id on the same host is already linked to that user. Otherwise link.
  - No match: create the user through the normal creation path, with `active: true`, confirmed email and a username from `UserNameSuggester`. Creation failure leaves the reader a visitor with no signal (FR-005).
  - The linking is done in a transaction under `DistributedMutex` keyed by host and reader id, to prevent duplicate accounts on concurrent first loads (SC-003).
  - Any account that later becomes staff is no longer usable through the link (checked on every session exchange).
- **Rationale**: Closes the "host team can sign in as any member" hole the spec calls out.

## R5. Avatar

- **Decision**: On create, and when the proof `avatar_url` differs from `reader_link.avatar_url_hash`, enqueue `UserAvatar#import_url_for_user` in a job (it already uses `FinalDestination`). Never fetched inline, and never through the Intranet bypass (US6-4).

## R6. Posting permission and caching

- **Decision**: `EmbedConversations::CreateComment` loads the topic and requires all of the following:
  - a `TopicEmbed` row whose `embed_url` is allowed for the same host (`EmbeddableHost.record_for_url`);
  - `commenting_enabled`;
  - `guardian.can_see?(topic)`;
  - an open, unarchived topic;
  - trust level ≥ `embed_comment_box_min_trust_level`;
  - the user is not suspended or silenced.

  It then calls `PostCreator` with `skip_guardian: false` plus a new narrow Guardian override. Guardian gets `can_create_post?` returning true when an explicit `embed_host_comment: true` is set on the guardian for that topic and the host is verified. Rate limiters, spam and watched words still run through `PostCreator`. Edit and delete stay on the normal post-edit window through the embed's own endpoints.
- **Caching**: The shell page for visitors and unrestricted topics keeps `discourse_expires_in 1.minute`. Reader-specific data comes from `GET /embed/reader/topics/:id`, with `Cache-Control: private, no-store`. Restricted topics render only the count and teaser in the shared shell (FR-018, FR-020). Post-comment reads are always from the no-store endpoint (FR-015).
- **Alternatives**: Varying the cache by reader: rejected (cache explosion, and a leak risk).

## R7. Feed polling

- **Decision**: A scheduled job (`EmbedFeedPoller`, every minute) enqueues `Jobs::EmbedCheckFeed` for each host whose `feed_url` is set and `feed_checked_at` is older than `embed_feed_poll_minutes`. Each host's check runs in its own job with a per-host `DistributedMutex`, so one failure never blocks others (FR-035).
  - The fetch goes through `FinalDestination` with a 5 MB streaming cap, a 10 s timeout and the redirect validation built into `FinalDestination`.
  - Format sniffing: RSS 2.0 / Atom 1.0 via stdlib `rss`; sitemap via Nokogiri with `lastmod`.
  - Entry links must belong to the host (`EmbeddableHost.record_for_url`) or they are ignored.
  - At most 100 new entries per check, oldest first. No pagination backfill.
  - New entries use `TopicEmbed.import`; changed entries (content SHA changed) update the first post.
  - The excerpt of the first 2,000 characters is stored as plain text and rendered escaped.
- **Intranet**: Only for hosts flagged `intranet`. `FinalDestination` gets a per-instance `allow_private_hosts: [host]` option so the SSRF detector skips the IP filter for that one hostname, not for redirects to other hosts (FR-034). Avatars and any other URL keep default protections. This is a small additive change in `lib/final_destination`; it is not in the JSON:API Kit paths.
- **Alternatives**:
  - Reusing the existing in-repo feed-polling plugin: rejected, because core cannot depend on a plugin and it has no per-host status or team model.
  - Per-host cron: rejected (unbounded jobs).

## R8. Moderation grants

- **Decision**: `EmbedConversations::SyncModerationGrants` computes the desired set `{(category_id, team_group_id)}` over all hosts that have a team. It reconciles against `embeddable_host_managed_moderation_grants`, which records only the `CategoryModerationGroup` rows this feature created.
  - If the grant is desired and no `CategoryModerationGroup` row exists, create it and record it as managed.
  - If the row existed before (admin grant), do not record it, so it survives removal (US4-4).
  - Managed rows that are no longer desired are deleted together with the record.
  - The sync is triggered from `EmbeddableHost` after_commit (team, category, destroy) and from group destroy, and is idempotent and covered by a nightly reconcile.
  - `enable_category_group_moderation` must be true for rights to take effect. The admin page and the feature enable check warn and the sync still writes the rows.
- **Privacy audit (FR-038)**: Category moderators can reach reviewables. Audit the `Reviewable*` serializers and post serializers used by the review queue for `ip_address`/`email` exposure to category moderators (`ReviewableUserSerializer` already gates email by `can_check_emails?`). Add specs that fetch review items as a team member.
- **Notices**: Reader-facing strings say "the moderators".

## R9. Host page access and the user menu

- **Decision**: `Guardian#can_manage_embeddable_host?(host)` is true for admins or members of `host.team_group` (membership checked live via `GroupUser`). The user menu receives the host list through a small authenticated JSON endpoint (`GET /embedding-hosts.json`) loaded when the menu opens, so membership changes show up on the next open (US3-7). Non-members get 404 for hosts they cannot manage, so hosts are not enumerable.

## R10. Reporting and CSV

- **Decision**: SQL aggregates over `Post` joined to `TopicEmbed` for host articles, cached for 5 minutes per host. The CSV is streamed via `send_data` with a fixed column list (`username,name,avatar_url,host_reader_id,comments_count,last_commented_at`), a whitelist in code (never `SELECT *`), and a spec asserting that no email or IP is present. Spreadsheet formula injection is mitigated by prefixing cells that start with `= + - @`. The download is written to the staff action log. FR-042's per-host summary adds counts of sign-ins from `reader_links.last_seen_at` and a "continued on forum" counter incremented by the continue endpoint.

## R11. Full discussion hand-off (FR-007)

- **Decision**: `POST /embed/continue` (embed token required) returns a single-use, 60-second URL `/embed/continue/:nonce` stored in Redis. Opening it in the new tab calls `log_on_user` for the linked non-staff account and redirects to the topic. Staff accounts and users who fail FR-005 are refused. Without a valid session no nonce is issued.

## R12. Admin-only Intranet flag and audit

- **Decision**: Params are split by role in `UpdateHostSettings`. Team members cannot send `intranet`, `team_group_id` or `host` (ignored plus 403 if present). Every update logs changed field names only through new `UserHistory` actions. The key is never logged.

## R13. Frontend

- **Decision**: Host page is an Ember route `/embedding-hosts/:id`, with an `Embedding` item in the user menu (profile tab list), built with ui-kit and FormKit. The admin host form gains the team group picker and Intranet toggle. The iframe uses a ~150-line vanilla script delivered with the existing embed asset path. A `class_name` option and the sign-in callback are relayed by `embed.js`.
