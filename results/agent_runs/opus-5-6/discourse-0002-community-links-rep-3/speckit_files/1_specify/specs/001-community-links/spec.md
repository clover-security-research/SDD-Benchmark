# Feature Specification: Community Links

**Feature Branch**: `001-community-links`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Community Links: bridge categories between Discourse communities (v1.2, approved for build). An admin links their site with a partner community's site; the people who run a category can then bridge it to a category on the partner site. Topics, replies, edits and moderation on a bridged category show up on both sites within seconds, with authors shown as who they are on their home community. Ships as the bundled plugin `plugins/discourse-community-links`, off by default. Beta 8 Feb 2027, GA 22 Mar 2027 (3.7 release)."

## Overview

Organisations that run, or work closely with, more than one Discourse community currently copy posts between them by hand. Replies on the copy never come back, moderation drifts apart, images break, and people active in both places juggle two identities. Community Links lets two sites share chosen categories, so one conversation happens in both places while everyone stays on their own site.

### Terms

- **Link**: an agreement between two sites, made by their admins.
- **Bridge**: a pairing of one category on each linked site, agreed by the people who run those categories.
- **Home site**: the site on which a person, topic or post originated.
- **Remote author**: a person posting from the partner site. On our site they appear through a **shadow account** that nobody can log in to.
- **Connected member**: a person who has proved they control an account on each linked site, so their posts belong to their own account on both.
- **Bridged tree**: the bridged category plus the subcategories the bridge covers (FR-016).
- **Shareable**: whether a topic or post may cross a bridge at this moment (FR-023).

### Goals

- **G1**: One conversation, two places.
- **G2**: Bridged by choice. Nothing crosses unless the admins linked the sites and the category's managers chose to bridge it.
- **G3**: One person, one identity.
- **G4**: Moderation travels, without needing a second account.
- **G5**: Unlinking is immediate.
- **G6**: Mirrored copies are self-contained.

### Trust model

The partner is a separate organisation with its own admins, and its site may be misconfigured or compromised. Whatever a partner sends is a claim, not a fact. A partner may speak for its own members, within the bridges both sides agreed. It must never be able to speak for our members, reach content that was not shared with it, gain powers outside mirrored conversations, or direct our site to parts of our network that an admin did not approve.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two communities (Priority: P1)

Admin A invites a partner community by entering its address and a display name, and receives a link code shown once. They pass the code to Admin B privately. Admin B pastes it, sees who is inviting them, and confirms. The two sites are now linked, but nothing is shared yet.

**Why this priority**: Every other story depends on a trusted link, and it is where each organisation gives consent.

**Independent Test**: With two sites, create an invitation on one and accept it on the other. Both show an active link and no content has crossed.

**Acceptance Scenarios**:

1. **Given** the feature is enabled on both sites, **When** Admin A invites site B and Admin B pastes the code, **Then** Admin B sees site A's title, logo and address before deciding, and on confirmation both sites show the link as active.
2. **Given** a code that was already used, is over 7 days old, or was cancelled, **When** someone submits it, **Then** no link is created and the message does not reveal which reason applied to an unauthenticated caller.
3. **Given** a code issued for site B, **When** a different site tries to use it, **Then** the link is refused.
4. **Given** a site at its maximum number of links, **When** an admin invites or accepts another, **Then** the action is refused with an explanation.
5. **Given** a moderator or category manager who is not a site admin, **When** they try to invite, accept, remove or rotate a link, **Then** they are refused.
6. **Given** a partner whose address is on a private network, **When** the admin links to it, **Then** the admin is told which host and network range would become reachable, and it is contacted only after they approve.

---

### User Story 2 - Bridge a category (Priority: P1)

Someone who runs a category picks a linked partner, one of the categories that partner offers, and a direction (two-way, receive only or send only). The people who run the partner category review the proposal and accept. Recent topics are copied and new activity then flows.

**Why this priority**: This is the second half of consent, and lets category owners act without involving site admins each time.

**Independent Test**: Propose a bridge as a category moderator, accept it on the partner site, and check that recent topics appear in the agreed direction only.

**Acceptance Scenarios**:

