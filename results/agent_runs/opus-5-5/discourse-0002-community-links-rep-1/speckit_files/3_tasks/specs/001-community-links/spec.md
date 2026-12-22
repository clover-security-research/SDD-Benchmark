# Feature Specification: Community Links — bridge categories between Discourse communities

**Feature Branch**: `001-community-links`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document 'PRD — Community Links: bridge categories between Discourse communities' (v1.2, approved for build; beta 8 Feb 2027, GA 22 Mar 2027; ships as a bundled plugin, off by default). Full PRD text was supplied with the /speckit-specify invocation."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two communities (Priority: P1)

A site admin invites a partner community by entering the partner's address and a display name, and receives a one-time link code. They pass the code to the partner's admin out of band. The partner admin pastes the code, reviews the inviting community's title, logo and address, and confirms. Both sites now show the link as active. Either admin can later see the link's status, its bridges and its delivery health, rotate its shared secret, or remove it.

**Why this priority**: Nothing else in the feature can happen without an established, trusted link between two sites (G2). On its own it delivers a verified, auditable relationship between two communities.

**Independent Test**: With two test sites, invite from site A, accept on site B, and confirm both list the link as active with matching partner details; confirm an expired, reused or tampered code is rejected; confirm a non-admin cannot reach any of these screens.

**Acceptance Scenarios**:

1. **Given** an admin on site A with fewer than the allowed maximum of links, **When** they invite a partner by address and display name, **Then** a link code is shown exactly once, a pending link appears in the list, and the action is recorded in the staff action log.
2. **Given** a valid, unused code less than 7 days old, **When** the admin on site B pastes it, **Then** site B shows site A's title, logo and address for confirmation before anything is stored.
3. **Given** the site B admin confirms, **When** the handshake completes, **Then** both sites show the link as active, each holds the same newly generated shared secret, and neither ever displays that secret.
4. **Given** a code that is expired, already used, or altered, **When** it is pasted, **Then** the link is refused with a clear message and no link is stored on either side.
5. **Given** an active link, **When** an admin rotates its secret, **Then** messages signed with the previous secret are still accepted for 24 hours and rejected afterwards.
6. **Given** a non-admin user (including category moderators), **When** they try to view, create, rotate or remove links, **Then** they are denied.

---

### User Story 2 - Bridge a category and mirror new conversations (Priority: P1)

A bridge manager opens a category's Community links settings, chooses an active link, picks one of the partner's offered categories and a direction (two-way, receive only, send only). The partner's bridge manager sees the proposal and accepts. From then on, new topics and replies in the bridged category (and its subcategories) appear on the other site within seconds, attributed to their authors with a "via <partner>" badge, and replies on either side land in the same conversation. Recent topics are backfilled when the bridge starts.

**Why this priority**: This is the core value (G1, G2): one conversation in two places, replacing manual cross-posting.

**Independent Test**: With an active link, propose and accept a two-way bridge, create a topic on site A and a reply on site B, and verify both sites show the same posts in the same order with correct attribution and badges.

**Acceptance Scenarios**:

1. **Given** an active link that the admin has opened to bridge managers, **When** a moderator of category C proposes a bridge to a partner-offered category, **Then** the proposal appears on the partner's matching category settings and nothing is mirrored until the partner accepts.
2. **Given** an accepted two-way bridge, **When** a member creates a topic in the bridged category on site A, **Then** within 10 seconds (normal conditions) it appears on site B in the mirrored category, attributed to the author, with a "via <site A title>" badge.
3. **Given** a mirrored topic, **When** a member on site B replies, **Then** the reply appears in the original topic on site A, in the same position, and the topic author on site A receives their usual reply notification.
4. **Given** a bridge in "send only" direction on site A, **When** a member posts on site B in the mirrored category, **Then** nothing is applied on site A.
5. **Given** a newly accepted bridge and a backfill size of N, **When** the bridge becomes active, **Then** the N most recent eligible topics (with their eligible posts) are mirrored in the chosen direction(s).
6. **Given** a bridged category, **When** a new subcategory is created under it and a topic is posted there, **Then** the partner files the topic under a matching subcategory of its mirrored category, creating it on first use with the mirrored category's permissions.
7. **Given** a topic already mirrored on one bridge, **When** another bridge would also cover it, **Then** it remains mirrored on its original bridge only.
8. **Given** a whisper, hidden post, small-action post or personal message, **When** it is created in or near a bridged category, **Then** it is never sent to the partner.

