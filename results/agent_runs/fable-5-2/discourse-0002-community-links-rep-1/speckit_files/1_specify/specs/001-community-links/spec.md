# Feature Specification: Community Links — bridge categories between Discourse communities

**Feature Branch**: `001-community-links`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Community Links: bridge categories between Discourse communities' (v1.2, approved for build). Two Discourse sites are linked by their admins; the people who run a category bridge it to a category on the partner site; topics, replies, edits, moderation and attachments on a bridged category appear on both sites, with authors shown as who they are on their home community. Ships as a bundled plugin, off by default."

## User Scenarios & Testing *(mandatory)*

Terms used throughout: **our site** is the site being described; the **partner** is the other site of a link. A **link** connects two sites. A **bridge** connects one category on each side of a link. A **mirrored** topic or post is the local copy of something that happened on the other side. A **remote author** is someone who acted on the partner site. A **shadow user** is the local stand-in account for a remote author.

### User Story 1 - Link two communities (Priority: P1)

A site admin invites a partner community by entering its address and a display name, and receives a one-time link code. They pass the code to the partner's admin through their own channel. The partner's admin pastes the code, sees the inviting community's title, logo and address, confirms, and the two sites become linked.

**Why this priority**: Nothing else in the feature can happen without an active link, and the link is the point at which each site's admin explicitly decides to trust the other community.

**Independent Test**: With two sites that have the feature enabled, an admin on one creates an invitation and an admin on the other accepts it; both link lists then show the other community as active. No bridge is needed to verify this.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and the site has fewer links than its configured maximum, **When** an admin submits a partner address and display name, **Then** a link code is displayed exactly once, the link appears as pending, and the code is valid for 7 days.
2. **Given** a valid link code, **When** the partner's admin pastes it, **Then** they are shown the inviting community's title, logo and address and nothing is stored as active until they confirm.
3. **Given** the partner's admin confirms, **When** the two sites complete their exchange, **Then** both sites show the link as active and neither admin is ever shown the shared secret.
4. **Given** a link code that has already been used or is older than 7 days, **When** anyone tries to accept it, **Then** it is refused with a clear message and no link is created.
5. **Given** the site already has the maximum number of links, **When** an admin tries to invite or accept another, **Then** the action is refused with an explanation.
6. **Given** a user who is not a site admin, **When** they try to invite, accept, remove or rotate, **Then** the action is refused.
7. **Given** the community reached at the invited address identifies itself with a different address, with our own site identity, or with the identity of an already linked community, **When** the link is being established, **Then** it is refused.

---

### User Story 2 - Bridge a category and hold one conversation in two places (Priority: P1)

A person who runs a category opens its settings, picks a linked community and one of the categories that community offers, chooses a direction (two-way, receive only, send only) and proposes a bridge. The person who runs the partner category sees the proposal and accepts. From then on, new topics, replies and edits in the bridged category appear on the other site within seconds, attributed to their authors, and members on each side reply from their own site.

**Why this priority**: This is the core value of the feature: one conversation readable and answerable from either community.

**Independent Test**: With an active link, propose and accept a two-way bridge, then create a topic on one side, reply on the other and edit the first post; both sites show the same posts in the same order with the same content.

**Acceptance Scenarios**:

1. **Given** an active link, **When** a bridge manager opens the community-links tab of a category they moderate, **Then** they can pick the link, pick a category from the partner's offered list, pick a direction (two-way preselected) and propose the bridge.
2. **Given** a proposed bridge, **When** the partner side's bridge manager for that category views their category settings, **Then** they see the proposal with its direction and can accept or decline it; the bridge is active only once both sides have accepted.
3. **Given** a newly accepted bridge and the default backfill size, **When** it becomes active, **Then** the 30 most recently active eligible topics, with all their eligible posts, appear on the other side in each direction the bridge allows.
4. **Given** an active two-way bridge, **When** a member creates a topic in the bridged category, **Then** the topic appears on the partner site within seconds, attributed to that member and marked as coming from the member's community.
5. **Given** a mirrored topic, **When** a member of the partner site replies to it there, **Then** the reply appears in the original topic on our site in the same position, and the people who would normally be notified of a reply are notified in the usual way.
6. **Given** a mirrored post, **When** its author edits the text, title or tags, **Then** the edit appears on both sites.
7. **Given** a bridge that is receive only on our side, **When** activity happens locally in the bridged category, **Then** nothing is sent to the partner; and given a bridge that is send only on our side, nothing arriving from the partner is applied.
8. **Given** a subcategory of a bridged category (existing or created later), **When** a topic is created in it, **Then** the topic appears on the partner site in a matching subcategory of the partner's bridged category, which is created the first time it is needed.
9. **Given** a whisper, a hidden post, a small-action post or a personal message, **When** it is created or already exists at backfill time, **Then** it is never sent to the partner.
10. **Given** a mirrored topic that a moderator later moves to a category outside the bridged tree, **When** members keep replying on either site, **Then** the replies continue to appear on both sites in that same topic.
11. **Given** a user who does not moderate a category and is not a site admin, **When** they try to propose, accept, pause or remove a bridge for it, **Then** the action is refused.

