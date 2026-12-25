# Feature Specification: Community Links — bridged categories between communities

**Feature Branch**: `001-community-links` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Community Links: bridge categories between Discourse communities (v1.2, approved for build)."

## Overview

Community Links lets two Discourse communities work as neighbours. A site administrator links their community with a partner community. After that, the people who run a category can bridge it to a category on the partner's site. Topics, replies, edits and moderation actions in a bridged category then appear on both sites within seconds. Authors appear as who they are on their home community. Members keep their own site, their own account and their own notification settings.

The feature ships as an optional bundled capability that is off by default.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two communities (Priority: P1)

A site administrator on one community invites a partner community. The partner's administrator accepts the invitation, and both sides end up with an active link that the other side confirmed.

**Why this priority**: Nothing else can happen until two sites are linked. Linking is the trust boundary for the whole feature (G2).

**Independent Test**: With two test sites, create an invitation on site A, accept it on site B, confirm, and verify both sites show the link as active with the partner's title and base address.

**Acceptance Scenarios**:

1. **Given** an administrator of site A with fewer links than the configured maximum, **When** they invite a partner by base address and display name, **Then** they receive a one-time link code that is valid for 7 days and is shown only once.
2. **Given** an unused, unexpired code, **When** the administrator of site B enters it, **Then** site B shows the partner's title, logo and base address and asks for confirmation before anything is stored.
3. **Given** site B's administrator confirms, **When** the handshake completes, **Then** both sites show the link as active, and the shared secret is never displayed again.
4. **Given** a code that has already been used or has expired, **When** someone enters it, **Then** the link is refused and no link is created.
5. **Given** a user who is not a site administrator, **When** they try to invite, accept, remove or rotate a link, **Then** the action is refused.

---

### User Story 2 - Bridge a category and see one conversation in two places (Priority: P1)

A bridge manager for a category chooses an active link and a partner category, and chooses a direction. After the partner's bridge manager accepts, new topics and replies on either side appear on the other side, attributed to their authors.

**Why this priority**: This is the core value of the feature (G1). It is the minimum viable product once linking exists.

**Independent Test**: Link two sites, bridge a category two-way, post a topic on site A and reply to it on site B. Verify each post appears on the other side in the right order with the right author.

**Acceptance Scenarios**:

1. **Given** an active link and a category the user moderates, **When** the bridge manager proposes a bridge to a partner category and chooses a direction (default two-way), **Then** the proposal appears for the partner's bridge manager.
2. **Given** a pending proposal, **When** the partner's bridge manager accepts, **Then** the bridge becomes active on both sides.
3. **Given** an active two-way bridge, **When** a member posts a new topic in the bridged category on site A, **Then** the topic appears on site B within 30 seconds, attributed to that member with a "via" badge naming site A.
4. **Given** that topic, **When** a person on site B replies, **Then** the reply appears on site A in the same topic, in order, attributed to the replier, and the topic's original author receives their normal reply notification on site A.
5. **Given** an author edits their first post, **When** the edit is saved, **Then** the edit appears on the other side.
6. **Given** a bridge that was just accepted, **When** the bridge starts, **Then** the 30 most recent topics with all their posts are copied in the chosen direction(s), then new activity is mirrored live.

---

### User Story 3 - Moderation travels across the bridge (Priority: P2)

A moderator on either side closes, pins, unlists, deletes, recovers or moves a mirrored topic, and the same change takes effect on the other side. A moderator from the partner community can do this without a second account on the site where the topic lives.

**Why this priority**: Without moderation parity, bridged conversations drift and become unsafe (G4). It is essential but depends on mirroring existing.

**Independent Test**: On an active bridge, close a topic on site A and verify it is closed on site B. Have a partner moderator delete a post on site B and verify it is removed on site A.

**Acceptance Scenarios**:

1. **Given** a mirrored topic, **When** a moderator on site A closes it, **Then** it is closed on site B, and the reverse also holds.
2. **Given** a mirrored topic, **When** a moderator moves it to a category outside the bridged tree, **Then** replies keep following the topic; **When** it is moved back into the tree, **Then** it is mirrored again.
3. **Given** a partner moderator's post on the partner's side, **When** their moderator status is reported as true, **Then** they can moderate mirrored topics on this site; **When** a later update reports false, **Then** that ability is removed.
4. **Given** a flag raised on a mirrored post on site B, **When** a moderator on site A resolves it, **Then** the flag is resolved on site B as well.