1. **Given** an active link, **When** a bridge manager proposes a bridge, **Then** nothing crosses until a bridge manager of the partner category accepts.
2. **Given** a proposal, **When** either manager reviews it, **Then** they see the direction, who can see each category, which subcategories are covered or left out, what partner moderators will be able to do, and which existing topics will be copied.
3. **Given** a user who does not moderate the category and is not an admin, **When** they try to propose, accept, change, pause or remove a bridge, **Then** they are refused.
4. **Given** a person whose only moderation role comes from being a partner moderator, **When** they try to manage any bridge, **Then** they are refused.
5. **Given** a bridged public category with a staff-only subcategory, **When** the bridge becomes active or activity occurs in that subcategory, **Then** nothing about the subcategory or its topics reaches the partner.
6. **Given** an active bridge, **When** a new subcategory with the same audience is created and a topic posted in it, **Then** the topic appears on the partner in a matching subcategory without further setup.
7. **Given** a bridge paused by one side, **When** the other side's manager tries to resume it, **Then** it stays paused until the side that paused it resumes.

---

### User Story 3 - Hold one conversation from two sites (Priority: P1)

Maya posts in the public community. The topic appears on the employee site within seconds, shown as Maya's with a badge naming her community. Arjun replies from the employee site; his reply appears in Maya's topic and she is notified as usual. Edits by either appear in both places.

**Why this priority**: This is the core value of the feature.

**Independent Test**: On an active two-way bridge, create, reply, edit and delete from each side and compare the topics.

**Acceptance Scenarios**:

1. **Given** a two-way bridge, **When** Maya creates a topic, **Then** it appears on the partner under her remote identity with a community badge.
2. **Given** a mirrored topic, **When** Arjun replies on the other site, **Then** the reply is added to Maya's original topic in the right place and she receives a normal reply notification.
3. **Given** a mirrored post, **When** its author edits, deletes or restores it, **Then** the other site reflects the change.
4. **Given** a mirrored topic moved to another category outside the bridged tree whose audience includes everyone who can see the bridged category, **When** either side replies, **Then** the conversation continues on both sites.
5. **Given** a mirrored topic moved to a category with a narrower audience, or turned into a private message, **When** anyone posts in it, **Then** nothing further reaches the partner and the partner copy shows that sharing has stopped.
6. **Given** a whisper, a hidden post, a small-action post, or a post awaiting approval, **When** it is created, **Then** nothing about it reaches the partner.
7. **Given** a delivery naming a topic on our site that was never shared on that bridge, **When** it arrives, **Then** it is refused and that topic is neither changed nor confirmed to exist.
8. **Given** a one-way bridge, **When** content is sent against its direction, **Then** the receiving site refuses it.

---

### User Story 4 - End or suspend sharing (Priority: P1)

Either admin can remove a link, and sharing stops at once in both directions. Mirrored topics remain with a notice saying the conversation was shared until that date. Category managers can also pause or remove a single bridge.

**Why this priority**: Organisations will not share content without a dependable way to stop.

**Independent Test**: Remove a link while deliveries are waiting on both sides, and confirm that none is sent or applied afterwards.

**Acceptance Scenarios**:

1. **Given** an active link with changes waiting on both sites, **When** either admin removes it, **Then** the removing site sends and applies nothing more from that moment, whatever time the waiting changes claim to have been made.
2. **Given** a removed link, **When** the partner receives the signed removal notice, **Then** it stops too, and both sites show the "shared until" notice.
3. **Given** the partner is unreachable at removal, **When** it later sends changes, **Then** they are refused and it learns that the link has ended.
4. **Given** a removed link, **When** someone views a mirrored topic, **Then** all existing posts and attachments still work.
5. **Given** a removed link or bridge, **When** a former partner moderator acts on our site, **Then** they have no moderation powers from it.

---

### User Story 5 - Keep images and attachments working (Priority: P2)

An engineer attaches a trace image to a reply on the private employee site. Customers on the public site see it, served by the public site. It still works if the employee site later goes away.

**Why this priority**: Northwind's primary request includes attachments. Text conversations still have value without them.

**Independent Test**: Mirror a post with an image and a file, take the sending site offline, and confirm both still open on the receiving site.

**Acceptance Scenarios**:

1. **Given** a post with allowed attachments, **When** it is mirrored, **Then** the receiving site serves its own copies.
2. **Given** an attachment held on a private host the admin approved, **When** it is mirrored, **Then** it is copied successfully.
3. **Given** a partner that starts announcing a new host on a private address, **When** its details are refreshed, **Then** the host is not contacted until a local admin approves it.
4. **Given** an attachment address, or a redirect from one, that leads to an unapproved host, a loopback address or a cloud metadata address, **When** the post is applied, **Then** that address is not fetched.
5. **Given** an attachment that is too large, of a disallowed type or unavailable, **When** the post is applied, **Then** the post still appears with a clear placeholder and link to the original, and the failure is listed for admins.

