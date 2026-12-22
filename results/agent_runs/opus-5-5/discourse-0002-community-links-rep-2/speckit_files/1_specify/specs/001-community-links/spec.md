# Feature Specification: Community Links — bridge categories between Discourse communities

**Feature Branch**: `001-community-links`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) below." — PRD "Community Links: bridge categories between Discourse communities", v1.2 (Approved for build). It ships as a bundled plugin, off by default. Beta is 8 Feb 2027 and GA is 22 Mar 2027.

## Overview

Community Links lets two Discourse sites work as neighbours. A site admin **links** their site with a partner community's site once. After that, the people who run a category can **bridge** it to a category on the partner site. Topics, replies, edits and moderation in a bridged category appear on both sites within seconds. Authors are shown as who they are on their home community. Members keep their own site, account and notification settings.

**Trust boundary (applies to the whole spec).** The partner site is run by a different organisation. Its admins, its software, or an attacker who has taken control of it can send anything. Anything that comes from the partner is **untrusted input**. This includes deliveries, author blocks, manifests, category lists, uploads, timestamps and claims about identity or moderator status. Partner input may change content that the partner is responsible for. It must never give the partner powers over our site beyond the bridged content. Several PRD mechanisms would break this rule as written. Where that happens, this spec narrows the mechanism and records the decision under **Security decisions (deviations from the PRD)**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two sites (Priority: P1)

Admin A invites a partner community. A link code is generated and shown once. Admin A sends the code to Admin B outside Discourse. Admin B pastes the code, sees the partner's title, logo and base URL, and confirms. Both sites now hold an **active** link with a shared secret that only the two sites know.

**Why this priority**: Nothing else works without a link (G2). The link is also the root of trust for everything that crosses between the sites.

**Independent Test**: Link two test sites using a code and confirm that both show the link as active. Confirm that an expired, reused, or wrong code is rejected. Confirm that a non-admin cannot reach any link screen.

**Acceptance Scenarios**:

1. **Given** Admin A has fewer than the maximum number of links, **When** they invite a partner by base URL and display name, **Then** a single-use link code valid for 7 days is shown once, and a **pending** link appears in the list.
2. **Given** a valid code, **When** Admin B accepts it and confirms the partner details, **Then** both sites show the link as **active**. Both sites also hold the same link secret, and that secret has never been shown to anyone or sent outside the handshake.
3. **Given** a code that is used, expired, or tampered with, **When** someone tries to accept it, **Then** the handshake fails and no link is created on either side.
4. **Given** an active link, **When** Admin A rotates the secret, **Then** new deliveries use the new secret, and deliveries signed with the old secret are accepted for no more than 24 hours.
5. **Given** a non-admin user (this includes category moderators), **When** they try to invite, accept, rotate or remove a link, **Then** the request is denied.

---

### User Story 2 - Bridge a category and mirror conversations (Priority: P1)

A bridge manager proposes a bridge from a category they moderate to a category that the partner offers. They choose a direction: two-way (the default), receive only, or send only. The partner's bridge manager accepts. Recent topics are backfilled. From then on, new topics, replies and edits appear on the other site within seconds, attributed to their authors with a "via <Partner>" badge. Readers on the receiving site get their usual notifications.

**Why this priority**: This is the core value (G1). The PRD's three shapes all depend on it: employee ↔ public, hub ↔ members, and vendor ↔ partner.

**Independent Test**: On two linked sites, bridge two categories two-way. Create a topic on A, reply on B and edit on A. Check that both sites show the same posts in the same order with the same content. Check that the author of a reply on one site gets a reply notification on their own site.

**Acceptance Scenarios**:

