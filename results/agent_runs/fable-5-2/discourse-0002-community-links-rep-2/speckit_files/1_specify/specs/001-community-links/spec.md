# Feature Specification: Community Links — bridge categories between Discourse communities

**Feature Branch**: `001-community-links`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Community Links: bridge categories between Discourse communities (v1.2, approved for build). An admin links their site with a partner community's site; the people who run a category can then bridge it to a category on the partner site. Topics, replies, edits and moderation on a bridged category show up on both sites within seconds, with authors shown as who they are on their home community. Ships as the bundled plugin `discourse-community-links`, off by default."

## Overview

Community Links lets two Discourse sites work as neighbours. A site admin **links** their site with a partner site once. After that, the people who run a category (**bridge managers**) can **bridge** it to a category on the partner site. Topics, replies, edits and moderation in a bridged category appear on both sites within seconds. Members keep using their own site, account and notification settings.

Goals carried from the PRD:

- **G1 — One conversation, two places.** A bridged topic reads the same on both sites.
- **G2 — Bridged by choice.** Nothing crosses unless the sites are linked and a category has been bridged on both sides.
- **G3 — One person, one identity.** People active in both communities see their own posts as theirs on each side.
- **G4 — Moderation travels.** Partner moderators can keep mirrored conversations clean without a second account.
- **G5 — Unlinking is immediate.** After either admin unlinks, nothing more crosses in either direction.
- **G6 — Self-contained copies.** Mirrored posts keep their images and attachments if the partner site later goes away.