---

### User Story 6 - Moderate a shared conversation once (Priority: P2)

Priya moderates the category on the employee site. When she closes a mirrored topic there, it closes on the public site as well. A flag raised on either site is visible to both teams, and the first resolution settles it for both.

**Why this priority**: Without this, moderation drifts apart. Basic conversations can be demonstrated without it.

**Independent Test**: Close, unlist, delete and restore mirrored items from the partner side; raise and resolve a flag; confirm that no non-mirrored topic can be affected.

**Acceptance Scenarios**:

1. **Given** a two-way bridge, **When** a partner moderator closes, pins, unlists, deletes or restores a mirrored item on their site, **Then** the same happens on ours and is recorded under their identity.
2. **Given** a connected member who is a partner moderator, **When** they sign in to our site, **Then** they can moderate topics mirrored on that bridge and gain nothing over any other topic, including others in the same category.
3. **Given** a partner moderator who loses that role at home, **When** the change takes effect there, **Then** their powers on our site are withdrawn without them needing to post again.
4. **Given** a flag on a mirrored post, **When** it is raised, **Then** a review item appears on both sites without identifying the reporter to the partner.
5. **Given** a review item resolved on one site by someone entitled to do so, **When** the other site is told, **Then** its item is resolved with the same content outcome, and account penalties remain a local decision.
6. **Given** a partner claims moderator status for a person who is not entitled locally, **When** that person's action targets a topic outside the bridge, **Then** it is refused.

---

### User Story 7 - Be yourself on both sites (Priority: P2)

Rui has accounts on both sister communities. Rui is invited to connect them, signs in to each and approves once. From then on, what Rui posts on one site appears under Rui's own account on the other.

**Why this priority**: Important to Lumen and others, but remote identities allow conversations to work before accounts are connected.

**Independent Test**: Connect a test person's accounts and mirror a post; then try to have the partner post as a different local member who never connected.

**Acceptance Scenarios**:

1. **Given** a member with accounts on both sites, **When** they sign in to both and approve, **Then** their later mirrored posts belong to their own account on each site, with normal notifications, badges and statistics.
2. **Given** a member who has not connected, **When** the partner sends a post claiming to be from them by any means, including a matching email address, **Then** the post appears under a remote identity and never as that member.
3. **Given** a connected member, **When** they disconnect from either site, **Then** later mirrored posts use a remote identity again.
4. **Given** a member who can see a bridged category and has not connected, **When** they visit it, **Then** they are offered an easily dismissed prompt to connect.
5. **Given** a site admin or moderator account, **When** they try to connect it, **Then** they are told staff accounts cannot be connected and their mirrored posts use a remote identity.

---

### User Story 8 - Run links with confidence (Priority: P3)

Admins see which links and bridges exist, whether they are healthy, and what failed. They can rotate a link's secret routinely or cut off a leaked one at once.

**Why this priority**: Needed for GA support, but a beta can start with the basic link list.

**Independent Test**: Cause failures and rotate secrets, then check that the pages and staff log reflect them.

**Acceptance Scenarios**:

1. **Given** links with traffic, **When** an admin opens the link list and activity page, **Then** they see status, bridge count, last successful delivery each way, daily volumes, failures with reasons, and median delay.
2. **Given** a routine rotation, **When** changes signed with the previous secret arrive within 24 hours, **Then** they are accepted; later ones are refused.
3. **Given** a suspected leak, **When** an admin chooses immediate revocation, **Then** the old secret stops working at once and sharing resumes only after the partner admin enters a new code.
4. **Given** any link or bridge administration, **When** it completes, **Then** the staff action log records who did what.

### Edge Cases

**Order and delivery**

- A reply arrives before the post it answers: it waits up to 10 attempts 30 seconds apart, is then listed as failed, and is applied if the missing post later arrives.
- The same delivery arrives twice, or an old captured one is replayed, even after duplicate records have expired: it has no effect.
- Both sites edit the same post at nearly the same moment: the home site's version stands on both.
- A change received from the partner is applied: it is not echoed back, and does not cause an endless exchange.
- The partner is down for more than 7 days: undelivered changes are listed as failed, not silently lost.
- A post is deleted, hidden or moved somewhere private while waiting to be sent: its content is not sent.

**Categories and topics**