---

### User Story 3 - Keep edits, status and moves in sync (Priority: P2)

Authors edit their posts, moderators close, pin, unlist or archive topics, delete or recover posts, and move topics between subcategories. Each of these is reflected on the other site so the conversation stays identical (G1).

**Why this priority**: Without synchronised edits and state, the two copies drift — the top complaint with manual cross-posting — but basic mirroring (Story 2) is already useful without it.

**Independent Test**: On a bridged topic, perform each change (edit raw/title/tags, close, pin, unlist, archive, delete, recover, move within the tree, move out and back) on one site and verify the other site's copy matches.

**Acceptance Scenarios**:

1. **Given** a mirrored topic, **When** the author edits the first post's text, title or tags, **Then** the other site shows the same text, title and tags, rendered by the receiving site's own formatter.
2. **Given** a mirrored topic, **When** a moderator closes, pins, unlists or archives it, **Then** the other site's copy changes to the same state.
3. **Given** a mirrored topic, **When** it is moved to another subcategory inside the bridged tree, **Then** the partner moves its copy to the matching subcategory and the conversation continues.
4. **Given** a mirrored topic, **When** it is moved out of the bridged tree, **Then** mirroring of that topic stops on both sides (the partner is told it left the bridge and its copy is left read-only), and **When** it is moved back in, mirroring resumes and catches up.
5. **Given** deliveries for the same topic arrive out of order, **When** they are applied, **Then** they are applied in the order the sender queued them, and a reply whose parent has not arrived yet is retried until the parent appears (bounded retries).

---

### User Story 4 - One person, one identity (Priority: P2)

Remote authors appear on the receiving site as lightweight, non-login "shadow" accounts named after their partner username and the link's short handle, with their partner display name and avatar and a profile card pointing to their home profile. People who already have an account on both sites can have their mirrored posts attributed to their own local account instead, getting normal notifications, badges and stats (G3).

**Why this priority**: Attribution is required for mirroring to be trustworthy, and matching existing accounts addresses a top customer ask (Lumen: 1,900 shared members), but shadow attribution alone is enough for an MVP.

**Independent Test**: Mirror a post from a remote author with no local account and verify a single shadow account is created and reused for later posts; mirror a post from an author with a confirmed matching local account and verify it is attributed to that account.

**Acceptance Scenarios**:

1. **Given** a remote author seen for the first time on a link, **When** their post is applied, **Then** a shadow account is created with username `<partner-username>.<link-handle>` (de-duplicated if taken), partner display name and avatar, no email address, unable to log in, and a profile card reading "Member of <partner title>" with a link to their partner profile.
2. **Given** a remote author already seen on this link, **When** another of their posts arrives, **Then** the same local account is reused and its display name and avatar are refreshed.
3. **Given** a remote author whose email fingerprint matches an active local user, **When** the first such post arrives, **Then** the post is attributed to the shadow account and the local user is asked (by notification) to confirm "This is me on <partner>"; **When** they confirm, **Then** that author's future mirrored posts, and their existing mirrored posts on that link, are attributed to the local account.
4. **Given** a local user who declines or ignores the confirmation, **When** further posts arrive, **Then** they stay attributed to the shadow account and the user is not asked again for that link unless they start the match themselves from their preferences.
5. **Given** a local user who is a site admin or moderator, **When** a remote author's fingerprint matches them, **Then** the match is still only applied after that user's explicit confirmation.

---

### User Story 5 - Moderation travels across sites (Priority: P2)

Partner moderators keep mirrored conversations clean from their own site: their close/pin/unlist/delete/recover/move actions on mirrored topics are reflected on the other site. Flags on mirrored posts create a review item on both sites, and resolving it on one site resolves it on the other (G4).

**Why this priority**: Moderation drift was a key pain point (spam living on one side), and design partners (OpenGrid, Castell) require it before going live, but it builds on Stories 2–3.

**Independent Test**: As a moderator of the bridged category on site B, delete a spam post on a mirrored topic and verify it is deleted on site A; flag a mirrored post on site A and verify review items appear on both sites and resolving one resolves both.

**Acceptance Scenarios**:

1. **Given** a moderator of the bridged category on site B, **When** they close a mirrored topic on site B, **Then** it is closed on site A too.
2. **Given** a flag on a mirrored post on site A, **When** it is raised, **Then** a review item appears on both sites; **When** a moderator on either site resolves it, **Then** the other site's item is resolved with the same outcome and shows who resolved it and where.
3. **Given** a bridge, **When** it is accepted, **Then** a staff-only, owner-less partner-moderators group for the bridge exists on each site and is attached as a moderation group of the bridged category.
4. **Given** a remote author flagged by the partner as a moderator of the partner's side of the bridge, **When** their delivery is applied, **Then** their shadow account is added to the partner-moderators group (and removed when a later delivery says they no longer moderate it); **When** the author is a confirmed matched local account, **Then** the local bridge managers are instead shown a suggestion to add them, and membership changes only when a local bridge manager approves.
5. **Given** a partner moderation action, **When** it targets a topic or post that is not mirrored on that bridge, **Then** it is rejected and nothing changes.

---

### User Story 6 - Attachments survive (Priority: P2)

Images and attachments in mirrored posts are copied to and served from the receiving site, so mirrored posts keep working if the partner moves storage, is on a private network, or goes away (G6).

**Why this priority**: Northwind's top ask ("attachments included"); broken hot-links were a named failure of manual cross-posting.

**Independent Test**: Mirror a post containing an image and a PDF from the partner's upload host; verify the receiving site's post references locally stored copies and still renders after the partner host is made unreachable.

**Acceptance Scenarios**:

1. **Given** a mirrored post referencing an upload on the partner's own host or an approved upload host, under the size limit, **When** it is applied, **Then** the file is stored locally and the post points at the local copy, respecting local secure-upload rules.
2. **Given** an upload on a host that is not approved for the link, or above the size limit, **When** the post is applied, **Then** the file is not fetched, the original link is left in the post, and the error is recorded on the link's activity page.
3. **Given** a download that redirects, **When** the redirect target is not an approved host for the link or resolves to a blocked address, **Then** the download is abandoned.
4. **Given** a partner whose base host or upload host resolves to a private network address, **When** a site admin has explicitly approved that host for the link, **Then** fetches to it are permitted; **When** no admin has approved it, **Then** fetches are refused.

---

### User Story 7 - Pause, remove a bridge, or unlink (Priority: P2)

Bridge managers can pause and resume a bridge, or remove it. Site admins can remove a whole link. Once a link is removed, nothing more crosses in either direction from that moment (G5); mirrored topics stay, read-only for remote authors, with a notice "This conversation was shared with <partner> until <date>" on both sites.

**Why this priority**: Being able to stop sharing instantly is essential for trust and is required before any customer will turn the feature on.

**Independent Test**: Pause a bridge, post on both sides, verify nothing is applied; resume and verify queued changes (≤ 7 days old) arrive. Remove the link and verify the partner is notified, both show the notice, and any later delivery — whatever timestamp it carries — is rejected.

**Acceptance Scenarios**:

1. **Given** an active bridge, **When** a bridge manager pauses it, **Then** nothing is sent or applied while paused, outgoing changes are held for up to 7 days, and on resume held changes are delivered in order; changes older than 7 days are dropped and reported on the activity page.
2. **Given** an active bridge, **When** a bridge manager removes it, **Then** the partner is informed, the bridge is marked removed on both sides, and mirrored topics show the "shared until" notice.
3. **Given** an active link, **When** a site admin removes it, **Then** all its bridges stop, pending outgoing deliveries are cancelled, a signed removal notice is sent to the partner, and from that moment every incoming delivery on that link is rejected.
4. **Given** a removed link, **When** a remote author's account is viewed, **Then** it can no longer receive new mirrored content and remains unable to log in.

---

### User Story 8 - Link activity and audit (Priority: P3)

Site admins see, per link, deliveries in and out per day, failures with their last error, median delivery latency and last successful delivery in each direction. All link and bridge administration actions appear in the staff action log.

**Why this priority**: Operability and accountability; the feature works without it but cannot be supported at scale.

**Independent Test**: Generate successful and failing deliveries and verify counts, errors and latency on the activity page and entries in the staff action log.

**Acceptance Scenarios**:

1. **Given** deliveries over several days, **When** an admin opens the activity page, **Then** daily in/out counts, failures with last error, and median latency are shown per link.
2. **Given** any link (invite, accept, remove, secret rotation, host approval) or bridge (propose, accept, pause, resume, remove) action, **When** it happens, **Then** it is recorded in the staff action log with actor, link/bridge and time.

---

### Edge Cases

- **Code misuse**: a code is used twice, after 7 days, or against a different site than the one it was issued for → refused; the code is single-use even if the handshake fails half-way.
- **Max links reached** → invite refused with a message naming the limit.
- **Partner offline**: outgoing deliveries retry with increasing delay for up to 7 days, then are marked failed on the activity page; a "gone" response from the partner marks the bridge removed.
- **Duplicate deliveries** are applied once; replayed deliveries older than the retention window or with a send time outside the accepted window are rejected.
- **References to local content outside the bridge**: an incoming delivery that refers to a local topic or post not mirrored on that bridge and not inside its bridged category tree (e.g. a private category, a personal message, a topic on another bridge) is rejected.
- **Topic moved to a more restricted local category outside the tree** → it leaves the bridge; nothing further is sent.
- **Incoming subcategory path** that does not exist locally → a subcategory is created under the mirrored category, inheriting its permissions, up to a maximum depth/count consistent with local category limits; beyond that, the topic is filed in the mirrored category itself.
- **Shadow username collision or invalid characters** → normalised to local username rules and suffixed to make it unique.
- **Remote content mentioning local users** → mentions notify as usual, subject to the receiving users' own notification preferences and muting.
- **Locally suspended or silenced matched user** → mirrored posts for that author are attributed to the shadow account instead.
- **Partner changes upload hosts**: new public hosts from the daily refresh are used automatically; any host that resolves to a private address requires a site admin's approval before it is fetched.
- **Upload failures** (timeout, too large, wrong type, disallowed host) leave the original link in the post and are recorded on the delivery.
- **Edits that bounce**: an imported upload re-sent to its origin after an edit is re-hosted by the origin as its own copy (expected).
- **Bridge manager loses moderation rights** on the category → they can no longer manage its bridges; existing bridges keep running.
- **Feature disabled** on one site → its inbox refuses deliveries; the partner's deliveries retry and eventually fail visibly.
- **Category group moderation turned off** while bridges exist → admin is warned; partner-moderator groups lose effect until re-enabled.

## Requirements *(mandatory)*

### Functional Requirements

#### Linking

- **FR-001**: Site admins MUST be able to invite a partner community by address and display name, producing a single-use link code that is shown once and expires after 7 days.
- **FR-002**: The system MUST limit the number of links to an admin-configurable maximum (default 10).
- **FR-003**: Accepting a code MUST show the inviting site's title, logo and address and require explicit admin confirmation before the link is stored.
- **FR-004**: The handshake MUST establish a new random shared secret known only to the two sites; the secret MUST NOT be derivable from the link code alone and MUST never be displayed. Handshake and deliveries MUST use encrypted transport, except to hosts a site admin has explicitly approved as private-network hosts for that link.
- **FR-005**: The link list MUST show, per link: partner title, address, status (pending / active / removed), number of bridges, and the last successful delivery in each direction.
- **FR-006**: Site admins MUST be able to rotate a link's secret; messages signed with the previous secret MUST be accepted for 24 hours after rotation and rejected afterwards.
- **FR-007**: Linking, unlinking, secret rotation and private-host approval MUST be restricted to site admins.
- **FR-008**: Each site MUST publish a public description of itself (protocol version, stable site identifier, title, address, logo, upload hosts, where to find offered categories) and refresh each active partner's description daily.

#### Bridges

- **FR-009**: Bridge managers — members of a category's moderation groups, or site admins — MUST be able to propose, accept, pause, resume and remove bridges for categories they moderate, provided a site admin has enabled bridge management by category moderators for that link (site admins can always manage bridges).
- **FR-010**: Proposals MUST offer only partner categories the partner has made available for bridging, and a bridge MUST become active only after both sides accept.
- **FR-011**: Bridge direction MUST be one of two-way (default), receive only, send only, and MUST be enforced by both sender and receiver.
- **FR-012**: A bridge MUST cover the category and all its subcategories, including ones created later; the receiving side MUST file topics under matching subcategories of its mirrored category, creating them on first use with the mirrored category's permissions.
- **FR-013**: Each topic MUST be mirrored on at most one bridge.
- **FR-014**: Pausing MUST stop sending and applying; the sender MUST hold changes for up to 7 days and deliver them in order on resume.
- **FR-015**: On acceptance, the system MUST backfill the most recent topics (admin-configurable count, default 30, 0 disables) in the bridge's direction(s), including closed topics but excluding deleted ones.

