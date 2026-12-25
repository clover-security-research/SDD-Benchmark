# Feature Specification: Community Links

**Feature Branch**: `001-community-links` (no branch was created; the spec directory name is independent of any branch)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Community Links: bridge categories between Discourse communities (v1.2, approved for build). An admin links their site with a partner Discourse site; people who run a category can then bridge it to a category on the partner site so topics, replies, edits and moderation appear on both sites, with authors shown as who they are on their home community. Ships as a bundled plugin, off by default."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admins link two communities (Priority: P1)

An administrator of one community invites a partner community and gets a one-time link code. The partner's administrator accepts it, reviews the partner's title, logo and address, and confirms. Both sites then show an active link that carries a shared secret neither admin ever sees again. This works whether the partner site is public or on a private network.

**Why this priority**: Nothing else can happen without an active, trustworthy link.

**Independent Test**: Two test sites complete invite → accept → confirm, and both list the link as active with no secret displayed.

**Acceptance Scenarios**:

1. **Given** the feature is enabled, **When** Admin A enters the partner's address and a display name, **Then** a link code is shown once and is valid for 7 days.
2. **Given** a valid code, **When** Admin B pastes it and confirms the partner details shown, **Then** both sites show the link as active.
3. **Given** an expired, already-used or malformed code, **When** Admin B submits it, **Then** acceptance is refused with a clear message and no link is created.
4. **Given** the link limit is reached, **When** an admin tries to create another, **Then** the request is refused with an explanation.
5. **Given** an active link, **When** an admin rotates the secret, **Then** deliveries signed with the new secret are accepted, and those signed with the previous secret are accepted for 24 hours only.
6. **Given** the link list, **Then** each link shows partner title, address, status (pending / active / removed), bridge count and last successful delivery in each direction.

---

### User Story 2 - Category managers bridge a category (Priority: P1)

A person who moderates a category proposes a bridge to a category the partner offers, chooses a direction (two-way by default, receive only, send only), and the partner's category manager accepts. After acceptance, recent topics are copied and new activity is mirrored live.

**Why this priority**: This is the unit of sharing and the point where content leaves a site; it must be a deliberate choice (G2).

**Independent Test**: Propose and accept a bridge between two test categories, then confirm the most recent topics are copied in the chosen direction only.

**Acceptance Scenarios**:

1. **Given** an active link, **When** a category manager opens the category's Community links settings, **Then** they can pick the link, a partner category and a direction.
2. **Given** a proposed bridge, **When** the partner's category manager accepts, **Then** the bridge becomes active and both sides copy up to the configured number of most recent topics (default 30, all posts, closed topics included with their closed state) in the chosen direction(s).
3. **Given** a bridge that has not been accepted by both sides, **Then** nothing is sent or applied.
4. **Given** an active bridge, **When** a manager pauses it, **Then** nothing is sent or applied; outgoing changes are held for up to 7 days and sent on resume.
5. **Given** a bridge, **When** a manager removes it, **Then** mirroring stops and existing copies remain.
6. **Given** a bridged category with subcategories, **When** a new subcategory is created on either side, **Then** it is mirrored as a subcategory of the partner's mirrored category on first use — unless it is more restricted than the bridged category (see FR-007).
7. **Given** a topic already mirrored on one bridge, **Then** it cannot also be mirrored on another.

---

### User Story 3 - One conversation across both sites (Priority: P1)

Members post and reply on their own site. Topics, replies, edits, status changes, deletions, recoveries and category moves appear on the partner site within seconds. Authors appear as who they are on their home community, with a "via <Partner>" badge. Replies always land in the same conversation, even after the topic is moved.

**Why this priority**: The core value (G1).

**Independent Test**: With a two-way bridge, create a topic on site A, reply on site B, edit the first post on A, close on B, move on A, and verify both sites show the same posts, order, edits, state and attribution.

**Acceptance Scenarios**:

1. **Given** a two-way bridge, **When** a member creates a topic, **Then** it appears on the partner within seconds, attributed to the author with a partner badge.
2. **When** a partner member replies, **Then** the reply appears in the same topic on the origin site and normal reply notifications fire.
3. **When** the first post is edited (title, body, category within the bridged tree, tags), **Then** both sites show the edit.
4. **When** a topic is closed, pinned, unlisted or archived, or a post is deleted or recovered, **Then** the same state appears on the partner.
5. **When** a topic is moved within the bridged tree on one side, **Then** later replies from either side still join the same topic.
6. **When** a topic is moved out of the bridged tree and back, **Then** mirroring stops and resumes accordingly.
7. **Given** a receive-only or send-only bridge, **Then** content crosses only in the allowed direction.
8. **Given** whispers, hidden posts, small-action posts or personal messages, **Then** they are never sent.
9. **Given** the same delivery arrives twice or out of order, **Then** the result is applied exactly once and in the original order; a reply whose parent has not yet arrived is retried for a limited time.
10. **Given** a change that was itself received from the partner, **Then** it is never echoed back as a new change.
11. **Given** partner-supplied formatted content, **Then** it is never trusted: only the source text is accepted and each site renders it itself.

---

### User Story 4 - People active in both communities keep one identity (Priority: P2)

Authors from the partner appear as stand-in (shadow) accounts that cannot log in. Where an administrator has enabled identity matching for the link and a person's verified address matches on both sites, the post is attributed to that person's own local account with their normal notifications, badges and stats.

**Why this priority**: Removes the "two accounts" pain (G3), but the safe baseline (shadow accounts) already works without it.

**Independent Test**: Mirror posts from a remote author with no local match (shadow account), and from one with a matching verified address with matching enabled (local account).

**Acceptance Scenarios**:

1. **Given** a post from an unmatched remote author, **Then** it is attributed to one stand-in account per (link, remote user) with the partner username plus link handle, partner display name and avatar, no email, no ability to log in, and a profile card saying "Member of <Partner>" linking to the partner profile.
2. **Given** identity matching is enabled for the link and the remote author's verified address matches an active, non-staff local user, **Then** the post is attributed to that user, who receives normal notifications, badges and stats.
3. **Given** matching is disabled (default), or the local user is an admin or moderator, or either address is unverified, **Then** a stand-in account is used.
4. **Given** a matched local user who opts out, **Then** future posts use a stand-in account.
5. **Given** a username already taken locally, **Then** the stand-in account gets a unique variant and never takes over an existing account.
6. **Given** any mirrored post, **Then** a small "via <Partner>" badge identifies it.

---

### User Story 5 - Moderation travels both ways (Priority: P2)

Moderators of the partner's side can close, pin, unlist and delete mirrored topics and posts, and handle flags, without a second account. A flag on a mirrored post creates a review item on both sites; resolving it on one resolves the other.

**Why this priority**: Prevents moderation drift (G4).

**Independent Test**: Close a mirrored topic on the partner, delete a mirrored post, and raise and resolve a flag; verify the effect on both sites.

**Acceptance Scenarios**:

1. **Given** a partner moderator closes, pins, unlists, deletes, recovers or moves (within the tree) a mirrored topic or post, **Then** the same change appears locally.
2. **Given** a flag on a mirrored post, **Then** a review item exists on both sites and resolving it on one side resolves it on the other.
3. **Given** each bridge, **Then** there is a staff-only, ownerless partner-moderators group attached to the bridged category as a moderation group.
4. **Given** a partner author is marked as a moderator on their side, **Then** their stand-in account is added to that group; when later marked as not a moderator, it is removed. Matched local accounts are never added or removed by partner claims.
5. **Given** a partner moderator's actions, **Then** they apply only to topics mirrored on that bridge and never grant any ability outside it.

---

### User Story 6 - Attachments come along (Priority: P2)

Images and attachments in mirrored posts are downloaded by the receiving site, stored locally, and the post is rewritten to use the local copy so it keeps working if the partner moves storage or disappears.

**Why this priority**: Explicit make-or-break ask from the first design partner (G6).

**Independent Test**: Mirror a post with an image from a partner on a private network and confirm the local copy renders after the partner is taken offline.

**Acceptance Scenarios**:

1. **Given** a post with uploads within the size limit (default 25 MB, max 100 MB), **Then** each is re-hosted locally and the body points to the local copy.
2. **Given** an upload on a host that is neither the partner's address nor a host it announced and an admin approved, **Then** it is not downloaded.
3. **Given** a download failure or oversized file, **Then** the post is still mirrored with the original reference and the error is recorded on the delivery.
4. **Given** the partner is on a private network, **Then** uploads work once an admin has explicitly approved that host for the link.

---