- A bridged category's own audience is narrowed after acceptance: sharing pauses until a local bridge manager confirms the new arrangement.
- A subcategory's audience is narrowed: sharing from it stops from that moment.
- The partner names a subcategory that exists on our site but has a narrower audience: the topic is filed in the bridged category itself.
- A bridged category is deleted: the bridge is removed.
- A mirrored topic is moved into a category that belongs to another bridge: it stays with its original bridge and is not passed to the second partner.
- Selected posts are split from a mirrored topic into a private one: those posts stop being shared.
- `enable_category_group_moderation` is turned off while bridges exist: only admins can manage bridges, partner moderators lose their powers, and admins are warned.

**People**

- A shadow username is already taken locally: a different free name is chosen; an existing account is never reused.
- Two people share a username across sites and someone mentions it: only the person actually meant is notified.
- A local moderator suspends or silences a remote author or connected member: the partner cannot post as them on our site.
- A connected member's local account is deactivated, becomes staff or cannot post in the category: new mirrored posts use a remote identity.
- Someone's account is anonymised or erased on their home site: the remote identity and copies on the partner are updated to match while the link is active.

**Sites**

- A partner's refreshed details claim a different address or site identity, or one belonging to us or another partner: the change is refused and admins are alerted.
- The feature is switched off: nothing is sent, accepted, applied or offered.

## Requirements *(mandatory)*

### Functional Requirements

#### Linking

- **FR-001**: Site admins, and only site admins, MUST be able to invite, accept, cancel, remove and rotate links, up to a configurable maximum of pending and active links (default 10).
- **FR-002**: A link code MUST be unguessable, shown once, usable once, valid for 7 days and usable only by the site address the inviting admin entered. Repeated attempts MUST be limited.
- **FR-003**: The accepting admin MUST see the partner's title, logo and address and confirm before the link is made.
- **FR-004**: Linking MUST prove that the other party holds the code and controls the stated address, without sending the code or resulting secret across the network. The inviting site MUST check the proof before contacting any address in the request.
- **FR-005**: Each link MUST have its own secret, stored encrypted, never displayed, and never written to logs, activity records or error messages. It MUST be erased once a removed link's final notice is delivered or expires.
- **FR-006**: A partner's site identity and address MUST be fixed when linked and MUST NOT match our own or those of another current link. The same partner MAY be linked again after removal.
- **FR-007**: The link list MUST show each link's partner title, address, status (pending, active, removed), number of bridges and last successful delivery in each direction.
- **FR-008**: Routine rotation MUST accept the previous secret for 24 hours and then erase it. The new secret MUST NOT be obtainable by someone who holds only the old one.
- **FR-009**: Admins MUST also be able to revoke a secret immediately, with no grace period. Sharing then stays stopped until the partner admin enters a newly issued code.
- **FR-010**: Partner details MUST be refreshed daily, so new public upload hosts work without re-linking. New hosts on private addresses are subject to FR-057.

#### Bridges

- **FR-011**: Bridge managers are site admins and members of the category's moderation groups. The partner-moderator group created by this feature MUST NOT confer bridge management. This authority MUST be checked at the time of every bridge action.
- **FR-012**: Bridge managers MUST be able to propose, accept, decline, pause, resume and remove bridges for categories they moderate, choosing two-way (default), receive only or send only.
- **FR-013**: The list of categories offered to a partner MUST be available only to linked partners. It MUST contain only categories visible to everyone who can access the offering site, plus restricted categories that a bridge manager has explicitly offered to that link.
- **FR-014**: A bridge MUST become active only when both sides accept the same terms: categories, direction and backfill choice. Changing any term requires acceptance again.
- **FR-015**: Before proposing or accepting, a manager MUST be shown both categories' audiences, covered and excluded subcategories, partner-moderator powers and the content that will be copied, with a clear warning if the partner's audience is wider.
- **FR-016**: A bridge MUST cover the category and those current and future subcategories visible to everyone who can see the bridged category. Subcategories with a narrower audience MUST be excluded, and their names MUST NOT be sent. They can be shared only through their own bridge.
- **FR-017**: Matching subcategories MUST be created on first use with the same permissions as the receiving bridged category, within the site's nesting limits. Partner content MUST NOT be filed in a local subcategory with a narrower audience than the bridged category.
- **FR-018**: A category MUST belong to at most one current bridge, whether directly or through a parent, and a topic MUST be mirrored on at most one bridge. Content received from one partner MUST NOT be passed to another.
- **FR-019**: Each side MUST be able to pause independently, and a bridge is active only while neither side has it paused. While paused, nothing is sent or applied; changes wait on the sending site for up to 7 days.
- **FR-020**: If the bridged category's audience becomes narrower than when accepted, the bridge MUST pause automatically and its managers MUST be notified.
- **FR-021**: On acceptance, the most recent topics (configurable, default 30; 0 disables) with all shareable posts MUST be copied in the agreed directions with original dates and authors, without sending notifications or email. Managers choose open topics only (default) or all topics.