---

### User Story 4 - One person, one identity (Priority: P2)

A person who is active on both communities sees their own posts as theirs on each side, with no extra sign-up. A person who is only active on the partner side appears as a read-only identity on this side, with a clear link to their partner profile.

**Why this priority**: Two accounts and two notification streams are a top pain point (G3). Matching is an important differentiator but the feature still works without it.

**Independent Test**: Use one person with the same primary email on both sites and one person with no local account. Verify the first is attributed to their local account and the second gets a separate remote identity.

**Acceptance Scenarios**:

1. **Given** a partner author whose primary email matches an active local user's primary email, **When** their post is mirrored, **Then** it is attributed to that local user, who receives the usual notifications, badges and statistics.
2. **Given** a partner author with no matching active local user, **When** their post is mirrored, **Then** it is attributed to a remote identity shown as "Member of [partner title]" with a link to their partner profile, and the same person always maps to the same remote identity on this site.
3. **Given** any mirrored post by a remote or matched author, **When** it is displayed, **Then** it shows a "via [partner title]" badge.
4. **Given** a remote identity, **When** anyone tries to log in as it, **Then** login is refused, and no email address is stored for it.

---

### User Story 5 - Unlinking stops everything immediately (Priority: P2)

Either site administrator removes the link. From that moment, nothing new crosses in either direction. Mirrored conversations remain readable with a notice that says when sharing ended.

**Why this priority**: Users must be able to end a partnership cleanly (G5), and the trust boundary depends on it.

**Independent Test**: Remove a link while a bridge is active. Verify new posts on either side stop crossing, mirrored topics remain with the notice, and the other site shows the same notice.

**Acceptance Scenarios**:

1. **Given** an active link, **When** a site administrator removes it, **Then** all its bridges stop, mirrored topics stay as they are, and they show "This conversation was shared with [partner] until [date]".
2. **Given** a link removal, **When** the partner receives the removal notice, **Then** the partner's side also stops sending and shows the same notice.
3. **Given** a link removal, **When** the partner had already queued deliveries before the removal moment, **Then** those deliveries are still accepted for 72 hours so the last replies are not lost.

---

### User Story 6 - Mirrored posts keep their images and attachments (Priority: P2)

Images and attachments in a mirrored post are copied to the receiving site, so the post still works if the partner's storage moves, goes offline or sits on a private network.

**Why this priority**: Broken attachments drive engineers back to copy-paste (G6), but the core conversation works without it.

**Independent Test**: Post a topic with an image on site A. Make site A's storage unreachable from site B after mirroring and verify the image still displays on site B.

**Acceptance Scenarios**:

1. **Given** a mirrored post with an image up to the configured size limit, **When** it is received, **Then** the image is stored locally and the post refers to the local copy.
2. **Given** an upload that cannot be fetched, **When** the post is received, **Then** the post still appears with the original link, and the failure appears on the link's activity page.
3. **Given** a partner file hosted on a host the partner did not announce, **When** a post references it, **Then** the file is not fetched.

---

### User Story 7 - Pause, remove and grow a bridge (Priority: P3)

A bridge manager can pause a bridge and resume it later, or remove it. Subcategories created later on the bridged side are shared automatically.

**Why this priority**: Important for day-to-day management, but the bridge works without it.

**Independent Test**: Pause a bridge, post on site A, verify nothing arrives on site B; resume and verify the queued posts arrive. Create a subcategory under the bridged category on site A and verify it appears under the mirrored category on site B.

**Acceptance Scenarios**:

1. **Given** an active bridge, **When** it is paused, **Then** nothing is sent or applied in either direction, and outgoing items are held for up to 7 days.
2. **Given** a paused bridge, **When** it is resumed, **Then** the held items are delivered in their original order.
3. **Given** an active bridge, **When** a subcategory is created under the bridged category, **Then** topics in it are mirrored under a subcategory of the same name on the partner side, created on first use.
4. **Given** an active bridge, **When** a bridge manager removes it, **Then** mirroring stops and the mirrored topics stay as read-only copies.

---

### Edge Cases

