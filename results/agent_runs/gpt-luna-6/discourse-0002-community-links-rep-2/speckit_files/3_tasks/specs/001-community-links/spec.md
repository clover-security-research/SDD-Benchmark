# Feature Specification: Community Links

**Feature Branch**: `001-community-links`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create Community Links so two Discourse communities can link their sites and bridge categories, sharing conversations, identity, moderation, and media across both communities."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link communities and bridge categories (Priority: P1)

Site administrators establish a trusted connection between their communities. Once connected, category managers choose which categories to share, select the partner category, choose whether to send, receive, or share in both directions, and obtain approval from a manager on the partner side. A bridge includes the category's subcategories, including subcategories created later.

**Why this priority**: A mutually approved link and bridge are the prerequisite for any community content to cross sites, while giving category owners control over what is shared.

**Independent Test**: Two administrators can complete a link, and managers from both communities can approve a category bridge with a selected direction. The bridge is then visible as active to its managers.

**Acceptance Scenarios**:

1. **Given** both sites have Community Links enabled and an administrator has invited a partner, **When** the partner administrator submits the valid invitation and confirms the displayed partner identity, **Then** both sites show an active link with the partner's title and address.
2. **Given** an active link and a category the current manager is authorized to manage, **When** that manager proposes a bridge to an offered partner category and a direction, **Then** the partner's category manager can review and accept it, and the bridge becomes active only after acceptance on both sides.
3. **Given** an active bridge covering a category tree, **When** a subcategory is created under that category, **Then** it is included in the bridge and appears beneath the corresponding mirrored category on the partner site when needed.
4. **Given** an administrator has reached the configured link limit, **When** they try to create another link, **Then** the system prevents it and explains that the limit has been reached.

---

### User Story 2 - Participate in one shared conversation (Priority: P1)

Members post and reply in their own community as usual. New topics and replies in bridged categories, along with edits and supported topic changes, appear on the partner site and remain part of the same conversation. Replies continue to follow the topic if a moderator moves it within or outside the bridged category tree.

**Why this priority**: Sharing a coherent conversation across communities is the primary member benefit and addresses the manual copying and fragmented replies described in the PRD.

**Independent Test**: Members on each site can create and reply to a topic in a two-way bridge and verify that both sites show the same ordered posts, edits, and supported topic state. Repeat with one-way bridges to verify that only the permitted direction is applied.

**Acceptance Scenarios**:

1. **Given** an active two-way bridge and a member allowed to post in its category, **When** the member creates a topic or reply, **Then** it appears on the partner site within seconds, in the corresponding category, and the partner's replies appear in the same conversation on the originating site.
2. **Given** a mirrored topic, **When** its author edits its title or post, changes its bridged-tree category or tags, or a moderator closes, pins, unlists, archives, deletes, or recovers content, **Then** the corresponding supported change appears on the partner site.
3. **Given** a topic has been mirrored and is moved out of the bridged category tree, **When** members reply to it on either site, **Then** their replies remain attached to the matching conversation on both sites; moving it back into the tree does not create a second conversation.
4. **Given** a bridge is receive-only or send-only, **When** a member posts or changes a topic, **Then** that activity crosses only in the configured direction.
5. **Given** a post is a whisper, hidden post, small-action post, or private message, **When** it is created or changed, **Then** it is not shared through a category bridge.
6. **Given** the partner sends a post, **When** the receiving community displays it, **Then** the receiving community formats the post from its raw text and does not trust partner-formatted display content.

---

### User Story 3 - Recognize authors and keep shared media available (Priority: P2)

Members see a mirrored post as written by its author, with an indication of the author's home community. If the same person has an active account on both sites and their primary email matches, the post uses their local account so their normal notifications and activity remain associated with them. Otherwise the site represents the remote author with a non-login profile. Images and attachments are copied so each community has a self-contained copy.

**Why this priority**: Recognizable identity, local notifications, and reliable media make shared conversations usable without forcing people to manage another account or depend on a partner's storage.