1. **Given** an active link, **When** a bridge manager proposes a bridge and the partner's bridge manager accepts, **Then** the bridge becomes **active** on both sites, and up to `community_links_backfill_topics` recent topics (30 by default) are mirrored in the chosen direction(s), with all their visible posts.
2. **Given** an active two-way bridge, **When** Maya creates a topic on the public site, **Then** the topic appears on the employee site within seconds, attributed to her with a "via Northwind Community" badge.
3. **Given** that mirrored topic, **When** Arjun replies on the employee site, **Then** the reply appears in Maya's original topic on the public site, and Maya gets her normal reply notification.
4. **Given** a mirrored post, **When** its author edits the title, body or tags, **Then** the edit appears on both sites.
5. **Given** a receive-only bridge on our side, **When** local members post in the bridged category, **Then** nothing is sent to the partner.
6. **Given** a bridged category, **When** someone posts a whisper, a hidden post or a small action, or sends a PM, **Then** none of it is sent.
7. **Given** a mirrored post that contains formatting, oneboxes or embedded HTML, **When** it is shown on the receiving site, **Then** it was rendered by the receiving site's own pipeline from the raw text, and any HTML the partner rendered was ignored.

---

### User Story 3 - Mirrored content stays inside the bridge (Priority: P1)

Only content that a bridge manager chose to share leaves our site. The partner can only affect content that the bridge covers. If a topic moves out of the bridged tree, mirroring stops for that topic. Private subcategories are not shared just because they sit under a bridged parent.

**Why this priority**: G2 ("bridged by choice") only works if this holds. Without it, a moved topic or a forged reference leaks private content to another organisation, or lets the partner change our content that is not bridged.

**Independent Test**: Send crafted deliveries from a test partner that point at local topic and post ids outside the bridge. Check that each one is rejected. Move a bridged topic into a staff-only category, then check that nothing more is sent for it.

**Acceptance Scenarios**:

1. **Given** a delivery whose topic reference names one of our topics that is not a mirrored topic of this bridge, **When** it is received, **Then** it is rejected and nothing changes. This covers our private categories, our PMs, and topics on other bridges.
2. **Given** a delivery that tries to edit, delete or recover one of our locally authored posts, **When** it is not a moderation action that this spec allows (Story 5), **Then** it is rejected.
3. **Given** a mirrored topic, **When** a moderator moves it out of the bridged category tree, **Then** the partner receives a "moved out of bridge" event, no more content is sent for that topic, and partner deliveries for it are rejected. **When** it is moved back into the bridged tree, **Then** mirroring resumes.
4. **Given** a bridged category, **When** a subcategory under it is created or exists with read access stricter than the bridged category, **Then** that subcategory is not mirrored unless a bridge manager explicitly includes it.
5. **Given** a partner whose category list is requested, **When** the request is not signed with a valid link secret, **Then** it is refused. A valid request returns only the categories that the partner offers for bridging.

---

### User Story 4 - One person, one identity (Priority: P2)

A remote author who has no account on our site appears as a **shadow user**, for example `maya.nwc`. A shadow user has the partner display name and avatar, a "Member of <Partner>" profile note, no email address, and no way to log in. Someone who has accounts on both sites can link them once, with explicit confirmation. Their mirrored posts then appear under their own local account, with the normal notifications, badges and stats.

**Why this priority**: G3, and the Lumen partner's main ask. It is P2 because mirroring already works with shadow users. Account matching adds convenience and carries impersonation risk, so it must be opt-in and verified.

**Independent Test**: Send posts from an unknown remote author and check that one shadow user is created and reused. Link a dual-account user through the confirmation flow and check that their later mirrored posts are attributed to their local account. Send a forged author block that claims an unlinked local user's identity and check that it falls back to a shadow user.

**Acceptance Scenarios**:

1. **Given** a remote author seen for the first time on a link, **When** their post is applied, **Then** a shadow user is created with username `<partner-username>.<link-handle>`. The shadow user has no email and cannot log in. Later posts from the same remote user on that link reuse the same shadow user.
2. **Given** a local user who has confirmed an account link with their partner account (see FR-030), **When** that remote user's post is mirrored in, **Then** it is created as the local user, and the local user gets the normal notifications, badges and stats.
3. **Given** a delivery whose author block carries an email hash or username that matches a local user who has **not** confirmed a link with that remote user, **When** it is applied, **Then** the post is attributed to a shadow user, never to the local user.
4. **Given** any local staff account (admin or moderator), **When** a partner delivery claims to be authored by it, **Then** the post is never attributed to the staff account unless that staff member confirmed the account link themselves.
5. **Given** a shadow user's partner display name that imitates a local user or staff member, **When** it is shown, **Then** the "via <Partner>" badge and the `.handle` username suffix make it clear that the author is remote.