- **Partner unreachable**: Outgoing items are retried with increasing waits from 1 minute up to 6 hours, for up to 7 days. After that they are marked failed and shown on the activity page.
- **Out-of-order arrival**: Items for one topic are applied in the order they were queued. A reply that arrives before its parent post is held and retried, up to 10 times, 30 seconds apart. If the parent never arrives, the item is marked failed.
- **Duplicate delivery**: An item already received (same identifier, kept 30 days) is acknowledged and ignored.
- **Topic moved out of the bridged tree and replies continue**: The conversation keeps flowing wherever the topic now lives on either site.
- **Topic already on another bridge**: A topic is mirrored on at most one bridge; attempts to mirror it again are refused.
- **Rejected rich content**: Partner-supplied rendered HTML is never displayed. Content is re-rendered locally, and oneboxes are regenerated locally.
- **Whispers, hidden posts, small-action posts and PMs**: Never sent.
- **Secret rotation**: For 24 hours after rotation, items signed with the previous secret are still accepted; after that only the new secret is accepted.
- **Partner rejects with "gone"**: The bridge is marked removed on the sender side and no further items are sent for it.
- **Partner moves uploads to a new host**: Continues to work after the daily manifest refresh, without re-linking, as long as the new host is announced in the manifest.
- **Partner base address on a private network**: Reachable for this link's own requests only, without changing any site-wide setting.
- **Link limit reached**: Creating a further invitation is refused until a link is removed.
- **Email match to an inactive account**: No match is made; a remote identity is used instead.
- **Partner moderator status revoked**: Removed from the partner-moderation group on the next item from that author.
- **Mirrored post edited after an upload was imported**: The local copy of the upload is sent back to the partner on the next outbound update; both copies remain self-contained.
- **Category group moderation disabled**: The feature cannot be enabled until it is turned on; the admin is prompted to do so.

## Requirements *(mandatory)*

### Functional Requirements

**Linking**

- **FR-001**: Site administrators MUST be able to create links only up to the configured maximum (default 10).
- **FR-002**: A link code MUST be single-use, valid for 7 days, and shown only once.
- **FR-003**: Accepting a code MUST show the partner's title, logo and base address and require explicit confirmation before a link is stored.
- **FR-004**: The link list MUST show, for each link, the partner title, base address, status (pending, active or removed), number of bridges, and time of the last successful delivery in each direction.
- **FR-005**: Site administrators MUST be able to rotate a link's shared secret. Items signed with the previous secret MUST be accepted for 24 hours after rotation.
- **FR-006**: Only site administrators MUST be able to create, accept, remove or rotate links.

**Bridges**