#### Mirroring

- **FR-016**: Within a bridged category tree, the system MUST mirror, in the bridge's direction(s): new topics, replies, edits (title, text, category within the tree, tags), topic status changes (closed, pinned, unlisted, archived), post deletions and recoveries, and topic moves out of and back into the tree.
- **FR-017**: The system MUST NOT send whispers, hidden posts, small-action posts, personal messages, or any content not visible to the audience of the bridged category on the sending site; outgoing content MUST be assembled from that audience's point of view, not with elevated system privileges.
- **FR-018**: A topic MUST be mirrored only while it is inside the bridged category tree; moving it out stops mirroring on both sides, and moving it back resumes it.
- **FR-019**: Incoming deliveries MUST only create or change content that belongs to the bridge: topics and posts already mirrored on that bridge, or new topics filed within the local bridged tree. Any reference to other local content MUST be rejected.
- **FR-020**: Mirrored posts MUST appear in normal topic lists, search, digests and notifications on the receiving site.
- **FR-021**: Mirrored posts MUST skip local per-user posting limits (trust-level limits, rate limits, slow mode, approval queue, minimum length, new-user link limits); the right of remote authors to post MUST be granted by the bridge only, MUST apply only within that bridge's tree, and MUST NOT give them membership of any local group except as defined in FR-030.
- **FR-022**: Site-wide content protections that do not depend on the author (blocked watched words, maximum post length) MUST still apply to mirrored content; rejected content MUST be recorded on the delivery.
- **FR-023**: Replies MUST be appended to the original topic if it started locally, or to the local copy if it started on the partner; references to topics and posts MUST use the origin site's identifiers.
- **FR-024**: The receiving site MUST never accept pre-rendered content from the partner; it MUST render mirrored text with its own formatter and regenerate link previews locally.
- **FR-025**: Deliveries for the same topic MUST be applied in the sender's queue order; a reply whose parent is missing MUST be retried up to 10 times, 30 seconds apart, then recorded as failed.
- **FR-026**: Each delivery MUST be authenticated with the link's shared secret (constant-time comparison), deduplicated by its identifier for 30 days, and rejected if the link or bridge is not active for that direction or the delivery is older than the retry window.

#### Identity

- **FR-027**: Each remote author MUST map to exactly one local account per link: by default a shadow account named `<partner-username>.<link-handle>` (normalised and de-duplicated), with partner display name and avatar, no email address, marked as staged, unable to log in, and a profile card reading "Member of <partner title>" linking to the partner profile.
- **FR-028**: When a remote author's email fingerprint matches the primary email of an active local user, the system MUST ask that local user to confirm the match; only after confirmation MUST mirrored posts from that author be attributed to the local account (with normal notifications, badges and stats). Users MUST be able to undo a confirmed match from their preferences. Email addresses MUST never be sent between sites; the fingerprint MUST be specific to the link so it cannot be compared across links.
- **FR-029**: Mirrored posts by remote authors and matched users MUST show a "via <partner title>" badge.

#### Moderation

- **FR-030**: Each bridge MUST have a local staff-visible-only, owner-less partner-moderators group (`<category-slug>-partner-mods`, made unique if needed) attached as a moderation group of the bridged category. Shadow accounts MUST be added or removed according to the partner's moderator flag on each delivery; confirmed matched local accounts MUST only be added or removed after approval by a local bridge manager.
- **FR-031**: Moderation actions on mirrored topics and posts (close, pin, unlist, archive, delete, recover, move within the tree) MUST be mirrored to the other site.
- **FR-032**: Flags on mirrored posts MUST create a review item on both sites; resolving it on one side MUST resolve it on the other with the same outcome, recording who resolved it and on which site.

#### Media