---

### User Story 5 - Moderation travels (Priority: P2)

Moderators on either side keep mirrored conversations clean. When a topic is closed, pinned, unlisted or archived, or a post is deleted or recovered, the change is mirrored. A flag on a mirrored post appears in both review queues. Resolving it on one side resolves it on the other. Partner moderators can act on mirrored content **only inside the bridged tree**, and their moderator powers are granted by our side, not claimed by the partner.

**Why this priority**: G4. Without it, the two copies of a conversation drift apart and spam lingers on one side.

**Independent Test**: Close a mirrored topic on B and check that it is closed on A. Flag a mirrored post on A and resolve the flag on B, then check that the flag is resolved on A. Send a delivery claiming `moderator: true` for a local account and check that our site grants no local moderation rights without local approval.

**Acceptance Scenarios**:

1. **Given** a mirrored topic, **When** a moderator on either site closes, pins, unlists, archives or moves it within the bridged tree, **Then** the same change appears on the other site.
2. **Given** a mirrored post, **When** a moderator deletes or recovers it, **Then** the other site deletes or recovers its copy.
3. **Given** a flag on a mirrored post, **When** it is raised on one site, **Then** a review item appears on both sites. **When** either side resolves it, **Then** it is resolved on both.
4. **Given** a delivery whose author claims to be a partner moderator, **When** the author resolves to a shadow user, **Then** the shadow user is added to the bridge's partner-mods group. That group can moderate only the bridged category tree, and its members can only act through the bridge, never by logging in.
5. **Given** a delivery that claims partner-moderator status for an author who resolves to a **linked local account**, **When** it is applied, **Then** the local account is not added to any group automatically. A bridge manager on our side receives a pending request to approve or decline.
6. **Given** a moderation event from the partner, **When** it targets content outside the bridged tree, or it would need powers beyond category moderation of the bridged tree, **Then** it is rejected.

---

### User Story 6 - Self-contained media (Priority: P2)

Images and attachments in mirrored posts are downloaded and re-hosted on the receiving site, and the post is rewritten to point at the local copy. The copy keeps working if the partner moves storage, sits on a private network, or disappears (G6).

**Why this priority**: This is Northwind's main ask ("attachments included"). Without it, mirrored posts break over time.

**Independent Test**: Mirror a post with an image and an attachment from the partner's announced upload host. Check that both are stored locally and that the post references the local copies. Take the partner offline and check that the post still renders. Check that an upload URL on an unannounced host, a host that resolves to a blocked internal address, or a redirect to such a host is not fetched.

**Acceptance Scenarios**:

1. **Given** a mirrored post with an upload on the partner base host or on an announced upload host, **When** it is applied, **Then** the file is downloaded (up to the size limit) and stored locally under the resolved author, and the post points to the local upload.
2. **Given** an upload URL on any other host, **When** it is applied, **Then** the file is not downloaded and the original URL stays in the post as an external link.
3. **Given** an upload whose host, or any redirect hop, resolves to an address in the site's blocked internal ranges, **When** that host has not been approved by a local admin for this link (FR-040), **Then** the download is refused and the error is recorded on the delivery.
4. **Given** an upload whose file type is not allowed locally, or whose size exceeds `community_links_upload_max_size_mb`, **When** it is applied, **Then** it is not imported and the error is recorded.

---

### User Story 7 - Pause, remove and unlink (Priority: P2)

Bridge managers can pause or remove a bridge. Either site admin can remove a link. From that moment, nothing more crosses in either direction (G5). Mirrored topics stay, read-only for remote authors, with the notice "This conversation was shared with <Partner> until <date>".

**Why this priority**: Organisations need an immediate kill switch they can trust.

**Independent Test**: Remove a link on A. Check that A sends `link_removed` and stops sending immediately, and that every later partner delivery is rejected, including ones with a backdated `queued_at`. Check that both sites show the end-of-sharing notice.

**Acceptance Scenarios**:

1. **Given** an active bridge, **When** a bridge manager pauses it, **Then** nothing is sent or applied for it. Outbound changes are held on the sender for up to 7 days and sent in order if the bridge resumes; changes held longer are dropped.
2. **Given** an active link, **When** either admin removes it, **Then** all its bridges are removed, pending outbound deliveries are cancelled, and a signed `link_removed` is sent to the partner.
3. **Given** a removed link, **When** any delivery arrives for it, **Then** it is rejected, whatever its claimed `queued_at`.
4. **Given** a removed link, **When** a user views a formerly mirrored topic, **Then** both sites show the end-of-sharing notice, and remote authors cannot add to the topic.
5. **Given** the partner answers a delivery with "gone", **When** that response is received, **Then** the bridge is marked removed on our side.

---

### User Story 8 - Link activity and audit (Priority: P3)

Site admins see, for each link: the partner title, base URL, status, number of bridges, last successful delivery in each direction, deliveries per day, failures with their last error, and median delivery latency. Link and bridge actions are recorded in the staff action log.

**Why this priority**: Operability and accountability. The feature works without this page, but it is hard to support or audit.

**Independent Test**: Run deliveries in both directions, force a few failures, and check that the activity page and staff action log show them.

**Acceptance Scenarios**:

1. **Given** links with activity, **When** an admin opens Community links, **Then** each link shows status, bridge count and last successful delivery in each direction.
2. **Given** these actions: link invited, accepted, removed or secret rotated; bridge proposed, accepted, paused or removed; account link confirmed or revoked; partner-mod approval granted, **When** any of them happens, **Then** a staff action log entry records who did it and when.

---

### Edge Cases

- **Forged or replayed delivery**: A bad signature, an unknown link, or a reused delivery id is rejected. A duplicate delivery id is dropped and has no effect.
- **Out-of-order delivery**: A reply arrives before its parent. The receiving site waits and retries up to 10 times, 30 s apart, then records a failure. Deliveries for the same topic are applied in the sender's order.
- **Forged references**: A delivery uses one of our own topic or post ids in a reference. It is accepted only if that id is a mirrored item of the same bridge (Story 3).
- **Category path abuse**: A delivery names subcategories that do not exist yet. Missing subcategories are created under the mirrored category, with the parent's permissions, within the platform's nesting limit and a cap of 50 auto-created subcategories per bridge. A path that is too long, or one that exceeds the cap, files the topic in the mirrored category itself.
- **Topic moved between bridges or out of the tree**: Each topic belongs to at most one bridge. A topic moved into a different bridged category keeps its original bridge until it leaves that bridge's tree. Mirroring then stops, and it does not start on the new bridge.
- **Mention flooding**: Mirrored raw text that mentions groups or many users is limited by the site's normal mention limits. Group mentions in mirrored posts do not notify group members unless the remote author resolves to a linked local user who may mention that group.
- **Username collision**: `<partner-username>.<handle>` is already taken locally. A numeric suffix is added, and the shadow user stays tied to (link, remote user id).
- **Partner changes username or avatar**: The shadow user's name and avatar update on the next delivery. Its link to the remote user id stays the same.
- **Manifest change**: The daily refresh finds new upload hosts. New public hosts take effect automatically. New hosts that resolve to blocked internal addresses need local admin approval before they can be used (FR-040).
- **Secret rotation race**: Deliveries signed with the previous secret are accepted for 24 hours only.
- **Inbox flood**: The partner sends more than the expected rate (≤ 20 deliveries/s) or very large bodies. The excess is rate-limited, and oversized bodies are rejected.
- **Plugin disabled**: Nothing is sent, the inbox and category endpoints are unavailable, and the public manifest is not served.
- **Category group moderation off**: Bridges cannot be created until a site admin turns it on, and the admin is asked to do so.
- **Upload already imported**: An imported upload comes back on an edit. It is deduplicated by content checksum and not re-created.
- **Bridge removed while deliveries are in flight**: Queued deliveries for it are dropped on both sides.

## Requirements *(mandatory)*

### Functional Requirements

#### Linking

