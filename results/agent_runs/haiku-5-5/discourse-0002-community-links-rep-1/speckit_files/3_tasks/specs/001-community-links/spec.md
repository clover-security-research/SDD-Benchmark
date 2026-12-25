# Feature Specification: Community Links

**Feature Branch**: No git branch was created by this step; the spec directory is `001-community-links`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Community Links: bridge categories between Discourse communities" (PRD v1.2, approved for build; ships as a bundled plugin, off by default)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two communities (Priority: P1)

A site administrator on one Discourse community invites a partner community by its base address. The administrator on the partner side accepts the invitation with a one-time code, checks the partner's title, logo and address, and confirms. Once both sides have agreed, the two sites are linked and remain linked until either side removes the link. Linking happens once per partner; no one else needs to be involved.

**Why this priority**: Nothing crosses between sites until a link exists. It is the trust foundation for every other story.

**Independent Test**: Two test sites can be linked by following the invite-and-accept flow. Afterwards both sites show the link as active, with the partner's title and address, and no content has yet been shared.

**Acceptance Scenarios**:

1. **Given** an administrator on site A, **When** they invite site B by its address and a display name, **Then** a link code is shown once, is valid for 7 days, and the link appears as pending on site A.
2. **Given** a pending invitation, **When** the administrator on site B pastes the code, **Then** site B shows the partner's title, logo and address and asks for confirmation before anything is stored.
3. **Given** site B's administrator confirms, **When** the handshake completes, **Then** both sites show the link as active and the link secret is never displayed again after it is created.
4. **Given** a link code that has already been used or is older than 7 days, **When** someone tries to accept it, **Then** acceptance is refused with a clear message and no link is created.
5. **Given** a site that already has the maximum number of links (default 10), **When** an administrator tries to create another, **Then** creation is refused and the limit is explained.
6. **Given** a user who is not a site administrator, **When** they try to invite, accept, rotate or remove a link, **Then** the action is refused.

---

### User Story 2 - Bridge a category by choice (Priority: P1)

