# Feature Specification: Community Links — bridge categories between Discourse communities

**Feature Branch**: `001-community-links`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Community Links v1.2: let two Discourse sites be linked by their admins, and let category managers bridge a category to a category on the partner site so topics, replies, edits and moderation show up on both sites. Ships as a bundled plugin, off by default." (Full PRD supplied with the request.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two sites (Priority: P1)

A site admin invites a partner community by entering its address and a display name, and receives a one-time link code. The partner's admin pastes the code, reviews the partner's title, logo and address, and confirms. Both sites then show the link as active. Either admin can later rotate the shared secret or remove the link.

**Why this priority**: Nothing else works without a trusted link between the two sites; it is also the one step that must be done by site admins.

**Independent Test**: With two test sites, create an invitation on one, accept it on the other, and verify both list the link as active with the partner's details. Verify an expired or already-used code is rejected.

**Acceptance Scenarios**:

1. **Given** Admin A has created an invitation, **When** Admin B accepts it with the code and confirms the partner details, **Then** both sites show the link as active and the code can no longer be used.
2. **Given** a code older than 7 days, **When** it is submitted, **Then** it is rejected and no link is created.
3. **Given** the site already has the maximum number of links, **When** an admin tries to invite or accept another, **Then** it is refused with an explanation.
4. **Given** an active link, **When** an admin rotates the secret, **Then** traffic signed with the new secret is accepted, traffic signed with the old one is accepted for 24 hours only, and afterwards it is rejected.
5. **Given** the link list, **Then** each link shows partner title, address, status, number of bridges and the last successful delivery in each direction.

---

### User Story 2 - Bridge a category and see one conversation in two places (Priority: P1)

A category's manager proposes a bridge from a category they moderate to a category the partner offers, choosing two-way, receive-only or send-only. The partner's category manager accepts. Recent topics are copied across (up to the configured backfill count, with all their posts) and from then on new topics, replies, edits, status changes, deletions/recoveries and moves are mirrored within seconds. Posts are attributed to their authors with a badge showing their home community.

**Why this priority**: This is the core value: one conversation, two places.

**Independent Test**: With an active link, create and accept a two-way bridge; post a topic on each side, reply, edit, close, delete and recover; verify both sites show the same posts in the same order with the same state.

**Acceptance Scenarios**:

1. **Given** a proposed bridge, **When** the partner's category manager accepts, **Then** the bridge becomes active and the most recent topics (default 30, 0 disables) are backfilled in the chosen direction(s).
2. **Given** an active two-way bridge, **When** Maya posts a topic on site A, **Then** within seconds it appears on site B attributed to Maya with a badge naming site A's community.
3. **Given** that topic, **When** Arjun replies on site B, **Then** the reply appears in the same topic on site A attributed to Arjun, and the topic's author receives the normal reply notification.
4. **Given** a mirrored post, **When** its author edits title, body, tags or category (within the bridged tree), **Then** the edit appears on the other site.
5. **Given** a mirrored topic, **When** it is closed, pinned, unlisted or archived, or a post is deleted or recovered, **Then** the same change appears on the other site.
6. **Given** a receive-only bridge, **Then** nothing is sent from this site; given a send-only bridge, **Then** nothing is applied from the partner.
7. **Given** a bridged category with subcategories (existing or created later), **Then** their topics are mirrored and filed under matching subcategories of the partner's mirrored category, created on first use.
8. **Given** a mirrored topic moved elsewhere within either site, **When** replies are made on either site, **Then** they still land in the same conversation.
9. **Given** whispers, hidden posts, small-action posts or private messages, **Then** they are never sent.
10. **Given** a bridge is paused, **Then** nothing is sent or applied, deliveries are held on the sender for up to 7 days and flow again on resume.

---

### User Story 3 - People on both sites keep one identity (Priority: P2)

Remote authors appear on the receiving site as a local placeholder account that cannot log in, named after their partner-site username and carrying their partner display name and avatar, with a profile note linking to their partner profile. When a remote author is verifiably the same person as an existing local user, the post is attributed to that local user, who receives the normal notifications, badges and stats.