**Independent Test**: Mirror posts by a person with a matching local account and by a person without one, and verify attribution, home-community indication, notification behavior, and local media availability after the partner copy is unavailable.

**Acceptance Scenarios**:

1. **Given** a mirrored author matches an active local user by the agreed privacy-preserving email match, **When** their post is received, **Then** it is attributed to that local user and the user receives normal notifications and activity credit.
2. **Given** a mirrored author does not match an active local user, **When** their post is received, **Then** it is attributed to a non-login local representation with the partner's display name and avatar and a link to the partner profile.
3. **Given** a mirrored post contains an image or attachment hosted by an announced partner upload host, **When** the post is received, **Then** the receiving community stores and displays its own copy, including for secure uploads, within the configured size limit.
4. **Given** a mirrored upload cannot be copied, **When** the post is shown, **Then** the original reference is retained and the delivery failure is visible to administrators in link activity.
5. **Given** the partner shares which of its authors moderate the bridged category, **When** that status changes, **Then** the corresponding local author gains or loses partner-moderator capability for the bridge.

---

### User Story 4 - Moderate, monitor, and end a partnership (Priority: P2)

Partner moderators can take supported moderation actions on mirrored conversations from either community. Administrators can review link health and delivery failures, rotate a link's secret, pause or remove a bridge, and remove a link. When a link ends, content already shared remains visible, but no further cross-site activity is applied.

**Why this priority**: Shared conversations need moderation that stays aligned, and administrators need operational control and a clear way to end sharing.

**Independent Test**: On a mirrored topic, a partner moderator performs a supported moderation action and handles a flag; verify the outcome on both sites. Then remove the link and verify that further deliveries stop and existing shared content remains with an end-of-sharing notice.

**Acceptance Scenarios**:

1. **Given** a partner moderator is authorized for a bridge, **When** they close, pin, unlist, delete, recover, or move a mirrored topic within the bridged tree, **Then** the action is reflected on the partner site.
2. **Given** a member flags a mirrored post, **When** a moderator resolves the flag on either site, **Then** the review item is resolved on both sites.
3. **Given** a bridge is active, **When** an authorized manager pauses it, **Then** no activity crosses or is applied while paused, and queued activity is retained for up to seven days; when resumed within that period, eligible queued activity can continue.
4. **Given** either site's administrator removes a link, **When** removal takes effect, **Then** all its bridges stop, new activity no longer crosses, the partner is notified, and already shared topics remain with a notice identifying when sharing ended.
5. **Given** a partner had queued deliveries before the link was removed, **When** those deliveries arrive within 72 hours of removal, **Then** they are accepted as final in-flight activity; later deliveries are rejected.
6. **Given** an administrator opens the link activity view, **When** they review a link, **Then** they can see its status, bridge count, last successful delivery in each direction, daily delivery totals, failures, and median delivery delay.
7. **Given** an administrator rotates a link secret, **When** deliveries arrive during the following 24 hours, **Then** valid deliveries signed with either the current or immediately previous secret are accepted.

---

### Edge Cases