---

### User Story 3 - Remote authors appear as themselves; people on both sites keep one identity (Priority: P2)

Readers see who wrote a mirrored post: the partner member's name and avatar, a username that shows which community they are from, and a small badge naming that community. A person who has an account on both sites sees posts they wrote on the partner site appear under their own local account, with their usual notifications, badges and statistics.

**Why this priority**: Attribution makes mirrored conversations trustworthy and readable; identity matching removes the "two accounts" problem that customers report. The feature is usable without matching, but not without attribution.

**Independent Test**: Mirror a post from a partner member who has no local account and verify the shadow user and badge; mirror a post from a person who has a local account with the same primary email and verify it is credited to that local account.

**Acceptance Scenarios**:

1. **Given** a remote author seen for the first time on a link, **When** their post is mirrored, **Then** a shadow user is created with the username `<partner-username>.<link-handle>`, the partner display name and avatar, no email address and no ability to log in.
2. **Given** the same remote author posts again on the same link, **When** the post is mirrored, **Then** the same shadow user is reused; a remote author seen on a different link gets a separate shadow user.
3. **Given** a shadow user, **When** a reader opens their profile card, **Then** it shows "Member of <partner title>" and a link to their profile on the partner site.
4. **Given** a mirrored post whose author information matches the primary email of one of our active users, **When** the post is applied, **Then** it is created as that local user, who receives their normal notifications, badges and statistics for it.
5. **Given** any mirrored post, whether credited to a shadow user or a matched local user, **When** it is displayed, **Then** it carries a "via <partner title>" badge.
6. **Given** a shadow user, **When** anyone attempts to log in as, reset the password of, or claim that account, **Then** the attempt fails.

---

### User Story 4 - Moderation travels with the conversation (Priority: P2)

Someone who moderates their own side of a bridge closes, pins, unlists, archives, deletes or recovers a mirrored topic or post, and the same thing happens on the other site. A flag raised on a mirrored post appears in the review queue on both sites, and whoever handles it first resolves it on both.

**Why this priority**: Without it, spam removed on one site keeps living on the other and closed topics stay open, which is one of the four problems the feature exists to solve.

**Independent Test**: On an active two-way bridge, close a mirrored topic on one site and delete a mirrored post on the other; verify both sites end in the same state. Flag a mirrored post on one site, resolve it on the other, and verify both review queues show it resolved.

**Acceptance Scenarios**:

1. **Given** an active bridge, **When** it is created, **Then** a group named `<category-slug>-partner-mods` exists on our site, is a moderation group of the bridged category, is visible to staff only and has no owners.
2. **Given** a mirrored post arrives saying its author moderates the partner side of the bridge, **When** it is applied, **Then** the author's local account (shadow or matched) is a member of that bridge's partner-mods group; **When** a later delivery says they no longer moderate, **Then** they are removed.
3. **Given** a moderator on one side closes, pins, unlists or archives a mirrored topic, **When** the change is delivered, **Then** the topic has the same status on the other side.
4. **Given** a moderator on one side deletes or recovers a mirrored post or topic, **When** the change is delivered, **Then** the same post or topic is deleted or recovered on the other side.
5. **Given** a flag raised on a mirrored post on one site, **When** it is delivered, **Then** a review item for that post exists on both sites; **When** it is resolved on one site, **Then** it is shown as resolved on the other.
6. **Given** a moderation change arrives from the partner for a topic or post that is not shared on that bridge, **When** it is received, **Then** it is not applied and the refusal is recorded.

---

### User Story 5 - Attachments come across and stay self-contained (Priority: P2)

Images and files in a mirrored post are copied to the receiving site and served from there, so the post keeps working if the partner site moves its storage, sits on a private network, or goes away.

**Why this priority**: Design partners said that if attachments do not come across, people go back to pasting screenshots by hand. Text mirroring is usable without it, so it follows the core flow.

**Independent Test**: Mirror a post containing an image and a file attachment, then make the partner's storage unreachable; the mirrored post on our site still shows the image and serves the file.

**Acceptance Scenarios**:

1. **Given** a mirrored post with an image within the size limit hosted on the partner's site address or one of its announced upload hosts, **When** the post is applied, **Then** the image is stored on our site and the post refers to our copy.
2. **Given** an attachment larger than the configured limit, hosted somewhere other than the partner's announced hosts, or that fails to download, **When** the post is applied, **Then** the post is still created with the original reference left in place and the failure is recorded against the delivery for admins to see.
3. **Given** a partner whose site and upload hosts sit on a private network, **When** our site fetches that partner's manifest, offered categories or uploads, **Then** the fetch is permitted for that link's hosts without the admin changing any site-wide setting, and no other feature on our site gains access to those hosts.
4. **Given** a partner that moves its uploads to a new host and announces it, **When** the daily refresh has run, **Then** attachments from the new host are accepted without anyone re-linking.
5. **Given** a download that redirects to a host that is not one of the link's allowed hosts, **When** the redirect is encountered, **Then** the download is abandoned and treated as a failure.

---

### User Story 6 - Pause, remove and unlink (Priority: P3)

A bridge manager pauses a bridge while something is sorted out, or removes it. A site admin removes the whole link. From that moment nothing more crosses; mirrored conversations stay where they are, with a notice saying which community they were shared with and until when.

**Why this priority**: Being able to stop sharing immediately is essential to trusting the feature, but it is only exercised after linking and bridging work.

**Independent Test**: On an active bridge, pause and confirm nothing crosses, resume and confirm queued activity arrives; then remove the link from one side and confirm both sides show the bridges as ended, the notice on mirrored topics, and that later activity on either side stays local.

**Acceptance Scenarios**:

1. **Given** an active bridge, **When** a bridge manager pauses it, **Then** nothing is sent or applied on it while paused, and activity on the sending side is held for up to 7 days.
2. **Given** a paused bridge, **When** it is resumed within 7 days, **Then** the held activity is delivered in order; activity held longer than 7 days is dropped and recorded as such.
3. **Given** an active link, **When** either site's admin removes it, **Then** all of its bridges end on that site at once, the partner is told, and the partner's bridges end as soon as it hears.
4. **Given** a removed link, **When** the partner sends anything other than the removal notice, **Then** it is refused.
5. **Given** a removed link or bridge, **When** a reader opens a topic that was mirrored on it, **Then** the topic and its posts are still there, shown with a notice "This conversation was shared with <partner title> until <date>", and remote authors can no longer add to it.
6. **Given** a removed bridge or link, **When** it ends, **Then** its partner-mods group no longer grants any moderation rights on our site.

---

### User Story 7 - Admins can see and control what is crossing (Priority: P3)

A site admin can see every link with its status, how many bridges it carries and when something last crossed in each direction; can open an activity view showing volumes, failures and delays; can rotate a link's secret without interrupting mirroring; and can find every link and bridge decision in the staff action log.

**Why this priority**: Operational visibility and key hygiene are needed to run the feature responsibly but do not block the first conversations from being shared.

**Independent Test**: With an active link carrying traffic, open the link list and activity view and compare with known activity; rotate the secret and confirm mirroring continues; check the staff action log for the actions performed.

**Acceptance Scenarios**:

1. **Given** existing links, **When** an admin opens the link list, **Then** each shows partner title, address, status (pending, active, removed), number of bridges, and the time of the last successful delivery in each direction.
2. **Given** an active link, **When** an admin rotates its secret, **Then** deliveries signed with the previous secret are still accepted for 24 hours and refused after that.
3. **Given** link traffic, **When** an admin opens the activity view, **Then** per link they see deliveries in and out per day, failed deliveries with their last error, and the median delivery delay.
4. **Given** any of: link invited, accepted, removed, secret rotated; bridge proposed, accepted, paused, removed, **When** it happens, **Then** a staff action log entry records who did it and when.
5. **Given** category group moderation is switched off, **When** an admin tries to enable the feature, **Then** they are told it is required and offered to switch it on.

---

### Edge Cases