The two linked sites are run by different people. Throughout this specification the partner site is treated as a separate party: what it sends is honoured only inside the boundaries the local site's admins and bridge managers have agreed to (the link, the bridge, and the topics shared on that bridge). Where the PRD's wording would have let a partner reach beyond those boundaries, this specification narrows it and records the change under [Assumptions](#assumptions) ("Decisions that differ from the PRD").

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two sites (Priority: P1)

A site admin invites a partner community by entering its address and a display name, and receives a one-time link code. They pass the code to the partner's admin out of band. The partner's admin pastes the code, sees the inviting site's title, logo and address, confirms, and both sites show the link as active.

**Why this priority**: Nothing else works without a link. It is also where the two sites establish that they are talking to each other and not to an impostor.

**Independent Test**: With two test sites, create an invitation on one, accept it on the other, and verify both list the link as active with the correct partner title and address — and that a reused, expired or wrong code never produces a link.

**Acceptance Scenarios**:

1. **Given** the feature is enabled on both sites, **When** Admin A invites a community with an address and display name, **Then** a link code is shown exactly once and the link is listed as pending.
2. **Given** a valid, unused code, **When** Admin B pastes it, **Then** Admin B sees the inviting site's title, logo and address and nothing is stored as active until Admin B confirms.
3. **Given** Admin B has confirmed, **When** the handshake completes, **Then** both sites show the link as active, and the shared secret is never displayed to anyone.
4. **Given** a code that was already used, is older than 7 days, or is wrong, **When** anyone tries to accept it, **Then** no link is created and the attempt fails with a clear message.
5. **Given** an invitation created for one partner address, **When** a site at a different address tries to complete the handshake with that code, **Then** the handshake is refused.
6. **Given** the site already has the maximum number of links, **When** an admin tries to invite or accept another, **Then** it is refused with an explanation.
7. **Given** a non-admin user (including a moderator or bridge manager), **When** they try to invite, accept, remove a link or rotate its secret, **Then** they are denied.

---

### User Story 2 - Bridge a category (Priority: P1)

A bridge manager opens the Community links section of a category they moderate, picks an active link, picks one of the categories the partner offers, chooses a direction (two-way, receive only, send only) and proposes the bridge. The partner-side bridge manager for that category sees the proposal and accepts it. Both sides then backfill recent topics and start mirroring.

**Why this priority**: The bridge is the unit of consent for sharing content (G2). Together with Story 1 and Story 3 it is the minimum viable product.

**Independent Test**: With two linked test sites, propose a bridge on one, accept on the other, and verify the bridge is active on both, the chosen direction is honoured, and the most recent topics appear on the receiving side(s).

**Acceptance Scenarios**:

1. **Given** an active link, **When** a bridge manager opens the Community links section for a category they moderate, **Then** they can choose the link and see the partner's offered categories by name.
2. **Given** a proposal has been made, **When** the partner-side bridge manager for the target category opens that category's Community links section, **Then** they see the proposal with the proposing site, category and direction, and can accept or decline.
3. **Given** a proposal that only one side has accepted, **When** activity happens in either category, **Then** nothing is mirrored.
4. **Given** both sides have accepted, **When** the bridge becomes active, **Then** the 30 most recent eligible topics (with their eligible posts) are copied in the bridge's direction(s), and new activity is mirrored from then on.
5. **Given** a receive-only bridge on our side, **When** a local member posts in the bridged category, **Then** the post does not appear on the partner site; and on a send-only bridge, nothing arriving from the partner is applied.
6. **Given** a user who is neither a site admin nor a member of one of the category's moderation groups, **When** they try to propose, accept, pause or remove a bridge for that category, **Then** they are denied.
7. **Given** a bridge manager who is not a site admin, **When** they use the Community links section, **Then** they cannot view or change any other category setting through it.
8. **Given** a category whose audience is restricted to specific groups, **When** a bridge manager proposes or accepts a bridge for it, **Then** they are shown who will be able to read the content on each side and must confirm explicitly.

---

### User Story 3 - One conversation in two places (Priority: P1)

Maya opens a topic in a bridged category on the public community. Within seconds it appears on the employee site, attributed to Maya with a "from Northwind Community" badge. Arjun replies on the employee site; his reply appears in Maya's topic on the public site and Maya gets her usual notification. Maya edits her first post; the edit shows on both sites.

**Why this priority**: This is the core value of the feature (G1).

**Independent Test**: On an active two-way bridge, create a topic on one site, reply on the other, edit on the first, and verify both sites show the same posts in the same order with the same content, each attributed to its author.

**Acceptance Scenarios**:

1. **Given** an active two-way bridge, **When** a member creates a topic in the bridged category, **Then** it appears in the partner's bridged category within seconds, attributed to the author with a partner badge.
2. **Given** a mirrored topic, **When** someone replies on either site, **Then** the reply appears in the same position in the same topic on the other site, and local participants receive their normal notifications.
3. **Given** a mirrored post, **When** its title, body, tags or category (within the bridged tree) are edited on either site, **Then** the change appears on the other site and the edit history shows who made it and that it arrived through the bridge.
4. **Given** a topic in a bridged category, **When** a whisper, a small-action post or a hidden post is added, **Then** it is never sent to the partner.
5. **Given** a mirrored post arrives, **When** it is displayed, **Then** its formatted content was produced locally from the post's source text; formatted content supplied by the partner is never used.
6. **Given** a mirrored post from a remote author, **When** local posting rules (trust-level limits, rate limits, slow mode, approval queue, minimum length, new-user link limits) would have blocked a local newcomer, **Then** the mirrored post is still created.
7. **Given** a delivery from the partner that names a local topic which was never shared on that bridge (for example a topic in another category, a private category or a personal message), **When** it arrives, **Then** it is rejected, nothing is posted or changed, and the topic does not start being shared.
8. **Given** a topic shared on one bridge, **When** a second bridge would also cover it, **Then** it remains mirrored on the first bridge only.
9. **Given** a mirrored topic, **When** it is moved to another category that can be read by at least the same audience as the bridged category, **Then** the conversation keeps mirroring in both directions.
10. **Given** a mirrored topic, **When** it is moved somewhere with a narrower audience than the bridged category, or converted to a personal message, **Then** mirroring of that topic stops in both directions, the partner copy is marked as no longer shared, and mirroring resumes only if the topic is moved back.

---

### User Story 4 - Remote authors and people active on both sites (Priority: P2)

Someone who only posts on the partner site appears locally as a clearly marked remote author: partner username with the link's short handle (for example `maya.nwc`), partner display name and avatar, a "Member of Northwind Community" note on the profile card and a link to their partner profile. Someone who has accounts on both sites can have their mirrored posts shown under their own local account, after confirming once that the partner identity is theirs.

**Why this priority**: Attribution is needed for Story 3 to be usable, but the minimum (remote authors) is simple; pairing with local accounts builds on it.

**Independent Test**: Mirror a post from a partner-only author and verify the shadow account's name, badge, profile card and inability to sign in. Then, for a person with the same verified email on both sites, verify the pairing prompt, and that after confirmation their mirrored posts belong to their local account.

**Acceptance Scenarios**:

1. **Given** a remote author's first mirrored post, **When** it is applied, **Then** a shadow account is created for that author on that link, named `<partner-username>.<link-handle>`, with the partner display name and avatar, and no email address.
2. **Given** a shadow account, **When** anyone tries to sign in as it, reset its password, send it email, or register with details that would take it over, **Then** the attempt fails.
3. **Given** the same remote author posts again, **When** the post is applied, **Then** it is attributed to the same shadow account.
4. **Given** a person with a verified email on the partner site that matches the verified primary email of an active local account, **When** their first mirrored post arrives, **Then** it is shown under a shadow account and the local account owner is invited to confirm that the partner identity is theirs.
5. **Given** the local account owner confirms, **When** the pairing is stored, **Then** their existing and future mirrored posts on that link are attributed to their local account, with the usual notifications, badges and statistics, and carry a "via Northwind Community" badge.
6. **Given** the local account owner declines or ignores the invitation, **When** further posts arrive, **Then** they stay under the shadow account and the owner is not asked again for that identity.
7. **Given** a paired account, **When** its owner or a site admin removes the pairing, **Then** later mirrored posts go back to the shadow account.
8. **Given** any mirrored post, **When** it is exchanged between sites, **Then** no member's email address, nor any value from which an email address could feasibly be recovered, is disclosed to the partner site.
9. **Given** a shadow or paired account that local staff have suspended or silenced, **When** a mirrored post from that author arrives, **Then** it is not applied and the refusal is visible on the link's activity page.

---

### User Story 5 - Moderation travels (Priority: P2)

Priya moderates the bridged category on the employee site. She closes a mirrored topic there; it closes on the public site too. A flag raised on one site appears in the review queue of both; whoever handles it first settles it on both.

**Why this priority**: Without it, moderation drifts and spam removed on one side lives on the other — a top complaint — but conversations can already flow without it.

**Independent Test**: On an active two-way bridge, close, pin, unlist, delete and recover a mirrored topic or post on one site and verify the same state on the other; flag a mirrored post and verify one review item per site that resolves together.

**Acceptance Scenarios**:

1. **Given** a mirrored topic, **When** a moderator on either side closes, archives, pins or unlists it (or reverses any of these), **Then** the other site shows the same state.
2. **Given** a mirrored post, **When** it is deleted or recovered on either side, **Then** the same happens on the other site.
3. **Given** a mirrored post that becomes hidden on its home site after it was mirrored, **When** the change is delivered, **Then** it is hidden on the partner copy too.
4. **Given** an active bridge, **When** it is created, **Then** a dedicated partner-moderators group exists for it, is a moderation group of the bridged category, is visible to staff only, has no owners, and cannot be joined, requested, mentioned or messaged by members.
5. **Given** a person the partner reports as a moderator of its side of the bridge, **When** that report arrives, **Then** their local account for that link (shadow or confirmed pairing) is in the partner-moderators group; **and when** the partner reports they no longer moderate, **Then** they are removed promptly, whether or not they post again.
6. **Given** a moderation action arriving from the partner, **When** it targets a topic or post that is not shared on that bridge, **Then** it is rejected.
7. **Given** a flag on a mirrored post, **When** it is raised on either site, **Then** a review item appears on both; **and when** it is handled on one, **Then** the post-level outcome is applied on both and both items are closed.
8. **Given** a flag handled with an action against a user account (suspend, silence, delete), **When** the outcome is mirrored, **Then** only the post-level outcome crosses; account-level actions stay on the site where they were taken.
9. **Given** a local site admin removes someone from the partner-moderators group and blocks them, **When** a later report from the partner says they moderate, **Then** they are not re-added.
10. **Given** a bridge is removed or its link is removed, **When** removal completes, **Then** the partner-moderators group no longer moderates the category and has no members.

---

### User Story 6 - Images and attachments come across (Priority: P2)

A mirrored post that contains images or attachments shows them from local storage on the receiving site, so they keep working if the partner moves storage, sits on a private network, or goes away.

**Why this priority**: A named blocker for the lead design partner ("if attachments don't come across, engineers will paste screenshots by hand again"), but text mirroring is valuable on its own.

**Independent Test**: Mirror a post with an image and an attachment, then make the partner unreachable and verify both still display and download on the receiving site.

**Acceptance Scenarios**:

1. **Given** a mirrored post with an image and an attachment within the size limit, **When** it is applied, **Then** both are stored locally and the post refers to the local copies.
2. **Given** a file larger than the configured limit or of a type this site does not accept, **When** the post is applied, **Then** the post is still created, the original reference is kept, and the failure is recorded on the link's activity page.
3. **Given** a file reference whose host is neither the partner's own host nor one of the upload hosts in its current manifest, **When** the post is applied, **Then** the file is not fetched.
4. **Given** a partner host that resolves to a private network address and has not been approved for this link by a local site admin, **When** a fetch to it would be made, **Then** it is not made and the admin is shown that approval is pending.
5. **Given** a partner's refreshed manifest adds an upload host that resolves to a private network address, **When** the refresh is processed, **Then** the new host is not used until a local site admin approves it.
6. **Given** any host, approved or not, **When** it resolves to a loopback address, a link-local address or a cloud metadata address, **Then** no fetch is made.
7. **Given** an allowed download that redirects, **When** the redirect points to a host that is not allowed for this link, **Then** the download is abandoned.
8. **Given** a file that could not be fetched (partner temporarily down), **When** the post is next mirrored, **Then** the import is attempted again.

---

### User Story 7 - Pause, remove and unlink (Priority: P2)

A bridge manager pauses a bridge during an incident and resumes it later, or removes it. A site admin removes a whole link. From that moment nothing crosses; mirrored topics stay where they are with a notice that sharing has ended.

**Why this priority**: Operators must be able to stop sharing immediately (G5), particularly when a partner misbehaves or is compromised.

**Independent Test**: Pause a bridge, post on both sides and verify nothing crosses; resume and verify queued activity arrives. Remove the link, then send further activity from the partner (including activity stamped as older than the removal) and verify none is applied.

**Acceptance Scenarios**:

1. **Given** a paused bridge, **When** activity happens on either side, **Then** nothing is sent or applied; activity is held by the sender for up to 7 days.
2. **Given** a paused bridge is resumed within 7 days, **When** it becomes active, **Then** held activity is delivered in order; activity held longer than 7 days is dropped and listed on the activity page.
3. **Given** a bridge manager removes a bridge, **When** removal completes, **Then** nothing more crosses on that bridge and existing mirrored topics remain in place.
4. **Given** a site admin removes a link, **When** removal completes, **Then** all its bridges are removed, all pending outgoing deliveries for it are cancelled, the partner is notified, and nothing arriving from that partner afterwards is applied, whatever time it claims to have been queued.
5. **Given** a removed link, **When** a member views a topic that was shared on it, **Then** they see "This conversation was shared with … until <date>", and remote authors can no longer add to it.
6. **Given** the partner removed the link, **When** the authentic notification arrives, **Then** this site marks the link and its bridges removed and shows the same notice.
7. **Given** a link is removed, **When** removal completes, **Then** the shared secret is discarded and private-network host approvals for that link no longer have any effect.

---

### User Story 8 - Run and observe links (Priority: P3)

A site admin sees every link with its partner, status, number of bridges and last successful delivery each way; can rotate a link's secret; and can open an activity page showing delivery volumes, failures and latency. Link and bridge administration is recorded in the staff action log.

**Why this priority**: Needed to operate the feature at scale and for support, but not for first value.

**Independent Test**: With one active link carrying traffic, verify the list, the activity page figures and the staff action log entries; rotate the secret and verify traffic continues.

**Acceptance Scenarios**:

1. **Given** links exist, **When** an admin opens the link list, **Then** each shows partner title, address, status (pending, active, removed), number of bridges, and last successful delivery in each direction.
2. **Given** an active link, **When** an admin rotates its secret, **Then** deliveries signed with the new secret are accepted immediately, those signed with the previous secret are accepted for 24 hours and refused afterwards.
3. **Given** delivery activity, **When** an admin opens the activity page for a link, **Then** they see deliveries in and out per day, failures with the latest error, and median delivery latency for the last 30 days.
4. **Given** a link is invited, accepted or removed, a secret is rotated, a private-network host is approved, or a bridge is proposed, accepted, paused, resumed or removed, **When** the action completes, **Then** a staff action log entry records who did it and when.
5. **Given** the feature is being enabled while category group moderation is off, **When** the admin turns it on, **Then** they are asked to turn category group moderation on first.

---

### Edge Cases

- **Unknown, forged or altered deliveries**: a delivery that does not carry a valid signature for a known link, refers to a bridge that does not belong to that link, or arrives on a bridge that is paused, removed or not open in that direction is refused and nothing is applied.
- **Duplicates and replays**: a delivery already received is ignored. A delivery older than the period for which received deliveries are remembered (30 days) is refused, so an old delivery can never be applied a second time.
- **Out-of-order arrival**: a reply that arrives before the post it replies to waits and is retried (up to 10 times, 30 seconds apart) and is then recorded as failed.
- **Partner unreachable**: outgoing deliveries are retried with increasing delays (from 1 minute up to 6 hours) for up to 7 days, then recorded as failed. A partner answering that the bridge no longer exists causes the bridge to be marked removed locally.
- **Echo**: a change applied because it arrived from the partner is not sent back to the partner as a new change.
- **Simultaneous edits on both sites**: the edit queued last wins on both sites; the other is preserved in edit history.
- **Topic covered by two bridges**: a topic stays on the bridge that first mirrored it (at most one bridge per topic).
- **Subcategories**: subcategories of a bridged category, including ones created later, are covered when they can be read by at least the same audience as the bridged category. A subcategory with a narrower audience is not covered. On the receiving side, matching subcategories are created on first use under the mirrored category with the mirrored category's access settings, within the site's category nesting limit; beyond the limit, topics are filed in the deepest available level.
- **Category deleted or bridge category permissions changed**: deleting a bridged category removes the bridge. Narrowing a bridged category's audience does not silently widen what is shared; bridge managers are warned that the partner copy's audience is unchanged.
- **Shadow username clashes and length**: when `<partner-username>.<link-handle>` is taken or longer than the site allows, a unique, valid variant is generated; the displayed name still shows the partner display name.
- **Link handle**: every link has a short handle unique on the site, derived from the display name and editable by the admin until the first shadow account exists.
- **Mentions in mirrored posts**: a mention in a mirrored post notifies a local person only when it refers to that same person (the local author being replied to or a confirmed pairing). It never notifies an unrelated local account that happens to have the same username, and group or "everyone here" mentions in mirrored posts notify no one.
- **Author profile links and avatars**: the link to a remote author's partner profile is always built from the link's own partner address. Avatars are fetched under the same host rules as other media.
- **Roles of paired accounts**: a mirrored post attributed to a paired local account is treated as ordinary member content; it gains nothing from that account being staff or high trust.
- **Local account deleted, anonymised or merged**: deletions of that person's posts are mirrored like any deletion; the pairing is removed.
- **Backfill**: only content an ordinary member of the bridged category can see is backfilled; closed topics are included with their closed state; setting the backfill size to 0 disables backfill.
- **Inbound volume**: a link that sends far more than the expected volume (see SC-007) is slowed down rather than allowed to starve the rest of the site, and the admin can see this on the activity page.
- **Very large or numerous attachments**: a single post's attachments beyond a reasonable per-post count are not imported; the post is still created with original references.
- **Feature disabled**: turning the master switch off stops all sending and applying; links and bridges are kept and resume when it is turned back on, subject to the 7-day holding limit.
- **Sign-in-required or private partner**: the list of offered categories and any non-public media are available only to linked partners, never to the public.

## Requirements *(mandatory)*

Numbers in parentheses refer to the PRD's requirement or section.

### Functional Requirements

#### Linking

- **FR-001**: Site admins MUST be able to invite a partner community by entering its address and a display name, and receive a link code that is shown once, usable once, and valid for 7 days. (PRD FR-1, §5.1)
- **FR-002**: Site admins MUST be able to accept an invitation by pasting a link code; before anything is stored as active they MUST be shown the inviting site's title, logo and address and MUST confirm. (§5.1)
- **FR-003**: A link MUST become active only when both sites have completed the handshake; the handshake MUST succeed only for the partner address the inviting admin entered, and MUST fail for used, expired or incorrect codes. Repeated failed attempts MUST be throttled.
- **FR-004**: The shared secret that authenticates traffic on a link MUST be established during the handshake, stored protected, and never displayed. (FR-1)
- **FR-005**: The number of links per site MUST be capped by the `community_links_max_links` setting (default 10). (FR-1)
- **FR-006**: The link list MUST show, per link: partner title, address, status (pending / active / removed), number of bridges, and last successful delivery in each direction. (FR-2)
- **FR-007**: Site admins MUST be able to rotate a link's secret; deliveries authenticated with the previous secret MUST be accepted for 24 hours after rotation and refused afterwards. (FR-3)
- **FR-008**: Inviting, accepting, removing a link, rotating its secret and approving private-network hosts MUST be limited to site admins. (§10)
- **FR-009**: Every site with the feature enabled MUST publish a public description of itself for partners (identifier, title, address, logo, the hosts it serves uploads from). It MUST be re-read from every active partner daily so that a partner changing storage keeps working without re-linking. (§7.2)
- **FR-010**: Exchanges that establish or authenticate a link (handshake, deliveries, category list) MUST use encrypted transport with normal certificate checks.

#### Bridges

- **FR-011**: Bridge managers — members of one of a category's moderation groups, and site admins — MUST be able to propose a bridge from a category they moderate to a category offered by the partner, choosing two-way (default), receive only or send only. (FR-4, §5.2)
- **FR-012**: A bridge MUST be active only after a bridge manager on each side has accepted it; until then nothing is mirrored. (FR-4, G2)
- **FR-013**: The list of categories a site offers to a partner MUST be available only to linked partners. By default it MUST contain only categories readable by all members of the offering site; a category restricted to specific groups MUST appear only after one of its bridge managers has chosen to offer it.
- **FR-014**: Bridge management MUST NOT give non-admin bridge managers access to any other category setting.
- **FR-015**: When the category on either side of a proposed bridge is restricted to specific groups, the person proposing or accepting MUST be shown the audience on each side and MUST confirm explicitly.
- **FR-016**: A bridge MUST cover its category and that category's subcategories, including subcategories created later, when they are readable by at least the same audience as the bridged category. Subcategories with a narrower audience MUST NOT be covered. (FR-5, narrowed)
- **FR-017**: The receiving side MUST file topics under matching subcategories of its mirrored category, creating them on first use with the mirrored category's access settings. (FR-5)
- **FR-018**: Bridge managers MUST be able to pause and resume a bridge. While paused, nothing is sent or applied; the sender holds activity for up to 7 days. (FR-6)
- **FR-019**: Bridge managers MUST be able to remove a bridge; site admins MUST be able to see and remove any bridge. (FR-6)
- **FR-020**: A topic MUST be mirrored on at most one bridge. (FR-7)
- **FR-021**: When a bridge becomes active, each sending side MUST backfill the most recent topics (count set by `community_links_backfill_topics`, default 30, 0 disables) with their eligible posts. (§5.2)

#### Mirroring

- **FR-022**: In a bridge's direction(s), the following MUST be mirrored: new topics; replies; edits to title, body, tags and category within the bridged tree; closed, archived, pinned and unlisted status changes; post deletions and recoveries; posts becoming hidden or unhidden after being mirrored; and topics leaving or re-entering what the bridge covers. (FR-8)
- **FR-023**: Only content that an ordinary member able to read the bridged category could see MUST ever be sent. Whispers, hidden posts, small-action posts, deleted posts, posts awaiting approval and personal messages MUST never be sent, regardless of who or what triggers the delivery. (FR-9)
- **FR-024**: A delivery MUST be applied only if it is authentic for an active link, names an active bridge of that link that is open in the delivery's direction, and concerns a topic that is already shared on that bridge (sent by this site on that bridge, or first received on that bridge) or a new partner topic for that bridge. A delivery naming any other local topic or post MUST be refused and MUST NOT cause that topic to become shared. (§7.3, narrowed)
- **FR-025**: Each delivery MUST be applied at most once. Duplicates MUST be ignored, and deliveries older than the retention period for received deliveries (30 days) MUST be refused. (§7.3)
- **FR-026**: Changes to one topic MUST be applied in the order they were queued by the sender; a reply whose parent has not yet arrived MUST wait and be retried before failing. (§7.4)
- **FR-027**: Mirrored posts MUST be created as their author (see Identity) and MUST appear in normal topic lists, search, digests and notifications on the receiving site. (FR-10)
- **FR-028**: Mirrored posts applied under FR-024 MUST NOT be subject to these local posting rules: trust-level limits, rate limits, slow mode, approval queue, minimum length, new-user link limits. This exemption MUST apply only to posts arriving on an active bridge for topics shared on that bridge; remote authors gain no other ability and no local group membership from it. (FR-11)
- **FR-029**: Replies to a topic that started on this site MUST be appended to that topic; replies to a topic that started on the partner site MUST be appended to this site's copy of it. (FR-12)
- **FR-030**: Formatted content MUST always be produced locally from the mirrored source text, with link previews regenerated locally; formatted content from the partner MUST never be accepted. (FR-13)
- **FR-031**: A shared topic that is moved to a place readable by at least the same audience as the bridged category MUST keep mirroring in both directions. A shared topic moved to a place with a narrower audience, or converted to a personal message, MUST stop mirroring in both directions until it is moved back, and the partner copy MUST be marked as no longer shared. (§5.3 step 5, narrowed)
- **FR-032**: A change applied because it arrived from the partner MUST NOT be sent back to the partner as new activity.
- **FR-033**: Outgoing deliveries MUST be retried with increasing delays for up to 7 days; a partner response indicating the bridge is gone MUST mark the bridge removed locally. (§7.4)
- **FR-034**: Mentions in mirrored posts MUST notify a local person only when they refer to that same person; group-wide mentions in mirrored posts MUST NOT notify anyone.

#### Identity

- **FR-035**: Each remote author MUST have exactly one shadow account per link, named `<partner-username>.<link-handle>` (made unique and valid where necessary), carrying the partner display name and avatar and no email address. (FR-14)
- **FR-036**: Shadow accounts MUST NOT be able to sign in, receive email, be claimed through registration or invitation, or be given credentials by any route. (FR-14)
- **FR-037**: A shadow account's profile card MUST show "Member of <partner title>" with a link to the partner profile, built from the link's partner address. (FR-14)
- **FR-038**: When a remote author's verified email on the partner site matches the verified primary email of an active local account, the local account owner MUST be invited to confirm that the partner identity is theirs. Only after the owner confirms MUST mirrored posts from that identity (past and future, on that link) be attributed to the local account, with the normal notifications, badges and statistics. Until then they remain under the shadow account. (FR-15, changed — see Assumptions)
- **FR-039**: The account owner and site admins MUST be able to remove a pairing; a declined invitation MUST NOT be repeated for the same identity.
- **FR-040**: Finding candidate pairings MUST NOT disclose to the partner site any member's email address or any value from which an email address could feasibly be recovered, and MUST NOT reveal to the partner whether a given person has an account on this site before that person confirms. (§7.3, changed — see Assumptions)
- **FR-041**: Mirrored posts by remote authors and paired accounts MUST show a "via <partner title>" badge. (FR-16)
- **FR-042**: A mirrored post attributed to a paired local account MUST be handled as ordinary member content regardless of the account's local role or trust.
- **FR-043**: Mirrored posts from a shadow or paired account that is suspended or silenced locally MUST NOT be applied, and the refusal MUST be visible to admins.

#### Moderation

- **FR-044**: Each bridge MUST have a local partner-moderators group, created with the bridge, named `<category-slug>-partner-mods` (made unique where necessary), added as a moderation group of the bridged category, visible to staff only, with no owners, and not joinable, requestable, mentionable or messageable by members. (FR-17)
- **FR-045**: Membership of the partner-moderators group MUST follow the partner's reports of who moderates its side of the bridge: reported moderators' local accounts for that link (shadow, or pairing confirmed under FR-038) are added; people the partner reports as no longer moderating are removed promptly, without depending on them posting again. (FR-18, tightened)
- **FR-046**: Membership of the partner-moderators group MUST be changeable only by the bridge's own reports and by local site admins. Site admins MUST be able to remove and block an individual so that later reports do not re-add them.
- **FR-047**: When a bridge or its link is removed, the partner-moderators group MUST stop being a moderation group of the category and MUST be emptied.
- **FR-048**: Closing, archiving, pinning, unlisting, deleting, recovering and moving (within the bridged tree) mirrored topics and posts MUST be mirrored to the other site, subject to FR-024. (FR-19)
- **FR-049**: A flag on a mirrored post MUST create a review item on both sites; handling it on one MUST apply the post-level outcome on the other and close its item. Account-level actions (suspend, silence, delete user) MUST NOT cross sites, and the identity of the person who flagged MUST NOT be sent to the partner. (FR-19, narrowed)
- **FR-050**: What a partner moderator can do locally MUST be exactly what category group moderation already allows for the bridged category, and nothing more. (§10)

#### Media

- **FR-051**: Images and attachments in mirrored posts, up to `community_links_upload_max_size_mb` (default 25, maximum 100), MUST be copied to local storage and the post MUST refer to the local copy, so the post is self-contained and works with secure uploads. (FR-20, G6)
- **FR-052**: Files (including avatars) MUST be fetched only from the partner's own host and the upload hosts in its current published description. (FR-21)
- **FR-053**: A partner host that resolves to a private network address MUST be reachable by this feature only after a local site admin has approved that specific host for that specific link. Approval MUST apply only to that link's own fetches. Hosts added by a later refresh of the partner's description MUST require the same approval before use. (§7.2, changed — see Assumptions)
- **FR-054**: No fetch MUST ever be made to loopback, link-local or cloud metadata addresses, and the operator of the hosting infrastructure MUST be able to disable private-network reach for all sites.
- **FR-055**: Redirects during a fetch MUST be followed only (at most 3) to hosts allowed for that link under FR-052–FR-054.
- **FR-056**: Unencrypted downloads MUST be accepted only from hosts approved under FR-053, and only for media; every imported file MUST be checked against the fingerprint announced in its authenticated delivery and discarded on mismatch. (§9, narrowed)
- **FR-057**: Imported files MUST obey the receiving site's accepted file types; files that fail any check MUST leave the post otherwise intact with the original reference, and the failure MUST be recorded. (§9)
- **FR-058**: A site MUST make non-public media available to a partner only for files referenced by posts shared with that partner.

#### Ending a link

- **FR-059**: When a site admin removes a link, the site MUST mark all its bridges removed, cancel its pending outgoing deliveries, notify the partner with an authenticated removal notice, and from that moment apply nothing from that partner — irrespective of when a delivery claims to have been queued. (G5, §5.5; §11 "72 hours" not adopted — see Assumptions)
- **FR-060**: On receiving an authentic removal notice, a site MUST mark the link and its bridges removed.
- **FR-061**: Topics shared on a removed link or bridge MUST remain in place, MUST NOT accept further contributions from remote authors, and MUST show "This conversation was shared with <partner> until <date>". (§5.5)

#### Configuration, audit and visibility

- **FR-062**: The feature MUST be off by default and controlled by `community_links_enabled`; enabling it MUST require category group moderation to be on, prompting the admin to enable it. (§11)
- **FR-063**: The settings `community_links_max_links` (10), `community_links_upload_max_size_mb` (25, max 100) and `community_links_backfill_topics` (30) MUST be available to site admins. (§11)
- **FR-064**: The staff action log MUST record: link invited, accepted, removed; secret rotated; private-network host approved or revoked; bridge proposed, accepted, paused, resumed, removed; restricted category offered; partner moderator blocked. (§12)
- **FR-065**: Site admins MUST have an activity page per link showing deliveries in and out per day, failures with the latest error, refused deliveries, and median delivery latency, covering 30 days. (§12)
- **FR-066**: The feature MUST make the following measurable: sites with at least one active link; bridges per link; mirrored posts per week; share of mirrored posts attributed to paired accounts versus shadow accounts; time to first reply on bridged versus non-bridged topics. (§12)

### Key Entities *(include if feature involves data)*

- **Link**: The relationship between this site and one partner site. Holds the partner's identifier, title, address, announced upload hosts, which private-network hosts an admin has approved, a short handle, the protected shared secret (and, for 24 hours after rotation, the previous one), status (pending, active, removed), removal date and who created it.
- **Link invitation**: The one-time, 7-day code that lets a specific partner address complete a link.
- **Bridge**: An agreement on one link to share one local category (and eligible subcategories) with one partner category. Holds direction (two-way, receive only, send only), status (proposed, active, paused, removed), who proposed and accepted it, and its partner-moderators group.
- **Shared topic**: The record that a local topic is shared on a particular bridge, and which site and topic it originated from. Exists only for topics this site sent on that bridge or first received on it; at most one per topic.
- **Shared post**: The record that a local post corresponds to a post on the origin site.
- **Remote author**: A person on the partner site as seen through one link, tied to their shadow account and, when confirmed by the owner, to a paired local account.
- **Pairing invitation / pairing**: A local account owner's pending, confirmed or declined decision that a remote author is them.
- **Partner-moderators group**: The local staff-visible group, one per bridge, whose members are the partner's moderators for that bridge.
- **Delivery**: One change sent or received on a link, with its unique identifier, direction, kind, status, attempts, latest error, and queued/applied times. Kept 30 days for duplicate detection and the activity page.
- **Offered category**: A local category that linked partners may see by name and propose a bridge to.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new topic, reply, edit or moderation action in a bridged category is visible on the partner site within 10 seconds for 95% of changes when both sites are reachable.
- **SC-002**: For any shared topic on an active two-way bridge, both sites show the same posts in the same order with the same content and the same open/closed state once deliveries have settled (100% in acceptance testing).
- **SC-003**: Two admins can link their sites in under 5 minutes, and a bridge manager can propose a bridge in under 2 minutes, without documentation.
- **SC-004**: After a link is removed, zero further changes from the partner are applied and zero are sent, measured from the moment removal is confirmed.
- **SC-005**: 100% of deliveries that reference content outside the bridge they arrive on, lack valid authentication, or repeat an earlier delivery are refused and change nothing.
- **SC-006**: At least 99% of images and attachments within the size and type limits in mirrored posts are available from the receiving site, and remain available with the partner site unreachable.
- **SC-007**: A site sustains 20 incoming deliveries per second from one partner without noticeable slowdown for people browsing and posting.
- **SC-008**: No member's email address can be learned by a partner site from anything this feature sends, and no mirrored post is ever attributed to a local account whose owner has not confirmed the pairing.
- **SC-009**: No fetch made by this feature reaches a private network address that a local admin has not approved for that link (0 in security testing).
- **SC-010**: 90 days after general availability: 150 sites have an active link; cross-site replies are at least 30% of replies in the lead design partner's bridged categories; support tickets tagged `cross-post` / `mirror-category` are down 50% from the Q3 2026 level.
- **SC-011**: At least 60% of people invited to pair their accounts confirm within 30 days of the invitation.

## Assumptions

### Decisions that differ from the PRD

The PRD is approved for build, and nobody was available to consult. The points below are places where implementing the PRD as worded would let a partner site, or someone who controls one, act outside what the local site agreed to share. Each was resolved in the narrowest way that keeps the PRD's goal; each should be confirmed with the PM (Elena Marsh), eng lead (Kwame Asante) and the hosting reviewer (Rafael Lindqvist) before planning.

1. **Pairing accounts needs the owner's one-time confirmation (PRD FR-15, G3; here FR-038–FR-040).** The PRD attributes a mirrored post to a local account whenever the partner sends a matching email fingerprint. The partner site alone decides what fingerprint to send, so any partner (or anyone able to set an email there) could publish posts as any local member, including admins, and — with PRD FR-18 — have that local account made a category moderator. This specification keeps automatic *detection* but requires the local account owner to confirm once. This costs G3's "no extra steps" a single click per person per link.
2. **Email fingerprints must not be recoverable (PRD §7.3, §8; here FR-040).** The PRD sends an unsalted fingerprint of every author's email with every delivery. Such fingerprints can be reversed by guessing addresses, and would reveal to the partner the emails of members who only use one site. The specification states the outcome required and leaves the mechanism to planning; the PRD's proposed fingerprint and the matching column on the email table do not meet it as described.
3. **Deliveries may only touch topics already shared on their bridge (PRD §7.3, §8; here FR-024).** The PRD resolves "a topic that started on our site" by its id alone and starts tracking a local topic when the partner first replies to it. A partner could then post into, moderate, and begin receiving every later post of any local topic, including private categories and personal messages.
4. **Moving a topic to a narrower audience stops mirroring (PRD §5.3 step 5, §8; here FR-031).** The PRD mirrors a shared topic "wherever it lives now". A moderator moving a thread into a staff-only category would keep sending the staff discussion to the partner. The PRD's own example (move to a sibling "Archive" category) still works.
5. **Restricted subcategories are not swept in (PRD FR-5; here FR-016).** A later-created subcategory with tighter access than its bridged parent would otherwise be shared automatically.
6. **Private-network hosts need per-link admin approval (PRD §7.2, §9; here FR-053–FR-056).** The PRD makes any host named in the partner's self-published description reachable even at private addresses, and refreshes that list daily without review. A partner could name internal hosts of *our* network, have the site fetch them and publish the result as an attachment. Approval is per host and per link, never covers loopback, link-local or metadata addresses, and can be switched off by the hosting operator; design partners on private networks (Northwind's MinIO host) are served by one approval at link time.
7. **Unencrypted transport only for approved internal media (PRD §9; here FR-010, FR-056).**
8. **Nothing is accepted after a link is removed (PRD §11 "Delivery after a link ends"; here FR-059).** The PRD accepts, for 72 hours, deliveries whose own timestamp predates the removal. The timestamp is written by the sender, so this would let a removed partner keep posting for three days, and it contradicts G5. Replies still in transit at removal are lost; this is called out to admins in the removal confirmation.
9. **Partner moderators (PRD FR-17, FR-18; here FR-044–FR-047).** Kept as designed, with three additions: removal does not wait for the person's next post, local admins can block an individual, and the group is detached and emptied when the bridge or link ends (the PRD does not say what happens to it).
10. **Flags (PRD FR-19; here FR-049).** Only post-level outcomes cross; account-level penalties and the flagger's identity stay local.
11. **Offered categories (PRD §5.2; here FR-013).** The PRD's wording ("categories visible to everyone who can see them on the partner site") is ambiguous. Resolved as: categories readable by all members are offered by default; group-restricted ones only when a bridge manager opts in; the list is never public.
12. **Imported files obey local file-type rules; avatars obey the same host rules as attachments (PRD §9; here FR-052, FR-057).** The PRD's exemption from local posting rules (FR-11) is read as covering exactly the rules it lists.