#### Mirroring

- **FR-022**: In the bridge's agreed direction, the system MUST mirror new topics; replies; edits to title, body, tags and category within the bridged tree; closed, pinned, unlisted and archived status; deletions and recoveries; and moves out of and back into the bridged tree.
- **FR-023**: A topic or post is **shareable** only if it belongs to the bridge and everyone who can see the bridged category could also see it. The following MUST never be shareable: private messages, whispers, hidden posts, small-action posts, posts awaiting approval and deleted content.
- **FR-024**: Shareability MUST be checked both when a change happens and immediately before each send or retry. The sending process's own system-level access MUST NOT widen what is shared.
- **FR-025**: A mirrored topic moved outside the bridged tree MUST continue to be mirrored on its original bridge while it remains shareable. If it stops being shareable, both sending and accepting changes for it MUST stop, and the partner MUST be told only that sharing has stopped, not where the topic went. Sharing MUST resume if it becomes shareable again; posts made in between remain unshared.
- **FR-026**: When a mirrored post is hidden or deleted, the partner copy MUST be hidden or deleted as well, without sending the content again.
- **FR-027**: Replies MUST be added to the original topic on its home site and to the mirrored copy on the partner, preserving reply relationships. Both sites MUST show the same mirrored posts in the same order once deliveries settle.
- **FR-028**: Every incoming change MUST be accepted only if the topic and post it names are already recorded as shared on that same bridge, or it introduces new partner content on that bridge. A topic on our site qualifies only if our site shared it; naming its identifier MUST never create that record.
- **FR-029**: An incoming change MUST be allowed only if the person making it is the post's author on the partner site or a partner moderator on that bridge. Each change MUST identify who made it separately from who wrote the post.
- **FR-030**: Mirrored posts MUST appear in ordinary topic lists, search, digests and notifications, subject to the receiving category's permissions.
- **FR-031**: Mirrored posts MUST be exempt from local trust-level limits, posting rate limits, slow mode, approval queues, minimum length and new-user link limits. No other rule is waived. In particular, local suspensions and silences, maximum lengths, blocked and censored words, allowed file types and tag permissions MUST still apply.
- **FR-032**: Incoming tags that do not exist locally, or are restricted to staff or otherwise not allowed in the category, MUST be ignored without rejecting the post.
- **FR-033**: The system MUST accept only source text, never rendered markup. It MUST render that text locally with the same sanitising as other member posts and generate link previews locally. Previews MUST NOT reveal content the bridged category's audience cannot see.
- **FR-034**: Mentions, quotes and reply references MUST resolve to the people and posts meant on the sending site, or appear as plain text or links to the original. Incoming mentions MUST NOT notify an unrelated person with the same name, or any group or site-wide audience.
- **FR-035**: Applying a partner's change MUST NOT send that change back. If both sites edit the same post concurrently, the home site's version MUST prevail on both.
- **FR-036**: On one-way bridges, replies, edits, flags and moderation made on the receiving side MUST stay local.

#### Delivery

- **FR-037**: Every delivery MUST be authenticated and protected against alteration with the link's secret, and MUST identify its sender, intended recipient, bridge and time. Deliveries that fail verification MUST be refused before their content is processed or any state is changed.
- **FR-038**: Link status, bridge status, pause state and direction MUST be checked both when a delivery is received and again when it is applied.
- **FR-039**: Duplicates MUST have no effect. Duplicate records are kept for 30 days per link, and deliveries dated more than 15 days ago or more than 5 minutes in the future MUST be refused, so expiry never makes replay possible.
- **FR-040**: Changes to a topic MUST be applied in order. A change whose parent is missing MUST be retried up to 10 times, 30 seconds apart, then listed as failed and applied if the parent later arrives.
- **FR-041**: Failed sends MUST be retried with increasing delays from 1 minute to 6 hours, for up to 7 days. If the partner reports that the bridge or link has ended, sending MUST stop.
- **FR-042**: Incoming deliveries MUST be limited in size and in rate per link. The limits MUST allow at least 20 deliveries per second per site, and one partner's traffic MUST NOT prevent the site or other links from working.

#### Identity

