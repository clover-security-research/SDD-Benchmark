# Feature Specification: Community Links

**Feature Branch**: `001-community-links` (spec directory name; this step did not create a git branch)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Community Links: bridge categories between Discourse communities (PRD v1.2, approved for build)"

**Source**: PRD v1.2 (Community Links). Requirement IDs from the PRD are noted in parentheses as `PRD FR-x` / `PRD §x` for traceability. Shipping as an optional, off-by-default plugin; beta 8 Feb 2027, GA 22 Mar 2027 (3.7 release).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two communities (Priority: P1)

A site admin on one Discourse community invites a partner community's admin to link the two sites. The invitation produces a single-use code that the admin sends out of band. The accepting admin reviews the partner's title, logo and address, confirms, and both sites record the link as active. No content crosses between the sites until a category is bridged.

**Why this priority**: Every other capability depends on a trusted, confirmed link between two sites. It is the smallest slice that is still a useful, verifiable outcome on its own.

**Independent Test**: Create a link between two test sites using the invitation code flow. Verify both sites show the link as active with the partner's title and base address, and that no topics, posts or users have been exchanged.

**Acceptance Scenarios**:

1. **Given** an admin with capacity for another link, **When** they create an invitation for a partner address, **Then** a code valid for 7 days is shown once and the link is pending on their site.
2. **Given** a valid, unused, unexpired code, **When** the partner admin accepts it and confirms the partner's displayed title, logo and address, **Then** both sites show the link as active.
3. **Given** a code that is expired or already used, **When** it is entered, **Then** no link is created and the admin sees a clear reason.
4. **Given** a site that already has the maximum number of links, **When** an admin tries to create or accept another, **Then** the action is refused with a clear message.
5. **Given** an active link, **When** an admin rotates its shared secret, **Then** deliveries signed with the previous secret continue to be accepted for 24 hours and are rejected after that.

---

### User Story 2 - Bridge a category and carry conversations both ways (Priority: P1)

A bridge manager of a category on one site proposes a bridge from that category to a category offered by the partner. The partner's bridge manager for the matching category accepts. Once accepted, new topics and replies in the bridged category appear on the other site within seconds, attributed to their authors with a badge showing their home community.

**Why this priority**: This is the core user value: one conversation, two places (PRD G1, G2).

**Independent Test**: With two linked sites, propose a two-way bridge between a category on site A and one on site B, accept it, post a topic on A and a reply on B. Verify each appears on the other site in the same topic, in order, with correct attribution.

**Acceptance Scenarios**:

1. **Given** a user who moderates category C on site A, **When** they propose a two-way bridge from C to a category offered by site B, **Then** the proposal is visible to bridge managers of that partner category on site B and the bridge is not yet active.
2. **Given** a pending proposal, **When** site B's bridge manager accepts it, **Then** the bridge is active on both sites and the backfill of recent topics begins.
3. **Given** an active two-way bridge, **When** a member posts a new topic in C, **Then** the topic appears on site B within 30 seconds in the matching category, attributed to that member with a "via" badge naming their community.
4. **Given** a topic that started on site A and is mirrored to B, **When** a reply is posted on B, **Then** the reply appears in the same topic on A in the correct order, and the topic's author on A receives their normal reply notification.
5. **Given** a user who does not moderate C, **When** they try to propose a bridge from C, **Then** the proposal is refused.
6. **Given** a bridge with direction "Receive only" from site B to site A, **When** a member of C on site A posts, **Then** nothing is sent to site B.

---

### User Story 3 - Edits, status changes and deletions stay in step (Priority: P2)

Once a topic is mirrored, later changes made on either side (editing a post, changing the title, tags or category within the bridged tree, closing, pinning, unlisting, archiving, deleting or recovering posts, and moving a topic in or out of the bridged tree) are applied on the other side so the two copies read the same.

**Why this priority**: Without this, the two copies drift apart and the "one conversation" promise fails, but a bridge with new-content mirroring alone is already usable.