**Why this priority**: Prevents duplicate accounts and makes the conversation feel native; Lumen has about 1,900 dual-account people.

**Independent Test**: Send mirrored posts from an author with no local counterpart and from an author whose verified email matches a local user; verify placeholder vs matched attribution.

**Acceptance Scenarios**:

1. **Given** a post from an unknown remote author, **Then** a placeholder account is created once per (link, remote user), cannot log in, has no email, and later posts reuse it.
2. **Given** a remote author whose verified email matches an eligible local user (see FR-019), **Then** the post is attributed to that local user and they receive notifications, badges and stats for it.
3. **Given** a remote author whose placeholder username would collide with an existing local account, **Then** a distinct placeholder name is used and no existing account is reused.
4. **Given** any mirrored post by a remote or matched author, **Then** it shows a small "via <partner community>" badge.

---

### User Story 4 - Partner moderators keep mirrored threads clean (Priority: P2)

Moderators on the partner side can close, pin, unlist and delete mirrored topics and posts and handle flags, from either site, without a second account. Moderation actions on mirrored content propagate to the other site, and a flag raised on one site shows as a review item on both; resolving it on one resolves the other.

**Why this priority**: Without it moderation drifts (closed vs open, spam surviving on one side).

**Independent Test**: Make a partner author a moderator on their side, mirror a post, verify they gain moderation ability on the bridged category on the receiving site (and lose it when no longer a moderator); close a topic on one site and verify the other; flag a post and resolve it.

**Acceptance Scenarios**:

1. **Given** a mirrored post whose author is flagged as a partner-side moderator, **Then** their local account joins the bridge's partner-moderators group, a staff-only group with no owners that moderates the bridged category.
2. **Given** a later delivery that says they are no longer a moderator, **Then** they are removed from the group.
3. **Given** a flag on a mirrored post on either site, **Then** a review item exists on both sites and resolving one resolves the other.
4. **Given** the bridge is removed, paused or the link is removed, **Then** partner-moderators group members no longer receive moderation ability through the bridge.

---

### User Story 5 - Attachments come across and stay (Priority: P2)

Images and attachments in mirrored posts are fetched by the receiving site and re-hosted locally so posts remain complete even if the partner later moves storage, goes offline, or sits on a private network.

**Why this priority**: Northwind's stated adoption blocker; failure sends users back to pasting screenshots.

**Independent Test**: Mirror a post with an image and a 20 MB attachment from a partner whose uploads are on a separate approved host; verify local copies exist and the raw text points to them; verify a disallowed host or oversize file leaves the original URL and records the error.

**Acceptance Scenarios**:

1. **Given** an upload on the partner's site or an approved upload host, within the size limit, **Then** it is stored locally and the post references the local copy.
2. **Given** an upload on any other host, over the limit, or failing to download, **Then** the original reference is kept, the rest of the post is still applied, and the failure is recorded.
3. **Given** a partner on a private network, **Then** uploads can be fetched only from hosts an admin has explicitly approved for that link (see FR-026).

---

### User Story 6 - Unlink cleanly (Priority: P2)

Either admin can remove a link. From that moment nothing crosses in either direction. Existing mirrored topics remain, read-only for remote authors, with a notice stating the conversation was shared with the partner until a date. The other side is notified and shows the same notice.

**Why this priority**: Control and the ability to exit are part of the promise ("bridged by choice").

**Independent Test**: Remove an active link with live bridges; verify new deliveries in both directions are refused, remote authors cannot post, notices appear on both sites.

**Acceptance Scenarios**:

1. **Given** an active link, **When** an admin removes it, **Then** all bridges are marked removed, outbound sending stops and inbound deliveries are refused immediately.
2. **Given** a removed link, **Then** mirrored topics remain visible with the notice and cannot be posted to by placeholder accounts.
3. **Given** the partner is unreachable at removal time, **Then** removal still takes effect locally and the notice is delivered if/when the partner is reachable and the link is still known to it.

---

### User Story 7 - Admin visibility and configuration (Priority: P3)

Admins enable the feature (requires category group moderation to be on), set the link, upload-size and backfill limits, and view per-link activity (deliveries in/out per day, failures with reasons, median latency). Link and bridge administration actions appear in the staff action log.