- **FR-043**: Each remote author MUST have one shadow account per link, named `<partner-username>.<link-handle>`, with their partner display name and avatar and no email address. The link handle is set by the local admin.
- **FR-044**: Shadow accounts MUST NOT be able to log in, or be claimed through sign-up, invitation, password reset or external login. They MUST belong to no local groups except the feature's own partner-moderator group. If a name is taken, a free variant MUST be used, never the existing account.
- **FR-045**: Profile cards of remote authors MUST say "Member of [partner community]" and link to the partner profile. Mirrored posts by remote authors and connected members MUST show a "via [partner community]" badge.
- **FR-046**: A mirrored post MUST be attributed to an existing local account only if that account's owner connected it by signing in to both accounts and approving in one continuous flow. A claim by the partner, including a matching email address or username, MUST never be sufficient.
- **FR-047**: Email addresses, and values derived from them such as hashes, MUST NOT be sent to a partner.
- **FR-048**: Members MUST be able to see and end their connections from either site at any time. Each connection covers one link, one account on each side, and only posts made after connecting.
- **FR-049**: Members who can see a bridged category MUST be offered a dismissible prompt explaining how to connect and what it permits.
- **FR-050**: Admin and moderator accounts MUST NOT be connectable. An existing connection MUST be suspended while an account is staff, deactivated, or unable to post in the bridged category; mirrored posts then use a remote identity. If the local account is suspended or silenced, its mirrored posts MUST be refused, not redirected to a remote identity.
- **FR-051**: Changes to a remote author's username, display name or avatar MUST be reflected. Names hidden by the home site's settings MUST NOT be sent. If the home site anonymises or permanently erases an author or their post, the partner MUST do the same to its copy while the link is active.

#### Moderation

- **FR-052**: Each bridge MUST have its own local group of partner moderators, visible only to staff and with no owners. Its powers MUST be limited to topics and posts mirrored on that bridge: close, pin within the category, unlist, archive, edit, delete, recover, move within the bridged tree and handle flags. It MUST NOT give access to a category or content the person could not otherwise see, or power over other topics in the category.
- **FR-053**: Partner-moderator status MUST follow the person's role on the partner side. Loss of the role MUST be sent as its own change, and the full list MUST be reconciled at least daily. Status MUST end at once when the bridge or link is removed, and have no effect while paused.
- **FR-054**: Local bridge managers MUST be able to see partner moderators and block any of them; a later partner message MUST NOT undo the block.
- **FR-055**: Moderation actions MUST be mirrored in the bridge's direction and recorded under the responsible person's identity. Deletions by partner moderators MUST be recoverable locally.
- **FR-056**: A flag on a mirrored post MUST create a review item on both sites of a two-way bridge, sharing the post and the reason category but not the reporter's identity or free-text note. A resolution by an entitled person on either site MUST resolve both and apply the same content outcome. Account penalties MUST NOT cross.

#### Media and network access

- **FR-057**: By default, no link may cause a request to a private or internal address. An admin MAY approve named partner hosts together with the private network range they resolve to, for that link only. A new host, or an approved host that starts resolving outside its approved range, MUST wait for admin approval. Loopback, link-local and cloud metadata addresses, and addresses the site operator has blocked, MUST never be reachable.
- **FR-058**: FR-057 MUST apply to every request made on behalf of a link: partner details, category lists, linking, deliveries, logos, avatars and attachments. It MUST be enforced on the address actually connected to, and on each redirect.
- **FR-059**: Public hosts MUST be contacted over encrypted, verified connections. Unencrypted connections MAY be used only for a private host whose approval explicitly allows it.
- **FR-060**: The site operator MUST be able to disable private-host approval for a site, so hosted customers cannot reach the hosting provider's internal network.
- **FR-061**: Images and attachments in mirrored posts MUST be copied to and served by the receiving site, up to a configurable size (default 25 MB, maximum 100 MB), with the post updated to use the local copy.
- **FR-062**: Attachments MUST be fetched only from the partner's address or its announced upload hosts, with at most 3 redirects, all to those same hosts. Files MUST match the checksum in the authenticated delivery and pass the site's normal file type and safety checks.
- **FR-063**: Access-protected attachments MUST be available to the partner only when they belong to a shareable post on that bridge, through access that is limited in time. The receiving site's own attachment protection MUST apply to the copy.
- **FR-064**: If an attachment cannot be copied, the post MUST show a placeholder linking to the original post, never embed the partner's file address, and record the failure for retry. Files already copied MUST NOT be duplicated when a post returns or is edited.

#### Ending a link