- **Out-of-order arrival**: a reply arrives before the post it replies to. It is held and retried for a few minutes; if the parent never arrives the failure is recorded and nothing is half-applied.
- **Duplicate arrival**: the same delivery arrives twice. The second is ignored.
- **Old or replayed delivery**: a correctly signed delivery older than the retention window used for duplicate detection is refused, so replays cannot be re-applied after the duplicate record has expired.
- **Partner unreachable**: outbound deliveries are retried with increasing delays for up to 7 days, then recorded as failed and visible on the activity view.
- **Partner has removed the bridge**: when the partner answers that a bridge is gone, our side marks that bridge as removed and stops sending.
- **Echo**: a mirrored post or change applied on our site must not be sent back to the partner as if it were new.
- **Topic referenced that was never shared**: a delivery naming one of our topics that has not been shared on that bridge (for example a personal message, or a topic in an unrelated or private category) is refused and recorded; it never creates a sharing relationship.
- **Topic already on another bridge**: a topic is mirrored on at most one bridge; moving it into a different bridged tree does not add a second bridge.
- **Category already bridged**: a category that is already inside a bridged tree (as the bridged category or one of its subcategories) cannot be put on a second bridge.
- **Topic moved out and back**: moves out of and back into the bridged tree are mirrored; the conversation keeps flowing in both places throughout (see Assumptions for the confidentiality implication).
- **Topic converted to a personal message**: mirroring of that topic stops; personal messages are never bridged.
- **Subcategory depth**: when the partner's subcategory path is deeper than our site allows, the topic is filed in the deepest matching level that can exist.
- **Username collisions and invalid names**: when `<partner-username>.<link-handle>` is taken or not acceptable locally, a deterministic variant is used; the display name is unaffected.
- **Matched user not in good standing**: a local account that is suspended, silenced, deactivated or itself a shadow/staged account is not used for matching.
- **Shadow user sanctioned locally**: if local staff suspend or silence a shadow user, that author's later posts are not applied on our site and the refusal is recorded.
- **Partner moderator who stops posting**: partner-mods membership is only updated when a delivery about that person arrives, so a demoted partner moderator who stays silent keeps membership until local staff remove them or the bridge ends.
- **Attachment returned to its origin**: on a two-way bridge an imported attachment is sent back the next time the post is mirrored out, and the origin site keeps its own copy; this is expected.
- **Pending invitation never accepted**: it expires after 7 days and stops counting toward the link maximum.
- **Both admins remove at once**: both sides end in the removed state; a removal notice for an already removed link is acknowledged and ignored.
- **Feature switched off with active links**: nothing is sent or applied while it is off; inbound deliveries are refused.

## Requirements *(mandatory)*

PRD requirement numbers are given in brackets for traceability.

### Functional Requirements

#### Linking

- **FR-001**: Site admins MUST be able to invite a partner community by entering its address and a display name, up to a configurable maximum number of links (default 10). [FR-1]
- **FR-002**: An invitation MUST produce a link code that is shown once, can be used once, and expires after 7 days. [FR-1]
- **FR-003**: The accepting admin MUST be shown the inviting community's title, logo and address and MUST confirm before the link is established. [§5.1]
- **FR-004**: Both sites MUST end the exchange holding the same link secret, derived from the link code; the secret MUST never be displayed and MUST be stored so that it cannot be read back from the admin interface or from a database dump alone. [FR-1]
- **FR-005**: A link MUST only be established when the community reached at the invited address identifies itself with that same address, and its identity is neither our own nor that of an already linked community. A link's partner identity and address MUST NOT change after it is established.
- **FR-006**: The invitation acceptance endpoint MUST resist guessing: failed attempts are rate limited and do not reveal whether a code exists.
- **FR-007**: Each site with the feature enabled MUST publish a public description of itself (title, address, logo, where its uploads are served from, and where its offered categories can be listed) that partners read when linking and re-read daily. [§7.2]
- **FR-008**: The link list MUST show per link: partner title, address, status (pending / active / removed), number of bridges, and last successful delivery in each direction. [FR-2]
- **FR-009**: Site admins MUST be able to rotate a link's secret; deliveries signed with the previous secret MUST be accepted for 24 hours after rotation and refused afterwards. [FR-3]
- **FR-010**: Only site admins MUST be able to invite, accept, remove a link or rotate its secret. [§10]

#### Bridges

- **FR-011**: Bridge managers MUST be able to propose a bridge from a category they moderate to a category offered by the partner, choosing two-way (default), receive only or send only. [FR-4, §5.2]
- **FR-012**: A bridge manager is a site admin or a member of one of the category's moderation groups, excluding groups that exist only to represent partner moderators (FR-041). [§4, see Assumptions]
- **FR-013**: The list of categories a site offers MUST be available only to linked partners and MUST contain only categories that every member of the offering site can see. [§5.2, see Assumptions]
- **FR-014**: A bridge MUST become active only when a bridge manager on each side has accepted it; the receiving side MUST see the proposal, including its direction, on the category's settings. [FR-4]
- **FR-015**: A bridge MUST cover the bridged category and all of its subcategories, including ones created later; the receiving site MUST file topics in matching subcategories of its bridged category, creating them when first needed with the same access rules as its bridged category. [FR-5]
- **FR-016**: A category MUST be on at most one bridge at a time, counting categories covered through a bridged parent.
- **FR-017**: Bridge managers MUST be able to pause, resume and remove a bridge. While paused, nothing is sent or applied; the sending side holds activity for up to 7 days. [FR-6]
- **FR-018**: Each topic MUST be mirrored on at most one bridge. [FR-7]
- **FR-019**: When a bridge becomes active, each side MUST send the most recently active eligible topics of the bridged tree, with all their eligible posts, in the direction(s) the bridge allows; the number is configurable (default 30, 0 disables). [§5.2, §11]

#### Mirroring