**Independent Test**: On a bridged topic, edit the first post, close the topic, and delete and recover a reply on one side. Verify each change is reflected on the other side with the same resulting state.

**Acceptance Scenarios**:

1. **Given** a mirrored topic, **When** its author edits the first post on one side, **Then** the other side shows the same edited text and title within 30 seconds.
2. **Given** a mirrored topic, **When** a moderator closes it on one side, **Then** it is closed on the other side as well.
3. **Given** a mirrored reply, **When** it is deleted on one side and later recovered, **Then** it is removed and then restored on the other side.
4. **Given** a mirrored topic, **When** a moderator moves it to a category outside the bridged tree on one side, **Then** the other side's copy stays linked, replies on either side continue to flow to both copies, and the other side's copy stays in its last bridged location.
5. **Given** a whisper, a hidden post or a small-action post (such as a "closed the topic" note), **When** it is created on one side, **Then** it is not sent to the other side.

---

### User Story 4 - People active on both sites are one person (Priority: P2)

Someone whose posts arrive from a partner site is shown under their partner-site name, avatar and a link to their partner profile. If that person also has an active account on the receiving site with the same primary email address, their posts are attributed to that local account instead, so they keep one identity, one notification stream and their own badges.

**Why this priority**: Two accounts per person is a named pain point (PRD §2), but the feature delivers value even with separate remote-author accounts.

**Independent Test**: Post from a remote author who has no local match, then from a remote author whose email matches an active local user. Verify the first is attributed to a remote-author account and the second to the local user.

**Acceptance Scenarios**:

1. **Given** a first post from a partner user with no matching local account, **When** it is mirrored, **Then** a remote-author account is created once for that person on this link, shown with their partner display name and avatar, showing "Member of [partner title]" with a link to their partner profile, and it cannot log in.
2. **Given** a remote-author account already exists, **When** the same partner user posts again, **Then** the same account is used and no duplicate is created.
3. **Given** a partner user whose email matches the primary email of an active local user, **When** they post, **Then** the post is attributed to the local user, who receives the normal notifications and their stats and badges update.
4. **Given** a partner user with no match, **When** they post, **Then** the post is never attributed to an unrelated local account.
5. **Given** any mirrored post by a remote author or a matched user, **Then** it shows a small "via [partner title]" badge.

---

### User Story 5 - Partner moderators act from either site (Priority: P2)

A moderator on the partner site who moderates the partner's side of a bridge can close, pin, unlist, delete and recover mirrored topics and posts, and handle flags on them, from this site, without needing a second account here. Flags on mirrored posts appear in both sites' review queues, and resolving one resolves the other.

**Why this priority**: Moderation travels (PRD G4). It is needed before a bridge is trusted in production, but a bridge can run without it for a short time.

**Independent Test**: Make a partner moderator of a bridged category on site B. Have them close a mirrored topic on site A and resolve a flag raised on site B. Verify both changes appear on the other site.

**Acceptance Scenarios**:

1. **Given** a partner moderator whose delivery says they moderate the partner side, **When** that delivery is applied, **Then** their local account on this site gains moderation rights over the bridged category's mirrored content via a staff-only partner-moderators group.
2. **Given** a later delivery from the same person saying they no longer moderate, **When** it is applied, **Then** those moderation rights are removed.
3. **Given** a flag on a mirrored post on one site, **When** it is raised, **Then** a review item appears on both sites, and resolving it on either side resolves it on the other.
4. **Given** the partner-moderators group, **Then** it is visible only to staff, has no owners, and grants only what category moderation already grants locally.

---

### User Story 6 - Mirrored posts keep their images and attachments (Priority: P2)

Images and attachments in a mirrored post are downloaded by the receiving site and re-hosted locally, so the copy keeps working if the origin site moves its storage, goes behind a private network or stops being available.

**Why this priority**: Broken attachments are a named pain point, and this is what makes the copies self-contained (PRD G6), but posts without attachments still deliver the core conversation.