- **FR-007**: Bridge managers (members of a category's moderation groups, and site administrators) MUST be able to propose a bridge for categories they moderate, to a category the partner offers.
- **FR-008**: Each bridge MUST have a direction of two-way (default), receive only, or send only.
- **FR-009**: A bridge MUST become active only after the partner's bridge manager accepts.
- **FR-010**: A bridge MUST cover its category and all its subcategories, including those created later. Matching subcategories MUST be created on the partner side on first use.
- **FR-011**: Bridge managers MUST be able to pause a bridge (nothing is sent or applied; outgoing items are held up to 7 days) and resume it, and to remove it.
- **FR-012**: A topic MUST be mirrored on at most one bridge.
- **FR-013**: On activation, the 30 most recent topics with all their posts MUST be copied in the bridge's direction(s), including both open and closed topics. The count is configurable, and 0 disables the copy.

**Mirroring**

- **FR-014**: In a bridge's direction(s), the following MUST be mirrored: new topics, replies, edits (title, content, category within the bridged tree, tags), status changes (closed, pinned, unlisted, archived), deletions and recoveries of posts, and moves of topics into and out of the bridged tree.
- **FR-015**: Whispers, hidden posts, small-action posts and private messages MUST never be sent.
- **FR-016**: Mirrored content MUST appear in normal topic lists, search, digests and notifications on the receiving site.
- **FR-017**: Mirrored content MUST NOT be subject to the receiving site's local posting restrictions (trust levels, rate limits, slow mode, approval queue, minimum length, new-user link limits). Remote authors MUST NOT become members of any local group; their ability to post comes only from the bridge.
- **FR-018**: Replies MUST follow their topic wherever it now lives on either site, so a move never splits a conversation.
- **FR-019**: Partner-supplied rendered HTML MUST never be displayed. Content MUST be rendered locally.
- **FR-020**: Items for one topic MUST be applied in the order they were queued. Items that arrive before their parent MUST be retried for up to 10 attempts, 30 seconds apart, and then marked failed.
- **FR-021**: Items MUST be identified uniquely; a repeated item MUST be acknowledged and ignored for 30 days.
- **FR-022**: Outgoing items that fail MUST be retried with increasing waits from 1 minute to 6 hours, for up to 7 days. A partner response of "gone" MUST mark the bridge removed on the sender side.

**Identity**

- **FR-023**: Each remote author MUST have one remote identity per (link, remote user). Its username MUST be `<partner-username>.<link-handle>`, it MUST show the partner display name and avatar, it MUST NOT have an email address, and it MUST NOT be able to log in.
- **FR-024**: The remote identity's profile MUST state "Member of [partner title]" and link to the partner profile.
- **FR-025**: When a mirrored post's author matches an active local user by primary email, the post MUST be attributed to that local user, who receives the usual notifications, badges and statistics. Email addresses MUST NOT be exchanged; only a one-way fingerprint of the lowercased primary email is compared.
- **FR-026**: The fingerprint MUST be kept current when a user's primary email changes.
- **FR-027**: Mirrored posts by remote or matched authors MUST show a "via [partner title]" badge.

**Moderation**

- **FR-028**: Each bridge MUST have a staff-only moderation group for its category, with no owners.
- **FR-029**: Membership of that group MUST follow the partner: an author whose partner moderator status is true MUST be added; a later update reporting false MUST remove them.
- **FR-030**: Moderation actions on mirrored topics and posts (close, pin, unlist, delete, recover, move within the bridged tree) MUST be mirrored to the other side.
- **FR-031**: A flag on a mirrored post MUST create a review item on both sites. Resolving it on one side MUST resolve it on the other.

**Media**

- **FR-032**: Images and attachments in mirrored posts up to the configured size limit (default 25 MB, maximum 100 MB) MUST be stored locally, and the post MUST refer to the local copy.
- **FR-033**: Files MUST be fetched only from the partner's base address and the upload hosts the partner announces. Plain HTTP is permitted only for those hosts.
- **FR-034**: Redirects MUST be followed up to 3 times, each target MUST be checked against the same allowance, and downloads MUST have a size cap and a 30-second read timeout.
- **FR-035**: A failed upload MUST leave the original link in place and record the error on the activity page.
- **FR-036**: The partner's base address and announced upload hosts MUST be reachable from this site even when they resolve to private network addresses, scoped to that link only. No other address may be reached on this basis.
- **FR-037**: A partner's upload hosts MUST be refreshed daily from its announcement, so a move to a new host needs no re-linking.

**Unlinking**

- **FR-038**: Removing a link MUST immediately stop all its bridges in both directions, and mirrored topics MUST remain as read-only copies with a notice naming the partner and the end date.
- **FR-039**: The removing side MUST notify the partner, and the partner MUST show the same notice.
- **FR-040**: Items the partner queued before the removal moment MUST still be accepted for 72 hours after removal. This is the only exception to FR-038 and applies only to inbound items.

**Administration, configuration and logging**

- **FR-041**: The feature MUST be off by default and controlled by a master setting.
- **FR-042**: The feature MUST NOT be enabled unless category group moderation is enabled. The admin MUST be prompted to turn it on if it is off.
- **FR-043**: Settings MUST include: master switch (off), maximum links (10), upload size limit in MB (25, max 100), and backfill topic count (30, 0 disables).
- **FR-044**: The following actions MUST be recorded in the staff action log: link invited, accepted, removed, secret rotated; bridge proposed, accepted, paused, removed.
- **FR-045**: The link activity page MUST show, per link: deliveries in and out per day, failures with their last error, and median delivery latency.

### Key Entities

- **Link**: A pairing with one partner community. Holds the partner's identity and base address, its announced upload hosts, a short handle used in remote usernames, the shared secret (current and previous), and a status (pending, active, removed).
- **Bridge**: A category on this site paired with a category on the partner site, with a direction and status (proposed, active, paused, removed). Owns the moderation group for that category.
- **Mirrored Topic**: A topic that lives on one site and is kept in step with a copy on the other. Records which site it originated on and which bridge carries it.
- **Mirrored Post**: A post belonging to a mirrored topic, recording its origin.
- **Remote Identity**: A local, non-login account representing one partner user on this site. One per (link, partner user).
- **Delivery Record**: A log entry for an item sent or received, with its identifier, direction, status, attempts, last error and timing. Kept 30 days.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In normal operation, 95% of new topics in a bridged category appear on the other site within 30 seconds.
- **SC-002**: In a test where the partner is unreachable for 24 hours, 100% of posts, edits and status changes sent during the outage appear on the other site, in their original order, once it recovers.
- **SC-003**: After a link is removed, no new posts, edits or status changes cross in the outbound direction. Inbound items queued before removal are accepted only within the 72-hour window.
- **SC-004**: A person active on both sites who has the same primary email on both sites can post and reply with their own identity on both sites without creating a second account.
- **SC-005**: A moderator's close, pin, delete or flag-resolve action on a mirrored topic is visible on the other site within 30 seconds in 95% of cases.
- **SC-006**: A mirrored image still displays after the partner's original storage is made unreachable.
- **SC-007**: Site administrators can link two sites in under 5 minutes, excluding the time a partner takes to send the code.
- **SC-008**: Bridge managers can propose and activate a bridge in under 3 minutes, once both sides are linked.
- **SC-009**: Within 90 days of general availability, 150 sites have at least one active link, and the number of "cross-post" support tickets falls by 50% from the Q3 2026 baseline.

## Assumptions

Decisions made where the PRD left choices open or where the request had no interviewee available. Each is a recorded assumption, not an open question.

- **Badge customisation (PRD §13.1)**: Not in v1. The "via [partner title]" badge uses the partner's title and no per-link colour or short name. Revisit in v1.1.
- **Backfill of closed topics (PRD §13.2)**: The backfill includes both open and closed topics, so that the open or closed state matches on both sides (G1). Northwind's request for open-only backfill is deferred; a per-bridge option is a possible v1.1 change.
- **Remote username form (PRD §13.3)**: `<partner-username>.<link-handle>` (for example `maya.nwc`), as FR-023 specifies. The `@` form is rejected because it clashes with mentions.
- **Partner-side topic counts on category lists (PRD §13.4)**: Out of scope for v1.
- **Unlink versus in-flight items (PRD G5 vs §11)**: PRD G5 says nothing crosses after unlinking, while §11 allows items queued before removal to be accepted for 72 hours. This spec treats the 72-hour window as the only exception, limited to inbound items queued before the removal moment (FR-040). The outbound stop is immediate. **This conflict should be confirmed with the PM.**
- **Retry exhaustion**: After 7 days of failed delivery, an item is marked failed and shown on the activity page. It is not retried further.
- **Backfill source order**: The 30 most recent topics are chosen by recent activity, and each is copied with its full post history.
- **Email matching privacy risk**: The fingerprint in FR-025 lets a partner check whether a given email address has an active local account by observing attribution. This is accepted for v1 because the partner is a bridge-approved community, but it should be reviewed by the hosting and infrastructure reviewer before beta. Mitigations to consider in planning: rate limiting matches, or restricting matching to users who have opted in.
- **Private-network reachability risk**: FR-036 lets fetches reach private addresses for a link's own hosts. This is a deliberate exception to the default outbound restrictions and must be limited to the hosts the link declares. The hosting and infrastructure reviewer should confirm it before beta.
- **Plain HTTP uploads**: Allowed only from the partner's own declared hosts (FR-033), because some partners sit behind VPNs with internal plain-HTTP storage.
- **Rendering**: Content is always re-cooked locally, so partner HTML is never trusted (FR-019).
- **Ordering scope**: Ordering is guaranteed per topic only; no ordering across topics is promised.
- **Bridge direction changes**: Changing direction is done by pausing and re-proposing, not by editing the active bridge in place. This is a simplification the PRD does not address.
- **Partner rollout**: Beta targets Northwind, OpenGrid and Castell on hosted sites, with Northwind's employee site self-hosted on its private network. General availability is for Business and Enterprise plans, with self-hosters on the 3.7 release.
- **Expected volume**: Inbound traffic is up to 20 items per second per site at Northwind's volume. Inbound processing runs at low priority.
- **Fixed external contracts**: The link manifest, the signed delivery format, the item identifiers and the topic and post references (always expressed in the origin site's identifiers) are fixed by the PRD §7 and are not redesigned here.
- **Dependencies**: Requires category group moderation, the existing post, revision, deletion and status-change behaviour, the existing staff action log, and the existing upload and notification systems.
- **Out of scope (v1)**: Non-Discourse platforms, PMs, chat, whole-site mirroring, likes, reactions, poll votes, solved status, account merging, and linking more than two sites in a ring.
