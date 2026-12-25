# Phase 0 Research: Community Links

**Feature**: `001-community-links` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below was decided from the specification and from reading this repository; items a human should confirm are collected in [Open items for sign-off](#open-items-for-sign-off).

Each entry: **Decision** / **Rationale** / **Alternatives considered**. Repository facts cited were checked in this checkout.

---

## R1. Delivery vehicle and repository conventions

**Decision**: A bundled plugin at `plugins/discourse-community-links`, Ruby namespace `DiscourseCommunityLinks`, tables prefixed `community_links_`, master switch `community_links_enabled` (`enabled_site_setting`). Backend follows the layout of existing bundled plugins (`plugins/boards`, `plugins/discourse-workflows`): `app/{controllers,models,serializers,services,jobs}`, `lib/`, `config/{settings.yml,routes.rb,locales}`, `db/migrate`, `spec/`, frontend under `assets/javascripts/discourse` and `admin/assets/javascripts`. Business logic lives in `Service::Base` services; controllers stay thin.

**Rationale**: The spec names the plugin and says it ships off by default. The layout matches what the repository already does, so linting, test runners (`bin/rspec`, `bin/qunit`) and autoloading work unchanged.

**Alternatives considered**: Building in core (rejected: spec says plugin; feature is optional). A separate repository (rejected: "bundled").

## R2. Core changes and the JSON:API Kit

**Decision**: No change to the JSON:API Kit (`lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/api_changes/` and the other paths in the **JSON:API Kit** section of `CODEOWNERS`, owner `@Flink`). The plugin uses plain Rails controllers with `ActiveModel::Serializer`s, as other bundled plugins do. No core table is altered; the PRD's proposed fingerprint column on the email table is not built (see R9).

Core changes are limited to generic extension points, and only where implementation proves an existing one is missing. Known existing points the plan relies on: `DiscourseEvent` triggers (`post_created`, `post_edited`, `post_destroyed`, `post_recovered`, `post_hidden`, `topic_created`, `topic_closed`, `topic_category_changed`, `topic_trashed`, `topic_recovered`, `topic_destroyed`, `flag_created`, `reviewable_transitioned_to`, `user_destroyed`, `user_anonymized`, `merging_users`, `site_setting_changed`), `register_modifier`, `add_to_serializer`, `add_model_callback`, `register_email_notification_filter`, `add_report`, `register_problem_check`, `StaffActionLogger#log_custom`, and the plugin outlets `post-meta-data-poster-name`, `user-card-after-username`, `user-card-after-metadata`, `topic-above-post-stream`, `category-navigation`, `user-preferences-nav`.

**Rationale**: `CLAUDE.md` forbids Kit changes without the owner's approval; nothing in this feature needs one. Keeping core untouched keeps the feature removable.

**Alternatives considered**: Exposing the admin and partner APIs through the Kit (not needed; would risk needing framework changes). If a later task finds the Kit must change, stop and ask the engineer to contact `@discourse/dev-xp`.

## R3. Establishing a link (handshake)

**Decision**:

- The **link code** is `base64url(JSON{ v, base_url, invitation_id, token })` with a 32-byte random `token`. The inviting site stores only a key derived from the token (HKDF-SHA256, purpose `handshake-mac`), never the code. Shown once (FR-001).
- **Accept, step 1 (preview)**: the accepting site reads the inviter's public manifest from the `base_url` in the code and shows title, logo and address. Nothing is stored as active (FR-002).
- **Accept, step 2**: on admin confirmation the accepting site stores a pending link and `POST`s `/community-links/handshake` to the inviter with the invitation id, its own `base_url` and site id, and a MAC over the request keyed from the token.
- The inviter verifies the MAC, expiry (7 days) and unused state, and requires the claimed `base_url` to equal the address the inviting admin entered (scheme + host + port + path prefix, normalised). It then generates the 32-byte **shared secret** and delivers it by calling **back** to `https://<invited address>/community-links/handshake/confirm`, with a MAC keyed from the token. Because the inviter opens that TLS connection itself, with normal certificate checks, only the site that really serves the invited address can receive the secret (FR-003, acceptance scenario 1.5).
- The accepting site matches the callback to its pending link, verifies the MAC, stores the secret, answers with a key-confirmation MAC under the new secret, and marks the link active. The inviter marks its link active and the invitation consumed only on a valid key confirmation.
- Failed attempts: `RateLimiter` per IP and per invitation; an invitation is void after 5 failed attempts.
- Link cap (`community_links_max_links`) is checked on invite and on accept, counting pending and active links.

**Rationale**: The code travels out of band (chat, email) and may leak. With the callback design a leaked code is useless to anyone not serving the invited address, and the secret never appears in anything a human handles (FR-004). No new cryptographic dependency: HMAC/HKDF from Ruby's OpenSSL.

**Alternatives considered**: Embedding the secret in the code (rejected: anyone who sees the code can forge traffic). Ephemeral X25519 exchange authenticated by the token (works, but the callback already gives address binding and confidentiality over TLS; extra moving parts). Deriving the secret from the token (rejected: same leak problem).

## R4. Authenticating traffic, rotation, protecting the secret

**Decision**:

- Every partner-facing request except the manifest and the first handshake call carries `X-Community-Links-Link` (the receiver's public link id), `X-Community-Links-Timestamp`, and `X-Community-Links-Signature: v1=<hex HMAC-SHA256>` over `method \n path+query \n timestamp \n sha256(body)`. Timestamps outside ±5 minutes are refused. Comparison is constant-time. Responses that change sender state (`bridge_gone`, `link_removed`) are signed the same way and ignored if not.
- HTTPS only, certificate and hostname verification on, through `FinalDestination::HTTP` (`CLAUDE.md` Security → TLS) (FR-010).
- **Rotation** (FR-007): the rotating side generates a new secret and sends it in a request signed with the current one. Both sides then sign with the new secret, keep the old one as `previous_secret` with `previous_secret_expires_at = now + 24h`, and a scheduled job clears it after expiry. Verification tries current, then unexpired previous.
- **At rest**: `secret` and `previous_secret` are stored encrypted with `ActiveSupport::MessageEncryptor`, key from `Rails.application.key_generator` with a plugin-specific salt (the mechanism `DiscourseWorkflows::FormTriggerToken` already uses). They are excluded from every serializer and from `inspect`/logs.
- On link removal the secret columns are nulled in the same transaction that marks the link removed (FR-059, scenario 7.7).

**Rationale**: Mirrors the existing outgoing-webhook HMAC (`X-Discourse-Event-Signature`) while adding path/timestamp binding. Encrypting with a key outside the database means a database dump or backup alone does not let someone impersonate the site to its partners.

**Alternatives considered**: Asymmetric signatures (`ed25519` gem is present): stronger separation, but the PRD and spec are written around a shared secret with a 24-hour overlap; noted as a v2 option. Plain-text column like `web_hooks.secret` (rejected: spec says "stored protected"). mTLS (operationally unrealistic for self-hosters).

**Consequence to document**: a backup restored on a site with a different `secret_key_base` cannot read link secrets; such links show "needs re-linking". This is intended: a clone must not speak as the original.

## R5. Delivery model: outbox, ordering, retries, replay protection

**Decision**:

- One table, `community_links_deliveries`, holds both directions. Outbound rows are written in the same transaction as the triggering change is observed (after-commit event handlers), with a random `uid` (UUID), `kind`, `queued_at`, and a per-shared-topic `sequence`.
- **Payloads are built at send time, not at enqueue time**, from current database state by one outbound serializer (see R7). The row stores only references.
- **Sending**: `Jobs::CommunityLinks::SendDelivery` (Sidekiq, default queue) is enqueued immediately. A per-shared-topic `DistributedMutex` and "lowest unsent sequence first" keep per-topic order (FR-026). Target p95 well under the 10 s of SC-001.
- **Retries** (FR-033): 1 min, 5 min, 15 min, 1 h, 3 h, then every 6 h until 7 days after `queued_at`, then `failed`. A signed `bridge_gone` answer marks the bridge removed locally; a signed `link_removed` answer marks the link removed.
- **Receiving**: `POST /community-links/deliveries` authenticates, checks link/bridge/direction, inserts the inbound row (unique index on `link_id, direction, uid`), answers `202`, and enqueues `ApplyDelivery`. Duplicates answer `200 duplicate` and do nothing (FR-025).
- **Replay**: `queued_at` is inside the signed body. It is refused if older than 30 days (the retention period, so a pruned uid can never be re-applied) or more than 5 minutes in the future. Rows are pruned after 30 days by a scheduled job.
- **Out-of-order**: an inbound delivery whose sequence is ahead of the topic's `last_applied_sequence`, or whose parent post is unknown, is re-enqueued 30 s later, at most 10 times, then `failed` (edge case "Out-of-order arrival").
- **Echo** (FR-032): inbound changes are applied inside `DiscourseCommunityLinks.applying_inbound { }` (thread-local); event handlers skip while it is set. As a second guard for asynchronous side effects, each shared post/topic stores a digest of the last state received from or sent to the partner, and the enqueuer drops a change whose resulting state equals it.
- **Pause** (FR-018): outbound rows for a paused bridge stay `held`; resume releases them in order; a scheduled job marks rows held longer than 7 days `dropped`. The same holding applies while the master switch is off.
- **Inbound volume** (SC-007, edge case): `RateLimiter` per link at the receive endpoint (sustained 20/s with burst headroom) answers `429` + `Retry-After`; the sender backs off without counting an attempt. The apply job is capped per link so one partner cannot occupy all workers; throttling is recorded for the activity page.

**Rationale**: A transactional outbox with send-time payloads is the simplest design that gives at-least-once delivery, idempotent receipt, and guarantees that eligibility (FR-023) is evaluated against what is true when data leaves, including on retries and after pauses.

**Alternatives considered**: Reusing outgoing webhooks (`WebHook`, `Jobs::EmitWebHookEvent`): no ordering, no per-recipient authorisation of content, payloads built from admin-level serializers. MessageBus or polling between sites (needs long-lived cross-site connections, worse through firewalls). Batch delivery endpoint (deferred; single deliveries meet SC-001/SC-007).

## R6. What an inbound delivery may touch (FR-024)

**Decision**: Inbound deliveries never address local records by local id. A delivery names a topic as `{ origin: "sender" | "receiver", topic_id }` and the receiver resolves it **only** through `community_links_shared_topics` filtered by the delivery's own `bridge_id`:

- `origin: "sender"` → row with that bridge and `remote_topic_id`; if absent and the kind is `topic.created`, a new local topic is created in the bridged category tree and the row is inserted.
- `origin: "receiver"` → row with that bridge, `origin = local`, `topic_id` = the given id. Such a row exists only because this site previously **sent** that topic on that bridge.

No row → `refused: not_shared`; nothing is created or changed and no row is inserted. Posts resolve the same way through `community_links_shared_posts` under the resolved shared topic. A shared topic whose state is not `active` refuses everything except `topic.reshared` from the side that suspended it. A unique index on `topic_id` enforces one bridge per topic (FR-020).

**Rationale**: Directly implements the spec's narrowing of PRD §7.3. The partner cannot start sharing a topic it was never sent, because the only way a local-origin row comes to exist is the local outbound path.

**Alternatives considered**: Looking topics up by id and checking the category (rejected: this is the PRD behaviour the spec removed; category checks alone would still let a partner reach every topic in a bridged category that was excluded for other reasons).

## R7. What may leave the site (FR-016, FR-023, FR-031)

**Decision**: One class, `Outbound::Eligibility`, is the only gate, and one serializer, `Outbound::PayloadBuilder`, is the only producer of wire payloads. Both run at send time.

- **Post eligible** iff: `post_type` is regular or moderator-action; not a whisper, not a small action; not hidden; not deleted (`deleted_at` nil and not `user_deleted`); its topic is a regular topic (not a personal message), not deleted; the topic's shared-topic state is `active`; the bridge is active and open in the sending direction. Posts awaiting approval are not posts yet and are never observed.
- **Topic covered** iff its current category is the bridged category or a descendant, **and** that category's audience contains the bridged category's audience. Audience = "everyone" when the category is not `read_restricted`, otherwise the set of group ids in `category_groups`. `A ⊇ B` is evaluated on those sets ("everyone" contains anything; a restricted set never contains "everyone"). A category outside the tree is treated the same way: covered only if its audience contains the bridged category's (scenario 3.9: sibling "Archive" category).
- **Leaving/entering coverage**: on `topic_category_changed`, conversion to a personal message, or a change to `category_groups`/`read_restricted` of a category holding shared topics, coverage is re-evaluated. Leaving sets the shared topic to `suspended_local` and sends `topic.unshared` (ids only). Re-entering sets it `active`, sends `topic.reshared`, and enqueues a reconcile of posts that are eligible now.
- **Payload contents**: ids, `raw`, title, tag names, category path within the tree, status flags, author reference (remote user id, username, name, avatar descriptor, optional pairing tag — R9), actor reference for edits/moderation, upload descriptors (R11), mention map (R8). Never `cooked`, never email, IP, custom fields, or flagger identity.

**Rationale**: Send-time evaluation in one place is what makes "regardless of who or what triggers the delivery" (FR-023) testable. Comparing group-id sets is conservative: it can refuse a category that happens to have the same people in different groups, but never shares to a narrower audience.

**Alternatives considered**: Evaluating with a synthetic member `Guardian` (hard to define "ordinary member" for restricted categories; set comparison is explicit). Deciding at enqueue time (wrong after retries, pauses or later hiding).

## R8. Applying mirrored content locally (FR-027–FR-030, FR-034, FR-042)

**Decision**:

- **Create**: `PostCreator` with the resolved author, `raw` only, `skip_validations: true`, `skip_guardian: true`, rate limits skipped. `NewPostManager` (approval queue) is not involved. These options are passed from exactly one service, `Inbound::ApplyPost`, which runs only after R6 resolution has succeeded, so the exemption cannot be reached any other way (FR-028).
- **Cooking**: always local, by the normal pipeline, from `raw`. The payload has no `cooked` field and unknown fields are dropped by the inbound contract (FR-030). Oneboxes regenerate locally under the site's own rules.
- **Member-level treatment** (FR-042): a mirrored post is marked in `community_links_shared_posts`; cooking and alerting for marked posts use member-level options whatever the author account's role (links `nofollow`, no staff-only behaviours). Uploads are always created for the author's **shadow** account (never staff), so staff-only file types are not unlocked by pairing.
- **Mentions** (FR-034): the payload carries a `mentions` map (`username` → remote user id, or `kind: group|here|all`). Before creation the receiver rewrites each user mention to the local username of the *same person* (shadow account, confirmed pairing, or — for topics that started here — the local user the sender received it from). Anything unresolved, and every group/`@here`/`@all` mention, is neutralised so it is not a mention locally. On the way out the mapping is reversed. No unrelated local user with a colliding username is linked or notified.
- **Edits and moderation**: applied with the *actor's* local identity through `PostRevisor`, `PostDestroyer`, `TopicStatusUpdate`-style core paths **with guardian checks on**, except that the origin author may always edit their own mirrored post. An actor the local guardian does not allow is refused (FR-050).
- **Simultaneous edits**: each shared post stores `(content_queued_at, content_site_id)` of the winning edit. A later-queued edit wins; an earlier one is recorded as a revision followed by a revision restoring the winner, so both appear in history. `queued_at` is clamped to receipt time.
- **Suspended/silenced author** (FR-043): refused with reason `author_restricted`, shown on the activity page.
- **Backfill**: `topic.created`/`post.created` deliveries flagged `backfill: true` keep origin timestamps and create no notifications.

**Rationale**: Uses the same core entry points imports and email-in use, so search, digests, topic lists and notifications behave normally (FR-027).

**Alternatives considered**: Accepting partner HTML (forbidden by FR-030). Leaving mentions untouched and filtering notifications only (the cooked post would still link an unrelated local profile). Blanket `skip_guardian` for moderation (would give partners more than category group moderation).

**To verify during implementation**: the exact hook for forcing member-level cook options for a marked post authored by a staff account. If none exists, add a generic modifier in core (mechanism-named, no plugin reference) rather than patching `Post`.

## R9. Remote authors, shadow accounts and pairing (FR-035–FR-043)

**Decision — shadow accounts**:

- Created by `RemoteAuthor::Provision`, modelled on `User::CreateBot`: `active`, `approved`, **not** `staged` (staged users can be claimed by signing up with their email), trust level 0, no password.
- **Email**: core requires a primary email on every later save (`validates :primary_email, presence: true, unless: :skip_email_validation`, and the flag is not persisted). The shadow account therefore gets a random placeholder at the reserved `.invalid` TLD (`<hex>@community-links.invalid`), the same pattern core uses for bots and anonymous shadows. No partner-supplied address is ever stored, and all email to these accounts is dropped by `register_email_notification_filter` plus "never" email preferences.
- **No credentials by any route** (FR-036): the authority for "is a shadow" is `community_links_remote_authors.shadow_user_id` (not a custom field). Plugin validations/callbacks refuse, for shadow users: changing or adding emails, setting a password, `admin`/`moderator`/`staged` flags, API keys and user API keys, associated accounts, security keys/passkeys, email tokens, impersonation, and invite redemption. Usernames ending in `.<handle>` of any link are reserved so members cannot register look-alikes.
- **Name**: `<partner-username>.<handle>` through `UserNameSuggester` for uniqueness and length; `name` = partner display name. Avatar imported through the media path (R11).

**Decision — pairing without disclosing emails** (FR-038–FR-040): a blinded evaluation protocol in which **the author's home site holds the key**.

- Each site has, per link, a pairing key pair (RSA-3072, blind RSA signatures per RFC 9474, deterministic variant). For an author with a verified email it attaches `pairing_tag = SHA-256(signature(normalised email))` to the author reference. The tag is pseudorandom to anyone without the private key.
- The receiving site obtains tags for **its own** members (active, non-staged, verified primary email) by sending *blinded* values to `POST /community-links/pairing/evaluate`; the home site signs them blind. Blinding is information-theoretic: the home site learns nothing about which addresses were asked, only how many. Results are stored in `community_links_pairing_tags (link_id, user_id, tag)` and maintained by a batched job.
- A match between an incoming `pairing_tag` and a stored tag creates a **pending** pairing invitation for that local user. Nothing is sent to the partner at detection, confirmation or decline.
- The owner confirms on their own preferences page, in their own browser session (not via API key, not by an admin). The confirmation screen shows the partner username, display name, profile link and a sample post, and says to confirm only if they created that account. On confirm, existing mirrored posts on that link are re-owned with `PostOwnerChanger` (echo-suppressed) and future ones are created as the local account. Decline is remembered per remote author. Owner or admin can remove a pairing; local account deletion, anonymisation or merge removes it.
- The evaluation endpoint is rate-limited per link per day (hidden setting) and its volume is shown on the activity page.

**Rationale**: Any hash of an email that the receiving site can compute by itself (plain or keyed with the shared secret) can be reversed by guessing addresses, which the spec rules out. With the key on the author's side, the receiver can test a guess only by asking the home site, which is metered and visible. What remains — a receiver confirming one specific guessed address per query — is inherent to the required behaviour ("tell the local owner when the emails match") and cannot be removed by any protocol. Only Ruby's OpenSSL big-number operations are needed; no new gem.

**Alternatives considered**: PRD's unsalted fingerprint (rejected by the spec). HMAC with the link secret (offline-guessable by the partner). Truncated hashes / k-anonymity (still confirm a targeted guess, and produce false invitations). Elliptic-curve OPRF (RFC 9497): smaller and faster but needs hash-to-curve, which Ruby's OpenSSL does not provide. Member-initiated linking only, with no automatic detection (simplest and discloses nothing, but does not meet FR-038's detection requirement; kept as the fallback if security review rejects the blinded protocol).

## R10. Partner moderators and flags (FR-044–FR-050)

**Decision**:

- **Group**: created by `Bridge::Activate`, name `<category-slug>-partner-mods` (uniquified), `visibility_level` and `members_visibility_level` staff, not mentionable, not messageable, no public admission, no membership requests, no owners, added to `category_moderation_groups` of the bridged category. A plugin guard refuses membership or settings changes that do not come from the reconcile service or a site admin (FR-046).
- **Reports**: delivery kind `moderators.snapshot` carries the full list of remote users who can moderate the sender's side (site staff and members of the category's moderation groups, **excluding** any partner-moderators group, capped at 500). Sent on activation, on relevant group/role changes, and daily. A full snapshot makes removal immediate and independent of posting (FR-045).
- **Reconcile**: membership = accounts for the snapshot's users on this link (confirmed pairing, else shadow) minus `community_links_moderator_blocks`. Admins can remove-and-block (FR-046, scenario 5.9).
- **Teardown** (FR-047): on bridge or link removal the group is detached from the category and emptied (kept, empty, for audit).
- **Bridge managers** (FR-011, FR-014): `can_manage_community_bridge?(category)` is true for admins and for members of the category's moderation groups **other than partner-moderators groups**. A paired partner moderator therefore gets category group moderation and nothing else (FR-050).
- **Flags** (FR-049): a flag on a shared post sends `flag.created` with post reference and flag type only. The receiver raises the same flag type as the system user with a "flagged on <partner>" note. `reviewable_transitioned_to` sends `flag.resolved` with a post-level outcome from a fixed set (`keep`, `hide`, `delete`, `disagree`, `ignore`); account-level actions are mapped to their post-level part before sending and are not accepted inbound. The receiver performs the matching reviewable action as the actor's local identity, guardian-checked.

**Rationale**: Reusing category group moderation is what the spec asks for and keeps the power of a partner moderator bounded by something that already exists and is tested.

**Alternatives considered**: Updating membership from actor data on each delivery (PRD; removal would wait for the next post). A dedicated moderation role (larger surface, new guardian paths).

## R11. Media (FR-051–FR-058)

**Decision**:

- **Descriptors**: each upload referenced by an eligible post is described in the signed delivery: original filename, size, SHA-256, and a URL on the sender's own host: `GET /community-links/media/:token`.
- **Serving** (FR-058): the media endpoint requires a signed request and serves a file only if the upload is referenced by a post currently shared with that link (or is the avatar of an author with a shared post there). It streams the file or redirects to a short-lived storage URL whose host is in the manifest's `upload_hosts`.
- **Fetching** is done by one class, `Media::Fetcher`, built on `FinalDestination::HTTP`, with its own redirect loop (max 3), a wall-clock timeout, a streamed size cap from `community_links_upload_max_size_mb`, and a per-post cap of 20 files. Before **every** connection, including each redirect hop, `Media::HostPolicy` decides:
  1. The host must be the link's partner host or in its current manifest `upload_hosts` (FR-052, FR-055).
  2. The host is resolved once (`FinalDestination::Resolver`). If **any** address is loopback, link-local, a cloud metadata address, unspecified, or in the site's `blocked_ip_blocks`, the fetch is refused — approved or not (FR-054).
  3. If all addresses are public (`FinalDestination::SSRFDetector.ip_allowed?`), proceed.
  4. If an address is private: proceed only if `community_links_allow_private_network_hosts` is on (operator switch, see R14) **and** a local admin approved this host for this link **and** the address is within the addresses recorded at approval time.
  5. The connection is pinned to the vetted address (`http.ipaddr =`), so a second DNS answer cannot redirect it; TLS still verifies the hostname.
- **Approval** (FR-053): `community_links_host_approvals` rows are per link and per host, record the resolved addresses the admin saw, and are consulted only by `HostPolicy`. The site-wide `allowed_internal_hosts` setting is **not** modified, so approval never affects oneboxes, webhooks or any other fetch. Hosts that appear in a refreshed manifest and resolve privately are stored as `pending` and shown to the admin. Removal of the link deletes the approvals.
- **Plain HTTP** (FR-056): accepted only for media, only from an approved private host. Protocol calls are HTTPS always.
- **Integrity and type**: SHA-256 of the downloaded file must equal the descriptor; then `UploadCreator#create_for(shadow_user_id)` applies the site's accepted file types. Any failure leaves the post created, rewrites the reference to the original absolute URL, records the failure on the delivery, and is retried when the post is next mirrored (scenarios 6.2, 6.8).
- **The partner's own host** is subject to the same policy for protocol calls, so a partner whose site sits on a private network (the design partner's employee site) needs one approval at link time, HTTPS required.

**Rationale**: `FinalDestination::SSRFDetector.host_bypasses_checks?` is driven by a site-wide setting, so using it would make an approval global, contrary to FR-053. Resolving, vetting and pinning in the plugin uses only existing public API (`FinalDestination::HTTP#connect` skips its own lookup when `ipaddr` is set) and no core change. Recording addresses at approval closes the gap where a partner re-points an approved hostname at a different internal machine.

**Alternatives considered**: Adding hosts to `allowed_internal_hosts` (global effect). `FileHelper.download` with `follow_redirect` (no per-hop, per-link policy). Hot-linking partner media (fails G6 and secure uploads).

**To verify during implementation**: how to let `UploadCreator` honour the plugin's size limit instead of the site's attachment size limit while keeping type checks; if not possible without `skip_validations`, the plugin performs the type check itself with the same site settings.

## R12. Bridges, offered categories and subcategories (FR-011–FR-021)

**Decision**:

- **Offered categories**: signed `GET /community-links/categories` returns, for the calling link, categories that are not `read_restricted`, plus restricted ones present in `community_links_offered_categories` for that link (opted in by a bridge manager, logged). Fields: id, name, parent id, `restricted`, and for restricted ones the reader group names (needed for the FR-015 confirmation on the other side). Never public.
- **Proposal/acceptance**: `bridge.proposed`, `bridge.accepted`, `bridge.declined`, `bridge.paused`, `bridge.resumed`, `bridge.removed` are link-level signed calls (not content deliveries). The target category of a proposal must be in the offered list at the time it is received. A bridge is `active` only when both `local_accepted_at` and `remote_accepted_at` are set (FR-012). Proposing counts as the proposer's acceptance.
- **Audience confirmation** (FR-015): when either category is restricted the propose/accept call must carry `audience_confirmed: true`; the UI shows both audiences first. The server rejects the call otherwise.
- **Subcategories on the receiving side** (FR-017): the wire carries the category path relative to the bridged category as slugs/names. The receiver finds or creates matching subcategories under its bridged category with that category's permissions, respecting `max_category_nesting`; deeper paths collapse into the deepest available level. Mapping is stored in `community_links_category_maps`.
- **Backfill** (FR-021): on activation each sending side enqueues the newest `community_links_backfill_topics` covered topics, oldest first, through the normal outbound path with `backfill: true`, so eligibility is identical to live traffic.
- **Category deleted**: removes the bridge. **Audience narrowed** on a bridged category: bridge managers get a notice; nothing is widened.

**Rationale**: Keeps consent on both sides explicit and reuses one outbound path for backfill.

**Alternatives considered**: Offering every category the partner could theoretically see (ambiguous in the PRD; spec assumption 11 narrows it).

## R13. User interface

**Decision**:

- **Admin** (site admins only): `/admin/plugins/discourse-community-links` with tabs *Links*, *Bridges*, *Settings*, built per the `discourse-admin-ui` skill (`DPageHeader`, `AdminConfigAreaCard`, `d-table`, empty states). Link detail has *Overview* (status, rotate secret, remove), *Hosts* (approve/revoke private-network hosts, showing resolved addresses) and *Activity* (FR-065). Invite and accept are FormKit forms; the link code is shown once in a modal.
- **Bridge managers**: a dedicated route `/c/:slug/:id/community-links`, linked from the category page (`category-navigation` outlet) for users who pass `can_manage_community_bridge?`. It is **not** a tab of the category settings UI, because that UI and its endpoints require full category edit rights (FR-014). It talks only to the plugin's bridge endpoints.
- **Members**: "via <partner>" badge beside the poster name; "Member of <partner>" with profile link on the user card (URL built from the link's stored partner address plus the URL-encoded remote username); "shared until" notice above the post stream; pairing invitations and current pairings under user preferences, with a notification on detection.
- All strings translatable, sentence case; ui-kit primitives; BEM class names; `.gjs` components, template-only where there is no state.

**Rationale**: Follows `CLAUDE.md` JavaScript/UI rules and the existing admin plugin pattern.

**Alternatives considered**: A tab inside category edit (would require loosening category-edit authorisation for non-admins).

## R14. Settings and operator control

**Decision** (`config/settings.yml`, area `community_links`):

| Setting | Default | Notes |
|---|---|---|
| `community_links_enabled` | `false` | Validator refuses enabling while `enable_category_group_moderation` is off, with a message telling the admin to turn it on (FR-062). A problem check warns if that setting is later turned off. |
| `community_links_max_links` | `10` | min 1, max 50 |
| `community_links_upload_max_size_mb` | `25` | min 1, max 100 |
| `community_links_backfill_topics` | `30` | min 0, max 200 |
| `community_links_allow_private_network_hosts` | `false` | `hidden`, `shadowed_by_global`. Operator-level switch for FR-054. |
| `community_links_pairing_evaluations_per_day` | `50000` | `hidden` |

**Rationale**: `shadowed_by_global` (already used by a bundled plugin) lets a hosting operator fix the value for every site from the environment. Default `false` means private-network reach is off until someone with server access turns it on, which is the safe posture for multi-tenant hosting.

**Alternatives considered**: Default `true` (works out of the box for the private-network design partner, but every hosted site would rely on the operator remembering to disable it).

## R15. Audit, activity and metrics (FR-064–FR-066)

**Decision**: `StaffActionLogger#log_custom` with types `community_links_<action>` for every action listed in FR-064, including actions by non-staff bridge managers (acting user recorded). The activity page aggregates `community_links_deliveries` for 30 days: per-day counts by direction and status, failures with latest error, refusals by reason, throttling, pairing-evaluation volume, and median latency (`percentile_cont(0.5)`; outbound = acknowledged − queued on the local clock, inbound = applied − received). FR-066 metrics are admin reports registered with `add_report`.

**Rationale**: Uses existing logging and reporting; no new storage beyond the delivery rows the feature needs anyway.

**Alternatives considered**: Separate metrics tables (unnecessary at 30-day retention).

## R16. Testing strategy

**Decision**: RSpec for models, services (per `discourse-service-authoring`), jobs and request specs; the partner is simulated in-process by a spec helper that signs and verifies with the real signer, and outbound HTTP is stubbed with WebMock. Each contract in [contracts/](./contracts/) has request specs for the success case and each refusal. Every numbered deviation in the spec's "Decisions that differ from the PRD" gets a named regression spec (see quickstart). System specs cover admin linking, the bridge manager route, pairing confirmation and the member-facing badges. QUnit component tests for new components.

**Rationale**: Matches repository practice (`.skills/discourse-writing-rspec-tests`, `.skills/discourse-writing-js-tests`). Two real sites are not available in CI; the simulator exercises both roles of the protocol against the same code.

**Alternatives considered**: Multisite-based two-site specs (possible later; slower and couples to multisite test plumbing).

## R17. Constitution

**Decision**: `.specify/memory/constitution.md` is an unfilled template, so there are no ratified principles to gate on. The gates applied are the repository's binding rules in `CLAUDE.md` (see plan → Constitution Check).

---

## Open items for sign-off

None of these block planning; each has a working decision above.

1. **Spec's deviations from the PRD** (spec → Assumptions 1–12) were never confirmed with the PM, eng lead or hosting reviewer. The plan implements the spec.
2. **Shadow account email** (R9): a random `.invalid` placeholder is stored because core requires an email row. No real or partner-supplied address is stored and no mail can be delivered. Confirm this satisfies "no email address" (FR-035).
3. **Pairing protocol** (R9): hand-assembled blind-RSA evaluation needs review by someone with cryptography experience before release. Fallback: member-initiated pairing with no automatic detection.
4. **Private-network switch default** (R14): `false`. The design partner on a private network must set one environment variable.
5. **Residual trust in a partner**: within a bridge, a partner states who authored and who moderates. After a member confirms a pairing, that partner can publish ordinary posts as that member in topics shared on that link. This follows the spec; it is shown to the member at confirmation.
6. **Bridge managers can share a restricted category without admin approval** (kept from the PRD by the spec, with confirmation, logging and admin removal).
7. **Shadow accounts count as users** in site statistics unless excluded; whether to exclude them from user counts is a product decision.