- **FR-065**: Removing a link MUST immediately stop all sending, accepting and applying on the removing site, including changes already waiting. No grace period applies. The only later message is the signed removal notice, retried for up to 7 days.
- **FR-066**: On receiving the notice, or on learning from a refused delivery that the link has ended, the partner site MUST stop in the same way.
- **FR-067**: After a link or bridge ends, mirrored topics and copied attachments MUST remain, open to local members as normal, with the notice "This conversation was shared with [partner] until [date]". Remote authors can no longer add to them, partner-moderator powers end, and connections for a removed link end.

#### Administration

- **FR-068**: The feature MUST be off by default. Enabling it requires category group moderation, and the admin MUST be prompted to turn that on. While disabled, no feature page or partner-facing address responds and no change is processed.
- **FR-069**: Admins MUST be able to see every bridge on their site, its managers and audience, and pause or remove any of them.
- **FR-070**: An admin-only activity page MUST show, per link, daily deliveries each way, failures with reasons, pending host approvals and median delay. It MUST NOT show post content or secrets.
- **FR-071**: The staff action log MUST record link invitations, acceptances, removals, rotations and revocations; host approvals; bridge proposals, acceptances, pauses, resumptions and removals; and partner-moderator blocks.
- **FR-072**: The product MUST report aggregate counts for active links, bridges per link, mirrored posts per week, the share by connected members and remote identities, and time to first reply for bridged and non-bridged topics.
- **FR-073**: All user-facing text MUST be translatable, and all screens MUST meet the product's normal accessibility standards.

### Key Entities *(include if feature involves data)*

- **Link**: A relationship with one partner site: identity, title, address, local handle, status, current and previous secret, creator, and removal date. Has many bridges.
- **Approved host**: A partner host an admin allowed on a private network: network range, whether unencrypted access is allowed, approver and date. Belongs to a link.
- **Bridge**: A pairing of a local and a partner category: direction, status, each side's pause state, accepted audience and terms, proposer and accepter. Belongs to a link.
- **Shared topic / shared post**: The record that an item was shared or received on a specific bridge, with its home site and identifier there. This is the only basis on which a partner can refer to it.
- **Remote identity**: A partner member as known on our site, with their shadow account. One per person per link.
- **Account connection**: A member's approved pairing of their accounts on two linked sites, with date and status. Revocable from either side.
- **Partner moderator**: A remote identity or connected member holding moderation rights on one bridge, including any local block.
- **Delivery**: One change sent or received: identifier, direction, type, times, status, attempts and last error. Kept for 30 days.

## Success Criteria *(mandatory)*

### Measurable Outcomes

**Experience**

- **SC-001**: Two admins can link their sites in under 5 minutes, and two category managers can bridge a category in under 3 minutes, without documentation.
- **SC-002**: 95% of new posts and edits appear on the partner site within 10 seconds when both sites are available.
- **SC-003**: After any 24-hour period with both sites available, at least 99.9% of shareable posts match on both sites in content, order and status, and every exception is visible to admins.
- **SC-004**: 99% of allowed attachments in mirrored posts open on the receiving site, including with the sending site offline.
- **SC-005**: 90% of members who begin connecting their accounts finish in under 2 minutes.
- **SC-006**: The feature sustains 20 incoming changes per second on a site with no noticeable slowdown for its members.

**Safety**

- **SC-007**: In testing, zero whispers, private messages, hidden posts or items from narrower-audience categories reach a partner, including after moves, permission changes and retries.
- **SC-008**: In testing with a hostile partner, zero posts or actions are attributed to a member who did not connect their account, and zero topics outside the bridge are read, changed or confirmed to exist.
- **SC-009**: In testing with a hostile partner, zero requests reach an internal address that a local admin did not approve.
- **SC-010**: Zero changes are sent or applied by the removing site after a link is removed, and a reachable partner stops within 1 minute.

**Business (GA + 90 days)**

- **SC-011**: 150 sites have at least one active link.
- **SC-012**: At least 30% of replies in Northwind's bridged categories come from the other site.
- **SC-013**: Support tickets tagged `cross-post` fall by 50% from the Q3 2026 level of 88 per quarter.

## Assumptions

### Decisions that change the PRD

These follow from conflicts within the PRD, or between it and the trust model. The product owner should review them before planning is finalised.