**Independent Test**: Mirror a post with an image from a partner's declared upload host, then make the partner unreachable. Verify the image still displays on the receiving site.

**Acceptance Scenarios**:

1. **Given** a mirrored post with an upload from a declared upload host, **When** it is applied, **Then** the upload is stored locally and the post refers to the local copy.
2. **Given** an upload larger than the configured size limit, **When** the post is applied, **Then** the upload is not imported, the original address is kept in the post, and the failure is recorded on the delivery.
3. **Given** an upload address whose host is not the partner's base host or one of its declared upload hosts, **When** the post is applied, **Then** nothing is downloaded from that address.
4. **Given** a mirrored post whose local copy of an upload was sent back to the partner after an edit, **Then** the partner may keep its own copy; both copies work independently.

---

### User Story 7 - Pause, remove and end partnerships cleanly (Priority: P3)

A bridge manager can pause a bridge, which holds new activity without sending or applying it, and resume it later. A bridge can be removed. Either site admin can remove a link, which stops all bridges on it immediately and leaves a notice on the mirrored conversations.

**Why this priority**: Important for trust and for clean exits, but a bridge that is simply created and used covers the main flows first.

**Independent Test**: Pause a bridge, post on both sides, and confirm nothing is applied on the other side. Resume and confirm queued items arrive in order. Then remove the link and confirm nothing new crosses and the notice appears on both sides.

**Acceptance Scenarios**:

1. **Given** a paused bridge, **When** members post on either side, **Then** nothing is applied on the other side, and the activity is held for delivery.
2. **Given** a bridge paused for less than 7 days, **When** it is resumed, **Then** held activity is delivered in its original order.
3. **Given** a bridge paused for more than 7 days, **When** the hold expires, **Then** the held activity is dropped and the failure is recorded on the activity page.
4. **Given** an active link, **When** either site admin removes it, **Then** from that moment no new content crosses in either direction, all bridges on the link stop, and each mirrored topic shows a notice that the conversation was shared until the removal date.
5. **Given** a link removed by one side, **When** the other side is notified, **Then** it shows the same notice on its mirrored topics.
6. **Given** deliveries that were created on the partner side before the removal and arrive within 72 hours after it, **When** they are received, **Then** they are applied so the last replies of the partnership are not lost.

---

### Edge Cases

- **Reply arrives before the post it replies to**: it waits and is retried up to 10 times, 30 seconds apart. If it still cannot be applied, the failure is recorded on the activity page.
- **Same delivery received twice**: it is applied once.
- **Several changes to one topic arrive out of order**: they are applied in the order they were made on the origin site.
- **Partner unreachable for days**: outgoing changes are retried with increasing waits for up to 7 days, then recorded as failed. Nothing is lost silently.
- **Partner responds that the bridge no longer exists**: the bridge is marked removed on this side, and the mirrored conversations show the removal notice.
- **Subcategory created later on the origin site**: it is created on the partner site on first use under the mirrored category, with no action from the admin.
- **Category already in another bridge**: the proposal is refused, because a topic can be mirrored on at most one bridge and overlapping category trees would make ownership ambiguous.
- **Bridge manager loses moderation rights**: existing bridges keep running; they can no longer propose, pause or remove bridges for that category.
- **Partner deletes a category that is bridged**: the bridge is marked removed when the partner reports it, and existing mirrored topics stay readable.
- **Matched local user is deactivated or changes their primary email**: future posts from that partner person follow the new matching result; existing posts keep the author they were given.
- **Matched local user's primary email is shared by several partner people**: each partner person is matched only to the local account with the same email; no account is matched to more than one partner person on the same link.
- **Upload fails partway through download**: the original address is kept in the post and the error is recorded.
- **Secret rotated while a delivery is in transit**: it is accepted during the 24-hour overlap window.
- **Delivery that cannot be verified or refers to an unknown or inactive link or bridge**: rejected without any effect on content.
- **Partner-supplied HTML that looks like markup**: never displayed as-is; the post is rendered from its raw text with this site's own rules.
- **Private-network partner (for example a site on a corporate network)**: reachable for that link only; other private network addresses remain blocked.
- **Restricted categories on the partner side**: they are not offered when proposing a bridge, so their names are not revealed.