One PRD decision is kept as written although it carries risk and deserves an explicit sign-off: non-admin bridge managers can share a group-restricted category with another site, whose own category settings then decide who reads it. This specification adds an explicit audience confirmation (FR-015), logging (FR-064) and admin visibility and removal (FR-019), but does not require admin approval, because the PRD is emphatic that admins should not be in the loop for each bridge.

### PRD open questions, resolved for v1

- **Badge customisation (Q1)**: not customisable in v1; the badge shows the partner title. Planned for v1.1.
- **Backfill of closed topics (Q2)**: closed topics are included, with their closed state, so both sides read the same (G1).
- **Shadow usernames (Q3)**: the dotted form `maya.nwc`; the `@` form clashes with mentions.
- **Mirrored-topic counts on the category list (Q4)**: not shown in v1.

### Other assumptions

- Both sites run Discourse with this feature enabled at a compatible version; other software is out of scope.
- Out of scope for v1: personal messages, chat, whole-site mirroring; likes, reactions, poll votes and solved status; bridging tags; linking more than two sites in a ring; merging accounts across sites.
- Each site keeps its own accounts; this feature only decides which local account a mirrored post belongs to.
- A partner site is trusted to report honestly who authored and who moderates content *within bridges it is party to*; it is not trusted beyond them.
- "Active local account" means activated, not staged, suspended, silenced or anonymised; "verified email" means an address the person has confirmed on that site.
- Mirrored topics carry the permissions of the local category they are filed in on each side.
- Edits made on one site by someone other than the author (for example a category moderator) are mirrored like other edits and attributed in edit history.
- Category group moderation is the existing capability that defines both who is a bridge manager and what partner moderators can do; today it does not give access to category settings, so bridge management needs its own narrowly scoped access (FR-014).
- Received and sent delivery records are kept 30 days.
- Rollout: beta with design partners on 8 Feb 2027; general availability on 22 Mar 2027 with the 3.7 release, on Business and Enterprise hosting plans and for self-hosters.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so no constitution principles were applied.