### User Story 7 - Unlinking and pausing are immediate (Priority: P2)

Either admin can remove a link. From that moment nothing crosses in either direction. Mirrored topics stay, become read-only for remote authors, and show a notice that the conversation was shared until a date. The other side is notified.

**Why this priority**: Control and trust (G5).

**Independent Test**: Remove a link while deliveries are queued; verify none is sent or applied afterwards and both sides show the notice.

**Acceptance Scenarios**:

1. **When** an admin removes a link, **Then** all its bridges are removed, queued outgoing deliveries are cancelled, and a signed removal notice is sent.
2. **Given** deliveries arrive after removal, **Then** they are rejected, regardless of when the sender queued them.
3. **Given** the partner reports the bridge as gone, **Then** the bridge is marked removed locally.
4. **Given** removed links and bridges, **Then** mirrored topics show "This conversation was shared with <Partner> until <date>".

---

### User Story 8 - Admins can see and audit activity (Priority: P3)

Admins see per-link deliveries per day in each direction, failures with their latest error, and median delivery latency. All link and bridge administration is recorded in the staff action log.

**Independent Test**: Perform each admin action and confirm a log entry; generate failures and confirm they appear on the activity page.

**Acceptance Scenarios**:

1. **Given** link invited / accepted / removed / secret rotated and bridge proposed / accepted / paused / removed, **Then** each is logged with the actor.
2. **Given** deliveries over a period, **Then** the activity page shows counts per day, failures and median latency; delivery records are kept 30 days.

---

### Edge Cases

- Partner unreachable: outgoing deliveries retry with increasing delays (1 minute up to 6 hours) for up to 7 days, then are marked failed and surfaced on the activity page.
- A partner uses a 410-style "bridge gone" reply: the bridge is marked removed locally.
- Partner changes its storage or CDN: a daily refresh of the partner's description picks up the change, but newly announced hosts needing private-network access wait for admin approval.
- Re-hosted uploads sent back to the partner after an edit: expected; the partner stores its own copy and no loop results.
- A new subcategory under a bridged category is more restricted than its parent: it is not mirrored unless a site admin approves it.
- A bridged category is made more restricted after bridging: mirroring pauses for it until a site admin re-approves.
- Partner supplies a username, display name or avatar impersonating a local person: the stand-in account name is suffixed with the link handle, always badged, and never merges into a local account.
- Two links use the same handle: handles are unique per site.
- A partner author is deleted or anonymised remotely: the stand-in account remains for attribution.
- A topic is deleted on one side: the deletion is mirrored; later replies from the partner for it are discarded and logged.
- The feature is disabled while links exist: nothing is sent, accepted or served until re-enabled.
- Spam bursts from the partner: volume is capped per link; excess is rejected as retryable, and admins are shown the failures.
- The partner's category list is unavailable: bridge proposals are blocked with a clear message.

## Requirements *(mandatory)*

### Functional Requirements

**Linking**

- **FR-001**: Site admins MUST be able to create up to a configurable number of links (default 10) using a single-use link code valid for 7 days. The shared secret MUST be derived during the handshake and never displayed.
- **FR-002**: The link list MUST show partner title, address, status, bridge count and last successful delivery in each direction.
- **FR-003**: Site admins MUST be able to rotate a link's secret; the previous secret MUST remain valid for exactly 24 hours.
- **FR-004**: Every incoming delivery MUST be authenticated against the link secret (constant-time comparison), checked against the link and bridge state and direction, and de-duplicated by its identifier for 30 days.
- **FR-005**: Accepting an invitation MUST show the partner's title, logo and address to the admin for confirmation before the link is created.

**Bridges**