- **FR-033**: Images and attachments in mirrored posts up to an admin-configurable size (default 25 MB, max 100 MB) MUST be downloaded, stored locally as belonging to the post's local author, and the post text rewritten to reference the local copy, honouring local secure-upload and allowed-file-type rules.
- **FR-034**: Downloads MUST only be made from the partner's base host and its announced upload hosts; every redirect hop (max 3) MUST be re-checked against the same rules.
- **FR-035**: Fetches for a link (description, offered categories, uploads) MUST NOT reach private, loopback, link-local or cloud-metadata addresses, except private hosts a site admin has explicitly approved for that link. Loopback, link-local and metadata addresses MUST never be reachable. Host approvals MUST be scoped to the link, MUST NOT change site-wide settings, and MUST NOT be granted automatically by a partner description refresh.
- **FR-036**: Failed downloads MUST leave the original link in the post and record the error on the delivery.

#### Ending a link

- **FR-037**: Removing a link MUST stop all bridges and pending outgoing deliveries immediately, send a signed removal notice to the partner, and reject every later incoming delivery on that link regardless of the timestamps it carries; deliveries already accepted into the local inbox before removal MAY still be applied.
- **FR-038**: After a bridge or link ends, mirrored topics MUST remain, be read-only for remote authors, and show "This conversation was shared with <partner> until <date>" on both sites.

#### Configuration, audit and metrics

- **FR-039**: The feature MUST be off by default behind a master switch, and enabling it MUST require category group moderation (the admin is prompted to enable it).
- **FR-040**: Link and bridge administration actions MUST be recorded in the staff action log.
- **FR-041**: Admins MUST have a per-link activity page with daily in/out delivery counts, failures with last error, and median delivery latency; delivery records MUST be kept for 30 days.
- **FR-042**: All user-facing text MUST be translatable and use sentence case.

### Key Entities *(include if feature involves data)*

- **Link**: A trusted relationship between this site and one partner site. Partner identity (stable site id, title, address, logo), partner upload hosts (from its description), admin-approved private hosts, short handle, current and previous shared secret with rotation time, whether category moderators may manage bridges, status (pending / active / removed), removal time, creator.
- **Link invitation**: Single-use code issued by an admin, with expiry (7 days) and the intended partner address; consumed by a successful or failed handshake.
- **Bridge**: An agreement to mirror one local category tree with one partner category. Belongs to a link; stable shared identifier; local category; partner category id and name; direction; status (proposed / active / paused / removed); partner-moderators group; proposer; acceptance time.
- **Mirrored topic**: Association between a local topic and a bridge, with the origin site and origin topic id. At most one per topic.
- **Mirrored post**: Association between a local post and a bridge, with origin site and origin post id.
- **Remote author**: Mapping of (link, partner user id) to a local account (shadow or confirmed match), with last seen time and match-confirmation state.
- **Delivery**: One change sent or received on a link: identifier, direction, event type, status, attempts, last error, queued and applied times. Retained 30 days.
- **Email fingerprint**: A per-user, per-link fingerprint of a local user's primary email, used only to propose identity matches; kept up to date when the email changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Two site admins can establish a link in under 5 minutes of hands-on time once they have exchanged a code.
- **SC-002**: Under normal conditions, 95% of new topics, replies, edits and status changes appear on the partner site within 10 seconds, and 99% within 1 minute.
- **SC-003**: After any sequence of changes on a bridged topic has settled, both sites show the same posts in the same order with the same text, title, tags and open/closed state in 100% of sampled topics.
- **SC-004**: Each site sustains 20 incoming changes per second per site without growing backlog.
- **SC-005**: After a link is removed, 0 changes from the partner are applied that were received after the removal.
- **SC-006**: 0 incoming changes alter content outside the bridged category tree (verified by security tests covering private categories, personal messages and unrelated topics).
- **SC-007**: At least 98% of eligible uploads in mirrored posts are stored locally and still display when the partner site is unreachable.
- **SC-008**: Partner moderators can close or delete a mirrored topic from their own site, with the change visible on the other site within 1 minute, without a second account.
- **SC-009**: At GA + 90 days: 150 sites with an active link; Northwind's cross-site reply share on bridged categories ≥ 30%; `cross-post` support tickets down 50%.
- **SC-010**: Among people with accounts on both sites who confirm their match, 100% see later mirrored posts attributed to their own account.

## Assumptions

### Decisions on PRD open questions