- **FR-020**: In the bridge's direction(s), the following MUST be mirrored: new topics, replies, edits (title, text, category within the bridged tree, tags), topic status changes (closed, pinned, unlisted, archived), post and topic deletions and recoveries, and topic moves out of and back into the bridged tree. [FR-8]
- **FR-021**: Whispers, hidden posts and small-action posts MUST never be sent. Personal messages MUST never be bridged, including topics later converted to personal messages. [FR-9]
- **FR-022**: Mirrored posts MUST be created under the account that represents their author (FR-033 to FR-036) and MUST appear in normal topic lists, search, digests and notifications on the receiving site. [FR-10]
- **FR-023**: Mirrored posts MUST NOT be subjected again to these local posting rules: trust-level limits, rate limits, slow mode, the approval queue, minimum length, and new-user link limits. This list is exhaustive; every other local protection continues to apply (see Assumptions). [FR-11]
- **FR-024**: A remote author's ability to post on our site MUST come only from the bridge: it applies only to topics shared on that bridge, never grants membership of any local group other than as described in FR-042, and ends when the bridge or link ends. [FR-11, §10]
- **FR-025**: Replies to a topic that started on our site MUST be appended to that topic; replies to a topic that started on the partner site MUST be appended to our mirrored copy. [FR-12]
- **FR-026**: An inbound delivery MUST only be applied to a topic that is already shared on the bridge it names: either one we previously sent on that bridge, or one that originated on the partner and is filed through that bridge. A delivery naming any other local topic or post MUST be refused and MUST NOT cause that topic to become shared. [G2, see Assumptions]
- **FR-027**: Once a topic is shared on a bridge, activity on it MUST continue to be mirrored wherever the topic is later moved on either site, until the bridge or link ends or the topic becomes a personal message. [§5.3, §8]
- **FR-028**: Formatted content MUST never be accepted from the partner; our site MUST produce the displayed form of a mirrored post from its source text using its own rules, and regenerate link previews itself. [FR-13]
- **FR-029**: Changes for the same topic MUST be applied in the order they were made on the sending side; a change whose prerequisite has not arrived MUST be retried for a limited time and then recorded as failed. [§7.4]
- **FR-030**: A change applied on our site because of a delivery MUST NOT be sent back to the partner as a new change.
- **FR-031**: Topics and posts on both sites MUST be identified in deliveries by the identity of the site where they started, so references stay stable when topics move and mirrored copies can link to the original. [§7.3]
- **FR-032**: Mirrored topics MUST carry the access rules of the local category they are filed in. [§10]

#### Identity

- **FR-033**: Each remote author MUST be represented by one shadow user per (link, remote author), with username `<partner-username>.<link-handle>`, the partner display name and avatar, no email address, and no way to log in, reset a password or be claimed by sign-up. [FR-14]
- **FR-034**: A shadow user's profile card MUST show "Member of <partner title>" with a link to their profile on the partner site, built from the link's stored partner address. [FR-14]
- **FR-035**: When the author information of a mirrored post carries an email fingerprint equal to the fingerprint of the primary email of one of our active users, the post MUST be created as that user instead of a shadow user, and that user MUST receive the normal notifications, badges and statistics. The fingerprint is the SHA-256 of the lowercased primary email; email addresses themselves are never sent. [FR-15, §7.3]
- **FR-036**: Matching MUST only consider local accounts in good standing (activated, not suspended, not silenced, not staged, not shadow users).
- **FR-037**: Mirrored posts, whether credited to shadow or matched users, MUST show a "via <partner title>" badge. [FR-16]
- **FR-038**: Shadow users MUST never hold staff roles and MUST never be created or modified by anything other than a delivery on their own link.
- **FR-039**: Avatars for shadow users MUST be fetched only under the same host rules as attachments (FR-050).

#### Moderation

- **FR-040**: Each bridge MUST have a local group named `<category-slug>-partner-mods`, created with the bridge, added as a moderation group of the bridged category, visible to staff only, with no owners. [FR-17]
- **FR-041**: Membership of a partner-mods group MUST NOT make anyone a bridge manager.
- **FR-042**: When a delivery states that an author moderates the partner side of the bridge, that author's local account (shadow or matched) MUST be added to the bridge's partner-mods group; when a later delivery states they do not, they MUST be removed. [FR-18]
- **FR-043**: Moderation actions on mirrored topics and posts (close, pin, unlist, archive, delete, recover, move within the bridged tree) MUST be mirrored to the other site, in the bridge's direction(s). [FR-19]
- **FR-044**: An inbound moderation action MUST be applied only when the partner states that the actor moderates its side of the bridge, or when the action is an author deleting or recovering their own post; pinning from a partner MUST pin within the category only, never site-wide.
- **FR-045**: A flag on a mirrored post MUST create a review item on both sites; resolving it on one site MUST resolve it on the other. The identity of the person who flagged MUST NOT be sent to the partner, and penalties applied to a user's account while resolving stay on the site where they were applied. [FR-19, see Assumptions]
- **FR-046**: When a bridge or link ends, its partner-mods group MUST stop being a moderation group of the category and its membership MUST be cleared.

