# Feature Specification: Community Links — bridge categories between Discourse communities

**Feature Branch**: `001-community-links`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Community Links (PRD v1.2): let two Discourse sites be linked by their admins, after which category owners can bridge a category to a category on the partner site so topics, replies, edits and moderation show up on both sites within seconds. Ships as a bundled plugin, off by default."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two sites (Priority: P1)

A site admin on community A invites a partner community by entering its address and a display name, and receives a one-time link code. The admin sends the code to the partner's admin out of band. The partner admin pastes the code, reviews the title, logo and address of the inviting site, and confirms. Both sites now show an active link.

**Why this priority**: Nothing else works without a link. It is also the explicit consent step between the two organisations (G2).

**Independent Test**: With two test sites, create an invitation on one, accept it on the other, and confirm both link lists show the partner as active.

**Acceptance Scenarios**:

1. **Given** the feature is enabled on both sites, **When** Admin A creates an invitation, **Then** a code is shown exactly once, is valid for 7 days, and the link appears as pending.
2. **Given** a valid code, **When** Admin B enters it, **Then** Admin B sees the partner's title, logo and address and must confirm before anything is stored; after confirming, both sides show the link as active.
3. **Given** a code that was already used, has expired, or is wrong, **When** Admin B tries to accept it, **Then** acceptance is refused with a clear message and no link is created.
4. **Given** a site already at its maximum number of links, **When** an admin invites or accepts another, **Then** the action is refused with a message naming the limit.
5. **Given** a partner address that resolves to a private network, **When** an admin invites or accepts, **Then** the admin is told explicitly that the partner is on a private network and must confirm that this is intended before the link can proceed (see FR-012).
6. **Given** an active link, **When** an admin views the link list, **Then** each link shows partner title, address, status, number of bridges, and the time of the last successful delivery in each direction.

---

### User Story 2 - Bridge a category and see it fill with history (Priority: P1)