- **FR-001**: Only site admins MUST be able to invite, accept, remove, and rotate the secret of a link. A site MUST hold at most `community_links_max_links` links that are not removed (default 10).
- **FR-002**: A link code MUST be single-use, expire after 7 days, be shown once, and be stored only in a form that cannot be reversed.
- **FR-003**: The link secret MUST be generated freshly during the handshake. It MUST NOT be derivable from the link code alone, MUST be stored encrypted, and MUST never be shown in the UI. The link code only proves that the handshake was authorised.
- **FR-004**: The handshake and all later traffic between partner sites (inbox deliveries, category lists) MUST use HTTPS with certificate verification.
- **FR-005**: The link list MUST show per link: partner title, base URL, status (pending / active / removed), number of bridges, and last successful delivery in each direction.
- **FR-006**: Admins MUST be able to rotate a link's secret. Deliveries signed with the previous secret MUST be accepted for no more than 24 hours after rotation.

#### Bridges

- **FR-007**: Bridge managers MUST be able to propose a bridge from a category they moderate to a category that the partner offers, choosing two-way (the default), receive only, or send only. Bridge managers are members of the category's moderation groups, or site admins.
- **FR-008**: A bridge MUST become active only after a bridge manager on each side has accepted it.
- **FR-009**: A bridge MUST cover the category and its subcategories, including subcategories created later. The exception is a subcategory whose read access is stricter than the bridged category's. Such a subcategory MUST be excluded unless a bridge manager explicitly includes it. On the receiving side, mirrored subcategories MUST be created on first use under the mirrored category with the mirrored category's permissions, subject to the edge-case limits.
- **FR-010**: Bridge managers MUST be able to pause, resume and remove a bridge. While a bridge is paused, nothing is sent or applied. Outbound changes are held for up to 7 days.
- **FR-011**: Each topic MUST be mirrored on at most one bridge.
- **FR-012**: The partner's list of offered categories MUST require a request signed with a valid link secret. It MUST list only categories that the offering site has made available for bridging. By default, these are categories that anonymous visitors can read; admins may add others explicitly.

#### Mirroring

- **FR-013**: In a bridge's direction(s), the following MUST be mirrored: new topics, replies, edits (title, body, category within the bridged tree, tags), topic status changes (closed, pinned, unlisted, archived), post deletions and recoveries, and topic moves out of and back into the bridged tree.
- **FR-014**: Whispers, hidden posts, small-action posts and PMs MUST never be sent. Outbound content MUST be limited to what a user who can read the bridged category can see. Running as a system account MUST NOT widen what is sent.
- **FR-015**: Outbound deliveries for a topic MUST be sent only while the topic is inside the bridged tree, and only for content created or changed while it was there. When a topic moves out, a single "moved out" event MUST be sent, and mirroring for it MUST stop until it returns.
- **FR-016**: Inbound deliveries MUST be applied only to: (a) local copies of partner-origin topics and posts created by this bridge; or (b) our own topics that are currently mirrored on this bridge and inside its tree. For (b), the only allowed changes are appending replies and the moderation actions in FR-034. A delivery that refers to any other local topic or post MUST be rejected. A partner reply that names one of our topics MUST NOT start tracking that topic.
- **FR-017**: Inbound edits, deletions and recoveries of post content MUST apply only to posts that originated on the partner. Locally authored posts can be changed by the partner only through the moderation actions in FR-034.
- **FR-018**: Mirrored posts MUST appear in normal topic lists, search, digests and notifications on the receiving site.
- **FR-019**: Mirrored posts MUST skip local trust-level limits, rate limits, slow mode, the approval queue, minimum length rules and new-user link limits. They MUST still pass local checks on mention limits, allowed upload types and sizes, maximum post length, and watched words that block content.
- **FR-020**: A remote author MUST be able to post in a bridged category only through the bridge. This MUST NOT grant posting rights anywhere else on the site.
- **FR-021**: HTML rendered by the partner MUST never be accepted. Raw text MUST be rendered by the receiving site, and oneboxes MUST be regenerated locally.
- **FR-022**: Deliveries for the same topic MUST be applied in the sender's order. A delivery whose parent is missing MUST be retried up to 10 times, 30 s apart.
- **FR-023**: Outbound deliveries MUST be retried with backoff (from 1 minute up to 6 hours) for up to 7 days. A "gone" response MUST mark the bridge removed locally.
- **FR-024**: Inbound deliveries MUST be authenticated with an HMAC of the raw body under the link secret, compared in constant time. Duplicate delivery ids MUST be dropped for 30 days. Inbound deliveries MUST be rate-limited per link, and request bodies MUST be size-limited.
- **FR-025**: Inbound deliveries MUST be accepted only for an active link and an active bridge on that link, in a direction the bridge allows.

