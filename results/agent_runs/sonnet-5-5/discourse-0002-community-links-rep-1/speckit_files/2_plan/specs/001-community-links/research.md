# Research: Community Links

No `NEEDS CLARIFICATION` markers remained in the spec. This document records technical decisions that the spec left open.

## R1. Where does the feature live?
- **Decision**: New bundled plugin `plugins/discourse-community-links`, setting `community_links_enabled` (default false, requires `enable_category_group_moderation`, validated server-side).
- **Rationale**: Spec says "ships as a bundled plugin, off by default"; matches `discourse-solved`/`post-voting` layout and keeps core clean.
- **Alternatives**: Core feature (rejected: large surface, opt-in needed); standalone external gem (rejected: not bundled).

## R2. Partner protocol and authentication
- **Decision**: JSON over HTTPS under `/community-links/partner/*`. Each request carries `X-CL-Link` (partner's link id), `X-CL-Timestamp`, `X-CL-Delivery-Id`, and `X-CL-Signature` = hex HMAC-SHA256 over `timestamp + "." + delivery_id + "." + raw body`. Compared with `ActiveSupport::SecurityUtils.secure_compare`; timestamp skew tolerated ±10 min; body capped (1 MB) before parsing. During the 24 h rotation window both current and previous secrets are tried. Unknown/pending/removed links get a uniform 401/403 with no detail.
- **Rationale**: FR-005 demands a signature over the full body with safe comparison. Including timestamp and id in the signed string prevents header tampering; the id is also the duplicate key (30 days).
- **Alternatives**: Per-request JWT (more moving parts); mTLS (operationally heavy for self-hosters); signing only the body (allows replay of headers).

## R3. Link handshake and the secret
- **Decision**: Invitation code = `base64url(json{inviter_origin, invitation_id, nonce})` + random 32-byte token; only the SHA-256 of the token is stored on the inviter, with `expires_at = 7 days`. Accepting side posts `{token, its own manifest URL, display name}` to the inviter's `/partner/handshake`; inviter validates token (single use, unexpired, link cap), fetches the acceptor's manifest, generates a 32-byte secret, returns it once over HTTPS, and activates. Accepting admin first sees the inviter's manifest (title, logo, address) and must confirm before the handshake call (FR-004). Secrets are encrypted at rest with `ActiveSupport::MessageEncryptor` (key derived from `SECRET_KEY_BASE`), never serialised.
- **Rationale**: Code is a bearer credential, so hashing at rest and single-use limit exposure; secret is never shown (FR-001).
- **Alternatives**: Diffie-Hellman exchange (unneeded given HTTPS + one-time code); storing the plaintext token (weaker).

## R4. Outbound/inbound pipeline and ordering
- **Decision**: Core `DiscourseEvent`s (`post_created`, `post_edited`, `post_destroyed`, `post_recovered`, `topic_status_updated`, `topic_category_changed` / `topic_edited`, tags changed) feed `CommunityLinks::EventListeners`, which, if the topic belongs to (or its category belongs to) an active sending bridge and passes visibility/whisper/hidden/small-action filters, writes a `deliveries` outbound row with a per-topic monotonically increasing sequence. A `Jobs::CommunityLinksDeliver` job per topic sends rows in sequence; failures reschedule with backoff 1 min → 6 h, giving up after 7 days; a "gone" response marks the bridge removed. Inbound: controller verifies, dedupes by delivery id, stores, enqueues `Jobs::CommunityLinksApply` which takes a Postgres advisory lock per mirrored topic (`DistributedMutex`) and applies in queued order; missing-parent replies are retried 10× at 30 s.
- **Rationale**: Satisfies FR-028/029: the web request stays cheap, ordering is per topic, throughput scales across Sidekiq workers.
- **Alternatives**: Synchronous apply (breaks 20/s without degrading site); one global queue (loses parallelism); Kafka-like external bus (out of scope).

## R5. Per-link private host approval vs `FinalDestination`
- **Decision**: All plugin fetches use `FinalDestination` (`FinalDestination::HTTP`/`FaradayAdapter`, or `FinalDestination#get/resolve`); each redirect hop is re-validated. For admin-approved hosts add a generic core helper: `FinalDestination::SSRFDetector.with_extra_allowed_hosts(hosts) { … }`, a thread-local scope consulted by `host_bypasses_checks?`; the plugin enters it only with the hosts approved for that specific link and only matching by exact name. Plain HTTP is requested only when the host is in the approved set. Manifest-announced hosts are stored as "announced" and never added to the approved set automatically; announced public hosts are accepted for uploads under the normal rules.
- **Rationale**: The existing bypass (`allowed_internal_hosts`) is global and site-wide; FR-026 requires per-link, per-host approval, visible and logged. A scoped, exact-name, thread-local allow-list keeps TLS verification on (never weakened) and keeps the boundary reviewable in core.
- **Alternatives**: Use the global setting (rejected: over-broad); prepend a module from the plugin (rejected: fragile security patch); skip SSRF for approved hosts via `validate_uri: false` (rejected: connect-time filter still blocks, and would drop hop checks). Verify during implementation that port rules in `validate_uri_format` (443/80) are satisfied by approved hosts; non-standard ports are out of scope for v1.

## R6. Content application
- **Decision**: Inbound raw content applied through `PostCreator`/`TopicCreator` with `skip_validations: true`-style options only for the checks FR-015 lists as exempt (rate limits, min length, TL limits, new-user link limits, approval queue, slow mode), while the plugin itself enforces: destination in bridged tree, author not suspended/silenced/banned, max content size. Revisions via `PostRevisor` (`skip_validations`, `bypass_bump` as appropriate), status via `TopicStatusUpdater`/`topic.update_status`, deletion via `PostDestroyer`. Cooked HTML is ignored; link previews regenerate locally (onebox on the receiving side).
- **Rationale**: Reuses core behaviour for notifications, search, digests (FR-014), and keeps validation exemptions explicit and tested.
- **Alternatives**: Direct `Post.create` (skips notifications/search indexing).

## R7. Conversation identity and moves
- **Decision**: `mirrored_topics` stores `(bridge_id, local_topic_id, origin_site_link_id, origin_topic_id)`, unique on both pairs, so replies resolve the local topic via origin ids regardless of where either copy lives. Visibility comparison (`CommunityLinks::Visibility`) uses category permissions: a move target must be at least as visible (readable by `everyone`, not PM) as the bridged tree, otherwise the mirrored topic is marked `paused_for_visibility` and nothing is sent until it returns (FR-017). A topic can have only one `mirrored_topics` row (FR-010).
- **Alternatives**: Matching by topic slug/url (breaks on rename/move).

## R8. Identity resolution
- **Decision**: `community_links_remote_users(link_id, remote_user_id)` unique; placeholder users created via `User.create!` with `staged`-like safe flags: no email (use a generated non-routable address only if validation requires it, never deliverable), random password never revealed, `active: false` for login, `approved: true`, plus a `community_links_placeholder` flag and `UserCustomField`; username `<partner-username>.<link-handle>` made unique by suffixing. Login is blocked by an `Guardian`/`Auth` extension (`User#can_log_in?`-style check via `DiscourseEvent`/plugin modifier) and posting outside the bridge path is blocked by `Guardian#can_create_post?`/`can_create_topic?` modifiers keyed on the placeholder flag. Profile note "Member of …" via user `bio_raw`-independent custom field rendered with a serializer field.
  Email matching: `community_links_email_fingerprints(user_id, fingerprint)` is `SHA256(lowercase primary email)` for verified primary emails only, updated on email change/confirmation; sent in the author block only to linked partners; matching requires exactly one eligible user (active, not suspended/silenced, not admin/moderator, link active both sides). Fingerprint comparison runs against the receiving site's table.
- **Rationale**: FR-018/019. Unsalted hash is a deliberate choice for cross-site comparison; mitigated by sharing only with active linked partners and over HMAC-authenticated TLS channels. Note as accepted risk in tasks/security review.
- **Alternatives**: Salted per-link hash (better privacy, but both sides would need a shared salt — could use the link secret as HMAC key; **chosen refinement**: fingerprint = `HMAC-SHA256(key = link-scoped fingerprint salt negotiated at handshake, lowercase email)` so a leak of one link's fingerprints is not reusable elsewhere). Implementation uses a per-link salt exchanged in the handshake; the spec's "hash of lowercase primary email" is still satisfied.

## R9. Moderation propagation and flags
- **Decision**: Per-bridge group `<category-slug>-partner-mods` (staff-visible, no owners, `visibility_level: staff`, `public_admission: false`) created with the bridge and attached via `CategoryModerationGroup`; membership driven by the author block's `is_moderator` flag; opt-in `trust_partner_moderator_status` on the link for matched ordinary users; placeholders always eligible. Removing/pausing a bridge or link removes the group's moderation ability (detach `CategoryModerationGroup`; keep the group for history, or delete it on bridge removal). Core moderation actions flow through the same event pipeline as other edits. Flags: a plugin Reviewable subclass `ReviewableCommunityLinksFlag` linked via `flag_links`; the partner is told only "flagged" (no flagger identity); resolving one side sends a `flag.resolved` event.
- **Alternatives**: Reuse core `ReviewableFlaggedPost` on both sides (it embeds flagger identities and `ReviewableScore`).

## R10. Uploads
- **Decision**: On apply, parse the raw text for `upload://` short URLs and `/uploads/…` / `/secure-uploads/…` URLs on the partner base host or its announced upload hosts; fetch via `FinalDestination` with a size ceiling (`community_links_max_upload_size_mb`, default 25, max 100), create with `UploadCreator`, rewrite raw to local short URLs; failures leave the original and record the error in the delivery; fetching happens in a separate job so a failure never blocks the post (SC-006).

## R11. Unlinking and notices
- **Decision**: `Link#status = removed` is checked first in the inbound controller and the outbound job, giving immediate effect (FR-027/SC-005). Mirrored topics get a topic custom field `community_links_shared_until` rendered as a notice; placeholder users are blocked from replying by Guardian. Partner notification best effort via `/partner/unlink` signed with the soon-to-be-dead secret, with the removal date.

## R12. Frontend and admin UI
- **Decision**: Admin → Community links page (list, invite wizard, accept wizard with confirmation, rotate, remove, approved hosts, activity) built with `DPageHeader`, `d-table`, FormKit; bridge management is a "Community links" tab in the category settings and uses a partner-category picker; badge via a post-meta-area plugin outlet; topic notice via topic title/footer outlet. All strings in `client.en.yml`, BEM CSS.

## R13. Staff action log and activity
- **Decision**: Use `StaffActionLogger#log_custom` for `community_links_*` actions listed in FR-031. Activity page aggregates the `deliveries` table (counts per day, failures with `error`, median `applied_at - sent_at`); table retained 30 days by a scheduled purge job.

## R14. Upstream moderation of dual-use risks (security notes)
- Partner-controlled text is untrusted everywhere: never `html_safe`, usernames sanitised with `UserNameSuggester`, titles through normal validators with length caps.
- Category listing endpoint is public by design but returns only everyone-visible categories (FR-032).
- Non-public bridge proposals require a site admin (FR-006), enforced in the service and surfaced in the UI.