A bridge manager (a member of one of the category's moderation groups, or a site admin) opens the category's settings, picks an active link, picks one of the partner's offered categories, and chooses a direction (two-way by default, receive only, or send only). The partner's bridge manager for the chosen category sees the proposal and accepts it. On acceptance, each side backfills its most recent topics, in the chosen direction(s), and then mirrors new activity live.

**Why this priority**: Bridging is the unit of sharing. Without it, links do nothing.

**Independent Test**: With an active link, propose a bridge from one site, accept it on the other, and verify the latest topics (with all their posts) appear on the receiving side(s) and a new topic then appears within seconds.

**Acceptance Scenarios**:

1. **Given** an active link, **When** a bridge manager of category X proposes a bridge, **Then** the proposal shows on the partner category's settings page for that category's managers and no content crosses yet.
2. **Given** a proposal, **When** the partner's bridge manager accepts it, **Then** the bridge becomes active and each side backfills its 30 most recent topics (configurable; 0 disables) with all their posts, only in the direction(s) chosen.
3. **Given** a bridge with direction "send only" on our side, **When** the partner posts in its category, **Then** nothing is applied on our site.
4. **Given** a category with subcategories, **When** the bridge is active, **Then** topics in those subcategories are mirrored into matching subcategories on the partner, which are created on first use, including subcategories created after the bridge was set up.
5. **Given** a user who is not a bridge manager of the category, **When** they open its settings, **Then** they cannot propose, accept, pause or remove bridges.
6. **Given** a topic already mirrored on one bridge, **When** another bridge would also cover it, **Then** the topic stays on its original bridge only.

---

### User Story 3 - One conversation in two places (Priority: P1)

Members post, reply, edit, close, move and delete in a bridged category on their own site, with their own account and notification settings. The same changes appear on the partner site within seconds, with authors shown as who they are on their home community and a small "via <partner>" marker. Replies on either site land in the same topic, even after the topic is moved to another category on either site.

**Why this priority**: This is the feature's core value (G1).

**Independent Test**: On a two-way bridge, create a topic on A, reply on B, edit on A, close on B, move on A, reply on B again, and verify both sites show identical posts in identical order with identical status.

**Acceptance Scenarios**:

1. **Given** an active two-way bridge, **When** Maya posts a topic on A, **Then** within seconds it appears on B attributed to Maya with a "via A" marker.
2. **Given** that mirrored topic, **When** Arjun replies on B, **Then** the reply appears in the same topic on A attributed to Arjun, and Maya receives her usual reply notification.
3. **Given** a mirrored post, **When** its author edits title, text, tags or category within the bridged tree, **Then** the edit appears on the other site.
4. **Given** a mirrored topic that is moved to another category (inside or outside the bridged tree) on either site, **When** anyone replies on either site, **Then** the reply joins the same topic on both sites and the conversation is not split.
5. **Given** a topic status change (closed, pinned, unlisted, archived) or a post deletion or recovery, **When** it happens on one side, **Then** the other side reflects it.
6. **Given** whispers, hidden posts, small-action posts, or private messages, **When** they occur in or near a bridged category, **Then** they are never sent.
7. **Given** a post with images or attachments, **When** it is mirrored, **Then** the receiving site downloads the files, stores them locally, and the post displays them from the receiving site. If the partner later disappears, the files still display.
8. **Given** a mirrored post received from the partner, **When** it is stored, **Then** the receiving site renders it from the raw text with its own rendering rules and never uses any partner-supplied rendered HTML.
9. **Given** a post received from the partner, **When** it is applied locally, **Then** it is not sent back to the partner as a new change (no echo loops).
10. **Given** the partner is unreachable, **When** changes are made locally, **Then** they are retried with growing delays for up to 7 days and then dropped with the failure recorded.

---

### User Story 4 - People keep one identity per site (Priority: P2)

Remote authors without a local account appear as clearly labelled "shadow" members (for example `maya.nwc`) with their partner display name and avatar, who cannot log in and have no email. A person who has an account on both sites is recognised via a privacy-preserving email match (when enabled for the link) and their mirrored posts appear under their own local account, with the normal notifications, badges and statistics.

**Why this priority**: It removes the "two accounts" pain, but the core flow works with shadow users alone.

**Independent Test**: Mirror a post from a partner author with no local account (a shadow user is created and reused for later posts), then mirror a post from a partner author whose confirmed email matches a local member (the post is authored by that member).

**Acceptance Scenarios**:

1. **Given** a delivery from an unknown remote author, **When** applied, **Then** exactly one shadow member exists per (link, remote user), named `<partner-username>.<link-handle>`, with a profile card reading "Member of <partner>" and a link to the partner profile.
2. **Given** a shadow member, **When** someone tries to log in as them, reset their password, or message them privately, **Then** it is not possible.
3. **Given** matching is enabled for the link and the author's confirmed email hash matches a local active, non-staff member with a confirmed email, **When** the post is applied, **Then** it is authored by that member and a "via <partner>" marker is shown.
4. **Given** the matched local account is staff, suspended, silenced, or inactive, **When** a post would match, **Then** a shadow member is used instead.
5. **Given** a username that collides with an existing or reserved local username, **When** the shadow member is created, **Then** a unique, valid username is still produced deterministically and reused for that remote user afterwards.

---

### User Story 5 - Moderation travels (Priority: P2)

Moderators on either side can keep mirrored conversations clean. Closing, pinning, unlisting, deleting, recovering and moving (within the bridged tree) a mirrored topic or post on one site is reflected on the other. Moderators of the partner side act on our site through a staff-only "partner moderators" group tied to the bridge, without needing a second account. Flags raised on mirrored posts create a review item on both sites; resolving one resolves the other.

**Why this priority**: It prevents drift (G4) but depends on mirroring.

**Independent Test**: With a two-way bridge, make a partner moderator author a post (flagged as moderator), then act on a mirrored topic from our site as that shadow member; flag a mirrored post on one side and resolve it on the other.

**Acceptance Scenarios**:

1. **Given** a new bridge, **When** it is created, **Then** a staff-only group with no owners is created and made a moderation group of the bridged category.
2. **Given** a mirrored post whose author is marked as a partner-side moderator, **When** applied, **Then** that author's local account joins the group; when a later post marks them as not a moderator, they leave it.
3. **Given** a partner moderator in the group, **When** they act on a mirrored topic on our site, **Then** they can do exactly what category group moderation allows and the action is mirrored back.
4. **Given** a flag on a mirrored post, **When** raised on either site, **Then** a review item exists on both sites; resolving on one resolves it on the other, and the reporter's identity is not shared across sites.
5. **Given** a bridge or link is removed, **When** removal completes, **Then** the group's members and its moderation role on the category are removed.

---

### User Story 6 - Pause, remove and unlink with immediate effect (Priority: P2)

Bridge managers can pause and resume a bridge or remove it. Either site's admin can remove the link. From that moment nothing crosses in either direction. Existing mirrored topics remain, are read-only for remote authors, and show a notice such as "This conversation was shared with <partner> until 3 Mar 2027". The other side is told with a signed notice and shows the same message.

**Why this priority**: Control and exit are central to trust (G2, G5), but secondary to getting content flowing.

**Independent Test**: Remove a link on one side; verify sends stop, further deliveries from the partner are rejected, the notice appears on both sides, and existing topics stay readable.

**Acceptance Scenarios**:

1. **Given** a paused bridge, **When** content changes locally, **Then** nothing is sent; changes are held for up to 7 days and sent on resume, and anything older is dropped.
2. **Given** a paused bridge, **When** the partner sends changes, **Then** nothing is applied and the partner keeps retrying within its own window.
3. **Given** a removed link, **When** any delivery arrives afterwards, regardless of when the partner claims it was queued, **Then** it is rejected and not applied.
4. **Given** a link removed on one side, **When** the other side is notified, **Then** its bridges stop, outstanding sends are cancelled, and the notice appears.
5. **Given** a partner that reports a bridge as gone, **When** we send to it, **Then** our side marks that bridge removed and stops retrying.

---

### User Story 7 - Secret rotation and activity monitoring (Priority: P3)

Site admins can rotate a link's shared secret, with the previous secret still accepted for 24 hours. An Activity page shows per link deliveries in and out per day, failures with their last error, and median delivery latency. Link and bridge administrative actions appear in the staff action log.

**Why this priority**: Operational hygiene; valuable but not needed for the first working bridge.

**Independent Test**: Rotate a secret and verify deliveries signed with the old secret succeed for 24 hours and fail afterwards; verify each admin action produces a log entry.

**Acceptance Scenarios**:

1. **Given** a rotation, **When** a delivery signed with the previous secret arrives within 24 hours, **Then** it is accepted; after 24 hours it is rejected.
2. **Given** failed deliveries, **When** an admin opens Activity, **Then** failures list their last error.
3. **Given** any of link invited/accepted/removed, secret rotated, bridge proposed/accepted/paused/removed, **When** it happens, **Then** a staff action log entry is recorded.

---

### Edge Cases

- **Forged or tampered deliveries**: unsigned, wrongly signed, replayed (duplicate delivery id within 30 days), or for an unknown or inactive link or bridge are rejected and never applied.
- **Partner targets content outside the bridge**: a delivery that names a topic or post not mirrored on that specific bridge — for example a local topic id in an unbridged or restricted category — is rejected. A partner can only affect topics mirrored on that bridge.
- **Partner changes content it did not originate**: edits are accepted only from the origin site of a post; deletion and status changes are accepted from the origin site or from a recognised partner moderator.
- **Parent post not yet arrived**: the delivery is retried (up to 10 times, 30 seconds apart) and then recorded as failed. Deliveries for one topic are applied in the order they were queued.
- **Category or subcategory becomes restricted** after bridging: it stops being mirrored (bridge or subtree paused) and managers are told.
- **Subcategory with restricted read access** under a bridged category is never mirrored.
- **Category deleted** on either side: the bridge is removed.
- **Upload fails** (unreachable, too large, forbidden file type, host not approved): the original URL stays in the post and the error is recorded on the delivery; the post itself is still applied.
- **Mentions**: partner posts may mention individual local members, but mentions of groups from remote authors do not notify the group.
- **Two links to the same partner**: not allowed (one link per partner site).
- **Partner moved storage or CDN**: refreshed daily, but newly announced private-network hosts need admin approval (see FR-012).
- **Plugin disabled** while links exist: nothing is sent or applied; data is kept.
- **Category group moderation disabled** later: the bridge group stops conferring rights and admins are warned.
- **Mirrored post later edited locally by a partner moderator on our site**: the edit is sent to the origin as a moderator action, with files referenced in a form the partner can fetch.

## Requirements *(mandatory)*

### Functional Requirements

**Enablement**

- **FR-001**: The feature MUST ship disabled by default, behind a master setting. Enabling it MUST require category group moderation to be on; admins are prompted to turn it on.
- **FR-002**: Admins MUST be able to configure: maximum number of links (default 10), maximum upload size in MB (default 25, max 100), and number of topics to backfill (default 30; 0 disables backfill).

**Linking**

- **FR-003**: Site admins MUST be able to create a link invitation up to the configured maximum. A code is single-use, valid 7 days, and shown only once.
- **FR-004**: The accepting admin MUST be shown the inviting site's title, logo and address and confirm before the link is stored. Links MUST exist only between Discourse sites running this feature.
- **FR-005**: The shared link secret MUST be derived during the handshake and never be displayed or retrievable afterwards.
- **FR-006**: The link list MUST show partner title, address, status (pending, active, removed), bridge count and last successful delivery in each direction.
- **FR-007**: Site admins MUST be able to rotate a link's secret; the previous secret MUST remain valid for 24 hours only.
- **FR-008**: Each link MUST have a short handle (used in shadow usernames) that is unique on the site.

**Bridges**

- **FR-009**: Bridge managers (members of a category's moderation groups, and site admins) MUST be able to propose, accept, pause, resume and remove bridges for categories they moderate, and choose the direction (two-way default, receive only, send only). A bridge is active only after both sides accept.
- **FR-010**: The partner's offered categories MUST be limited to categories without group-restricted read access. Categories with group-restricted read access MUST NOT be offered or proposable in this version. If a bridged category later becomes restricted, its bridge MUST pause automatically and managers MUST be notified.
- **FR-011**: A bridge MUST cover the category and its subcategories, including ones created later, with the partner creating matching subcategories on first use. Subcategories whose read access is restricted MUST be excluded. Each topic MUST belong to at most one bridge.
- **FR-012**: Fetches that the link makes to the partner (manifest, offered categories, uploads, avatars) MUST be allowed to reach private-network addresses only for hosts an admin has explicitly approved for that link, with the approval shown at link time and recorded in the staff action log. Hosts the partner announces later MUST NOT become reachable on private addresses without a new admin approval. Redirects MUST be re-validated against the same rule. This MUST NOT change any site-wide setting.
- **FR-013**: On acceptance, each side MUST backfill the most recent topics (count per FR-002) in the chosen direction(s), including closed topics, then mirror live.

**Mirroring**

- **FR-014**: In the bridge's direction(s), the following MUST be mirrored: new topics, replies, edits (title, text, tags, category within the bridged tree), topic status changes (closed, pinned, unlisted, archived), post deletion and recovery, and topic moves out of and back into the bridged tree.
- **FR-015**: Whispers, hidden posts, small-action posts and private messages MUST never be sent.
- **FR-016**: Mirrored posts MUST be created as their resolved author and appear in topic lists, search, digests and notifications on the receiving site like any other post.
- **FR-017**: Mirrored posts MUST bypass only these local posting rules: trust-level limits, rate limits, slow mode, approval queue, minimum length, and new-user link limits. All other protections MUST still apply, including upload file-type and size rules and the silenced/suspended status of matched users. Remote authors MUST NOT belong to any local group because of the bridge, apart from the partner moderators group where applicable.
- **FR-018**: Replies MUST join the one shared topic, wherever it now lives on either site, so moving a topic never splits it. Both sites MUST refer to a topic by its originating site and id.
- **FR-019**: Rendered HTML from the partner MUST never be accepted; posts MUST be rendered locally from raw text, including link previews.
- **FR-020**: A change applied from the partner MUST NOT be sent back to the partner as a new change.
- **FR-021**: A delivery MUST only affect topics and posts that are mirrored on the bridge it names. Edits MUST be accepted only from a post's origin site; deletion and status changes only from the origin site or a recognised partner moderator.
- **FR-022**: Mentions of local groups in mirrored posts from remote authors MUST NOT notify those groups.

**Delivery**

- **FR-023**: Changes MUST be delivered automatically, in order per topic, authenticated with a signature that the receiver verifies with a constant-time comparison, rejected when unsigned or wrong, deduplicated by delivery id for 30 days, and acknowledged before processing.
- **FR-024**: Failed sends MUST be retried with growing delays (1 minute up to 6 hours) for up to 7 days. A "gone" reply from the partner MUST mark the bridge removed locally.
- **FR-025**: Each site MUST publish a public, short-lived-cached description of itself (title, address, logo, upload hosts, offered categories) and refresh each active partner's description daily.
- **FR-026**: Mirrored changes SHOULD be visible on the other site within 30 seconds for 95% of changes when both sites are reachable.

**Identity**

- **FR-027**: Each remote author without a match MUST get exactly one shadow member per (link, remote user), named `<partner-username>.<link-handle>`, with the partner display name and avatar, no email, no login, shown as "Member of <partner>" with a link to their partner profile. The separator is a dot.
- **FR-028**: Matching to existing accounts MUST be a per-link admin setting (off until enabled). When enabled, a mirrored post MUST be created as the local member whose confirmed primary email's lowercase SHA-256 equals the confirmed author email hash supplied by the partner. Staff, suspended, silenced, inactive or unconfirmed accounts MUST NOT be matched.
- **FR-029**: Neither site MUST ever send email addresses. Shadow members MUST NOT receive email.
- **FR-030**: Remote authors and matched members MUST show a small "via <partner>" marker on mirrored posts.

**Moderation**

- **FR-031**: Each bridge MUST have a staff-only group with no owners, named `<category-slug>-partner-mods`, which is a moderation group of the bridged category.
- **FR-032**: The group's membership MUST follow partner-side moderator status asserted on the author block of mirrored posts (add on true, remove on later false), MUST NOT include staff accounts, and MUST be emptied when the bridge or link is removed.
- **FR-033**: Moderation actions (close, pin, unlist, delete, recover, move within the bridged tree) MUST be mirrored.
- **FR-034**: Flags on mirrored posts MUST create review items on both sites, and resolving one MUST resolve the other. The reporter's identity MUST NOT be shared.

**Media**

- **FR-035**: Files in mirrored posts MUST be downloaded, stored locally, and the text rewritten to point at the local copy, up to the configured size. Downloads are allowed only from the partner's address and the upload hosts it announces, over http or https, following at most 3 redirects with a 30-second read timeout.
- **FR-036**: On download failure the original reference MUST remain and the error be recorded on the delivery.
- **FR-037**: Files sent outbound MUST be retrievable by the partner without making private or secure files publicly accessible.

**Unlinking and logging**

- **FR-038**: Removing a link MUST immediately stop all sending and applying in both directions, mark all its bridges removed, notify the partner with a signed notice, and show on retained mirrored topics a "shared with <partner> until <date>" notice. Retained topics MUST be read-only for remote authors.
- **FR-039**: After a link or bridge is removed, any later delivery MUST be rejected, regardless of timestamps it claims.
- **FR-040**: Pausing a bridge MUST stop sending and applying; local changes are held for up to 7 days.
- **FR-041**: Admin actions on links and bridges (invite, accept, remove, rotate, propose, accept, pause, remove, approve private host) MUST be recorded in the staff action log.
- **FR-042**: An Activity page MUST show, per link, daily deliveries in and out, failures with their last error, and median delivery latency; delivery records are kept 30 days.
- **FR-043**: The system MUST handle at least 20 inbound deliveries per second per site, with application of deliveries running as low-priority background work.

### Key Entities

- **Link**: An agreement between this site and one partner site. Has partner identity, address, approved hosts, handle, shared secret (never shown), status, matching setting, and removal date.
- **Bridge**: A pairing of a local category with a partner category on a link. Has direction, status (proposed, active, paused, removed), the partner moderators group, and who proposed/accepted.
- **Mirrored topic / mirrored post**: Records tying a local topic or post to its origin site and origin id, and to the bridge it belongs to.
- **Remote user**: Mapping from (link, partner user id) to a shadow or matched local member.
- **Delivery**: One change sent or received, with direction, event, status, attempts, last error, and timestamps.
- **Partner moderators group**: Staff-only group per bridge representing partner-side moderators.
- **Link description**: The public self-description a site publishes so partners can link, bridge and fetch files.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin pair can link two sites in under 10 minutes without engineering help.
- **SC-002**: A category manager can propose, and the partner manager accept, a bridge in under 5 minutes each.
- **SC-003**: 95% of changes on a bridged category are visible on the partner site within 30 seconds when both are reachable.
- **SC-004**: In a two-way bridge, a topic and all its replies show the same posts, order, edits and open/closed state on both sites in 100% of tested scenarios, including after moves.
- **SC-005**: 100% of images and attachments within the size and file-type limits remain viewable on the receiving site after the partner is made unreachable.
- **SC-006**: After a link is removed, 0 changes cross in either direction, verified from the moment of removal.
- **SC-007**: 0 deliveries with a bad, missing, or expired signature, or targeting content outside their bridge, are applied.
- **SC-008**: A receiving site sustains 20 inbound deliveries per second without delaying interactive use of the site.
- **SC-009**: Of mirrored posts by people with accounts on both sites and matching enabled, at least 95% are attributed to their own local account.
- **SC-010**: By 90 days after general availability: 150 sites have an active link, "cross-post" support tickets are down 50%, and the design partner Northwind reports at least 30% of replies in bridged categories coming from the other site.

## Assumptions

- Version 1 covers Discourse-to-Discourse only, categories only (not PMs, chat or whole sites), two sites per link, and does not mirror likes, reactions, poll votes or solved status. User deletions and profile changes are not mirrored.
- Both sites run this feature and share one protocol version. Delivery format and endpoints are design matters for the plan.
- **Decisions on PRD conflicts and gaps** (made without stakeholder input):
  - **Unlinking vs. grace period**: The PRD both says nothing crosses after unlinking (G5) and that deliveries queued before removal are accepted for 72 hours. Because the queued time is claimed by the sender and cannot be trusted, G5 wins and no deliveries are accepted after removal.
  - **Private-network hosts**: The PRD makes every host the partner announces reachable on private addresses. That would let a partner point the site at its own internal services. This spec requires explicit admin approval per link and per newly announced private host (FR-012).
  - **Scope of a delivery**: The PRD resolves "our topic with that id" without checking the bridge. This spec restricts deliveries to topics mirrored on the named bridge (FR-021).
  - **Email-hash matching**: The PRD matches anyone whose email hash a partner claims. This spec makes it per-link opt-in, requires confirmed emails on both sides, and never matches staff or restricted accounts, to prevent impersonation and probing for accounts (FR-028).
  - **Partner moderators**: Staff accounts are excluded from group sync and membership is cleared on removal (FR-032), so partner claims cannot raise anyone's privileges beyond category moderation.
  - **Restricted categories**: Group-restricted categories and subcategories are not bridged in v1, so private content is never exposed to a different audience on the partner (FR-010, FR-011).
  - **Echo prevention**: Changes applied from the partner are not re-sent. The PRD's remark about re-sending imported uploads applies only to genuinely local edits (FR-020).
  - **Flags**: Review items are shared; reporter identity is not (FR-034).
  - **Group mentions**: Remote authors cannot notify local groups (FR-022).
- **Open questions from the PRD, resolved**: the "via <partner>" marker is not customisable in v1; backfill includes closed topics (to preserve identical state); shadow usernames use a dot separator; no mirrored-topic counts are added to category lists in v1.
- A "partner moderator" can act on our site only through the group's category moderation rights; this spec adds nothing beyond them.
- The local posting-rule exemptions in FR-017 apply to mirrored posts only, never to local members posting locally.
- Hosted sites use Business/Enterprise availability at GA; self-hosters receive it in the 3.7 release. Beta is 8 Feb 2027 and GA is 22 Mar 2027.
- Admin and category-settings interfaces follow the existing admin and category-settings patterns; interface wording follows sentence case and is translatable.