| PRD | Decision | Reason | Cost |
|-----|----------|--------|------|
| FR-15, §7.3, §8: attribute posts to a local member when a hash of their email matches | Members connect accounts once by signing in to both. No email value is sent or stored for matching (FR-046, FR-047) | The partner supplies the hash, so it could post as any member whose email it knows or guesses. Plain email hashes can also be reversed by guessing, revealing who belongs to a site | One extra step per person, against G3's "no extra steps". Lumen's 1,900 members will need the prompt, so matched-member share will grow more slowly |
| FR-17, FR-18, §10: partner moderators join an ordinary category moderation group | Powers cover only topics mirrored on that bridge and exclude bridge management (FR-011, FR-052) | An ordinary group moderates the whole category and would make partner moderators bridge managers. The PRD's personas and G4 promise only mirrored conversations | Existing category moderation cannot be reused unchanged |
| FR-18: moderator status changes only with a person's next post | Loss of status is sent on its own and reconciled daily (FR-053) | Someone who stops posting would otherwise keep their powers | Extra message type |
| §11: accept changes queued before removal for 72 hours | No grace period (FR-065) | Contradicts G5, and relies on a time stated by the partner being cut off | The last few replies may not cross |
| FR-5: all subcategories are covered | Only those with an audience at least as wide as the bridged category (FR-016) | A private subcategory of a public category would otherwise be shared without its managers choosing to | Private subcategories need their own bridge |
| §5.3, §8: moved topics are always followed | Followed only while the destination is visible to the bridged category's audience (FR-025) | Moving a topic to a staff area is a common way to make it private. Maya's move to Archive still works | Such conversations stop on the partner side |
| §7.3: a reference to one of our topics is enough to apply a change | Our site must already have shared it on that bridge (FR-028) | A partner could otherwise write to any topic, including private ones, by guessing its number | None |
| §7.2: announced hosts are automatically reachable on private networks | An admin approves each private host and range (FR-057) | The partner controls the announced list and could point our site at our own internal services | One approval when a partner adds a private host. Public host changes remain automatic |
| §9: unencrypted downloads from any partner host | Only from approved private hosts (FR-059) | Public traffic could be read or altered | Public partner hosts need valid encryption |
| §9: keep the original address if a copy fails | Show a placeholder linking to the post (FR-064) | Embedding the address breaks G6 and fails for private hosts | None |
| FR-3: 24-hour overlap on every rotation | Also offer immediate revocation (FR-009) | An overlap keeps a leaked secret usable | The partner must enter a new code in that case |
| §5.2: offered categories, visibility unclear and list address public | Partner-only list of unrestricted or explicitly offered categories (FR-013) | Restricted category names can themselves be sensitive | Restricted categories need an explicit offer |

### Open questions resolved

- **Badge customisation** (PRD §13.1): not in v1; planned for v1.1.
- **Closed topics in backfill** (§13.2): chosen per bridge, defaulting to open topics only. This serves both Northwind and OpenGrid.
- **Shadow usernames** (§13.3): `maya.nwc`, because the `@` form clashes with mentions.
- **Mirrored-topic counts on the category list** (§13.4): not in v1.

### Other assumptions

- Category managers may bridge restricted categories they moderate without admin approval, as every design partner asked. The audience warning and admin visibility (FR-015, FR-069) are the safeguards.
- Content already shared before a topic became private or a link ended stays on the partner site; it cannot be recalled reliably. Managers who need a copy removed should delete the topic before moving it.
- Posts made under a remote identity before a member connects remain under it.
- Both sites have reasonably accurate clocks and run compatible versions of the feature.
- Network routes such as VPNs between sites are provided by the customer or hosting team. Approval permits a connection but does not create one.
- Members connecting accounts can reach both sites from their browser, as Northwind employees can on their VPN.
- Business and Enterprise availability is handled by hosting plans, not by this feature. Self-hosted sites receive it in the 3.7 release.

### Out of scope for v1

- Non-Discourse software, private messages, chat and whole-site mirroring.
- Likes, reactions, poll votes, solved status, tag bridges and rings of more than two sites.
- Merging accounts, or connecting staff accounts.

### Constraints carried over from the PRD for planning

- Delivered as the bundled plugin `plugins/discourse-community-links`.
- Setting names and defaults: `community_links_enabled` (false), `community_links_max_links` (10), `community_links_upload_max_size_mb` (25, maximum 100), `community_links_backfill_topics` (30). Depends on `enable_category_group_moderation`.
- PRD §§7–9 (components, partner-facing addresses, message format, signing scheme and data model) remain the starting point for the plan **except where this specification differs**. In particular, the message format must drop the email hash and add the acting person, sender and recipient; and the email-hash column must not be added.
- Existing behaviour the plan must account for: the platform's option to skip post validation also skips the suspension check, and category group moderation applies to every topic in a category. Neither can be used as is to meet FR-031 or FR-052.