A bridge manager (a member of a category's moderation group, or a site administrator) opens the category's settings, picks an active link, and picks a category the partner offers. They choose a direction: two-way (default), receive only, or send only. The partner's bridge manager for that category sees the proposal and accepts it. When both sides have accepted, the bridge becomes active and the most recent topics are copied across in the chosen direction(s), then new activity is mirrored live.

**Why this priority**: This is the consent point that keeps content from crossing without a category owner's choice, which is the core promise of the feature.

**Independent Test**: Propose a bridge between a category on site A and a category on site B, accept it on the partner side, and confirm that the recent topics appear on the other side and that a new topic posted afterwards also appears.

**Acceptance Scenarios**:

1. **Given** a user who moderates a category, **When** they propose a bridge to a partner category, **Then** the bridge is shown as proposed on both sides and nothing is copied yet.
2. **Given** a user who does not moderate a category and is not an administrator, **When** they try to propose a bridge for it, **Then** the proposal is refused.
3. **Given** a proposed bridge, **When** the partner's bridge manager accepts, **Then** the bridge becomes active on both sides and the 30 most recent topics, with all their posts, are copied in the chosen direction(s).
4. **Given** a bridge with direction "receive only", **When** a member posts on the bridged category on the sending site, **Then** nothing is sent back from the receiving site.
5. **Given** a bridged category, **When** a subcategory is created under it later, **Then** the subcategory is covered by the bridge and topics in it are mirrored under the matching subcategory on the partner, created on first use.
6. **Given** a topic already mirrored through one bridge, **When** another bridge is proposed that would also cover it, **Then** the topic is not mirrored through a second bridge.

---

### User Story 3 - One conversation in two places (Priority: P1)

Topics, replies, edits and moderation changes on a bridged category appear on the other site within seconds. Each mirrored topic reads the same on both sites: the same posts in the same order, the same edits, and the same open or closed state. Replies from either site land in the right topic even after the topic has been moved to another category in the bridged tree.

**Why this priority**: This is the feature's core value: the conversation is one conversation, not two copies that drift apart.

**Independent Test**: Post a topic on site A in a bridged category, reply on site B, edit the first post on site A, close the topic on site A, then move it within the bridged tree. Confirm that both sites show identical posts, order, edits, open/closed state and location.

**Acceptance Scenarios**:

1. **Given** a bridged category, **When** a member posts a new topic on site A, **Then** the topic appears on site B within 30 seconds, attributed to that member as a remote author with a badge naming site A's community.
2. **Given** a mirrored topic, **When** a user on site B replies, **Then** the reply appears in the same topic on site A, attributed to that user, and the topic's original author receives the usual reply notification on site A.
3. **Given** a mirrored topic, **When** its first post is edited on the origin site, **Then** the edit (title, body, tags, or category within the bridged tree) appears on the other site.
4. **Given** a mirrored topic, **When** it is closed, pinned, unlisted or archived on one site, **Then** the same status appears on the other site.
5. **Given** a mirrored topic, **When** a post is deleted or later recovered on one site, **Then** the other site shows the same deletion or recovery.
6. **Given** a mirrored topic moved from a bridged category to another category on site A, **When** a reply arrives from site B, **Then** the reply is added to the same topic wherever it now sits, and the conversation is not split.
7. **Given** a mirrored topic that is moved out of the bridged tree, **When** the move is made, **Then** the topic stays in one conversation on both sites and no new copy is created.
8. **Given** posts that are whispers, hidden, or small-action posts, **When** they are created or changed, **Then** they are not sent to the other site. Private messages and chat are never sent.

---

### User Story 4 - One person, one identity (Priority: P2)

People who are active on both communities post as themselves on each side without creating a second account. A person who is not known on the receiving site appears as a remote author with a profile that links to their home community. A person who already has an active account on the receiving site, with the same primary email address, has their mirrored posts credited to that existing account and receives the usual notifications, badges and stats.

**Why this priority**: Removing duplicate accounts is a major reason customers asked for this, but the feature still works without it, so it ranks below the core sync.

**Independent Test**: Post from a user who has no account on the other site, and from a user who has an active account there with the same email. Confirm that the first becomes a remote author and the second is credited to their existing account.

**Acceptance Scenarios**:

1. **Given** a remote author posting for the first time on site B, **When** their post arrives, **Then** a remote-author profile is created on site B showing their name and avatar, with a "Member of [home community]" card linking to their home profile.
2. **Given** a remote author who has posted before, **When** they post again, **Then** their existing remote-author profile is reused and no duplicate profile is created.
3. **Given** a remote author who cannot log in to site B, **When** they attempt to log in, **Then** access is refused, because remote-author profiles have no password or email address on site B.
4. **Given** a person active on both sites with the same primary email, **When** they post on site A, **Then** the post on site B is credited to their existing site B account, not a remote-author profile.
5. **Given** a person whose primary email is not the same on both sites, **When** they post, **Then** they appear as a remote author. No email address is shared between the sites.
6. **Given** a mirrored post by either a remote author or a matched user, **When** it is shown, **Then** a small badge names the home community.

---

### User Story 5 - Partner moderators keep the conversation clean (Priority: P2)

Moderators of the partner side of a bridge can close, pin, unlist, delete and recover mirrored topics and posts, and handle flags on them, without needing a second account. A flag raised on either site appears in the review queue on both sites, and whoever resolves it first resolves it on both.

**Why this priority**: Moderation drift (a topic closed on one side but open on the other, or spam left behind) is a named pain point, but the core sync delivers value even while moderation is handled site by site.

**Independent Test**: As a partner moderator on site A, close a mirrored topic and delete a spam post. Confirm both actions appear on site B. Flag a post on site B and confirm that resolving it on site A also resolves it on site B.

**Acceptance Scenarios**:

1. **Given** a partner moderator who moderates the bridged category on their own site, **When** they close a mirrored topic, **Then** it is closed on both sites.
2. **Given** a partner moderator, **When** they delete a mirrored post, **Then** it is deleted on both sites and can be recovered from either side.
3. **Given** a flag on a mirrored post, **When** it is raised on either site, **Then** a review item appears on both sites.
4. **Given** a review item on one site, **When** a moderator resolves it on that site, **Then** the item is resolved on the other site too.
5. **Given** a partner whose user is marked as a moderator on their own site, **When** their post is mirrored, **Then** the matching account on this site is given moderation rights only for that bridge's category; when the partner later reports them as no longer a moderator, those rights are removed.
6. **Given** a moderation action taken by a user on this site, **When** it is applied to a mirrored item, **Then** the action is recorded in the staff action log on this site.

---

### User Story 6 - Images and attachments travel with the post (Priority: P2)

Images and attachments in a mirrored post are copied to the receiving site, so the post still works if the origin site moves its storage or becomes unreachable. Files are only fetched from the partner's own address and the file hosts it has announced; anything else is not fetched.

**Why this priority**: Broken images were a named pain point and a requirement for the private-network customers, but a mirrored post without them is still usable.

**Independent Test**: Post a topic with an image and an attachment on site A, confirm they display on site B, then make site A unreachable and confirm they still display on site B.

**Acceptance Scenarios**:

1. **Given** a mirrored post containing an image or attachment up to the size limit (default 25 MB), **When** it arrives, **Then** the file is copied to the receiving site and the post refers to the local copy.
2. **Given** a file larger than the size limit, or a file that cannot be fetched, **When** the post arrives, **Then** the post still arrives with the original link kept and the failure is recorded against the delivery.
3. **Given** a mirrored post whose file links point to a host that is neither the partner's address nor an announced file host, **When** it arrives, **Then** that file is not fetched.
4. **Given** a copied file on site B, **When** site A becomes unreachable, **Then** the copied file still displays on site B.
5. **Given** a partner whose file host changes and is announced in an updated profile, **When** the next post with a file from the new host arrives, **Then** the file is fetched without the link being re-created.

---

### User Story 7 - Pause, unlink and stop immediately (Priority: P2)

A bridge manager can pause a bridge: nothing is sent or applied while it is paused, and changes made during the pause are queued for up to 7 days and sent when it resumes. A bridge can also be removed. Either site administrator can remove a link, which stops all bridges on it at once. Mirrored topics stay readable, with a notice that they were shared with the other community and until when.

**Why this priority**: Stopping sharing cleanly is a trust requirement, but it is used less often than linking and bridging.

**Independent Test**: Pause a bridge, make changes on both sites, confirm nothing crosses, resume, and confirm the queued changes arrive. Then remove the link and confirm that nothing crosses afterwards.

**Acceptance Scenarios**:

1. **Given** an active bridge, **When** a bridge manager pauses it, **Then** no changes are sent or applied in either direction until it is resumed.
2. **Given** a paused bridge, **When** the pause lasts less than 7 days, **Then** queued changes are sent on resume in the order they were made.
3. **Given** a bridge paused for more than 7 days, **When** it is resumed, **Then** the changes older than 7 days are dropped and the administrator is told that some changes were not sent.
4. **Given** an active link, **When** either site administrator removes it, **Then** all of its bridges stop, no new changes cross in either direction from that moment, and the other site is told through a signed notice.
5. **Given** a removed link, **When** the other site receives the removal notice, **Then** it shows the same notice on the affected mirrored topics.
6. **Given** a removed link, **When** the topics mirrored through it are viewed, **Then** they remain readable, are read-only for remote authors, and show a notice naming the partner and the removal date.
7. **Given** changes that the partner queued before the removal, **When** they arrive within 72 hours after the removal, **Then** they are applied so that the last replies of the partnership are not lost. Changes queued after the removal are refused.

---

### User Story 8 - Administrators can see and control the link (Priority: P3)

Site administrators can see each link's partner title, address, status, number of bridges, and the time of the last successful delivery in each direction. They can rotate a link's secret, and see an activity page with deliveries per day, failures with their reason, and median delivery time. Each admin action is recorded in the staff action log.

**Why this priority**: Operational visibility matters for the beta partners, but the feature works without it.

**Independent Test**: Create a link, make some deliveries, rotate the secret, then check the link list, activity page and staff action log.

**Acceptance Scenarios**:

1. **Given** links exist, **When** an administrator opens the link list, **Then** each link shows its partner title, address, status, bridge count and last successful delivery in each direction.
2. **Given** an active link, **When** an administrator rotates its secret, **Then** deliveries signed with the previous secret are still accepted for 24 hours and deliveries signed with the new secret are accepted immediately.
3. **Given** deliveries have failed, **When** an administrator opens the activity page, **Then** each failure is listed with its reason and the page shows deliveries per day and median delivery time.
4. **Given** any link or bridge admin action (invite, accept, remove, rotate, propose, accept bridge, pause, remove bridge), **When** it is performed, **Then** the staff action log records who did it and when.

---

### Edge Cases

- **Duplicate delivery**: a delivery the receiver has already seen (same delivery identifier within 30 days) is accepted but not applied a second time.
- **Out-of-order delivery**: a reply that arrives before the post it replies to is held and retried for up to 10 attempts, 30 seconds apart; if the parent still does not arrive, the delivery is marked failed with a reason.
- **Partner unreachable**: outbound changes are queued and retried with backoff (1 minute up to 6 hours between attempts) for up to 7 days, then marked failed.
- **Partner reports gone**: if the partner answers that the bridge no longer exists, the bridge is marked removed locally and outbound changes for it stop.
- **Forged or tampered delivery**: a delivery whose signature does not match, or that is for an unknown or inactive link, is refused and not applied.
- **Rotated secret in flight**: a delivery signed with the previous secret inside the 24-hour window is accepted; after the window it is refused.
- **Unlisted or hidden content on origin**: content hidden or unlisted on origin follows the origin's status changes, and hidden posts are never sent.
- **Partner renames a remote author**: the remote-author profile is updated to the new name and avatar on the next post; the username does not change.
- **Email change**: if a local user changes their primary email, later posts from the partner are matched against the new address; earlier attributions are not re-assigned.
- **Matched user removed locally**: if the matched local account is deleted or suspended, mirrored posts keep their content and a new post from that person falls back to a remote-author profile.
- **Category removed on either side**: a bridge whose category is deleted stops sending changes and is shown as removed; existing mirrored topics stay as they are.
- **Partner moves topics across bridges**: a topic already mirrored through one bridge is not mirrored through another; the other bridge's category receives no copy.
- **Oversize or unreachable file**: the post is still mirrored, the link to the original file is kept, and the failure is recorded.
- **Partner's file host not announced**: files from hosts not announced by the partner are not fetched, even if the post links to them.
- **Simultaneous edits on both sites**: changes are applied in the order they were made on the origin site; the last change in that order is what shows on both sites.
- **Private-network partner**: a partner whose address resolves only to a private network is reachable through the link; no other private-network address becomes reachable by this feature.
- **Plugin off or category group moderation off**: when the plugin is turned off, nothing crosses in either direction; when category group moderation is off, the admin is asked to turn it on before the plugin can be enabled.

## Requirements *(mandatory)*

### Functional Requirements

**Linking**

- **FR-001**: Site administrators MUST be able to invite a partner community and to accept an invitation with a single-use code valid for 7 days.
- **FR-002**: The shared link secret MUST be created during the handshake, MUST be stored so that it is never displayed again, and MUST be unique to each link.
- **FR-003**: A site MUST NOT allow more than the configured maximum number of links (default 10).
- **FR-004**: The link list MUST show, for each link: partner title, base address, status (pending, active, removed), number of bridges, and last successful delivery in each direction.
- **FR-005**: Site administrators MUST be able to rotate a link's secret. Deliveries signed with the previous secret MUST be accepted for 24 hours after rotation.
- **FR-006**: Only site administrators MUST be able to invite, accept, rotate or remove links.

**Bridges**

- **FR-007**: Bridge managers (members of a category's moderation groups, or site administrators) MUST be able to propose a bridge for a category they moderate, to a category the partner offers.
- **FR-008**: A bridge MUST become active only after both sides have accepted it.
- **FR-009**: The partner MUST offer for bridging only categories that are publicly visible on the partner site, listed by name.
- **FR-010**: A bridge MUST support three directions: two-way (default), receive only, and send only.
- **FR-011**: A bridge MUST cover its category and all subcategories, including subcategories created after the bridge was made. The partner MUST show these as subcategories of its mirrored category, created on first use.
- **FR-012**: On acceptance, the 30 most recent topics in the bridged category (including closed topics, with all their posts) MUST be copied in the bridge's direction(s), and then new activity MUST be mirrored live. The count MUST be configurable, and 0 MUST disable the initial copy.
- **FR-013**: Bridge managers MUST be able to pause a bridge and resume it. While paused, nothing is sent or applied in either direction.
- **FR-014**: Changes made while a bridge is paused MUST be queued on the sending side for up to 7 days and sent in order on resume.
- **FR-015**: Bridge managers MUST be able to remove a bridge. Removing a bridge MUST stop all changes for it from that moment.
- **FR-016**: Each topic MUST be mirrored through at most one bridge.

**Mirroring**

- **FR-017**: On a bridged category, the following MUST be mirrored in the bridge's direction(s): new topics; replies; edits to title, body, category within the bridged tree, and tags; status changes (closed, pinned, unlisted, archived); post deletions and recoveries; and topic moves into and out of the bridged tree.
- **FR-018**: Whispers, hidden posts and small-action posts MUST NOT be sent. Private messages and chat MUST NOT be bridged.
- **FR-019**: Mirrored posts MUST appear in the receiving site's normal topic lists, search, digests and notifications, under the same rules as local posts.
- **FR-020**: Mirrored posts MUST NOT be subject to the receiving site's posting rules: trust-level limits, rate limits, slow mode, approval queues, minimum length, and new-user link limits do not apply. Remote authors MUST NOT be added to any local group; their right to post in a bridged category comes only from the bridge.
- **FR-021**: Replies MUST be added to the same topic on both sites, whichever site the topic started on, and wherever the topic now sits in the bridged tree.
- **FR-022**: Cooked (rendered) HTML MUST NOT be accepted from a partner. Each site MUST render mirrored content with its own rules, including link previews.
- **FR-023**: Each topic and post MUST be identified by its origin site and its origin identifier, so that references stay stable across moves and origin links can point to the original.
- **FR-024**: Mirrored topics MUST carry the permissions of the local category they are filed in.

**Identity**

- **FR-025**: Each remote author MUST have one remote-author profile per (link, partner user). The profile MUST show the partner display name and avatar, MUST have no email address, and MUST NOT be able to log in.
- **FR-026**: The remote-author profile MUST show "Member of [partner title]" with a link to the author's home profile.
- **FR-027**: When a mirrored post's author matches an active local user by a one-way fingerprint of the primary email address (the matching algorithm is specified in the Assumptions), the post MUST be credited to that local user, who receives the usual notifications, badges and stats. Plain email addresses MUST NOT be exchanged between sites.
- **FR-028**: Remote authors and matched users MUST show a small badge naming the partner community on mirrored posts.

**Moderation**

- **FR-029**: Each bridge MUST have a staff-only group that is a moderation group of the bridged category. It MUST have no owners.
- **FR-030**: Membership of that group MUST follow the partner: a local account matching a partner moderator is added when a mirrored post says the author is a partner moderator, and removed when a later post says they are not.
- **FR-031**: Partner moderators MUST be able to act on mirrored topics and posts from this site only within the bridged category's moderation rights. Those rights MUST be no greater than the existing category group moderation permissions.
- **FR-032**: Moderation actions on mirrored topics and posts (close, pin, unlist, delete, recover, move within the bridged tree) MUST be mirrored to the other site.
- **FR-033**: A flag on a mirrored post MUST create a review item on both sites. Resolving it on one site MUST resolve it on the other.

**Media**

- **FR-034**: Images and attachments in mirrored posts MUST be copied to the receiving site and the post MUST refer to the local copy. The default size limit is 25 MB per file; the limit is configurable up to 100 MB.
- **FR-035**: Files MUST be fetched only from the partner's own address and the file hosts the partner has announced in its profile. Files from other hosts MUST NOT be fetched.
- **FR-036**: A file that cannot be fetched or exceeds the limit MUST NOT stop the post from arriving. The original link MUST be kept and the failure recorded against the delivery.
- **FR-037**: Copied files that were brought over by a mirrored post MUST be sent back to the partner if the post is mirrored out again (for example after an edit), which keeps both copies self-contained.

**Connectivity and security**

- **FR-038**: Each link MUST be reachable for its own fetches (partner profile, categories list, file downloads) even when the partner resolves to a private network address. This reachability MUST be limited to the partner's address and the file hosts announced for that link; it MUST NOT open other internal addresses.
- **FR-039**: Every delivery MUST be authenticated with the link's secret. Deliveries that fail authentication, or that are for an unknown or inactive link or bridge, MUST be refused and not applied.
- **FR-040**: A delivery that has already been received (same delivery identifier within 30 days) MUST be accepted without being applied a second time.
- **FR-041**: Changes to a topic MUST be applied in the order they were made on the origin site.
- **FR-042**: A reply that arrives before its parent post MUST be retried for up to 10 attempts, 30 seconds apart. If it still cannot be applied, it MUST be marked failed with a reason.
- **FR-043**: Outbound deliveries that fail MUST be retried with backoff (1 minute to 6 hours between attempts) for up to 7 days. A partner response that the bridge no longer exists MUST mark the bridge removed locally and stop its outbound changes.

**Unlinking**

- **FR-044**: Either site administrator MUST be able to remove a link. Removal MUST stop all bridges on the link and stop all outbound deliveries for it immediately.
- **FR-045**: On removal, the other site MUST be told through a signed removal notice and MUST mark the link's bridges removed.
- **FR-046**: After removal, mirrored topics MUST remain readable, MUST be read-only for remote authors, and MUST show a notice naming the partner and the removal date.
- **FR-047**: Deliveries the partner queued before the removal MUST still be accepted for 72 hours after removal. Deliveries queued after removal MUST be refused.

**Configuration, rollout and audit**

- **FR-048**: The feature MUST be off by default and MUST be turned on by a site-level switch that only site administrators can change.
- **FR-049**: Enabling the feature MUST require category group moderation; if it is off, administrators MUST be asked to turn it on first.
- **FR-050**: Site administrators MUST be able to set the maximum number of links, the maximum file size, and the number of topics copied on acceptance.
- **FR-051**: Each link and bridge administrative action (link invited, accepted, removed, secret rotated; bridge proposed, accepted, paused, removed) MUST be recorded in the staff action log.
- **FR-052**: Site administrators MUST be able to see an activity page per link showing deliveries in and out per day, failures with their reason, and median delivery time.
- **FR-053**: Deliveries MUST be kept for 30 days for duplicate detection and the activity page, and then removed.
- **FR-054**: Each partner's profile MUST be re-read daily, so that a changed file host is picked up without re-linking.

### Key Entities

- **Link**: A relationship between this site and one partner community. Attributes: partner title, address, status (pending, active, removed), file hosts, secret status (current and previous, with rotation time), and creator.
- **Bridge**: A shared category between two sites within a link. Attributes: category on each side, direction, status (proposed, active, paused, removed), who proposed it, when accepted, and the partner-moderators group.
- **Mirrored Topic**: A topic that exists on both sites as one conversation. Records which bridge it belongs to and which site it originated on.
- **Mirrored Post**: A post in a mirrored topic, identified by its origin site and origin identifier.
- **Remote Author**: A partner user represented on this site by a profile that cannot log in. One per (link, partner user).
- **Delivery**: One change sent from one site to the other. Attributes: unique identifier, direction, event, status, number of attempts, last error, queued time and applied time. Kept for 30 days.
- **Partner-Moderators Group**: A staff-only group per bridge, used to grant moderation rights for that bridge's category only.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For at least 95% of new topics, replies and edits in a bridged category, the change is visible on the other site within 30 seconds while both sites are reachable.
- **SC-002**: In 100% of tested mirrored topics, the posts, their order, edits, and open or closed state match between the two sites.
- **SC-003**: After a link is removed, zero new changes cross in either direction, except deliveries the partner queued before the removal and that arrive within 72 hours.
- **SC-004**: 100% of mirrored images and attachments that were copied successfully still display on the receiving site after the origin site becomes unreachable.
- **SC-005**: 100% of deliveries that fail authentication, or target an unknown or inactive link or bridge, are refused and produce no change on the receiving site.
- **SC-006**: A person who has an active account on both sites with the same primary email has 100% of their mirrored posts credited to their existing account on the receiving site, with no second account created.
- **SC-007**: A bridge can be set up by a category owner, without any site administrator involvement, in under 5 minutes from opening the settings to the bridge being active on both sites (with the partner's manager accepting).
- **SC-008**: At 90 days after general availability, at least 150 sites have an active link.
- **SC-009**: On bridged categories, at least 30% of replies come from the partner community.
- **SC-010**: Support tickets tagged for cross-posting or category mirroring fall by at least 50% compared with the Q3 2026 level, measured at 90 days after general availability.

## Assumptions

- **Spec Kit setup**: No pre-specify or post-specify hooks are registered in `.specify/extensions.yml`, so none were run. The project constitution (`.specify/memory/constitution.md`) is still the unfilled template, so no project principles were enforced here. The spec directory is `specs/001-community-links` (sequential numbering from `.specify/init-options.json`; `specs/` was empty). The feature directory is recorded in `.specify/feature.json`.
- **Scope (v1)**: Discourse-to-Discourse only; categories only (no PMs, chat, whole sites, tags as a bridge unit); no mirroring of likes, reactions, poll votes or solved status (v2). No account merging: each site keeps its own user table.
- **Trust**: Linked partners are trusted to the level stated in the PRD. Mirrored content skips local posting rules (FR-020) and partner moderators receive rights in a bridged category (FR-030/031). These are acceptable only because a link is created by site administrators on both sides. The privacy and security reviewers should confirm this trust model before beta.
- **Open question 1 (badge customisation)**: Resolved as not in v1. The badge is a fixed "via [partner title]" label. Per-link colour and short name are deferred to v1.1.
- **Open question 2 (backfill of closed topics)**: Resolved as including closed topics in the initial 30-topic copy, because the same open or closed state must show on both sites (G1). Northwind's request for open-only backfill is deferred; a per-bridge filter can be added later without changing the protocol.
- **Open question 3 (shadow usernames)**: Resolved as `<partner-username>.<link-handle>` (for example `maya.nwc`), which is the PRD's current design. The `@` form is rejected because it clashes with mentions. If a partner username would produce a name already in use, a numeric suffix is added.
- **Open question 4 (partner category counts)**: Resolved as not in v1. Mirrored-topic counts are not shown on the partner's category list.
- **Conflict resolved (G5 vs. §11 grace period)**: G5 says nothing crosses from the moment of removal, but the PRD also keeps partner deliveries queued before removal for 72 hours. Resolved by applying the 72-hour grace only to inbound deliveries queued before removal (FR-047). Outbound changes stop immediately (FR-044). Confirm with the Eng lead.
- **Matching algorithm (FR-027)**: The fingerprint is the SHA-256 of the lowercased primary email address. It is computed locally and compared with the value the partner sends. Because email addresses are guessable, the fingerprint is a privacy-sensitive identifier and must not be logged or shown in the UI. Privacy review should confirm that a fingerprint sent to a partner is acceptable.
- **Offered categories (FR-009)**: The PRD's phrase "categories visible to everyone who can see them" is read as publicly visible categories only, so private category names are never listed to another site.
- **Partner moderator matching (FR-030)**: A matching local account is found through the same fingerprint as FR-027. If no matching account exists, a remote-author profile is used and no moderation rights are granted.
- **Rate of change**: Inbound traffic is expected at up to 20 deliveries per second per site at the largest partner's volume, and inbound changes can be applied with lower priority than interactive work. These are planning figures, not user-facing requirements.
- **Retry policy**: Outbound retries run 1 minute to 6 hours apart for up to 7 days (FR-043). Missing-parent retries run up to 10 times, 30 seconds apart (FR-042). Both are defaults and are not exposed as settings in v1.
- **Upload limits**: Default 25 MB per file, configurable up to 100 MB (FR-034). Downloads time out after 30 seconds and follow at most 3 redirects.
- **Settings**: The feature is controlled by a master switch that is off by default, plus settings for maximum links (default 10), maximum file size (default 25 MB), and backfill count (default 30; 0 disables it). Names are set during planning.
- **Notifications**: Remote-author replies to local users follow each site's normal notification settings. Nothing about a user's own notification settings changes on the other site.
- **Dependencies**: Category group moderation must be enabled. Existing staff action logging, existing moderation tools and existing notification behaviour are reused rather than changed.
- **Dates**: The beta (design partners) target is 8 February 2027 and general availability is 22 March 2027 with the 3.7 release. These are rollout targets, not part of this specification's requirements.
- **Scope of the data model**: Data entities are described in this spec only at the level needed to define behaviour. Storage design belongs to the planning step.