#### Identity

- **FR-026**: Each remote author who is not a linked local user MUST get one shadow user per (link, remote user id). The shadow user has username `<partner-username>.<link-handle>` (with collision suffixing), the partner display name and avatar, staged status and no email. It MUST be unable to log in, receive email, or be unstaged by registration.
- **FR-027**: A shadow user's profile card MUST show "Member of <Partner>" with a link to their partner profile.
- **FR-028**: Mirrored posts by shadow users and by linked local users MUST show a "via <Partner>" badge.
- **FR-029**: A mirrored post MUST be attributed to a local account only if that local user has confirmed an account link with that remote user on that link (FR-030). An email hash, username or display name in the author block MUST NOT, on its own, cause attribution to a local account.
- **FR-030**: A local user MUST be able to link their account to their account on a linked partner site with an explicit, two-sided confirmation. They confirm on our site while logged in, and the partner confirms the same person while logged in there. The local user MUST be able to revoke the link at any time. An email-hash match MAY be used only to *suggest* a link to the local user. It MUST never create one.
- **FR-031**: A user's email hash MUST be sent to a partner only if that user has opted in to account-link suggestions for that link. Otherwise the author block MUST omit it.

#### Moderation

- **FR-032**: Each bridge MUST have a local `<category-slug>-partner-mods` group. It is created with the bridge, added as a moderation group of the bridged category only, visible to staff only, and has no owners. Its powers MUST be exactly what category group moderation allows for that category tree.
- **FR-033**: A partner claim of `moderator: true`/`false` MUST add or remove **shadow users** in the partner-mods group automatically. For **linked local accounts**, the claim MUST only create a pending request. A local bridge manager approves or declines it, and the account is removed automatically when a later delivery says `moderator: false`. Partner claims MUST never grant site-wide staff status or membership of any other group.
- **FR-034**: Moderation actions (close, pin, unlist, archive, delete, recover, move within the bridged tree) on mirrored topics and posts MUST be mirrored to the other site. An inbound moderation action MUST be applied only if its target is inside the bridged tree and the acting author resolves to a member of the bridge's partner-mods group.
- **FR-035**: A flag on a mirrored post MUST create a review item on both sites. Resolving it on one site MUST resolve the matching item on the other site. Partner resolutions MUST be applied only to review items for mirrored posts on that bridge.

#### Media

- **FR-036**: Uploads in mirrored posts, up to `community_links_upload_max_size_mb` (default 25, max 100), MUST be downloaded, re-hosted locally, and the post rewritten to point at the local upload. Secure-upload rules of the receiving category MUST apply.
- **FR-037**: Uploads MUST be downloaded only from the partner's base host or the upload hosts announced in its manifest. Every redirect hop MUST be checked against the same rules, and downloads MUST follow at most 3 redirects.
- **FR-038**: Imported uploads MUST obey local allowed file types and size limits. A failed import MUST leave the original URL in the post and record the error on the delivery.
- **FR-039**: Upload downloads SHOULD use HTTPS. Plain HTTP MUST be allowed only for hosts that a local admin has approved for this link (FR-040).

#### Network reachability

- **FR-040**: By default, fetches made for a link (manifest, categories, uploads) MUST follow the site's normal outbound protections, which block private and internal addresses. A host announced by the partner MUST NOT be allowed to reach private addresses just because the partner announced it. A local site admin MAY approve specific hosts per link to be reached at private addresses, for example Northwind's `minio.corp.northwind.example`. Approvals MUST be explicit, listed on the link, and logged. Link-local, loopback and cloud metadata addresses MUST never be reachable, even with approval.
- **FR-041**: When the daily manifest refresh finds new upload hosts that need private-address access, the hosts MUST NOT be used for private access until a local admin approves them. Admins MUST be shown that approval is pending.

#### Unlinking