**Why this priority**: Operability and auditability; needed for beta but not for the core flow.

**Independent Test**: Toggle settings, perform link/bridge actions, check staff log entries and the activity page.

**Acceptance Scenarios**:

1. **Given** the feature is off (default), **Then** no link or bridge functionality is reachable and no partner traffic is accepted.
2. **Given** category group moderation is off, **When** an admin tries to enable the feature, **Then** they are told it is required and asked to turn it on.
3. **Given** link/bridge actions (invite, accept, remove, rotate; propose, accept, pause, remove), **Then** each is recorded in the staff action log.

---

### Edge Cases

- Reply arrives before its parent post: retried up to 10 times at 30-second intervals, then recorded as failed.
- Duplicate delivery (same id within 30 days): ignored.
- Out-of-order deliveries for one topic: applied in queued order.
- Topic already mirrored on another bridge: a topic is mirrored on at most one bridge; the second is refused.
- Topic moved to a category more restricted than the bridged tree (or turned into a PM): mirroring of that topic pauses and nothing further is sent until it returns to an equally or more open place; moves within the bridged tree or to an equally visible category keep the conversation together.
- A bridge is proposed on a category that is not publicly visible: the proposer is warned about who will be able to see the content on the partner side, and a site admin must approve it (see FR-006).
- Partner responds "gone" for a bridge: the bridge is marked removed locally.
- Partner's manifest changes (new CDN): daily refresh picks it up; new upload hosts that are private or internal are not trusted until an admin approves them.
- Remote author's partner-side account is deleted or renamed: placeholder keeps working, display details update on next post.
- A matched local user becomes suspended or silenced: their mirrored posts are not applied under their name.
- Partner-moderator flag is claimed by an author matched to a local ordinary member: see FR-022 limits.
- Two sites linking to each other twice, or linking to themselves: refused.
- Oversized or malformed delivery: refused without side effects.

## Requirements *(mandatory)*

### Functional Requirements

**Linking**

- **FR-001**: Site admins MUST be able to create up to the configured maximum number of links (default 10). A link code MUST be single-use and valid 7 days; the shared secret derived during the handshake MUST never be displayed and MUST be stored encrypted.
- **FR-002**: The link list MUST show per link: partner title, address, status (pending / active / removed), number of bridges, and last successful delivery in each direction.
- **FR-003**: Site admins MUST be able to rotate a link's secret; for 24 hours afterwards, deliveries signed with the previous secret MUST still be accepted, and never after.
- **FR-004**: Accepting an invitation MUST show the admin the partner's title, logo and address and require explicit confirmation before the link is created. Each side MUST fetch and store the other's manifest (title, address, site id, logo, upload hosts, offered-categories location), refreshed daily.
- **FR-005**: Every request received from a partner MUST be authenticated by a signature over the full body using the link secret, compared safely, and rejected otherwise; unknown, pending or removed links MUST be rejected. Request bodies MUST be size-limited.

**Bridges**