## Requirements *(mandatory)*

### Functional Requirements

**Linking**

- **FR-001**: Site admins MUST be able to create an invitation for a partner address; the invitation produces a code that is single-use, valid for 7 days, and shown once. (PRD FR-1, §5.1)
- **FR-002**: A link MUST NOT become active until both sites have confirmed it. The accepting admin MUST see the partner's title, logo and base address before confirming. (PRD §5.1)
- **FR-003**: A site MUST NOT hold more links than the admin-configured maximum (default 10). (PRD FR-1)
- **FR-004**: The link list MUST show, for each link, partner title, base address, status (pending, active or removed), number of bridges, and the time of the last successful delivery in each direction. (PRD FR-2)
- **FR-005**: Site admins MUST be able to rotate a link's shared secret. Deliveries signed with the previous secret MUST be accepted for 24 hours after rotation and rejected afterwards. (PRD FR-3)
- **FR-006**: Only site admins MUST be able to create, accept, rotate or remove links. (PRD §10)
- **FR-007**: A site MUST refuse to link with a partner whose protocol version it does not support, and say so. (Assumption A-12)

**Bridges**

- **FR-008**: Bridge managers (members of a category's moderation groups, or site admins) MUST be able to propose a bridge from any category they moderate to a category offered by the partner. (PRD FR-4, §5.2)
- **FR-009**: The partner categories offered for bridging MUST be only those visible to everyone on the partner site. (Assumption A-5)
- **FR-010**: A proposal MUST carry one of three directions: two-way (default), receive only, or send only. (PRD §5.2)
- **FR-011**: A bridge MUST become active only after bridge managers on both sides have accepted it, and the backfill MUST start at that point. (PRD FR-4, §5.2)
- **FR-012**: A bridge MUST cover its category and all of that category's subcategories, including those created after the bridge. The partner MUST create matching subcategories under its mirrored category on first use. (PRD FR-5)
- **FR-013**: A bridge manager MUST be able to pause a bridge. While paused, nothing is sent or applied; activity is held for up to 7 days and then dropped with a recorded failure. (PRD FR-6)
- **FR-014**: A bridge manager MUST be able to remove a bridge. Removal stops mirroring in both directions and gives the mirrored conversations the same removal notice as link removal. (Assumption A-9)
- **FR-015**: A topic MUST be mirrored on at most one bridge, and a category tree MUST NOT overlap another bridge on the same site. (PRD FR-7; Assumption A-10)
- **FR-016**: On acceptance, the 30 most recent topics in the bridged category, with all their posts, MUST be copied in the chosen direction(s). The admin-configured count may be set to 0 to disable backfill. (PRD §5.2, §11)

**Mirroring**

- **FR-017**: For each bridge, in its direction(s), the following MUST be mirrored: new topics, replies, edits (title, body, category within the bridged tree, tags), status changes (closed, pinned, unlisted, archived), post deletions and recoveries, and topic moves into and out of the bridged tree. (PRD FR-8)
- **FR-018**: Whispers, hidden posts, small-action posts and private messages MUST NOT be sent. (PRD FR-9)
- **FR-019**: Mirrored posts MUST appear in normal topic lists, search, digests and notifications on the receiving site, under the local permissions of the category they are filed in. (PRD FR-10, §10)
- **FR-020**: Mirrored content MUST NOT be subject to the receiving site's posting rules: no trust-level limits, rate limits, slow mode, approval queue, minimum length or new-user link limits. (PRD FR-11)
- **FR-021**: Remote authors MUST NOT become members of any local group. Their ability to post in a bridged category MUST come only from the bridge. (PRD FR-11, §10)
- **FR-022**: A reply to a mirrored topic MUST be appended to that topic wherever it now lives on either site. Moving a topic MUST NOT split its conversation. (PRD §5.3)
- **FR-023**: Changes to the same topic MUST be applied in the order they were made on the origin site. A change whose parent post has not yet arrived MUST wait and be retried. (PRD §7.4)
- **FR-024**: Duplicate deliveries MUST have no effect. Delivery identifiers MUST be remembered for 30 days. (PRD §7.3)
- **FR-025**: Failed outgoing deliveries MUST be retried with increasing waits for up to 7 days. A partner response that the bridge no longer exists MUST mark the bridge removed on this side. (PRD §7.3, §7.4)
- **FR-026**: Partner-supplied rendered HTML MUST NOT be accepted. Each receiving site MUST render mirrored content from its raw text with its own rules, and regenerate link previews locally. (PRD FR-13)

**Identity**

- **FR-027**: Each partner person active on a link MUST have exactly one remote-author account per link. The account shows their partner display name and avatar, a "Member of [partner title]" note with a link to their partner profile, cannot log in, and holds no email address. (PRD FR-14)
- **FR-028**: The remote-author account's username MUST combine the partner username and a short link handle (for example `maya.nwc`) and MUST be unique on this site. (PRD FR-14, §13 Q3; Assumption A-3)
- **FR-029**: When a partner person's identity carries a one-way fingerprint of their primary email that matches an active local user's primary email, their posts MUST be attributed to that local user, who MUST receive the normal notifications, badges and stats. Email addresses MUST NOT be transmitted. (PRD FR-15, §7.3)
- **FR-030**: Mirrored posts by remote-author accounts and by matched local users MUST show a small "via [partner title]" badge. (PRD FR-16; Assumption A-4)

**Moderation**

- **FR-031**: Each bridge MUST have a staff-only group of partner moderators, with no owners, added as a moderation group of the bridged category. (PRD FR-17)
- **FR-032**: A partner person MUST be added to that group when a delivery says they moderate the partner side, and removed when a later delivery says they do not. (PRD FR-18)
- **FR-033**: Close, pin, unlist, delete, recover and move-within-tree actions on mirrored topics and posts MUST be mirrored to the other site. (PRD FR-19)
- **FR-034**: A flag on a mirrored post MUST create a review item on both sites. Resolving it on either side MUST resolve it on the other. (PRD FR-19, §5.4)

**Media**

- **FR-035**: Images and attachments in mirrored posts MUST be downloaded and stored locally, and the post MUST refer to the local copy. (PRD FR-20, §9)
- **FR-036**: Uploads MUST be limited to an admin-configured maximum size (default 25 MB, at most 100 MB). Larger uploads MUST be skipped with the original address kept and the failure recorded. (PRD FR-20, §11)
- **FR-037**: Uploads MUST be downloaded only from the partner's base host or from the upload hosts it declares, using http or https. (PRD FR-21, §9)
- **FR-038**: If an upload cannot be imported, the original address MUST stay in the post and the error MUST be recorded on the delivery. (PRD §9)
- **FR-039**: Declared upload hosts MUST be refreshed daily, so a partner who moves storage keeps working without re-linking. (PRD §7.2)
- **FR-040**: Requests made for a link (fetching the manifest, offered categories and uploads) MUST be allowed to reach that partner's declared hosts even when they resolve to private network addresses. This exception MUST apply to that link's declared hosts only and MUST NOT open other private addresses. (PRD §7.2; security-sensitive, see Assumption A-11)

**Security and integrity**

- **FR-041**: Every incoming delivery MUST be verified against the link's current or recently rotated shared secret before any of its content is read or applied. Unverifiable deliveries MUST be rejected without effect. (PRD §7.3, FR-3)
- **FR-042**: A delivery MUST be rejected if its link is not active, or if its bridge is not active or is paused for that direction. (PRD §7.3)
- **FR-043**: Deliveries created before a link's removal and received within 72 hours after it MUST still be applied. No other content may cross after removal. (PRD §11; Assumption A-8)

**Administration and configuration**

- **FR-044**: The feature MUST be off by default and enabled by a single site-wide switch. (PRD §11)
- **FR-045**: Enabling the feature MUST require the category group moderation setting. If it is off, the admin MUST be asked to turn it on. (PRD §11)
- **FR-046**: Admins MUST be able to configure the maximum number of links (default 10), the upload size limit (default 25 MB, maximum 100 MB) and the backfill count (default 30). (PRD §11)
- **FR-047**: Admins MUST have an activity page per link showing deliveries in and out per day, failures with the last error, and median delivery time. (PRD §12)
- **FR-048**: Link invitation, acceptance, removal and secret rotation, and bridge proposal, acceptance, pausing and removal, MUST be recorded in the staff action log. (PRD §12)

### Key Entities

- **Community Link**: A confirmed or pending trust relationship between this site and one partner site. Attributes include partner title, partner base address, declared upload hosts, status (pending, active, removed), and a shared secret that can be rotated.
- **Link Invitation**: A single-use, 7-day code created by one admin to start a link. It is never stored in readable form after it is shown.
- **Bridge**: A pairing of one local category with one partner category on a link, with a direction, a status (proposed, active, paused, removed) and the group of partner moderators.
- **Mirrored Topic**: A topic that exists on this site as a copy of a topic on the partner site, or the origin of a copy. It keeps a reference to its origin site and origin identifier, and to the bridge that carries it.
- **Mirrored Post**: A post that is part of a mirrored topic, with its origin reference and the bridge it came through.
- **Remote Author Account**: A non-login account representing one partner person on one link. It may be superseded in attribution by a matched local user.
- **Delivery**: One change sent between the sites (a new post, an edit, a status change, a deletion, and so on), with its identifier, direction, status, attempts, last error and times. Kept for 30 days for duplicate detection and the activity page.
- **Imported Upload**: A partner-hosted file stored locally and referred to by a mirrored post.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In an active two-way bridge under normal conditions, 95% of new topics and replies appear on the other site within 30 seconds of being posted.
- **SC-002**: After a link is removed, zero new topics, replies, edits or status changes cross in either direction. Only deliveries created before the removal and received within the 72-hour grace period are applied.
- **SC-003**: For a bridged topic, both sites show the same posts in the same order, the same current text of each post, and the same open or closed state in 100% of acceptance test cases.
- **SC-004**: 100% of images and attachments in mirrored posts (within the size limit) remain viewable while the origin site is unreachable.
- **SC-005**: A person who posts from a partner site and has an active local account with the same primary email is attributed to that local account in 100% of matching cases, and to no unrelated local account in any case.
- **SC-006**: A site admin can complete linking two sites in under 5 minutes, and a bridge manager can propose and have accepted a bridge in under 5 minutes, without contacting support.
- **SC-007**: Partner-supplied rendered HTML is displayed on the receiving site in 0 cases; all mirrored content is rendered from raw text by the receiving site.
- **SC-008** (business outcome, measured at GA + 90 days): 150 sites have at least one active link; at least 30% of replies on bridged categories for the largest design partner come from the other site; "cross-post" and "mirror-category" support tickets fall by 50% from the Q3 2026 level of 88 per quarter.

## Assumptions

Open questions in the PRD (§13) and gaps in the feature description were resolved as follows. Each is a decision for this specification and can be revisited in a later clarification.

- **A-1 (Scope and rollout)**: The feature ships as an optional, off-by-default plugin. Beta and GA dates are the PRD's; GA is limited to Business and Enterprise hosted sites, with self-hosted sites getting it in the 3.7 release. Non-Discourse software, PMs, chat, whole-site mirroring, likes, reactions, poll votes and solved status, tag bridging, and multi-site rings are out of scope for v1.
- **A-2 (Users)**: Only the roles defined in the PRD exist (site admin, bridge manager, partner moderator, member, remote author). "Bridge manager" means a member of a category's moderation groups, or a site admin. Partner moderators are granted rights only through the partner-moderators group and are subject to the same limits as any category moderator.
- **A-3 (Shadow usernames)**: The dotted form `<partner-username>.<link-handle>` is used (PRD FR-14). The `@` form is rejected because it clashes with mentions. If the username is already taken on this site, a numeric suffix is added.
- **A-4 (Badge)**: The "via [partner title]" badge text is fixed in v1 and not customisable per link (PRD §13 Q1 deferred to v1.1). Its colour is the site's standard badge styling.
- **A-5 (Offered categories)**: Only categories readable by anyone on the partner site are offered, so restricted category names are not revealed. The receiving side's own permission rules still apply to anything mirrored into its categories.
- **A-6 (Backfill and closed topics)**: Backfill includes closed topics, with their closed state preserved, so that the two copies match (PRD G1). Northwind's wish for open-only backfill is deferred to v1.1 as a per-bridge option (PRD §13 Q2). The backfill count is the 30 most recent topics.
- **A-7 (Mirrored topics after moving out)**: When a mirrored topic moves outside the bridged tree on one site, its copy on the other site stays where it was last bridged, and both copies keep exchanging replies and changes. This keeps the conversation together (PRD §5.3) without inventing a category on the other site.
- **A-8 (Removal grace period)**: The PRD asks both that nothing crosses "from that moment" (G5) and that deliveries queued before removal are accepted for 72 hours (§11). This specification keeps both: deliveries authored before the removal and received within 72 hours are applied, and nothing authored after removal crosses. Owners should confirm this reading.
- **A-9 (Bridge removal notice)**: Removing a bridge gives the mirrored topics the same "shared until [date]" notice as link removal, so readers can see why replies stop. (PRD does not specify this; chosen for consistency.)
- **A-10 (Overlapping categories)**: A proposal is refused if its category tree overlaps another bridge on the same site, rather than allowing a topic to be mirrored on two bridges (PRD FR-7).
- **A-11 (Private network access and trust)**: Links may reach partner hosts that resolve to private addresses (PRD §7.2), because several design partners need it. This is scoped to hosts declared by that link and is accepted only because an admin confirmed the link. Security review must confirm that this scoping blocks other private addresses and that no other internal service is reachable through it. Trust is placed in the partner: a partner's claim that a person is a moderator, or that a person's email matches a local account, is accepted as stated, which is the basis of FR-029 and FR-032.
- **A-12 (Protocol versions)**: Both sites must support the same protocol version to link. The version is the first in the manifest (`protocol: 1` in the PRD). Future protocol versions are handled by a separate change.
- **A-13 (Matching)**: Matching uses only the primary email of active local users, not unconfirmed or secondary addresses. Matching is one-to-one per link: a local account is never matched to two partner people on the same link.
- **A-14 (Rate and volume)**: Expected inbound volume is up to 20 deliveries per second per site at the largest design partner's volume. Mirrored posts are processed in the background and are not counted against local rate limits (FR-020).
- **A-15 (Editing mirrored content locally)**: Both sides may edit mirrored content, and each edit is mirrored when the bridge direction allows. Conflicts are resolved by last applied change in origin order (FR-023). The PRD does not define a conflict policy beyond ordering, and this is the simplest rule that keeps the two copies converging.
- **A-16 (Uploads sent back)**: A locally re-hosted upload may be sent back to the partner on a later edit; the partner may keep its own copy. Each site must be able to serve its own uploads to the other, so each declares its upload hosts in its manifest (PRD §9).
- **A-17 (Sensitive data)**: Only display names, usernames, avatars, a one-way email fingerprint, moderator status and content are exchanged. Email addresses, passwords and private settings are never transmitted.
- **A-18 (Dependencies)**: The feature depends on the category group moderation setting (FR-045) and on the existing notification, badge, search, digest, flagging and review-queue behaviour of the receiving site, which it reuses rather than replaces.