- **FR-042**: When a link is removed, the removing side MUST send a signed `link_removed`, cancel all pending outbound deliveries, and mark all its bridges removed. From that moment, both sides MUST reject every delivery on the link, whatever its claimed send time.
- **FR-043**: After a bridge or link ends, mirrored topics MUST remain, MUST be read-only for remote authors, and MUST show "This conversation was shared with <Partner> until <date>".

#### Settings, audit and activity

- **FR-044**: The feature MUST provide these settings: `community_links_enabled` (default off), `community_links_max_links` (10), `community_links_upload_max_size_mb` (25, max 100), and `community_links_backfill_topics` (30, where 0 disables backfill). Enabling the feature MUST require category group moderation to be on. If it is off, the admin MUST be asked to turn it on.
- **FR-045**: The staff action log MUST record: link invited, accepted, removed, secret rotated, and private-host approved or revoked; bridge proposed, accepted, paused, resumed or removed; partner-mod approval granted or declined.
- **FR-046**: The activity page MUST show per link: deliveries in and out per day, failures with their last error, and median delivery latency. Delivery records MUST be kept for 30 days.
- **FR-047**: Every user-facing string MUST be translatable and use sentence case.

### Key Entities *(include if feature involves data)*

- **Link**: A trust relationship with one partner site. It holds the partner's identity (site id, title, base URL), announced upload hosts, admin-approved private hosts, a short handle, the current and previous secret (encrypted), the rotation time, the status (pending / active / removed), the removal time and the creator.
- **Bridge**: Ties one local category tree to one partner category on a link. It has a unique id, a direction, a status (proposed / active / paused / removed), a partner-mods group, any explicitly included restricted subcategories, the proposer and the acceptance time.
- **Mirrored topic**: Maps a local topic to its bridge and its origin reference (origin site and origin topic id). There is at most one per topic. It also records whether the topic is currently inside the bridged tree.
- **Mirrored post**: Maps a local post to its bridge and its origin reference.
- **Remote user**: Maps (link, remote user id) to the local shadow user, or to a confirmed linked local account, and records when the remote user was last seen.
- **Account link**: A local user's confirmed, revocable link to their account on a partner site.
- **Partner-mod request**: A pending approval for a linked local account that the partner claims is a partner moderator.
- **Delivery**: A record of one inbound or outbound change: link, delivery id, direction, event, status, attempts, last error, queued and applied times. Kept 30 days for deduplication and the activity page.
- **Manifest**: The public description each site publishes: protocol version, site id, title, base URL, logo, upload hosts, and where to find offered categories.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of mirrored changes appear on the partner site within 10 seconds when both sites are healthy.
- **SC-002**: In end-to-end tests, a bridged topic on both sites has the same posts in the same order, the same post bodies, and the same open/closed state after every change type listed in FR-013.
- **SC-003**: Two site admins can link their sites in under 5 minutes, and a bridge manager can propose a bridge in under 2 minutes, without help.
- **SC-004**: After a link is removed, 0 deliveries are applied on either site, including deliveries with backdated timestamps.
- **SC-005**: In security tests, 100% of crafted deliveries that target non-bridged topics or posts, forge local identities, claim moderator rights for local accounts, or point uploads at unapproved internal addresses are rejected with no change on the receiving site.
- **SC-006**: 99% of uploads from approved hosts are re-hosted, and mirrored posts still render fully when the partner is unreachable.
- **SC-007**: Each site sustains 20 inbound deliveries per second without delaying other background work.
- **SC-008**: At GA + 90 days: 150 sites have an active link, Northwind's share of replies that cross sites is ≥ 30% on bridged categories, and support tickets tagged `cross-post` are down 50%.

## Assumptions

### Security decisions (deviations from the PRD)

These narrow PRD mechanisms that, as written, would let a partner site (or someone who has taken control of one) act on our site beyond the bridged content. Each one should be confirmed with the PM and the hosting reviewer during `/speckit-clarify` or planning.

