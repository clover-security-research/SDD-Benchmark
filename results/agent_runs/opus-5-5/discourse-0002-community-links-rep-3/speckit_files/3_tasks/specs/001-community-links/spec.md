# Feature Specification: Community Links — bridge categories between Discourse communities

**Feature Branch**: `001-community-links`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Community Links: bridge categories between Discourse communities' (v1.2, approved for build; ships as a bundled plugin, off by default). Site admins link their site with a partner Discourse site; category owners bridge a category to a partner category; topics, replies, edits and moderation on a bridged category appear on both sites within seconds, with authors shown as who they are on their home community." (Full PRD supplied with the request; the PRD's §-numbers and FR-numbers are referenced below as "PRD §x" / "PRD FR-x".)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two communities (Priority: P1)

A site admin on site A invites a partner community by entering its base address and a display name, and receives a one-time link code. They send it to the partner's admin out of band. The admin on site B pastes the code, reviews the partner's identity (title, logo, address) and confirms. Both sites now show an active link. Either admin can later rotate the link's shared secret or remove the link.

**Why this priority**: Nothing else in the feature works without an established, trusted link between two sites. It is also the trust boundary for everything that follows, so it must be right first.

**Independent Test**: With two test sites, complete the invite/accept flow and verify both sites list the link as active with the partner's title, address, zero bridges, and no deliveries; verify an expired, reused or wrong code is rejected.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and site A has fewer links than the configured maximum, **When** site A's admin invites a partner by base address and display name, **Then** a link code is shown exactly once, a pending link is listed, and the action is recorded in the staff action log.
2. **Given** a valid unused link code less than 7 days old, **When** site B's admin pastes it, **Then** site B shows site A's title, logo and base address for confirmation before anything is stored.
3. **Given** site B's admin confirms, **When** the handshake completes, **Then** both sites list the link as active and each holds a shared secret that is never displayed to anyone and was not derivable from the link code alone.
4. **Given** a link code that has expired, was already used, or was tampered with, **When** it is pasted, **Then** the link is refused with a clear message and no link is stored on either side.
5. **Given** an active link, **When** an admin rotates its secret, **Then** new deliveries use the new secret and deliveries signed with the previous secret are still accepted for 24 hours, then refused.
6. **Given** a non-admin user (including a category moderator), **When** they try to create, accept, rotate or remove a link, **Then** they are refused.

---

### User Story 2 - Bridge a category and mirror conversations (Priority: P1)