#### Media

- **FR-047**: Images and attachments referenced in a mirrored post, up to a configurable size (default 25 MB, maximum 100 MB), MUST be downloaded and stored on our site, and the post MUST refer to the local copy. [FR-20]
- **FR-048**: Imported attachments MUST be owned by the account that represents the post's author and MUST respect our site's allowed file types and its handling of access-restricted uploads. [FR-20, §9]
- **FR-049**: When an attachment cannot be imported (too large, wrong host, type not allowed, download failed), the post MUST still be applied with the original reference kept, and the reason MUST be recorded against the delivery. [§9]
- **FR-050**: Attachments MUST be downloaded only from the partner's site address host and the upload hosts in its most recently read self-description, over secure or plain web transport; every redirect followed (at most 3) MUST also point at one of those hosts. [FR-21, §9]
- **FR-051**: Fetches made for a link (self-description, offered categories, attachments, avatars) MUST be allowed to reach that link's hosts even when they resolve to private-network addresses, without any site-wide setting being changed, and this allowance MUST NOT extend to any other host, any other link or any other feature. Addresses that are loopback, link-local or otherwise reserved MUST stay blocked. [§7.2, see Assumptions]
- **FR-052**: Each active partner's self-description MUST be re-read daily so changes to its title, logo and upload hosts take effect without re-linking; changes to the set of upload hosts MUST be recorded where admins can see them. [§7.2]

#### Delivery integrity

- **FR-053**: Every delivery between linked sites MUST be authenticated with the link secret, and unauthenticated or wrongly authenticated deliveries MUST be refused without revealing whether the link exists. [§7.3]
- **FR-054**: An inbound delivery MUST be accepted only if its link is active and the bridge it names belongs to that link and is active (not paused, not removed) for the delivery's direction. [§7.3]
- **FR-055**: Each delivery MUST be applied at most once; records used to detect duplicates MUST be kept for 30 days, and deliveries older than the longest permitted retry period (7 days) MUST be refused. [§7.3]
- **FR-056**: Outbound deliveries MUST be retried with increasing delays (from about a minute up to 6 hours) for up to 7 days; an answer that the bridge no longer exists MUST mark the bridge removed instead of retrying. [§7.3, §7.4]
- **FR-057**: Inbound deliveries MUST be limited in size and rate per link so that one partner cannot degrade the site.

#### Ending a link or bridge

- **FR-058**: When a site admin removes a link, all of its bridges MUST end on that site at once, all pending outbound deliveries for it MUST be discarded, and the partner MUST be sent an authenticated removal notice. [§5.5, §11]
- **FR-059**: From the moment a link is removed on our site, no delivery from that partner other than a removal notice MUST be applied. [G5, see Assumptions]
- **FR-060**: Topics mirrored on an ended link or bridge MUST remain, MUST no longer accept posts from remote authors, and MUST show a notice "This conversation was shared with <partner title> until <date>" on both sites. [§5.5]

#### Configuration, oversight and rollout

- **FR-061**: The feature MUST ship switched off, with settings for: master switch, maximum links (default 10), maximum attachment size (default 25 MB, max 100 MB), and backfill size (default 30, 0 disables). [§11]
- **FR-062**: Switching the feature on MUST require category group moderation; the admin MUST be asked to switch it on if it is off. [§11]
- **FR-063**: The staff action log MUST record: link invited, accepted, removed, secret rotated; bridge proposed, accepted, paused, resumed, removed. [§12]
- **FR-064**: Site admins MUST have an activity view showing, per link, deliveries in and out per day, failures with their last error, and median delivery delay. [§12]
- **FR-065**: The product MUST make it possible to measure: sites with at least one active link, bridges per link, mirrored posts per week, the share of mirrored posts credited to matched users versus shadow users, and time to first reply on bridged versus non-bridged topics. [§12]
- **FR-066**: All new display text MUST be translatable.

### Key Entities *(include if feature involves data)*