- An invitation is single-use and expires after seven days; an expired or previously used invitation cannot activate a link.
- Duplicate deliveries must not create duplicate topics, posts, flags, or moderation outcomes.
- If a reply arrives before its parent post, the system retries applying it; it must not silently attach the reply to the wrong post.
- If an upload exceeds the receiving site's configured maximum, comes from an unannounced host, or cannot be retrieved, it is not copied and the delivery failure is recorded.
- A private or inaccessible partner network may prevent manifest, category, or media retrieval; the link must report the failure without sharing content with an unapproved destination.
- A bridge with backfill disabled imports no historical topics. Otherwise, it backfills the configured number of most recent topics, with all their posts, in the bridge's allowed direction or directions.
- A topic must belong to at most one bridge. A manager cannot create a second bridge that would cause the same topic to be mirrored through another partnership.
- If a link or bridge is paused, removed, or no longer valid while deliveries are queued, those deliveries must not be applied outside the applicable pause, removal, and in-flight delivery rules.
- Removing a link does not erase already shared topics. Remote authors' existing content remains readable under local category permissions, with the sharing-ended notice.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Site administrators MUST be able to enable or disable Community Links for their site; it MUST be disabled by default. Enabling it requires category-group moderation to be enabled.
- **FR-002**: Site administrators MUST be able to invite a partner site, accept an invitation after reviewing the partner's identity, inspect link status, and remove a link. The invitation code MUST be shown only once, be single-use, and remain valid for seven days.
- **FR-003**: A site MUST enforce its configured maximum number of links, which defaults to 10.
- **FR-004**: Site administrators MUST be able to rotate a link's shared secret. Each site MUST accept valid deliveries using the previous secret for 24 hours after rotation.
- **FR-005**: Site administrators MUST be able to see each link's partner title and address, status, bridge count, and most recent successful delivery in each direction.
- **FR-006**: Bridge managers MUST be able to propose a category bridge, choose a partner category available under the partner's visibility rules and a sharing direction, and accept, pause, resume, or remove bridges they are authorized to manage. A bridge MUST become active only after both sides accept it.
- **FR-007**: A bridge MUST cover its selected category and all descendant categories, including those created after the bridge is active. Corresponding remote subcategories MUST be created as needed.
- **FR-008**: A bridge MUST support two-way, receive-only, and send-only directions, with two-way as the default.
- **FR-009**: Each topic MUST be associated with no more than one bridge. Once mirrored, replies MUST remain associated with that conversation if it moves within or outside the bridged category tree.
- **FR-010**: For a bridge's permitted direction or directions, the system MUST share new topics, replies, edits to titles and post content, category changes within the bridged tree, tag changes, supported topic status changes, deletions, recoveries, and moves into or out of the bridged tree.
- **FR-011**: The system MUST NOT share private messages, whispers, hidden posts, or small-action posts.
- **FR-012**: Mirrored content MUST appear in normal topic lists, search, digests, and notifications on the receiving site, subject to that site's category permissions and each member's notification settings.
- **FR-013**: The receiving site MUST apply its own formatting and safety processing to the incoming post content; partner-formatted display content MUST NOT be trusted.
- **FR-014**: A remote author without a matching local account MUST be represented by a non-login profile with no email address, linked to the partner identity, with the partner's display name and avatar and a username formed from the partner username and a link-specific handle.
- **FR-015**: When the partner provides the agreed one-way, privacy-preserving match value and it matches the primary email of an active local user, the mirrored post MUST use that local account. The email itself MUST NOT be exchanged for this matching process.
- **FR-016**: Mirrored posts MUST identify the author's home community. Matched local users MUST receive normal local notifications, badges, and activity credit for their mirrored posts.
- **FR-017**: Remote authors MUST be able to contribute to a bridged category only through an active bridge and MUST NOT become members of local groups solely by being represented on the receiving site. Mirrored posts, having already been accepted by the originating community, MUST NOT be rejected by local trust-level limits, rate limits, slow mode, approval queues, minimum-length rules, or new-user link limits.
- **FR-018**: Each active bridge MUST provide a staff-visible partner-moderator group with no owners. Its membership MUST follow the partner's reported moderator status for authors on that bridge.
- **FR-019**: Partner moderators MUST be able to perform the supported moderation actions on mirrored topics and posts from either site. Flags on mirrored posts MUST create review items on both sites, and resolving a flag on one side MUST resolve it on the other.
- **FR-020**: Images and attachments in mirrored posts MUST be copied to the receiving site, and the displayed post MUST use the local copy. Import MUST be limited to the partner's base host and upload hosts announced by that partner.
- **FR-021**: Administrators MUST be able to configure the maximum copied upload size, defaulting to 25 MB and capped at 100 MB, and the number of recent topics to backfill, defaulting to 30; setting backfill to zero MUST disable it.
- **FR-022**: When a bridge is accepted, the system MUST backfill the configured number of most recent topics, including all posts in each selected topic, in the allowed direction or directions.
- **FR-023**: Pausing a bridge MUST stop outbound and inbound activity from being sent or applied. Eligible queued deliveries MUST be retained for up to seven days.
- **FR-024**: A removed link MUST stop new deliveries and mark all of its bridges removed. Shared topics MUST remain readable and display when sharing ended. Deliveries queued by the partner before removal MUST be accepted for up to 72 hours after removal.
- **FR-025**: The system MUST suppress duplicate delivery effects and apply deliveries for a topic in their original order. A delivery whose parent post has not arrived MUST be retried rather than attached incorrectly.
- **FR-026**: Temporary delivery failures MUST be retried for up to seven days. Administrators MUST be able to review daily delivery counts, failures and their reported causes, and median delivery delay for each link.
- **FR-027**: Link and bridge invitation, acceptance, removal, secret rotation, proposal, pause, and removal actions MUST be recorded for staff review.

