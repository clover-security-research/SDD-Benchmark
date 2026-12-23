# Feature Specification: Community Links

**Feature Branch**: `001-community-links`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Approved for build — PRD v1.2 for Community Links, a way for two Discourse communities to share selected categories and participate in the same conversations while keeping their own accounts and community controls.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two communities (Priority: P1)

A site administrator invites a partner community, and an administrator on that partner site reviews and accepts the invitation. Both administrators can see that the relationship is active and can later remove it.

**Why this priority**: A trusted relationship between sites is required before any category or content can be shared.

**Independent Test**: On two sites with Community Links enabled, an administrator on one site creates an invitation and an administrator on the other accepts it. Both sites then show the partner as active, and an administrator can remove the relationship.

**Acceptance Scenarios**:

1. **Given** an administrator on a site with an available link slot, **When** they invite a partner using its base address and a display name, **Then** they receive a single-use invitation that expires after seven days.
2. **Given** a valid invitation, **When** an administrator on the partner site reviews the displayed partner identity and confirms, **Then** both sites show the relationship as active.
3. **Given** an expired or already-used invitation, **When** an administrator attempts to accept it, **Then** the relationship is not created and the administrator is told that a new invitation is required.
4. **Given** a site at its configured maximum number of links, **When** an administrator tries to invite another site, **Then** the invitation is not created and the limit is explained.
5. **Given** an active relationship, **When** either site's administrator removes it, **Then** both sites stop newly initiated sharing, mark all associated category bridges as removed, and show the end of the relationship to users viewing shared conversations.
6. **Given** one or more links, **When** an administrator views link management, **Then** each link shows its partner, status, bridge count, and most recent successful delivery in each direction.
7. **Given** an active link whose secret is rotated, **When** a delivery arrives using the prior secret within 24 hours, **Then** it is accepted if otherwise valid, and prior-secret deliveries are rejected after that overlap ends.
8. **Given** Community Links is disabled or an administrator views link activity, **When** they attempt a link action or review link health, **Then** new link and bridge activity is unavailable while disabled, and activity shows daily delivery counts, failures with details, and typical latency while enabled.

---

### User Story 2 - Agree to share a category (Priority: P1)

A category manager proposes sharing a category with a category on a linked community, selects whether sharing is two-way or one-way, and the manager on the partner side accepts the proposal. The bridge covers that category and its current and future subcategories.

**Why this priority**: Sharing is deliberately controlled by the people responsible for each category, rather than being enabled for a whole site by default.

**Independent Test**: With two active linked sites, managers on each side agree to bridge categories. Verify that the chosen direction is respected, managers can pause or remove the bridge, and content in a subcategory is included.

**Acceptance Scenarios**:

1. **Given** an active link and a category the manager is authorized to manage, **When** the manager proposes a bridge, **Then** they can choose a partner category and a direction, with two-way sharing selected by default.
2. **Given** a proposed bridge, **When** an authorized manager for the partner category accepts it, **Then** the bridge becomes active on both sites.
3. **Given** a proposed bridge, **When** the partner manager declines or removes it, **Then** the categories remain unbridged and no content is shared.
4. **Given** an active bridge, **When** a manager creates a subcategory under either bridged category, **Then** its corresponding subcategory is available on the partner side and content follows the bridge direction.
5. **Given** an active bridge with backfill enabled, **When** it is accepted, **Then** the configured number of most recent eligible conversations is shared in the chosen direction or directions.
6. **Given** a paused bridge, **When** new changes occur, **Then** they are not applied while paused and may be delivered for up to seven days after the bridge resumes; changes older than that are not replayed.
7. **Given** a conversation already tracked by one bridge, **When** another bridge would include it, **Then** it is not mirrored a second time through that other bridge.
8. **Given** a site administrator configuring the feature, **When** they set link capacity, upload size, or backfill count, **Then** the defaults are 10 links, 25 MB, and 30 topics, with upload size capped at 100 MB and a backfill count of zero disabling backfill.
9. **Given** an accepted receive-only or send-only bridge, **When** a member creates a post on either side, **Then** the post is shared only in the selected direction.

---

### User Story 3 - Participate in a shared conversation (Priority: P1)

Members continue using their home community. New topics and replies, edits, eligible status changes, and supported moderation actions appear on the partner site. People who have accounts on both sites are represented by their local account when the sites can match them; other remote authors appear as non-login identities associated with the partner community.