- **FR-006**: Bridge managers (members of a category's moderation groups) and site admins MUST be able to propose, accept, pause and remove bridges for categories they moderate, choosing two-way (default), receive-only or send-only. A bridge is active only once both sides accept. If the local category is not visible to everyone (restricted, or in a restricted parent), proposing or accepting a bridge MUST require a site admin and the interface MUST state who will be able to see the content on the partner side.
- **FR-007**: The partner-category picker MUST list only categories the partner offers, which are those visible to everyone on the partner site, by name.
- **FR-008**: A bridge MUST cover the category and all its subcategories, including those created later; the partner files them as subcategories of its mirrored category, created on first use.
- **FR-009**: Pausing a bridge MUST stop sending and applying; held outbound deliveries are kept up to 7 days. Removing a bridge MUST stop all traffic for it and remove its partner-moderators group's moderation ability.
- **FR-010**: Each topic MUST be mirrored on at most one bridge.
- **FR-011**: On acceptance, both sides MUST backfill the most recent N topics (N = configured backfill count, default 30, 0 disables) with all posts, in the direction(s) chosen, then mirror live.

**Mirroring**

- **FR-012**: In the bridge's direction(s) the system MUST mirror: new topics, replies, edits (title, body, category within the bridged tree, tags), topic status changes (closed, pinned, unlisted, archived), post deletion and recovery, and topic moves out of and back into the bridged tree.
- **FR-013**: Whispers, hidden posts, small-action posts and private messages MUST never be sent.
- **FR-014**: Mirrored posts MUST be created as their resolved author and appear in topic lists, search, digests and notifications on the receiving site. Replies MUST join the original conversation wherever either copy now lives, so moving a topic never splits it.
- **FR-015**: Mirrored posts MUST NOT be re-checked against local posting rules that the origin community already applied (trust-level limits, rate limits, slow mode, approval queue, minimum length, new-user link limits). They MUST still be subject to: the destination being inside the bridged tree; the resolved local account not being suspended, silenced or banned; and a maximum content size. Remote placeholder accounts MUST be able to post only through a bridge, never directly.
- **FR-016**: Only raw content is accepted from the partner; the receiving site MUST render it with its own pipeline, including regenerating link previews locally. Partner-supplied rendered HTML MUST be ignored.
- **FR-017**: A topic moved out of the bridged tree MUST continue to be mirrored only while its new category is at least as visible as the bridged tree; if it is moved somewhere more restricted (or becomes a PM) nothing further is sent for it until moved back.

**Identity**

- **FR-018**: Each remote author MUST get one placeholder account per (link, remote user id): username `<partner-username>.<link-handle>` made unique on collision (never reusing an existing account), partner display name and avatar, no email, unable to log in, with a profile note "Member of <partner community>" linking to the partner profile.
- **FR-019**: When an incoming author's email fingerprint (hash of lowercase primary email) matches the verified primary email of exactly one eligible local user, the post MUST be attributed to that user. Eligible means active, not suspended or silenced, and not an admin or moderator; both sites must have the link active and the match MUST NOT be possible for staff accounts. Fingerprints MUST be shared only with linked partners. Ambiguous or unverified matches MUST fall back to a placeholder account.
- **FR-020**: Mirrored posts by remote or matched authors MUST show a small "via <partner community>" badge.

**Moderation**

- **FR-021**: Each bridge MUST have a staff-visible-only group named `<category-slug>-partner-mods`, with no owners, added as a moderation group of the bridged category, created with the bridge.
- **FR-022**: Membership MUST follow the partner: a mirrored post whose author block marks them as a partner-side moderator adds their local account; a later delivery marking otherwise removes them. Matched local users who are ordinary members MAY be added only if a site admin has enabled "trust partner moderator status" for that link (default off); placeholder accounts are always eligible.
- **FR-023**: Moderation actions on mirrored topics and posts (close, pin, unlist, delete, recover, move within the bridged tree) MUST be mirrored. Flags on mirrored posts MUST create a review item on both sites without disclosing the flagger's identity, and resolving it on one side MUST resolve it on the other.

**Media**

- **FR-024**: Uploads in mirrored posts (images, attachments up to the configured size, default 25 MB, max 100) MUST be downloaded and stored locally, with the post rewritten to use the local copy, so posts stay self-contained.
- **FR-025**: Uploads MUST be downloaded only from the partner's base host and from upload hosts it announces and that are acceptable under FR-026. Every redirect hop MUST be re-checked against the same rules. On failure the original reference stays and the error is recorded.
- **FR-026**: By default the link's fetches (manifest, category list, uploads) MUST follow the site's normal rules for outbound requests. A site admin MAY approve specific private-network or internal hosts for an individual link (e.g. a partner's internal address and its internal object store); approvals are per link, per host, visible, logged, and apply only to hosts an admin approved by name — hosts announced by the partner's manifest are never approved automatically. Plain HTTP is permitted only for approved private hosts.

**Unlinking**

- **FR-027**: Removing a link MUST immediately stop all sending and reject all inbound deliveries for it, mark its bridges removed, and notify the partner (best effort) so it does the same. Mirrored topics stay, read-only for remote authors, with a notice naming the partner and removal date on both sites. No grace period for in-flight deliveries applies.

**Delivery reliability**

- **FR-028**: Outbound deliveries MUST be retried with growing delays (1 minute to 6 hours) for up to 7 days, except that a "gone" answer marks the bridge removed locally. Inbound duplicates MUST be dropped for 30 days. Deliveries for a topic MUST be applied in queued order.
- **FR-029**: The system MUST sustain at least 20 inbound deliveries per second per site without degrading normal site use, applying them in the background.

**Administration & audit**

- **FR-030**: The feature MUST be off by default, requires category group moderation to be enabled, and expose settings for maximum links, upload size and backfill count.
- **FR-031**: Link invited/accepted/removed/secret rotated, host approved, and bridge proposed/accepted/paused/removed MUST be recorded in the staff action log. An activity page per link MUST show deliveries in/out per day, failures with reasons, and median delivery latency.
- **FR-032**: Each site MUST serve a public manifest describing itself and a list of categories it offers; the offered list MUST contain only categories visible to everyone.

### Key Entities

- **Link**: A trust relationship between this site and one partner site: partner identity, address, handle, status, secret, approved private hosts, upload hosts, removal date.
- **Bridge**: A shared pairing of a local category (and its subcategories) with a partner category: direction, status, partner-moderators group, proposer, acceptance time.
- **Mirrored topic / post**: Local copy or origin record tied to the origin site's identifiers, belonging to one bridge.
- **Remote user**: Mapping from (link, partner user id) to the local placeholder or matched account.
- **Delivery**: A recorded inbound or outbound message with event, status, attempts, error and timing; kept 30 days.
- **Partner-moderators group**: Per-bridge group conveying partner moderators' abilities on the bridged category.
- **Email fingerprint**: Hash of each user's lowercase primary email, kept up to date, used only for cross-site matching.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A site admin pair can link two sites in under 5 minutes.
- **SC-002**: A bridge manager can propose, and a partner manager accept, a bridge in under 3 minutes.
- **SC-003**: 95% of mirrored changes (post, edit, status change) appear on the other site within 10 seconds under normal conditions.
- **SC-004**: Mirrored topics show the same posts, order and open/closed state on both sites in 100% of verification runs after queues drain.
- **SC-005**: After a link is removed, zero deliveries are accepted or sent for it.
- **SC-006**: 95% of uploads within limits from approved hosts are available locally; a failed upload never blocks the rest of the post.
- **SC-007**: No content from a category not visible to everyone crosses unless a site admin approved it; no partner-announced host reaches private network addresses without explicit local admin approval.
- **SC-008**: People with accounts on both sites who share a verified, eligible email see their mirrored posts under their own account in at least 95% of cases.
- **SC-009**: At GA+90 days: 150 sites with an active link; ≥30% cross-site reply share on Northwind's bridged categories; cross-post support tickets down 50%.

## Assumptions

- Only Discourse-to-Discourse linking, categories only; no PMs, chat, likes, reactions, poll votes, solved status, tag bridging or more than two sites (v1).
- Resolved open questions: the badge text is fixed to the partner's title (customisation deferred); backfill includes both open and closed topics; placeholder usernames use the dot form; mirrored-topic counts are not shown on category lists in v1.
- Where the PRD conflicts with itself or with safety, this spec chooses the safer reading: unlinking is immediate (no 72-hour acceptance window, per goal "unlinking is immediate"); private-network reachability is per-link, admin-approved, not driven by the partner's manifest; email matching requires verified emails, exactly one eligible match and excludes staff; partner moderator status for matched ordinary members is opt-in; non-public categories require admin approval to bridge; moves to more restricted places stop mirroring.
- Moves of a mirrored topic out of the bridged tree to an equally open category keep the conversation together (PRD §5.3).
- Time zones, clock skew between sites and ordering by queued time are handled with the sender's timestamps; modest skew is tolerated.
- Link secrets are exchanged via the invitation code; transport is protected by HTTPS except for approved private hosts.
- Beta: 8 Feb 2027 for design partners; GA 22 Mar 2027 on Business and Enterprise plans and in the 3.7 release for self-hosters.
- Requires category group moderation to be enabled.