A bridge manager (a member of one of the category's moderation groups, or a site admin) opens the category's Community links settings, picks an active link and a category offered by the partner, and picks a direction (two-way, receive only, send only). The partner's bridge manager for that category accepts the proposal. From then on, new topics, replies, edits, tag/title changes and status changes in the bridged category tree appear on the other site within seconds, attributed to their authors and marked "via <partner>". The most recent topics are backfilled on acceptance.

**Why this priority**: This is the core value of the feature (G1, G2): one conversation readable and answerable in two places.

**Independent Test**: With an active link, propose and accept a two-way bridge; create a topic and replies on each side and verify they appear on the other side in the same order with the same content, author attribution and badge; edit a post and close the topic and verify both changes appear on the other side.

**Acceptance Scenarios**:

1. **Given** an active link and a user who moderates category C, **When** they propose a bridge from C to a partner-offered category P with direction two-way, **Then** the proposal is shown on the partner's settings for P and nothing is mirrored yet.
2. **Given** a proposed bridge, **When** the partner's bridge manager for P accepts, **Then** the bridge becomes active on both sides, the configured number of most recent topics (default 30) with their visible posts are backfilled in the chosen direction(s), and new activity mirrors live.
3. **Given** an active two-way bridge, **When** a member creates a topic in C or a subcategory of C, **Then** the topic appears in the matching location under P on the partner site within seconds, attributed to the author and marked "via <site>".
4. **Given** a mirrored topic, **When** a reply is posted on either site, **Then** it appears on the other site in the same topic, in posting order, and the people who would normally be notified on the receiving site (e.g. the topic author, replied-to user, watchers) are notified as usual.
5. **Given** a mirrored post, **When** its author edits the title, body or tags, or a moderator changes the topic's closed/pinned/unlisted/archived state, **Then** the same change appears on the other site.
6. **Given** a "send only" bridge on site A, **When** a member of site B posts in the partner copy, **Then** nothing is sent to site A; and for "receive only" the reverse holds.
7. **Given** a whisper, hidden post, small-action post or personal message, **When** it is created in or about a bridged topic, **Then** it is never sent to the partner.
8. **Given** a user who does not moderate category C and is not a site admin, **When** they try to propose, accept, pause or remove a bridge on C, **Then** they are refused.
9. **Given** an active bridge, **When** a bridge manager pauses it, **Then** nothing is sent or applied while paused, changes are held on the sending side for up to 7 days and delivered on resume; changes older than 7 days are dropped and shown as failed in the activity page.
10. **Given** a mirrored post containing images or attachments hosted by the partner, **When** it is received, **Then** the files are downloaded from an approved partner host, stored locally, and the post on the receiving site references the local copy, so it keeps working if the partner later goes away.

---

### User Story 3 - Members active on both sites keep a single identity (Priority: P2)

Remote authors appear on the receiving site under a clearly-marked shadow identity (e.g. `maya.nwc`) with their partner display name and avatar and a "Member of <partner>" profile note. A person who has an account on both sites can confirm, once per link, that the partner account is theirs; after that, their mirrored posts appear under their own local account and they receive the usual notifications, badges and statistics.

**Why this priority**: Important for adoption (G3, Lumen's ask) but the bridge works without it, using shadow identities. It is also the highest-risk identity decision and must not allow a partner to post as an arbitrary local user.

**Independent Test**: Post from site A as a user who has no account on site B and verify a non-loginable shadow identity is created on B; post from site A as a user whose verified email matches a site B account, verify B's user is asked to confirm, and that after confirmation the post (and later posts) are attributed to the local account.

**Acceptance Scenarios**:

1. **Given** a remote author with no confirmed local identity, **When** their first post is received, **Then** a shadow identity is created once per (link, remote user), with a username derived from the partner username plus the link handle, partner display name and avatar, no email address, no ability to log in, and no group memberships.
2. **Given** a remote author whose verified email matches the verified primary email of an active, non-staff local user, **When** their post is received, **Then** the post is attributed to the shadow identity and the local user receives a single private prompt "Is this you on <partner>?".
3. **Given** the local user confirms, **When** later posts from that remote author arrive, **Then** they are attributed to the local user, who receives the normal notifications, badges and statistics; previously mirrored posts by that shadow identity are reassigned to the local user.
4. **Given** the local user declines or ignores the prompt, **When** later posts arrive, **Then** they remain attributed to the shadow identity and the user is not prompted again for that link.
5. **Given** a confirmed connection, **When** the local user or a site admin disconnects it, **Then** future posts are attributed to a shadow identity again.
6. **Given** any mirrored post, **When** it is displayed, **Then** it carries a "via <partner>" badge whether attributed to a shadow identity or a confirmed local user.

---

### User Story 4 - Moderation travels across the bridge (Priority: P2)

A moderator on either site closes, pins, unlists, deletes, recovers or moves a mirrored topic or post within the bridged tree, and the same happens on the other site. A flag raised on a mirrored post appears in the review queue on both sites, and handling it on one side resolves it on the other. Partner moderators therefore keep mirrored conversations clean from their own site without a second account.

**Why this priority**: Needed to avoid moderation drift (G4) but builds on Story 2.

**Independent Test**: With an active bridge, close and delete a mirrored topic/post on each side and verify the other side follows; flag a mirrored post on one side, verify a review item exists on both, resolve it on the other side and verify both are resolved.

**Acceptance Scenarios**:

1. **Given** a mirrored topic, **When** a moderator of the bridged category on site B closes it, **Then** it is closed on site A, and the change is attributed on site A to that moderator's identity with "via <site B>".
2. **Given** a mirrored post, **When** it is deleted on one site, **Then** it is deleted on the other; when recovered, it is recovered on the other.
3. **Given** a flag on a mirrored post on site A, **When** it is raised, **Then** a review item is created on both sites; **When** it is resolved on either site, **Then** it is resolved on the other.
4. **Given** a moderation action received from the partner, **When** it targets a topic or post that is not mirrored on that bridge (including local-only topics in the same category), **Then** it is refused and recorded as a failed delivery.
5. **Given** a partner moderator, **When** they want to act directly on site A's user interface, **Then** they can only do so if a site A bridge manager has added their confirmed local account to the bridge's partner moderators group; the partner cannot add anyone to that group.

---

### User Story 5 - Unlink and pause cleanly (Priority: P2)

Either admin removes the link. From that moment nothing crosses in either direction. Mirrored topics stay as they are, become read-only for remote authors, and carry a notice "This conversation was shared with <partner> until <date>". The partner is told with a signed notice and shows the same message.

**Why this priority**: Required for trust (G5) and for partners to agree to try the feature.

**Independent Test**: Remove an active link with queued deliveries in both directions; verify no further delivery is sent or applied on either side, notices appear on mirrored topics on both sites, and mirrored content remains readable.

**Acceptance Scenarios**:

1. **Given** an active link, **When** an admin removes it, **Then** all its bridges are marked removed, all outbound queued deliveries for it are cancelled, a signed removal notice is sent to the partner, the link secret is retired, and the action is logged.
2. **Given** a removed link, **When** any delivery claiming that link arrives, whatever timestamp it claims, **Then** it is refused.
3. **Given** a removed link, **When** members view a previously mirrored topic, **Then** it is still readable with the "shared until" notice and local members can keep replying locally.
4. **Given** a partner reports a bridge or link as gone, **When** the sending site receives that answer, **Then** it marks the bridge removed and stops sending.

---

### User Story 6 - Admin visibility into link activity (Priority: P3)

Site admins see a list of links (partner title, address, status, number of bridges, last successful delivery in each direction) and an activity page per link: deliveries in and out per day, failures with their error, and median delivery latency.

**Why this priority**: Operational support; the feature functions without it but is hard to support at scale.

**Independent Test**: Generate successful and failing deliveries for a link and verify the list and activity page show correct counts, last-success times, error messages and latency.

**Acceptance Scenarios**:

1. **Given** links in pending, active and removed states, **When** an admin opens the link list, **Then** each row shows title, address, status, bridge count and last successful delivery in each direction.
2. **Given** failed deliveries in the last 30 days, **When** an admin opens the link's activity page, **Then** failures are listed with their error and per-day in/out counts and median latency are shown.

---

### Edge Cases

- **Partner references one of our topics it never received.** A delivery that names a topic or post on our site that was not previously mirrored to that partner on that bridge, or that is a personal message, or that is no longer in the bridged category tree, is refused. A partner must never be able to read from or write into a local topic just by knowing its id.
- **Topic moved out of the bridged tree.** A move-out is sent to the partner once; the partner's copy is closed with a notice and no further changes cross in either direction until the topic is moved back into the bridged tree, at which point mirroring resumes. Content of a topic that lives outside the bridged tree (e.g. moved into a staff-only category) is never sent.
- **Subcategory with narrower read access.** A subcategory of a bridged category whose read access is more restricted than the bridged category is not included in the bridge unless a bridge manager explicitly opts it in.
- **Partner sends an unknown subcategory path.** A missing subcategory is created under the bridged category, inheriting the bridged category's permissions, up to a cap of 20 auto-created subcategories per bridge; beyond the cap, topics are filed directly in the bridged category.
- **Topic already on another bridge.** A topic is mirrored on at most one bridge; changes from a second bridge targeting it are refused.
- **Parent post not yet received.** A reply whose parent has not arrived is retried up to 10 times, 30 seconds apart, then recorded as failed.
- **Out-of-order deliveries.** Changes for the same topic are applied in the order the sender queued them.
- **Duplicate deliveries.** A delivery already applied (same delivery identifier within 30 days) is acknowledged and ignored.
- **Upload from an unapproved host, too large, or failing.** The original link is kept in the post, the post is still mirrored, and the error is recorded on the delivery.
- **Upload host resolves to a private or internal address.** It is refused unless a site admin has explicitly approved that host for this link (see FR-031).
- **Manifest refresh adds new upload hosts.** Public hosts are accepted automatically; hosts that resolve to private/internal addresses are held pending admin approval and shown on the link page.
- **Username collision for a shadow identity.** A numeric suffix is added; partner-supplied usernames and names are sanitised to local rules.
- **Mirrored post mentions local users.** Mentions notify local users as usual, subject to the site's existing per-post mention limits.
- **Local watched words.** Mirrored posts are still subject to local "block" and "censor" watched words; a blocked post is not created and is recorded as failed.
- **Partner sends far more traffic than expected.** Inbound deliveries above a per-link rate limit are rejected with a retryable response.
- **Secret rotation while deliveries are in flight.** Deliveries signed with the previous secret are accepted for 24 hours after rotation.
- **Feature disabled site-wide.** All endpoints for partners refuse requests, nothing is sent, and queued deliveries remain queued (subject to the 7-day limit).
- **Category group moderation is off.** The feature cannot be enabled until category group moderation is enabled; the admin is told so.

## Requirements *(mandatory)*

### Functional Requirements

#### Linking

- **FR-001**: Site admins MUST be able to invite a partner community by base address and display name, producing a single-use link code valid for 7 days that is shown only once.
- **FR-002**: The system MUST limit the number of non-removed links to a configurable maximum (default 10).
- **FR-003**: Accepting an invitation MUST show the partner's title, logo and base address and require explicit confirmation before the link is stored.
- **FR-004**: The link code MUST only authenticate the handshake; the long-lived shared secret MUST be freshly generated during the handshake, MUST NOT be derivable from the link code alone, MUST be stored encrypted, and MUST never be displayed.
- **FR-005**: Partner base addresses and all partner-facing traffic (handshake, manifest, offered categories, deliveries, uploads) MUST use HTTPS with certificate verification.
- **FR-006**: Site admins MUST be able to rotate a link secret; deliveries signed with the previous secret MUST be accepted for 24 hours after rotation and refused afterwards.
- **FR-007**: Site admins MUST be able to remove a link. On removal the system MUST stop all deliveries for it in both directions immediately, mark all its bridges removed, retire the secret, and send a signed removal notice to the partner. Deliveries arriving for a removed link MUST be refused regardless of the time they claim to have been queued.
- **FR-008**: Linking, removal and secret rotation MUST be restricted to site admins and recorded in the staff action log.
- **FR-009**: Each site MUST publish a public description of itself (protocol version, site identifier, title, base address, logo, upload hosts, where to find offered categories), cacheable for 5 minutes, and MUST refresh each active partner's description daily.

#### Bridges

- **FR-010**: Bridge managers (members of a category's moderation groups) and site admins MUST be able to propose a bridge from a category they moderate to a category offered by an active partner, choosing two-way (default), receive only, or send only.
- **FR-011**: The list of offered categories MUST be served only to authenticated linked partners and MUST contain only categories readable by everyone on the offering site; a private category can only be bridged by a proposal made from its own site.
- **FR-012**: A bridge MUST become active only after a bridge manager or admin on each side has accepted it.
- **FR-013**: A bridge MUST cover the category and its subcategories, including subcategories created later, except subcategories whose read access is narrower than the bridged category, which are included only when a bridge manager opts them in.
- **FR-014**: The receiving site MUST file topics in the matching subcategory under its bridged category, creating missing subcategories on first use with the bridged category's permissions, up to 20 per bridge.
- **FR-015**: Bridge managers MUST be able to pause, resume and remove bridges. While paused nothing is sent or applied; outgoing changes are held for up to 7 days.
- **FR-016**: Each topic MUST be mirrored on at most one bridge.
- **FR-017**: On acceptance, each side MUST backfill its configured number of most recent topics (default 30; 0 disables) with their visible posts in the bridge's direction(s). Backfill includes open and closed topics; archived and unlisted topics are excluded.
- **FR-018**: Proposing, accepting, pausing, resuming and removing bridges MUST be recorded in the staff action log.

#### Mirroring

- **FR-019**: For topics in the bridged category tree, the system MUST mirror in the bridge's direction(s): new topics, replies, edits (title, body, tags, category within the bridged tree), topic status changes (closed, pinned, unlisted, archived), post deletions and recoveries, and moves out of and back into the bridged tree.
- **FR-020**: The system MUST NOT send whispers, hidden posts, small-action posts, personal messages, or any content of a topic while it is outside the bridged category tree.
- **FR-021**: The system MUST accept an incoming change that targets a local topic or post only if that topic or post has previously been mirrored to that partner on that same bridge, is not a personal message, and is currently in the bridged category tree; all other references MUST be refused.
- **FR-022**: Incoming changes MUST only be accepted when they are authenticated with the link's current (or, during rotation, previous) secret, the link and bridge are active, and the bridge's direction allows the change.
- **FR-023**: Mirrored posts MUST appear in normal topic lists, search, digests and notifications on the receiving site.
- **FR-024**: Mirrored posts MUST bypass local trust-level, rate, slow-mode, approval-queue, minimum-length and new-user link limits, but MUST still be subject to local block/censor watched words, maximum post length, and maximum mentions per post. Inbound traffic MUST be rate-limited per link.
- **FR-025**: Rich content MUST be rendered locally from the mirrored source text; pre-rendered content from the partner MUST never be accepted, and link previews MUST be regenerated locally.
- **FR-026**: Replies MUST be appended to the local topic (when the topic started locally) or to the local copy (when it started on the partner), regardless of where the topic currently sits within the bridged tree.
- **FR-027**: Changes to the same topic MUST be applied in the order they were queued by the sender; replies whose parent is missing MUST be retried up to 10 times, 30 seconds apart. Failed sends MUST be retried with backoff (1 minute up to 6 hours) for up to 7 days. Duplicates MUST be ignored for 30 days.
- **FR-028**: When a topic moves out of the bridged tree, the partner's copy MUST be closed with a notice; mirroring resumes if it moves back.

#### Media

- **FR-029**: Images and attachments in mirrored posts, up to a configurable size (default 25 MB, max 100 MB), MUST be downloaded, stored locally as belonging to the post's attributed author, and referenced locally in the post, so copies are self-contained. Secure-upload rules of the receiving category apply.
- **FR-030**: Uploads and avatars MUST only be downloaded from the partner's base host or its announced upload hosts, over HTTPS, and every redirect hop MUST be checked against the same allow list and network-safety rules.
- **FR-031**: Partner-controlled data (descriptions, manifests, redirects) MUST NOT grant access to private, loopback, link-local or other internal network addresses. A partner host that resolves to such an address MUST be reachable only after a site admin explicitly approves that specific host for that link; approvals are shown on the link page and can be revoked.
- **FR-032**: On upload failure, the original reference MUST be kept in the post and the error recorded against the delivery.

#### Identity

- **FR-033**: Each remote author MUST get one shadow identity per (link, remote user), with a sanitised username of the form `<partner-username>.<link-handle>`, the partner display name and avatar, no email address, no ability to log in, no group memberships, and a profile note "Member of <partner>" linking to their partner profile.
- **FR-034**: Mirrored posts MUST be attributed to a local account only after that local user has explicitly confirmed, once per link, that the partner account is theirs. A match on verified email MAY be used to offer that confirmation; it MUST NOT attribute posts on its own. Staff accounts are never offered automatic matching; staff may connect manually.
- **FR-035**: Email-derived identifiers exchanged between partners MUST be keyed per link so they cannot be correlated across links or reversed by guessing common email addresses, and MUST only be sent for users with a verified email.
- **FR-036**: Users and site admins MUST be able to disconnect a confirmed identity; future posts are then attributed to a shadow identity.
- **FR-037**: Mirrored posts MUST display a "via <partner>" badge.

#### Moderation

- **FR-038**: Each bridge MUST have a local partner moderators group, created with the bridge, visible to staff only, with no owners, and added as a moderation group of the bridged category.
- **FR-039**: Membership of the partner moderators group MUST be managed only by local bridge managers and site admins, and MUST only include confirmed local accounts. The partner's statement that an author moderates their side MUST only be shown as a suggestion to local bridge managers and MUST NOT change local permissions by itself.
- **FR-040**: Close, pin, unlist, archive, delete, recover and moves within the bridged tree on mirrored topics and posts MUST be mirrored to the other site, attributed to the acting moderator's identity.
- **FR-041**: A flag on a mirrored post MUST create a review item on both sites; resolving it on one side MUST resolve it on the other. Incoming moderation actions MUST only affect topics and posts mirrored on that bridge (FR-021).

#### Admin and settings

- **FR-042**: The feature MUST be off by default, controlled by a master switch, and MUST require category group moderation to be enabled.
- **FR-043**: Site admins MUST see a link list (FR-002 fields plus last successful delivery per direction) and a per-link activity page (deliveries in/out per day, failures with error, median latency) covering the last 30 days.
- **FR-044**: All user-facing text MUST be translatable.

### Key Entities *(include if feature involves data)*

- **Community link**: A trusted relationship with one partner site. Partner identifier, title, base address, short handle, announced upload hosts, admin-approved internal hosts, encrypted current/previous secret and rotation time, status (pending, active, removed), removal time, creator.
- **Link invitation**: Single-use code, expiry (7 days), intended partner address and display name, used/unused.
- **Bridge**: Connection between one local category and one partner category on a link. Unique identifier, local category, partner category id and name, direction, status (proposed, active, paused, removed), partner moderators group, proposer, acceptance time, opted-in restricted subcategories.
- **Mirrored topic**: Association of a local topic with exactly one bridge and its origin (site, origin topic id).
- **Mirrored post**: Association of a local post with its bridge and origin (site, origin post id).
- **Remote author**: A partner user seen on a link; maps to a shadow identity or, after confirmation, a local user; last seen time; pending/declined/confirmed connection state.
- **Delivery**: One change sent or received; identifier, link, direction, event, status, attempts, last error, queued and applied times; retained 30 days for deduplication and reporting.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of changes on an active bridge appear on the partner site within 10 seconds when both sites are healthy.
- **SC-002**: After any sequence of posts, edits and status changes on a two-way bridge, both copies of a topic show the same posts in the same order, same content and same open/closed state once deliveries settle.
- **SC-003**: Two site admins can complete linking in under 5 minutes, and a bridge manager can propose a bridge in under 2 minutes, without help.
- **SC-004**: After a link is removed, zero changes are applied on either site.
- **SC-005**: Zero incoming changes are applied to topics or posts that were not mirrored on that bridge, and zero local accounts receive mirrored posts or moderation rights without a local person's confirmation (verified by security tests).
- **SC-006**: Mirrored images and attachments remain viewable on the receiving site after the partner site is taken offline.
- **SC-007**: Each site sustains 20 incoming changes per second without delaying other background work.
- **SC-008**: 90 days after GA: 150 sites with an active link; at Northwind, at least 30% of replies on bridged categories come from the other site; support tickets tagged cross-post down 50%.

## Assumptions

Decisions made without stakeholder input (nobody available to answer). Where a decision deviates from the PRD, the reason is stated.

- **Partner-referenced local topics (deviates from PRD §7.3 / §8)**: The PRD lets a partner reply to "our topic with that id" and then mirrors every topic with a tracking row "wherever it lives now". Taken literally, a partner could write into, and then receive, any local topic including private ones by guessing an id. Decided: only topics previously mirrored on that bridge and currently in the bridged tree are addressable (FR-021), and topics outside the bridged tree are never sent (FR-020, FR-028). The PRD's flow 5.3 step 5 is satisfied for moves within the bridged tree.
- **Identity matching (deviates from PRD FR-15)**: Automatic attribution on an unkeyed email hash would let a partner post as any local user whose email it knows (including admins), and an unkeyed SHA-256 of an email is reversible by guessing. Decided: email match only offers a one-time confirmation to the local user (FR-034), identifiers are keyed per link (FR-035), and staff are excluded from auto-offers. Lumen's users get a one-click confirmation instead of "no extra steps".
- **Partner moderator membership (deviates from PRD FR-18)**: Category group moderation applies to the whole category, including local-only topics, and also grants review-queue access. Letting the partner decide who joins that group would let it grant moderation rights on our site. Decided: the partner's flag is a suggestion and local bridge managers decide (FR-039). G4 is still met, because partner moderators' actions on their own site are mirrored (FR-040/041).
- **Private-network reach (deviates from PRD §7.2 / §9)**: Partner-announced hosts, refreshed daily, would let a partner make our server fetch internal addresses on our network. Decided: internal addresses are reachable only for hosts a local admin explicitly approves per link, every redirect is re-checked (FR-030/031), and HTTPS is required (FR-005). Northwind's admins approve their employee site and internal file host once at link time.
- **Plain HTTP (deviates from PRD §9.1)**: Not supported in v1; partner sites on private networks are expected to terminate HTTPS (e.g. internal CA trusted by the server).
- **Secret derivation (deviates from PRD FR-1)**: The secret is generated during the handshake rather than derived from the code, so anyone who saw the code in transit cannot forge deliveries (FR-004).
- **72-hour post-removal grace (deviates from PRD §11)**: Dropped. It conflicts with G5, and the "queued at" time is claimed by the partner, so it cannot be trusted. Nothing is accepted after removal (FR-007).
- **Local posting rules**: Trust and rate limits are bypassed as the PRD asks, but watched words, maximum length and mention limits still apply, and there is a per-link inbound rate limit (FR-024). Mirrored content still has to meet local content policy.
- **Restricted subcategories**: Automatically including later subcategories (PRD FR-5) could share a staff-only subcategory. Restricted subcategories therefore need an explicit opt-in (FR-013). Auto-created subcategories on the receiving side are capped at 20 per bridge.
- **Offered categories**: Only categories readable by everyone are offered to partners (FR-011), and only to authenticated partners, so private category names do not leak.
- **Backfill of closed topics (PRD open question 2)**: Backfill includes open and closed topics and excludes archived and unlisted topics. The 30-topic default keeps volume low, and Northwind can set it lower.
- **Shadow username format (PRD open question 3)**: `<username>.<handle>` (e.g. `maya.nwc`), because `@` clashes with mentions. Collisions get a numeric suffix.
- **Badge customisation (PRD open question 1)** and **partner topic counts on the category list (open question 4)**: Out of scope for v1.
- **Paused deliveries older than 7 days**: Dropped and shown as failed. They are not delivered on resume.
- **Scope**: Discourse-to-Discourse only. Likes, reactions, poll votes, solved status, tags-only bridges, PMs, chat and links among more than two sites are out of scope (PRD §3, §14).
- **Dependencies**: Existing category group moderation, staged users, upload storage (including secure uploads), staff action log, background jobs, and the outbound-request network-safety layer.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template. The project's `CLAUDE.md` rules apply instead (Guardian-based authorization, SSRF/TLS rules for outbound requests, translatable sentence-case strings).