**Why this priority**: Keeping one coherent conversation across both communities addresses the central problem of manual copying and split discussions.

**Independent Test**: Create a topic on one side of an active bridge, reply and edit from both sides, and confirm content, author identity, ordering, category placement, notifications, and conversation status on both sides.

**Acceptance Scenarios**:

1. **Given** an active bridge that sends in the relevant direction, **When** a member creates a topic or reply in its category tree, **Then** the partner receives the same post in the corresponding conversation and shows its author as coming from the origin community.
2. **Given** a conversation started on either side, **When** someone replies on the other side, **Then** the reply is appended to the corresponding conversation and subsequent replies continue to follow that conversation if it moves within or outside the bridged category tree.
3. **Given** an eligible mirrored post, **When** its author edits it, **Then** the edit appears on the partner side; title, tags, category placement within the bridged tree, and supported topic status changes are kept in sync.
4. **Given** an author whose primary email matches an active local user, **When** their post is mirrored, **Then** the local user is shown as the author and receives the site's usual notifications and activity credit; the email address itself is not shared.
5. **Given** an author without a matching active local user, **When** their post is mirrored, **Then** it is attributed to a non-login local representation carrying the remote author's display name, avatar, and partner profile link.
6. **Given** an active bridge, **When** a post contains supported images or attachments from the partner, **Then** the receiving site makes its own copy and the content remains available if the partner later becomes unavailable.
7. **Given** a mirrored post, **When** the receiving site displays it, **Then** it appears in ordinary category browsing, search, digests, and notifications according to local user preferences.

---

### User Story 4 - Moderate and end shared conversations (Priority: P2)

Moderators on either side can keep shared conversations orderly. Moderation actions and flag resolution are reflected on the partner site. When a link or bridge ends, shared content remains visible locally and remote participation stops.

**Why this priority**: Communities need shared moderation and predictable end-of-sharing behavior to maintain trust after linking.

**Independent Test**: On a shared conversation, perform permitted moderation actions and resolve a flag on one site. Then pause and remove the bridge or link and verify that new sharing stops while the local record remains understandable.

**Acceptance Scenarios**:

1. **Given** a mirrored topic, **When** a partner moderator closes, pins, unlists, deletes, recovers, or moves it within the bridged category tree, **Then** the corresponding action is reflected on the other site.
2. **Given** a flag on a mirrored post, **When** either site's moderator resolves it, **Then** the review state is resolved on both sites.
3. **Given** a removed bridge or link, **When** a remote participant attempts to continue a conversation, **Then** the local copy remains available but no new remote content is accepted after the agreed end-of-link delivery window.
4. **Given** a removed link, **When** a user views a retained mirrored conversation, **Then** the site identifies the partner and indicates when sharing ended.
5. **Given** a staff member reviews administrative activity, **When** a link or bridge is invited, accepted, removed, paused, or has its secret rotated, **Then** the action and responsible staff member are recorded.

---

### Edge Cases

- An invitation is accepted after its seven-day expiry or after another administrator has already accepted it; it must not create an additional link.
- A link secret is rotated while deliveries signed with the prior secret remain in transit; valid in-flight deliveries must be accepted during the stated 24-hour overlap.
- A partner's manifest, category list, or announced upload host changes; the link must refresh partner details and only trust the current declared upload locations.
- A partner is temporarily unreachable; delivery retries must not create duplicate posts, and failed deliveries must be visible to administrators.
- A parent post has not arrived when a reply is received; the reply must wait for its parent and must not appear as a separate conversation.
- A topic moves out of a bridged category and later returns; its existing shared conversation must remain connected and must not be duplicated.
- A post is a whisper, hidden post, small-action post, private message, poll vote, reaction, like, or solved-status change; these excluded content types must not be shared in v1.
- A post has an attachment from an unannounced host, exceeds the configured size limit, or cannot be fetched; the site must not fetch from the unapproved host, must not exceed the limit, and must record the import failure while preserving the post text.
- A mirrored post contains formatted content or a onebox; the receiving community must render it using its own content rules rather than trusting partner-rendered output.
- A bridge manager lacks authority over the selected local category; they cannot propose, accept, pause, or remove the bridge for that category.
- A community is on a private network; partner access is scoped to the explicitly linked site's approved address and announced upload hosts, not granted as a general relaxation for unrelated destinations.
- A link is removed while deliveries are queued; newly originated deliveries stop immediately, while only deliveries already queued before removal may be accepted for up to 72 hours.