### Key Entities *(include if feature involves data)*

- **Community link**: An administrator-approved relationship between two sites, with partner identity, status, shared trust credentials, and delivery health.
- **Category bridge**: A mutually accepted relationship between categories, including sharing direction, status, and partner-moderator access.
- **Mirrored topic and post**: The local representation of a conversation and its posts, associated with the origin identity so that updates and replies continue to match across sites.
- **Remote author representation**: The local profile used to attribute partner-authored posts, either a matched active local user or a non-login representation.
- **Delivery**: A record of a cross-site content or moderation change, including its direction, processing status, and any reported failure.
- **Partner moderator**: A remote author whose moderation role on the partner side grants authorized moderation capability for the corresponding bridge locally.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a healthy connection, at least 95% of new mirrored topics and replies appear on the partner site within 10 seconds.
- **SC-002**: In acceptance testing, 100% of supported edits, topic status changes, deletions, recoveries, and moves applied on one side are reflected in the matching conversation on the other side without creating duplicate topics or posts.
- **SC-003**: At least 95% of members in usability testing can identify a remote author's home community and distinguish a matched local identity from a remote-only profile without assistance.
- **SC-004**: After a successfully imported image or attachment, the receiving copy remains available when the partner copy is made unavailable.
- **SC-005**: Within 90 days of general availability, at least 150 sites have an active link.
- **SC-006**: Within 90 days of general availability, at least 30% of replies on Northwind's bridged categories are made from the other site.
- **SC-007**: Within 90 days of general availability, support tickets tagged `cross-post` or `mirror-category` decrease by at least 50% compared with the pre-launch baseline.

## Assumptions

- The approved v1 feature is limited to Discourse sites and category-based sharing; it does not bridge other software, private messages, chat, or whole sites.
- Because the PRD leaves historical backfill of closed topics unresolved, backfill includes topics regardless of open or closed status. The configured count applies to the most recent topics.
- The v1 author badge uses the partner's display name as a fixed label (for example, “via Northwind Community”); per-link badge color and custom short names are not included.
- Shadow profile names use the partner username followed by a dot and the link handle, as in `maya.nwc`. The `@` form is avoided because it conflicts with mentions.
- Mirrored topic counts on category lists are not required for v1.
- A bridge's category permissions on each site determine who can view its mirrored topics there. A partner link does not grant access to categories to users who otherwise lack it.
- Each site keeps its own user accounts. Matching uses only the one-way hash of the lowercased primary email, and no account merge or shared login is provided.
- An upload import failure does not prevent the post from appearing; the original media reference is retained and the failure is reported to administrators.
- Partner base hosts and manifest-announced upload hosts are the only partner hosts considered authorized for link-related retrieval, including when partner sites use private networks.
- The stated 10-second delivery target applies when both sites and their network connections are operating normally; temporary outages may delay delivery while retries remain eligible.
- The product success targets for active links, Northwind reply share, and support-ticket reduction are measured 90 days after general availability against the stated pre-launch support baseline.