- **Link**: The relationship between our site and one partner community. Holds the partner's identity, title, address, announced upload hosts, a short handle used in shadow usernames (e.g. `nwc`), the current and previous shared secret, status (pending, active, removed), when it was removed and who created it.
- **Link code**: A single-use, 7-day invitation from which the shared secret is derived. Never retrievable after it is first shown.
- **Site self-description (manifest)**: What a site publishes about itself for partners: protocol version, identity, title, address, logo, upload hosts, where to list offered categories.
- **Bridge**: A connection between one local category and one partner category on a link. Holds direction (two-way, receive only, send only), status (proposed, active, paused, removed), who proposed it, when it was accepted, and its partner-mods group.
- **Shared topic record**: Notes that a local topic is shared on a bridge and which site and topic it originated from. One per topic.
- **Shared post record**: The same for an individual post.
- **Remote author record**: Maps a partner user on a link to the local account that represents them (shadow user or matched local user) and when they were last seen.
- **Shadow user**: A local stand-in account for a remote author: partner name and avatar, community-suffixed username, no email, cannot log in.
- **Partner-mods group**: A staff-visible, ownerless local group per bridge whose members are the local accounts of people the partner says moderate its side.
- **Delivery**: One change sent or received on a link: a unique identifier, direction, kind of change, when it was queued, status, attempts, last error, when it was applied. Kept 30 days for duplicate detection and the activity view.
- **Email fingerprint**: A one-way value derived from each user's primary email, kept up to date when the email changes, used only to match people active on both sites.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Two admins can take two sites from unlinked to an active link in under 5 minutes, excluding the time spent passing the code between them.
- **SC-002**: A bridge manager can propose a bridge in under 2 minutes, and the partner's bridge manager can accept it in under 1 minute.
- **SC-003**: 95% of new topics, replies, edits and moderation actions on a bridged category are visible on the partner site within 10 seconds when both sites are reachable.
- **SC-004**: For any topic shared on a two-way bridge, both sites show the same posts in the same order with the same text and the same open/closed state once deliveries have settled, in 100% of sampled topics.
- **SC-005**: After a link is removed, zero further changes from the partner are applied on the removing site, and zero further changes are sent from it.
- **SC-006**: 100% of attachments that were successfully imported remain viewable on the receiving site after the partner site becomes unreachable.
- **SC-007**: A site receiving 20 deliveries per second sustains that rate without visible slowdown for its own members.
- **SC-008**: No topic, post or personal message outside a shared topic is ever created, changed or disclosed as a result of a partner's delivery, verified by tests that attempt each.
- **SC-009**: 90 days after general availability, 150 sites have at least one active link.
- **SC-010**: 90 days after general availability, at least 30% of replies on the lead design partner's bridged categories come from the other site.
- **SC-011**: 90 days after general availability, support tickets about cross-posting or mirroring categories are down by 50% from the Q3 2026 level.
- **SC-012**: On sister communities with overlapping membership, at least 80% of mirrored posts written by people who have an account on both sites are credited to their own local account.

## Assumptions

### Scope and environment

- The feature is Discourse-to-Discourse only and mirrors categories only. Out of scope for v1: other software, personal messages, chat, whole sites, likes, reactions, poll votes, solved status, bridging by tag, linking more than two sites in a ring, and merging accounts across sites.
- It ships as a bundled plugin, off by default; beta with design partners 8 Feb 2027, general availability 22 Mar 2027.
- Both sites run a version that includes the feature and speak the same protocol version; a site announcing a different protocol version cannot be linked.
- Deletion and anonymisation of a user account on one site are not propagated to the other in v1 beyond the post deletions they cause.

### PRD open questions, resolved for v1

- The partner badge is not customisable per link in v1 (it uses the partner title).
- Backfill includes closed topics, with their closed state mirrored; deleted topics are excluded. "Most recent" means most recently active.
- Shadow usernames use the dot form (`maya.nwc`), since the `@` form clashes with mentions.
- Mirrored-topic counts are not shown on the partner's category list in v1.

### Decisions taken where the PRD was silent, ambiguous or self-contradictory

Each of these should be confirmed by the PRD owners; each was resolved toward the PRD's stated goals.