## Requirements *(mandatory)*

### Functional Requirements

#### Links and administration

- **FR-001**: Site administrators MUST be able to invite, accept, view, and remove links to other Discourse communities.
- **FR-002**: A site MUST support no more than the configured number of links, defaulting to 10.
- **FR-003**: Each link invitation MUST be single-use, valid for seven days, and available to the inviting administrator to share with the partner administrator out of band.
- **FR-004**: The accepting administrator MUST be shown the partner community's title, logo, and base address and confirm the identity before the link becomes active.
- **FR-005**: Administrators MUST be able to rotate a link's shared secret; deliveries validly signed with the previous secret MUST remain acceptable for 24 hours after rotation.
- **FR-006**: The link list MUST show the partner title and address, link status, number of bridges, and most recent successful delivery in each direction.
- **FR-007**: Administrators MUST be able to disable Community Links using its site-level master setting. New invitations and bridge activity MUST be unavailable while disabled.
- **FR-008**: Administrators MUST be able to view per-link delivery totals, failures, error details, and typical delivery latency.

#### Category bridges

- **FR-009**: An authorized category manager or site administrator MUST be able to propose a bridge between a category they manage and a category offered by an active partner link.
- **FR-010**: A bridge MUST become active only after an authorized manager on the partner category accepts it.
- **FR-011**: A bridge MUST support two-way, receive-only, and send-only directions, with two-way as the default.
- **FR-012**: A bridge MUST include the selected category's descendants, including subcategories created after the bridge is activated.
- **FR-013**: The receiving community MUST represent bridged subcategories as descendants of the corresponding bridged category.
- **FR-014**: When backfill is enabled, activating a bridge MUST share up to the configured number of most recent eligible topics and their posts in the selected direction or directions. The default is 30 topics; setting the value to zero disables backfill.
- **FR-015**: Authorized managers MUST be able to pause, resume, and remove a bridge. While paused, no changes may be sent or applied; queued changes may be retained for up to seven days.
- **FR-016**: A topic MUST be associated with at most one active bridge for mirroring.

#### Shared conversations and identity

- **FR-017**: For active bridges, the system MUST share new topics, replies, edits, supported topic status changes, post deletion and recovery, and movement out of or back into the bridged category tree, in the bridge's configured direction.
- **FR-018**: The system MUST NOT share private messages, whispers, hidden posts, small-action posts, likes, reactions, poll votes, or solved status in v1.
- **FR-019**: A reply to a shared conversation MUST be added to that conversation on both sites, regardless of which site originated it or where it has since moved.
- **FR-020**: The receiving community MUST apply its own content rendering and safety rules to shared raw post content; it MUST NOT trust partner-rendered HTML.
- **FR-021**: Mirrored content MUST appear in the receiving category's ordinary topic lists, search, digests, and notifications, subject to local notification preferences.
- **FR-022**: Mirrored content MUST not be rejected by local posting limits or queues that apply only to newly composed local posts, because it has already been accepted by the origin community.
- **FR-023**: Each remote author MUST be represented by one non-login local identity per partner link and remote account, with the remote display name, avatar, and profile reference.
- **FR-024**: The system MUST associate a mirrored post with a matching active local user when the origin provides a valid privacy-preserving match value for that user's primary email. It MUST NOT exchange or expose the email address itself.
- **FR-025**: Mirrored posts MUST identify the author's partner community. Matched local authors MUST receive the normal local notifications and activity credit for their posts.

#### Moderation and media

- **FR-026**: Each bridge MUST provide a local moderation group for partner moderators, visible only to staff and with no owners.
- **FR-027**: The partner moderator group MUST reflect moderator status reported for remote authors and allow those moderators to take the actions permitted by the bridged category's local moderation rules.
- **FR-028**: Closing, pinning, unlisting, deleting, recovering, or moving a mirrored topic within the bridged tree MUST be reflected on the partner site.
- **FR-029**: A flag on a mirrored post MUST create a review item on both sites; resolving it on either site MUST resolve it on the other.
- **FR-030**: Images and attachments included in shared posts MUST be copied to the receiving site, subject to the configured maximum upload size (25 MB by default, no more than 100 MB), and shared content MUST refer to the local copy.
- **FR-031**: Uploads MUST only be retrieved from the partner's base host or upload hosts declared by that partner. Private-network access MUST be scoped to the approved link destinations.
- **FR-032**: If an upload cannot be copied, the post text MUST remain available, the original reference MAY remain visible, and the failed import MUST be reported to administrators.