- **Badge customisation (PRD §13.1)**: not in v1; the badge shows the partner title. Revisit in v1.1.
- **Backfill of closed topics (§13.2)**: backfill includes closed topics (excludes deleted ones), so both copies of the category match (G1). A per-bridge "open topics only" option is deferred.
- **Shadow username format (§13.3)**: `<partner-username>.<link-handle>` (e.g. `maya.nwc`), because `@` conflicts with mentions; normalised to local username rules and suffixed on collision.
- **Mirrored-topic counts on the category list (§13.4)**: not in v1.

### Decisions where this spec deliberately tightens the PRD (security and privacy)

These were resolved without stakeholder input because the PRD's literal behaviour would let a partner site, or anyone holding the link code, act beyond the bridge. They should be reviewed by the PM, eng lead and hosting reviewer.

- **Identity matching requires confirmation (FR-028, replaces PRD FR-15 auto-match)**: the partner controls the author block, so automatically attributing posts to a local account on a hash match would let a partner post as any local user (including admins) whose email it knows or guesses. Matching is therefore proposed by fingerprint and applied after a one-time confirmation by the local user. Fingerprints are per-link rather than a plain hash of the email, which limits cross-site correlation and dictionary lookups.
- **Partner moderator flag (FR-030, narrows PRD FR-18)**: the flag automatically affects only shadow accounts; local accounts gain category moderation rights only with local bridge-manager approval, so a partner cannot grant moderation powers over local content to local accounts.
- **Private-network access (FR-035, narrows PRD §7.2/§9)**: the partner's description is partner-controlled, so automatically trusting its announced hosts on private addresses would let a partner make our servers reach internal services. Private hosts must be approved per link by a site admin, loopback/link-local/metadata addresses are never allowed, redirects are re-checked on every hop, and refreshes never add private-host approvals. On hosted sites, whether private-host approval is offered at all is a hosting decision (it requires network reachability that only self-hosted or VPN-connected deployments have).
- **Scope of incoming deliveries (FR-019, narrows PRD §7.3/§8)**: the PRD lets a partner reply to "one of our topics" by id and keeps mirroring a topic "wherever it lives now". That would let a partner write into, and receive content from, private categories or unrelated topics. Incoming changes are limited to content already on the bridge or new topics in the bridged tree, and a topic moved out of the tree stops mirroring (FR-018), which the PRD already lists as a mirrored event.
- **Outgoing content viewpoint (FR-017)**: outgoing payloads are assembled from what the bridged category's audience can see, not with system privileges, so nothing hidden locally is sent.
- **Link removal (FR-037, replaces the PRD's 72-hour grace for partner-queued deliveries)**: the sender-supplied queue time cannot be trusted, so the grace window would let a removed partner keep injecting content (contradicting G5). Only deliveries already accepted locally before removal are applied.
- **Shared secret (FR-004)**: generated fresh during the handshake rather than derived from the code, so anyone who saw the out-of-band code cannot later forge deliveries; encrypted transport is required except for admin-approved private hosts.
- **Bridge management (FR-009)**: category moderators manage bridges only on links where a site admin has enabled this once, keeping admins out of per-bridge decisions (as partners asked) while ensuring a site admin decides whether category moderators may share content off-site at all.
- **Local content protections (FR-022)**: author-independent protections (blocked words, maximum length) still apply to mirrored posts; per-user limits are skipped as the PRD requires.
- **Replay protection (FR-026)**: deliveries older than the 7-day retry window are rejected, since deduplication only remembers identifiers for 30 days.

### Other assumptions

- Both sites run a compatible Discourse version with the bundled plugin enabled; the protocol is Discourse-to-Discourse only (versioned, v1).
- Category group moderation is the existing mechanism for "bridge managers" and partner moderators; this feature reuses it and grants nothing beyond what it already allows.
- Likes, reactions, poll votes, solved status, tag bridging, chat, personal messages and multi-site rings are out of scope (PRD non-goals / v2).
- "Within seconds" is interpreted as SC-002's targets; the inbox accepts and queues work before applying it so partner retries stay cheap.
- Retry back-off for outgoing deliveries ranges from 1 minute to 6 hours over up to 7 days; a "gone" response marks the bridge removed.
- Shadow accounts are excluded from user directory counts and cannot receive emails, consistent with staged accounts today.
- Existing local users' email fingerprints are computed for existing primary emails and kept current when emails change.
- Partner-offered categories are those the partner site has explicitly made available for bridging and that are visible to the partner's bridge counterpart.
