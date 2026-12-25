# Research: Community Links

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Findings come from reading this checkout. No Ruby, PostgreSQL or Redis was available while planning. The assumptions that needed a running site were checked during implementation; see [To prove first](#to-prove-first). Decisions made or changed while building are in [Implementation decisions](#implementation-decisions).

## Delivery

### R1. Send the current state, not a recorded event

- **Decision**: An event handler records only *that* a topic, post or status changed. The payload is composed immediately before sending, from current state and after an eligibility check. Pending changes to the same item collapse into one. Each item carries an increasing version; the receiver ignores older versions.
- **Rationale**: This meets FR-026 and the "hidden between queued and sent" edge case directly. It keeps post content out of delivery records (FR-075), and retries and reordering become harmless.
- **Alternatives**: Storing payloads as webhooks do (`Jobs::EmitWebHookEvent`) would send stale, possibly now-private content.

### R2. A database outbox with one batching sender per link

- **Decision**: Rows in `community_links_outbound_changes`, inserted in the same transaction as the change where the event allows it. One job per link, under a `DistributedMutex`, sends up to 50 changes or 1 MB per request. It takes only the oldest pending change of each topic stream and loops until nothing is due.
- **Rationale**: Core limits each IP to 200 requests a minute and 50 per 10 seconds, in `block` mode (`config/global_settings.yml:251`). At the target of 20 changes a second, one request per change would be blocked before reaching the plugin. Batching stays far below it. A failing topic does not hold up others, and order within a topic is kept (FR-043).
- **Alternatives**: `add_request_rate_limiter` cannot help: its key would rest on an unauthenticated header, letting anyone escape the IP limit. Sidekiq arguments as the queue would not survive a Redis flush and cannot be held for a 7-day pause.

### R3. Store, acknowledge, then apply in a job

- **Decision**: The inbox authenticates, removes duplicates, stores the payload in a separate table and returns a result per item. A job applies each topic stream in order, then deletes the payload. Rejections found while applying return to the sender as a contentless `receipt`.
- **Rationale**: Creating posts inside the request would tie up web workers (FR-076).

### R4. Capturing changes, plus an hourly comparison

- **Decision**: Use core events where they exist: `post_created`, `post_edited`, `post_destroyed`, `post_recovered`, `post_hidden`, `post_moved`, `first_post_moved`, `post_owner_changed`, `topic_status_updated`, `topic_category_changed`, `topic_trashed`, `topic_recovered`, `category_updated`, `category_destroyed`, `flag_created`, `reviewable_transitioned_to`, `user_added_to_group`, `user_removed_from_group`, `user_anonymized`, `user_destroyed`.
- Two gaps: `Post#unhide!` fires no event, so a model callback watches `hidden`. Changes made with `update_columns` or by other plugins may fire nothing, so an hourly job compares fingerprints of recently active mirrored topics and queues what differs. The origin site's state wins.
- **Note**: `topic_status_updated` fires inside a transaction, so jobs are enqueued with `DB.after_commit`.

### R5. No echoes, no relaying

- **Decision**: Two independent guards. A thread-local marker suppresses capture while a delivery is applied, and each mirrored item stores the fingerprint last agreed with the partner, so an unchanged state is never sent. Separately, a post whose origin is any partner is never eligible for another bridge.
- **Rationale**: The marker alone misses follow-up jobs; the fingerprint alone would allow relaying (FR-033).

### R6. "Nothing further crosses" under concurrency

- **Decision**:
  - *Applying*: the job takes a shared advisory lock for the link and locks the link and bridge rows `FOR KEY SHARE`, repeats every check, and writes in that transaction. Removal, pause and every other change to a link or bridge take the advisory lock exclusively and then `FOR UPDATE`, so they wait for writes in progress and block later ones (`LinkLock`). `PostCreator` runs with `skip_jobs: true` and `enqueue_jobs` is called after commit, as its documentation describes.
  - *Sending*: no transaction is open during HTTP. The sender records a short lease, re-reads the status, then sends. Removal commits the new status, then waits for live leases (at most the 15-second request limit) before confirming to the admin.
- **Rationale**: With both orders covered, either the sender sees the removal or the removal sees the lease (FR-070, SC-006).
- **Changed after load testing**: the first version used `FOR SHARE` alone. PostgreSQL lets new shared row locks pass a waiting exclusive one, so with several apply jobs on a busy link the row was never free: a timestamp update waited 36 seconds, and a removal could have waited for as long as deliveries kept coming. Advisory locks are granted in order. An apply job only *tries* to take the lock and retries outside its transaction, because it may hold a topic's mutex that a local moderation action needs.

## Trust between sites

### R7. Handshake

- **Decision**: The link code contains the inviting base URL, an invite id and 32 random bytes; the inviting site stores what it needs to verify it, encrypted. The accepting site sends its identity, an ephemeral X25519 public key and a MAC derived from the code. The inviting site then calls back **the base URL it originally invited**, not one from the request, with its own key and MAC. Both derive the secret with HKDF from the key agreement and the code.
- **Rationale**: Neither the code nor the secret is transmitted (FR-007). Holding the code is not enough: the callback proves control of the invited address (FR-005). A code leaked later does not expose past traffic. The bundled `openssl` gem (4.0.2) provides the primitives.
- **Alternatives**: Sending the secret over TLS fails FR-007, particularly on approved unencrypted private hosts. Trusting the base URL in the request lets anyone holding the code impersonate the partner.

### R8. Signatures

- **Decision**: HMAC-SHA256 as in webhooks, over a canonical string: protocol version, method, path, sender identity, link id, key id, timestamp and body digest. Unknown link, unknown key and bad signature all return the same 401 after the same work. Responses that end a bridge or link are signed too.
- **Rationale**: Signing the body alone, as webhooks do, would allow reflection back to the sender and reuse on another endpoint. An unsigned "link ended" would let a network attacker end links.

### R9. Secrets at rest and rotation

- **Decision**: `ActiveSupport::MessageEncryptor` with a purpose-specific key derived from the application secret, as `plugins/discourse-workflows/lib/discourse_workflows/form_trigger_token.rb` does. Rotation derives a new key through a signed key exchange; the previous key has a 24-hour expiry. "Revoke now" deletes both keys and suspends the link until a new code is exchanged. A key that cannot be decrypted, for example after a restore with a different application secret, suspends the link in the same way.

### R10. Private network access per link

- **Decision**: `DiscourseCommunityLinks::PartnerHttp`, a small client on a subclass of `FinalDestination::HTTP`. It applies the link's own address policy and handles redirects itself, checking every hop. It needs one behaviour-preserving core change: extract address lookup in `lib/final_destination/http.rb` into an overridable method. The subclass connects only to addresses that passed, so DNS cannot change between check and connection.
- **Rationale**: Core offers only the site-wide `allowed_internal_hosts`, which the spec rules out. That setting, the site's own host and the S3 CDN also **skip all address checks** (`SSRFDetector.host_bypasses_checks?`), so link traffic must not consult it. `FinalDestination`, `FileHelper.download` and `UserAvatar.import_url_for_user` all do and are not used for partner fetches.
- **Always refused**: loopback, link-local, multicast, unspecified and metadata addresses (including those outside link-local, `100.100.100.200`, `168.63.129.16` and `fd00:ec2::254`), IPv6 forms that embed IPv4 (`64:ff9b::/96`, `2002::/16`), and `blocked_ip_blocks`.
- **Operators**: a global setting `community_links_private_hosts` is `allow` (default), `deny`, or a list of permitted ranges.
- **Alternatives**: A thread-local override inside `SSRFDetector` could leak into unrelated requests.

- **Slow partners**: downloads that a partner can cause (files, avatars) use at most two background workers per link (`FetchSlots`). Repeated manifest checks and renames are combined (`Throttle`). A whole request, including writing, has one deadline, because `Net::HTTP`'s write timeout restarts with every part.

### R11. Files

- **Decision**: Add one partner endpoint, `/community-links/files/:id`, authenticated like deliveries. It checks that the post is still shared with that link, then streams the file or redirects to a short-lived signed storage URL.
- **Rationale**: Sites with secure uploads, `login_required` or `prevent_anons_from_downloading_files` cannot otherwise serve the partner without making files public (FR-063). The four addresses fixed by the PRD are unchanged; this is an addition to confirm with the engineering lead.
- Imported bytes go through `UploadCreator`, so local type, size and SVG rules apply. Checksums are computed from received bytes, never taken from the partner.

## Content

### R12. Making received text safe

- **Decision**: The sender lists the mentions, quotes and files it found in the rendered post. The receiver rewrites raw text outside code, then **renders the result and checks it**: every mention, quote and local upload in the output must be in the resolved set. Anything else is neutralised, and if the check still fails the reference is reduced to text everywhere.
- Unresolved mentions get an invisible word joiner after `@`. Unresolved quotes lose their attribution attributes. Files not imported for this post, including local upload paths and `upload://` addresses, become plain text or links. Hashtags resolve only if an anonymous visitor could see the target (`PrettyText.scan_hashtags`/`splice_hashtags`).
- **Rationale**: Rewriting Markdown by pattern alone is unreliable; checking the output fails safely (FR-037, FR-064). Hashtags matter because core resolves them with the author's access (`Post#markdown_options`), so a hostile partner writing as a connected admin could reveal restricted category names.
- **Tags that act**: some plugins give a tag in a post an effect that depends on the author's rights. `[policy]` can add members to a group. Only tags on a list of purely visual ones are kept, and the rendered result is checked for the known acting elements. This applies to remote authors too, because their posts can later move to a connected account.
- A partner's names and titles that core places in posts or messages of this site go through `MarkdownText.inert`.

### R13. Creating posts without local limits

- **Decision**: Use `PostCreator` and `PostRevisor` with `skip_validations`, `skip_rate_limits`, `skip_guardian` and slow-mode bypass, never `import_mode` for live posts. Because `skip_validations` also skips rules the spec keeps, the plugin itself checks maximum length, blocked watched words, title length, tag permissions, and suspension or silence.
- The initial copy uses `silent`, `auto_track: false` and `skip_jobs`, then enqueues only rendering, so no notification, email or tracking update is sent (FR-023).

### R14. Audience comparison

- **Decision**: A pure function compares category permissions. A category is open if it is not `read_restricted` or grants read access to all members (`everyone`, `logged_in_users`, `trust_level_0`). Otherwise another category is at least as wide only if it is open or includes every reading group of the first. Unclear cases count as narrower.
- **Rationale**: It never uses the background job's access (FR-026) and errs towards not sharing.

## People and moderation

### R15. Shadow accounts

- **Decision**: Ordinary `users` rows with `staged: true`, `active: true`, no email and trust level 0, identified by `community_links_remote_authors`. The stored trust level is 1, because core validates level 0 users against sandbox rules, but `has_trust_level?` answers as for level 0. Model validations stop them gaining an email, password, staff role or other group, or being unstaged.
- **Rationale**: Core already keeps staged users out of login, digests, automatic groups and new-user notices. Sign-up claims them only by email, and they have none. `active: true` avoids `User.purge_unactivated`.
- **Gaps in core to cover**:
  - `has_trust_level?` is true for every staged user, so their links would lose `nofollow` (`Post#add_nofollow?`). Override it for shadow authors to deny spam value.
  - Mentions of staged users are not linked (`PrettyText.lookup_mentions`); an `after_post_cook` filter links known shadow accounts.
  - `User#email_hash` raises without an email, so Gravatar lookups must be skipped.
- **Alternatives**: Negative-id bots are excluded from notifications by actor, reviewables and reports. Ordinary accounts would join trust-level groups, which FR-051 forbids.

### R16. Partner moderators act through the plugin only

- **Decision**: The partner moderators group holds membership but is **never** linked in `category_moderation_groups`, and validations prevent an admin adding it there or to category permissions. All partner moderation, whether received or done locally by a connected member, goes through one service, `MirroredContent::Moderate`, with its own page and topic menu. Core `Guardian` is not changed.
- **Rationale**: `is_category_group_moderator?` opens every topic in the category, hidden and deleted posts, the review queue and category description edits. It would also satisfy the bridge manager check. One service with an explicit list of actions is far easier to verify against FR-057 than a dozen `Guardian` overrides.
- The roster sent to a partner is the category's group moderators plus site staff, because staff can moderate that category and their actions must match on both sites. Suspended and silenced people are left out.

### R17. Flags

- **Decision**: A partner's flag creates a separate reviewable type, `DiscourseCommunityLinks::ReviewablePartnerFlaggedPost`. No `PostAction` is created.
- **Rationale**: Adding a score to the existing `ReviewableFlaggedPost` would count towards automatic hiding (`PostActionCreator#auto_hide_if_needed`) and flag statistics, against FR-060.

### R18. Bridge managers need their own page

- **Decision**: Bridges are managed at `/community-links/categories/:category_id`, linked from the category page and, for admins, from category settings.
- **Rationale**: Category settings require `can_edit_category?`, which category group moderators do not have. The spec's "opens their category's settings" would work only for admins.

### R19. Connecting accounts

- **Decision**: Starting a connection sends the partner a request containing a link-specific HMAC of the member's email, then sends the member's browser to the partner's confirmation page. The partner compares the value only with **the signed-in person's own** confirmed email. No account search takes place.
- **Rationale**: With no search there is no difference to observe between "no account" and "not confirmed" (FR-047). The value is deleted on completion or after 7 days (FR-046). The partner knows the key and could test guessed addresses against it; the spec accepts this for the member who asked.

## Platform choices

### R20. Interfaces and code structure

- Business logic uses `Service::Base`; member and admin pages use ui-kit components and FormKit. The admin UI follows `.skills/discourse-admin-ui`.
- Endpoints are ordinary plugin controllers. The JSON:API Kit's controllers expose only reads (`index`, `show`), while most of these endpoints change state, and the partner format is fixed by the PRD. No Kit change is needed or proposed.
- No new gems or npm packages.
- No foreign keys, following `.skills/discourse-migration`. A daily job removes orphans.

### R21. Version

- The spec names release 3.7, while this checkout is `2026.12.0-latest`. The plan uses the dates (beta 8 Feb 2027, GA 22 Mar 2027) and protocol version 1, not a Discourse version number.

## To prove first

All four are now permanent specs in `spec/integration/core_assumptions_spec.rb` and `spec/multisite/two_sites_spec.rb`.

| Assumption | Outcome |
|---|---|
| Staged users without email survive avatar, profile and post serialisation | Holds, apart from the Gravatar lookup (`email_hash`), which the plugin skips as planned in R15 |
| `PostCreator` in an outer transaction with `skip_jobs` publishes nothing harmful before commit | Holds. Capture is suppressed while applying, and `enqueue_jobs` runs after commit |
| The word joiner reliably stops mention matching | Holds, including next to code, links and quotes. No fallback was needed |
| Two sites can be driven in one spec run | Holds. Each site has its own database, and WebMock routes requests through the real controllers |

## Implementation decisions

Nobody was available to answer questions while building, so these were decided with the information at hand.

### Delivery

- Received deliveries are applied in 8 parallel shards per link. A stream always belongs to one shard, so its order is kept.
- A change that was not attempted yet is reused for a later change to the same item. One that may already be on its way is not.
- A topic and its first post are recorded in one transaction. A running sender could otherwise send the topic alone, and the partner would refuse it.
- Content that arrives after `bridge.accepted` but before that message was applied is stored and held, not refused. The partner uses a bridge from the moment it accepts.
- A site answers `paused` only if it paused the bridge itself. If only the partner did, content is kept until `bridge.resumed` was applied.
- A suspended link answers `paused` to everything except `link.removed`.
- What a summary shows to be missing is kept in Redis for an hour (`WantedItems`). Losing it is harmless, because the next comparison finds it again. Differences are corrected on two-way bridges only (FR-061).
- A system edit of a received post, for example after an image was downloaded, counts as agreed unless a change is already waiting.
- Moving posts from a shared topic to one that is not shared is sent as a deletion. If local staff move a post that came from the partner, the partner is not told.

### Trust

- If both sites start a rotation or propose the same bridge at once, the one from the site with the lower identity stands.
- Revoking a secret works on one side at once. The partner's admin should revoke too, and the README and the admin page say so. A new code can only be created for a link suspended by a revoked or unreadable secret.
- Refusal reasons from a partner are checked against a fixed list before they are stored or shown.
- Link codes and deliveries are filtered from logged request parameters.

### Files

- Files that failed are tried again after 1, 5 and 30 minutes, 2, 6 and 12 hours, and a day. Too large, 404, 410, refused address, too many redirects and invalid address are final. A private host waits for its approval.
- `FileCreator`, a subclass of `UploadCreator`, applies the plugin's own size limit.
- An unsigned request for a shared file is redirected to its ordinary address, where the site's own rules apply.

### People and moderation

- `flag.created` names only a type of reason. No flagger, message or actor is sent.
- Declining a connection request is not told to the partner. The member who asked sees it expire.
- A partner moderator acting from the partner's side is accepted only while in the roster, which lists group moderators of the category and staff in good standing.

### Interface

- What a member can manage or moderate is sent once with the current user (`community_bridges`). Category pages get their category from the site's list, which has no room for a check per category.
- Text from the partner is never passed to a dialog's `message` or a subheader's description, because both render HTML.
- A dismissed prompt to connect an account is remembered in the browser.
- The badge is placed after the author's name through the wrapper outlet `post-meta-data-poster-name__after`.