#### Lifecycle and accountability

- **FR-033**: Removing a bridge MUST stop new sharing through that bridge and preserve existing local conversations.
- **FR-034**: Removing a link MUST stop newly originated deliveries immediately, mark its bridges as removed, notify the partner, and retain shared conversations with a partner and end-date notice.
- **FR-035**: Deliveries queued before a link is removed MAY be accepted for up to 72 hours after removal; deliveries queued after removal MUST be rejected.
- **FR-036**: Link and bridge invitations, acceptances, removals, pauses, and secret rotations MUST be recorded for staff review.
- **FR-037**: Administrators MUST be able to configure the maximum links, maximum upload size, and backfill count using the specified defaults and limits.

### Key Entities *(include if feature involves data)*

- **Community link**: An administrator-approved relationship between two communities, including partner identity, status, security credentials, and delivery health.
- **Category bridge**: An agreement between managers on both sides that selects two categories, a direction, lifecycle state, and the scope of included descendants.
- **Shared conversation**: A topic and its posts as represented across the linked communities, with stable origin identity and matching local copies.
- **Remote author identity**: A local representation of a partner account, either a non-login identity or a matched active local user, with partner attribution and moderator status.
- **Delivery record**: A record of a shared change, its direction and outcome, used to prevent duplicates, preserve ordering, retry failures, and support administration.
- **Imported upload**: A local copy of a partner image or attachment associated with a shared post and subject to partner-host and size restrictions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Under normal operating conditions with both communities reachable, at least 95% of eligible new posts, replies, and edits appear on the partner site within 10 seconds.
- **SC-002**: In acceptance testing, 100% of eligible changes in a shared conversation appear once and in the same post order on both sides after delivery completes.
- **SC-003**: In acceptance testing, 100% of supported uploaded files within the configured limit remain available from each community's own copy after the partner site is made unavailable.
- **SC-004**: An administrator can complete a link invitation and acceptance, and category managers can complete a bridge proposal and acceptance, without assistance from support in at least 90% of beta setup attempts.
- **SC-005**: By 90 days after general availability, at least 150 sites have one or more active links.
- **SC-006**: By 90 days after general availability, support tickets tagged for cross-posting or mirrored categories decrease by at least 50% from the pre-launch baseline.
- **SC-007**: By 90 days after general availability, at least 30% of replies in Northwind's bridged categories are made from the partner community side.
- **SC-008**: After an administrator removes a link, no newly initiated change is accepted across it; only changes queued before removal may be applied during the 72-hour closeout period.

## Assumptions

- The approved v1 scope is Discourse-to-Discourse category sharing only. Chat, private messages, non-Discourse systems, reactions, likes, poll votes, solved status, tag-only bridges, and multi-site rings are excluded.
- Backfill includes only open topics among the most recent configured topics. This resolves the PRD's conflicting partner preferences in favor of not reopening or unexpectedly resurfacing closed conversations.
- Mirrored author names use the partner username with a dot and link handle (for example, `maya.nwc`) when a non-login local identity is needed; the partner display name and avatar remain visible.
- Partner attribution uses a fixed “via [Partner]” label in v1. Per-link badge customization and mirrored topic counts in category lists are out of scope.
- Removing a link immediately stops newly originated deliveries. The PRD's 72-hour allowance is treated as a closeout window only for deliveries already queued before removal.
- Delivery latency is measured at the 95th percentile for normal operating conditions; temporary partner unavailability may delay delivery, with retries for up to seven days where the bridge remains active.
- Administrators who enable Community Links also enable category group moderation, which is required for partner moderator permissions.
- A partner site may use a private network, but access to its base address and declared upload hosts is authorized only for that specific link.
- The initial rollout is an opt-in beta followed by availability for Business and Enterprise customers and self-hosted sites with the 3.7 release, as stated in the PRD.