- **FR-006**: Category managers (members of a category's moderation groups) and site admins MUST be able to propose, accept, pause and remove bridges for categories they moderate, choosing direction. A bridge is active only when both sides have accepted. Enabling the feature requires category group moderation to be on; admins are prompted to enable it.
- **FR-007**: Only categories visible to all users MAY be bridged by category managers. Bridging a category with restricted read access, and mirroring subcategories more restricted than their bridged parent, MUST require a site admin's explicit approval, so that no private content leaves a site through a category manager's action alone.
- **FR-008**: A bridge MUST cover the category and its subcategories, including later ones; the partner creates matching subcategories on first use.
- **FR-009**: While paused nothing is sent or applied; outgoing changes are held up to 7 days.
- **FR-010**: Each topic MUST be mirrored on at most one bridge.
- **FR-011**: On activation, up to a configurable number of recent topics (default 30; 0 disables) MUST be copied with all posts, including closed topics with their closed state, in the allowed direction(s).

**Mirroring**

- **FR-012**: In the bridge's direction(s), the following MUST be mirrored: new topics, replies, edits (title, body, category within the tree, tags), status changes (closed, pinned, unlisted, archived), post deletions and recoveries, and moves out of and back into the bridged tree.
- **FR-013**: Whispers, hidden posts, small-action posts and personal messages MUST never be sent.
- **FR-014**: Mirrored posts MUST be created as their resolved author and behave like normal posts on the receiving site (lists, search, digests, notifications).
- **FR-015**: Because the origin community already accepted a mirrored post, the receiving site MUST NOT re-apply posting limits that depend on the author's local standing: trust-level limits, rate limits, slow mode, approval queues, minimum length and new-user link limits. The receiving site MUST still enforce: the bridge's direction and tree boundary, local bans/suspensions/silences of matched local users, blocked and watched words, maximum post size, and safe handling of content.
- **FR-016**: Replies MUST join the same conversation wherever it currently lives on either site, identified by origin-site references so that moves never split a topic.
- **FR-017**: Only source text MUST be accepted from the partner; each site renders it with its own pipeline and regenerates previews locally.
- **FR-018**: Changes received from a partner MUST NOT be sent back as new changes; deliveries for one topic MUST be applied in the order they were queued, with limited retry (up to 10 times, 30 seconds apart) when a parent post is missing.
- **FR-019**: Outgoing deliveries MUST retry with increasing delay (1 minute to 6 hours) for up to 7 days, treating every failure as retryable except an explicit "bridge gone" answer, which marks the bridge removed.
- **FR-020**: Inbound volume MUST be bounded per link so that one partner cannot degrade the receiving site (expected load: up to 20 deliveries per second).

**Identity**

- **FR-021**: Each remote author MUST map to one stand-in account per (link, remote user) with partner username plus link handle, partner display name and avatar, no email, no login ability, and a profile card showing "Member of <Partner>" with a link to the partner profile. It MUST never take over an existing account.
- **FR-022**: Each link MUST have an admin setting, off by default, to attribute posts to existing local users by matching a privacy-preserving identifier of their verified primary email. The identifier MUST be derived so that it cannot be used to discover whether an address exists on a site without being a linked partner, and no email address is ever sent. Matching MUST only apply to active, non-staff local users with verified addresses, MUST honour a user's opt-out, and MUST NOT occur when the partner's claim is unverified.
- **FR-023**: Mirrored posts from remote authors and matched users MUST show a "via <Partner>" badge.

**Moderation**

- **FR-024**: Each bridge MUST have a staff-visible-only, ownerless "partner moderators" group, created with the bridge and attached as a moderation group of the bridged category.
- **FR-025**: Membership in that group MUST follow the partner's claim only for stand-in accounts (added when the partner says the author moderates its side, removed when it later says otherwise). Matched local accounts MUST never be added by a partner claim. Partner moderators' powers MUST be limited to what category group moderation already allows, within the bridged category.
- **FR-026**: Moderation actions (close, pin, unlist, delete, recover, move within tree) on mirrored content MUST be mirrored; flags on mirrored posts MUST create review items on both sites and resolve together. Flagger identity MUST NOT be sent to the partner.

**Media**

- **FR-027**: Uploads in mirrored posts (up to the configured limit, default 25 MB, max 100 MB) MUST be downloaded, stored locally and the post rewritten to the local copy; failures keep the original reference and record the error.
- **FR-028**: Downloads, partner metadata fetches and avatar fetches MUST go only to the partner's address and hosts it announces. Hosts that resolve to private or internal addresses MUST be reachable only after an explicit site-admin approval of that specific host on that link (never automatically because a partner announced it), and MUST be scoped to that link. Loopback, link-local and cloud-metadata addresses MUST never be reachable. These rules MUST be re-checked on every redirect and on the address actually connected to. Redirects are limited to 3. Plain unencrypted transport is allowed only to admin-approved private hosts.

**Unlinking**

- **FR-029**: Removing a link MUST immediately stop all sending and applying in both directions, remove all its bridges, cancel queued outgoing deliveries, notify the partner with a signed notice, and reject every later delivery regardless of when it was queued. Mirrored topics MUST remain, be read-only for remote authors, and show a "shared until <date>" notice.

**Administration and audit**

- **FR-030**: Settings MUST exist for: master enable (off by default), maximum links, upload size limit (max 100 MB) and backfill topic count.
- **FR-031**: Link and bridge administration (invite, accept, remove, rotate; propose, accept, pause, remove; approvals of private hosts, restricted categories and identity matching) MUST be recorded in the staff action log.
- **FR-032**: An activity view MUST show per link deliveries per day in each direction, failures with their latest error and median delivery latency; delivery records MUST be kept 30 days.
- **FR-033**: A public description of the site (title, address, logo, upload hosts, protocol version, offered categories) MUST be available to linked partners and refreshed daily. It MUST list only categories visible to everyone.
- **FR-034**: All new user-facing text MUST be translatable.

### Key Entities

- **Link**: relationship between two sites: partner identity, display name, unique handle, status, secret (current and previous), approved private hosts, identity matching setting, timestamps.
- **Bridge**: a category-to-category sharing agreement on a link: local and partner category, direction, status, proposer, acceptance, partner-moderators group.
- **Mirrored topic / post**: association of a local topic or post with its origin site and origin identifier.
- **Remote author**: mapping from (link, remote user) to the local stand-in or matched user.
- **Delivery**: a single change in either direction: identifier, event, status, attempts, last error, timings; kept 30 days.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of new topics, replies and edits on a bridged category appear on the partner within 10 seconds when both sites are reachable.
- **SC-002**: Two admins can complete linking in under 5 minutes; a category manager can propose a bridge in under 2 minutes.
- **SC-003**: After a link is removed, 0 deliveries cross in either direction.
- **SC-004**: 100% of mirrored posts on a bridge match the origin in post order, content and open/closed state after the system settles.
- **SC-005**: Over 99% of attachments within the size limit on approved hosts are available locally and still render after the partner is offline.
- **SC-006**: No private content, email address or flagger identity reaches a partner in any test scenario, and a partner cannot gain local login or moderation ability beyond its bridge.
- **SC-007**: 150 sites with an active link within 90 days of general availability.
- **SC-008**: Design partner Northwind's cross-site reply share reaches at least 30% on bridged categories, and cross-posting support tickets fall by 50%, within 90 days of general availability.

## Assumptions

- Decisions made without a product owner available; each resolves a PRD ambiguity or conflict:
  - **Unlink vs the 72-hour grace**: the PRD's goal "unlinking is immediate" conflicts with accepting pre-removal deliveries for 72 hours. The goal wins; nothing is accepted after removal.
  - **Email matching**: the PRD's unsalted hash of every email, plus automatic matching of any user, would let a partner impersonate any account (including staff) and test whether an address exists. We use a per-link, admin-enabled, off-by-default, verified-address, non-staff-only matching with opt-out and a link-scoped identifier.
  - **Partner moderators**: the PRD's "partner moderator group follows partner claim" could grant local moderation to matched accounts, and shadow accounts cannot log in. Group membership applies only to stand-in accounts, whose actions arrive through the bridge; partner claims never alter matched local users.
  - **Private-network access**: announced upload hosts alone would let a partner direct fetches to internal services. We require explicit per-host admin approval, per link, with metadata and loopback addresses always blocked.
  - **Category managers sharing content**: category managers can bridge only categories visible to everyone; restricted ones and restricted subcategories need an admin.
  - **Posting rules**: the PRD list of skipped rules is kept, but bans, silences, watched words and size limits still apply.
- Open questions from the PRD are resolved for v1: the badge is fixed (not customisable; planned for v1.1); backfill includes closed topics, keeping their state; shadow usernames use the dot form (`maya.nwc`); mirrored-topic counts on category lists are not shown.
- Only Discourse-to-Discourse linking of exactly two sites is supported; PMs, chat, likes, reactions, poll votes, solved status and tag bridging are out of scope.
- Delivered as an optional bundled plugin, off by default; GA for Business and Enterprise, self-hosters with the next release.
- Both sites run the feature at a compatible protocol version; incompatible versions are refused at link time.
- Site administrators on both sides are trusted to exchange the link code through a secure channel.
- Each partner site, not this one, controls its own content rendering and moderation policies.