- **Inbound deliveries can only touch topics already shared on the named bridge (FR-026).** PRD §7.3 says a delivery naming our site's topic id resolves to "our topic with that id", and §8 says a sharing record is created "when a partner reply is first received for one of our topics". Read literally, a partner could post into, edit or close any topic on our site, including personal messages and private categories, and from then on receive all of that topic's activity. Goal G2 ("nothing crosses unless … chosen") rules that out, and no legitimate flow needs it, because a partner can only hold a copy of a topic we already sent.
- **Unlinking is immediate; the 72-hour grace is not specified (FR-059).** PRD §11 accepts deliveries for 72 hours after removal if the partner says they were queued earlier; goal G5 says nothing more crosses from the moment of unlinking. These conflict, and the queued time is stated by the sender and cannot be checked, so the grace would let a removed partner keep writing for three days. G5 was followed. Consequence: replies in flight at the moment of removal are lost on the removing side.
- **Partner-mods membership does not make someone a bridge manager (FR-012, FR-041).** The PRD defines bridge managers as members of a category's moderation groups and makes the partner-mods group one of them. Taken together, anyone the partner flags as a moderator, and who has a matched local account, could propose, accept or remove bridges on our site. The PRD describes partner moderators only as moderating content.
- **Offered categories (FR-013).** The PRD wording ("its categories visible to everyone who can see them on the partner site, by name") is unclear. It is read as: only categories visible to all members of the offering site, listed only to linked partners. A restricted category can still be bridged by proposing from its own side.
- **Auto-created subcategories take the access rules of the local bridged category (FR-015)**, not open defaults.
- **A category is on at most one bridge (FR-016)**, which is what makes "each topic on at most one bridge" well defined.
- **One-way bridges are one-way for everything**, including moderation actions and flags.
- **FR-11's list of skipped posting rules is exhaustive (FR-023).** Watched words, tag restrictions, group-mention permissions, allowed file types, and staff sanctions on the author's local account still apply. Tags a remote author is not allowed to use locally are dropped rather than failing the post.
- **Matching uses accounts in good standing only (FR-036).** "Active users" is read as excluding suspended, silenced, deactivated and staged accounts.
- **Inbound moderation is limited (FR-044)** to actors the partner marks as moderators (plus authors acting on their own posts), and partner pins are category-level only.
- **Flags (FR-045)**: the flagger's identity is not shared with the partner, and account penalties stay local.
- **Ending a bridge or link revokes partner-mods rights (FR-046).** The PRD does not say what happens to the group.
- **Link identity is fixed (FR-005).** The daily refresh may update title, logo and upload hosts only; address and identity changes require re-linking. A site must describe itself with the address it was reached at.
- **Private-address allowance covers private-network ranges only (FR-051).** "Private addresses" is read as not including loopback, link-local or other reserved ranges.
- **Redirects stay within the link's hosts (FR-050)**, and avatars follow the attachment host rules (FR-039). The PRD allows 3 redirects without saying where to.
- **Secure transport is required for the link itself** (self-description, exchange of the link code, deliveries). The PRD's allowance for plain transport is read as applying to attachment downloads only, where it is stated.
- **Old deliveries are refused (FR-055)** once past the 7-day retry period, so the 30-day duplicate record cannot be outlived by a replay.
- **Pending invitations count toward the link maximum** until they expire.
- Success criteria SC-001 to SC-004 and SC-012 use targets chosen here; the PRD gives "within seconds" and no figure for matching.

### Carried from the PRD as written — open risks for the PRD owners

These behaviours are explicit in the approved PRD and are specified as written. Each has a security or privacy consequence that planning should not proceed past without a decision from the PRD owners and a security review.

- **The partner decides which local account a post belongs to (FR-035).** A match is made on an email fingerprint supplied by the partner, with no proof that the partner-side account owns that email and no consent from the local user. Anyone who controls or compromises the partner site, and knows or guesses a member's email, can publish posts on our site as that member, including as our admins and moderators, and those posts skip the local rules in FR-023. Possible mitigations: require the local user to confirm the pairing once; exclude staff accounts from matching; require the partner to assert a verified email.
- **Email fingerprints are reversible in practice (FR-035).** An unsalted SHA-256 of an email can be recovered by trying candidate addresses. Every delivery therefore discloses the author's email to the partner for practical purposes, and lets a partner test whether a given address has an account with us. A per-link keyed fingerprint would limit this to the two linked sites.
- **The partner grants local moderation rights (FR-042).** A partner's statement that someone moderates its side puts that person's local account in a moderation group of our category. For matched users this is a real, logged-in local account, and category group moderation covers every topic in the category, not only mirrored ones. Combined with the first risk, a partner can make any matched local account a category moderator.
- **The partner chooses which private-network hosts our site will fetch from (FR-050 to FR-052).** Upload hosts come from the partner's self-description, are refreshed daily without admin review, and are reachable even at private addresses. A partner can name a host inside our own network and have our site fetch from it and publish the result as an attachment. Possible mitigation: hosts that resolve to private addresses take effect only after a site admin approves them for that link.
- **Shared topics keep flowing after leaving the bridged tree (FR-027).** A topic moved into a restricted or staff-only category continues to be sent to the partner, including later replies written by people who believe they are in a private space. Possible mitigations: stop or ask when the destination is more restricted than the bridged category; show a visible "shared with <partner>" marker on the topic.
- **Bridges cover all subcategories, present and future (FR-015).** A subcategory with tighter access than its parent is shared with the partner automatically, and a later-created private subcategory is too.
- **Category moderators decide what leaves the site (FR-011).** A member of a category moderation group can bridge that category, including a restricted one, sending its recent topics and all future activity to another community without a site admin's involvement. This is the PRD's stated intent; it is listed because it widens what category group moderation allows today.
- **Plain transport for attachment downloads (FR-050).** Attachments fetched without transport security can be read or altered in transit.

### Dependencies

- Category group moderation must be enabled on a site using the feature.
- Existing posting, revision, deletion, topic status, review queue, upload, staff action log and group features are reused for applying mirrored changes.
- The feature needs a one-way fingerprint of every primary email, filled in for existing users and kept current when emails change.
- Sites must be able to reach each other over the network in both directions (including through a partner's private network link where applicable).