1. **Identity matching by email hash (PRD FR-15) → opt-in, confirmed account links (FR-029–FR-031).** The partner controls the author block. It can compute the SHA-256 of any email it knows, for example a local admin's address, and so post as that local user. It could also exploit partner-side accounts with unverified emails. Unsalted email hashes can also be reversed by guessing, so they are personal data. Matching therefore needs a one-time confirmation by the person on both sites, and hashes are sent only for users who opt in. This still serves Lumen's goal, at the cost of one confirmation per person.
2. **Partner-asserted moderator status (PRD FR-18) → automatic only for shadow users (FR-033).** Without this, a partner could make any of our users, including those matched by forged email hashes, a category moderator on our site.
3. **Topic references by our own ids and "replies follow the topic wherever it lives" (PRD §5.3 step 5, §7.3, §8) → scoped to the bridge (FR-015, FR-016).** As written, the partner could append to, edit or close any of our topics by id, including PMs and topics in private categories. A partner reply could also start tracking any local topic, which would then be sent out. Moving a bridged topic into a private category would also keep sending its content to the partner. The PRD's own FR-8 already lists "moves out of the bridged tree" as an event. We treat that event as the end of mirroring for that topic.
4. **Partner-announced hosts reachable at private addresses (PRD §7.2, §9) → admin-approved per host (FR-040, FR-041).** As written, a partner manifest listing `169.254.169.254`, or a hostname that resolves to our hosting provider's internal services, would let the partner make our site fetch internal resources (SSRF). The daily manifest refresh would let that list change silently. Northwind-style private hosts still work, but a local admin approves them once.
5. **Late deliveries accepted for 72 h after unlink based on `queued_at` (PRD §11) → dropped.** `queued_at` is set by the sender and can be backdated, so this would break G5. Removal is immediate in both directions.
6. **Link secret derived from the link code (PRD FR-1, §5.1) → fresh secret exchanged during the handshake (FR-003).** The code travels outside Discourse (email or chat). Anyone who saw it could otherwise forge deliveries for the life of the link.
7. **Auto-inclusion of subcategories created later (PRD FR-5) → excludes subcategories with stricter read access (FR-009).** Without this, a staff-only subcategory created under a bridged category would be sent to another organisation without anyone choosing to share it.
8. **Partner's offered category list → signed requests, public-by-default offering (FR-012).** This interprets the PRD wording "categories visible to everyone who can see them" so that private category names are not listed to anyone who asks.
9. **Outbound job running as the system user (PRD §7.3) → outbound content limited to what readers of the bridged category can see (FR-014).** This prevents whispers, hidden content and similar posts from leaking because the system user can see everything.
10. **Posting-rule bypass (PRD FR-11) kept, with safety limits retained (FR-019).** Mention limits, upload type and size limits, and watched words that block content still apply, so a partner cannot mass-notify our members or bring in blocked content.
11. **Plain HTTP for upload hosts (PRD §9) → only for admin-approved hosts (FR-039).** Handshake and inbox traffic always use HTTPS.

### Other resolved decisions

- PRD open question 2 (backfill of closed topics): backfill includes closed topics, because the copy should match the original (G1). Admins who want fewer topics can lower `community_links_backfill_topics`.
- PRD open question 3 (shadow username form): `<username>.<handle>` (for example `maya.nwc`). The `@` form clashes with mentions.
- PRD open question 1 (customisable badge) and question 4 (mirrored counts on the category list) are out of scope for v1.
- The link handle is chosen by the admin who accepts or creates the link, and defaults to a short slug of the partner title. It is lowercase alphanumeric, 2–10 characters, and unique per site.
- Pausing holds outbound changes for 7 days. Changes held longer are dropped, and the drop is shown on the activity page.
- Bridge managers can bridge any category they moderate, as the PRD states (§4, Appendix A). Admins see all bridges on the link page and can remove any of them.
- Cap of 50 auto-created subcategories per bridge, within the platform's existing nesting limit.

### Scope and dependencies

- Discourse-to-Discourse only. Mirroring PMs, chat, likes, reactions, poll votes and solved status is out of scope for v1. So are tag bridges and links between more than two sites.
- Each site keeps its own user table. Accounts are never merged.
- Ships as a bundled plugin, off by default. It depends on category group moderation, the existing outbound HTTP protections (blocked internal ranges and per-hop redirect checks), the existing upload, post creation, revision, destruction and topic-status machinery, the webhook-style HMAC signing format, and the staff action log.
- Both sites run a protocol-compatible version of the plugin. The manifest carries a protocol version, and incompatible versions refuse to link.
