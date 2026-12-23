# Feature Specification: Community Links

**Feature Branch**: Not assigned

**Created**: 2026-12-22

**Status**: Draft

**Input**: Approved v1.2 product requirements document: Community Links, a Discourse-to-Discourse feature for linking communities and sharing selected categories.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link partner communities and bridge a category (Priority: P1)

A site administrator links their Discourse community with a partner community. Once linked, moderators of a category can propose a bridge to a category on the partner site, select whether the conversation flows both ways or in one direction, and have the partner category moderators accept it. No category content is shared until both sides accept.

**Why this priority**: Linking and mutually accepted bridges are the foundation for all cross-community activity. They let category owners control what their communities share without requiring site administrators to approve every bridge.

**Independent Test**: Link two test communities, propose and accept a category bridge, and verify that it becomes active only after both category managers accept. Verify that an unbridged category sends no content.

**Acceptance Scenarios**:

1. **Given** two communities have not been linked, **When** an administrator invites the partner and that partner administrator confirms the invitation, **Then** both communities show an active link and neither reveals the one-time invitation code again.
2. **Given** an active community link, **When** a moderator proposes a bridge to a category visible on the partner site, **Then** the partner's relevant category moderators can review and accept or decline the proposal.
3. **Given** a bridge proposal accepted by both sides, **When** it becomes active, **Then** the communities share only the selected category tree and selected direction, and the configured number of recent topics is backfilled.
4. **Given** a category or subcategory has no active bridge, **When** a member posts or edits content there, **Then** that activity is not shared with a partner.
5. **Given** the link limit has been reached, **When** an administrator tries to add another link, **Then** the action is rejected with a clear explanation and the existing links remain unchanged.
6. **Given** an administrator changes the link, upload-size, or backfill settings, **When** a new upload or bridge backfill is processed, **Then** the configured limits apply, including a zero-topic backfill setting and an upload limit no greater than 100 MB.
7. **Given** a bridge covers a category with subcategories, **When** a new subcategory is created under it, **Then** the bridge covers that subcategory on both sites without a new bridge proposal.
8. **Given** a bridge is accepted with a non-zero backfill count, **When** recent topics are copied, **Then** the configured number of most recent topics includes both open and closed topics.

---

### User Story 2 - Participate in one shared conversation (Priority: P1)

Members of either community can create topics and reply in bridged categories using their own community accounts. People on the other site see the same conversation, with posts in order, locally rendered content, and clear attribution to the author's home community.

**Why this priority**: A shared conversation eliminates repeated announcements and split discussions while letting members continue using the community where they already participate.

**Independent Test**: With an accepted two-way bridge, create a topic on either site, reply from the other, edit a post, and verify the resulting conversation and notifications on both sites.

**Acceptance Scenarios**:

1. **Given** an active two-way bridge, **When** a member creates a topic or reply in its category tree, **Then** the other community displays the post in the same conversation with the same ordering and attribution to its origin community.
2. **Given** a topic that began on either side of a two-way bridge, **When** a member replies from the other side, **Then** the reply is added to the existing mirrored conversation rather than creating a separate topic.
3. **Given** an active one-way bridge, **When** members post on the sending side, **Then** the receiving side gets the activity; **When** members post on the receiving side, **Then** their activity is not sent back across that bridge.
4. **Given** a mirrored post is edited or its topic changes title, category within the bridged tree, tags, or supported status, **When** the change is shared, **Then** the receiving copy reflects it.
5. **Given** a topic moves out of and later back into a bridged category tree, **When** the move is shared, **Then** the conversation remains associated with its existing mirrored copy and resumes sharing when it returns.
6. **Given** a mirrored topic or post is deleted or recovered, **When** that change is shared, **Then** the other side reflects the corresponding deletion or recovery.
7. **Given** a mirrored post appears on a site, **When** the site generates normal topic listings, search, digests, and notifications, **Then** the mirrored content is included according to that site's existing user preferences and category access.

---

### User Story 3 - Keep familiar identity and moderation (Priority: P2)

A person who participates on both sites is recognized as their local account when the sites can safely match them. Other remote authors have a clearly identified partner profile. Partner moderators can take supported moderation actions and handle flags from either side.

**Why this priority**: Familiar attribution, notifications, and moderation make a shared conversation usable and maintainable by both communities.

**Independent Test**: Mirror posts from a matched user, an unmatched user, and a partner moderator. Verify identity display, local notifications, moderator permissions, and that moderation or flag resolution is reflected on both sides.

**Acceptance Scenarios**:

1. **Given** an incoming author can be matched to an active local user through the agreed privacy-preserving comparison of primary email addresses, **When** their post is mirrored, **Then** it is attributed to that user's local account and receives the site's usual notification, badge, and activity treatment.
2. **Given** an incoming author has no matching active local account, **When** their post is mirrored, **Then** it is attributed to a non-login partner identity with the partner name, avatar, profile link, and a partner-origin badge.
3. **Given** a post author's partner moderation status changes, **When** the change is received, **Then** their local partner-moderator permissions are added or removed for the bridged category accordingly.
4. **Given** a moderator closes, pins, unlists, deletes, recovers, or moves a mirrored topic within the bridged tree, **When** the action is shared, **Then** the other site reflects it.
5. **Given** a member flags a mirrored post, **When** a moderator resolves the flag on either site, **Then** both sites show the flag as resolved and do not require a second resolution.
6. **Given** an author is not a member of the receiving community, **When** their content is accepted through an active bridge, **Then** it can appear in the bridged category without granting that author an account login or unrelated local group membership.

---

### User Story 4 - Keep shared media self-contained (Priority: P2)

Members can share images and attachments through bridged posts without relying on the partner site to remain available. Each community keeps its own copy, including for content served from partner-approved internal or external upload hosts.

**Why this priority**: Attachments are essential to the design partners' workflows, and local copies keep mirrored conversations usable when the other site or its storage changes.

**Independent Test**: Share a post containing an allowed image and attachment, verify each site's copy works when the partner copy is unavailable, and verify an unapproved host or over-limit upload is not fetched.

**Acceptance Scenarios**:

1. **Given** a post contains an attachment within the configured size limit and hosted on a partner-approved host, **When** it is mirrored, **Then** the receiving community hosts a local copy and the post uses that copy.
2. **Given** an upload exceeds the configured size limit or comes from a host not announced by the partner, **When** the post is mirrored, **Then** the receiving site does not download that upload and records a delivery issue for administrators.
3. **Given** an allowed upload cannot be retrieved, **When** the post is mirrored, **Then** the rest of the post remains available and the failed media import is visible in link activity.
4. **Given** a partner changes its approved upload hosts, **When** its community information is refreshed, **Then** subsequent media imports can use the updated hosts without recreating the community link.

---

### User Story 5 - Pause, monitor, and end a link safely (Priority: P1)

Bridge managers can pause or remove a bridge, and either site administrator can remove a community link or rotate its shared secret. Administrators can see link health and delivery failures. Ending a link stops new sharing and leaves already mirrored conversations in place.

**Why this priority**: Administrators need a reliable way to control sharing and respond to failures. Immediate control over future sharing is a core trust requirement.

**Independent Test**: Pause a bridge and verify no new events are applied while queued events wait; resume it and confirm eligible queued events apply. Remove a link and confirm new changes stop, existing copies remain, and the partner receives an end notice.

**Acceptance Scenarios**:

1. **Given** an active bridge, **When** an authorized bridge manager pauses it, **Then** new activity is not sent or applied while paused and queued activity is retained for up to seven days.
2. **Given** a paused bridge is resumed while queued activity is still eligible, **When** delivery resumes, **Then** queued activity is applied without duplicating conversation content.
3. **Given** a link is active, **When** an administrator removes it, **Then** new activity sharing stops, its bridges are ended, mirrored copies remain, and both sites show that the conversation had been shared until the removal date.
4. **Given** deliveries were queued before link removal, **When** they arrive within the 72-hour grace period, **Then** they may be accepted as final pre-removal activity; later deliveries are rejected.
5. **Given** a link's shared secret is rotated, **When** deliveries use the old or new secret during the 24-hour transition, **Then** valid deliveries are accepted; after that transition only the new secret is accepted.
6. **Given** an administrator opens link activity, **When** they review a link, **Then** they can see its status, partner details, bridge count, successful delivery recency by direction, daily delivery activity, failures, and delivery latency.
7. **Given** the feature is disabled by default, **When** an administrator enables it, **Then** the site informs them if category group moderation must first be enabled.
8. **Given** a link or bridge action is invited, accepted, removed, paused, or has its secret rotated, **When** a site staff member reviews the staff activity history, **Then** the action is recorded.
9. **Given** an administrator reviews link activity, **When** deliveries have succeeded or failed, **Then** the activity shows delivery direction, failure reason where applicable, and summarized delivery latency.

---

### Edge Cases

- An invitation code is expired, already used, or invalid; the invitation cannot be accepted and the administrator receives a clear explanation.
- Either community is temporarily unreachable or returns a failed delivery; delivery retries are visible to administrators, and the same event does not create duplicate content when retried.
- A bridge is paused while events are queued; eligible events are retained for up to seven days, and expired events are not applied after that period.
- A topic has already been mirrored from the other side and is moved between categories; its origin identity and conversation association remain stable.
- The receiving site cannot find a parent post for a reply; the reply is delayed and retried rather than attached to the wrong post.
- A category becomes unavailable to the proposing manager, or the bridge is removed while new activity is in flight; the system does not expose categories the manager cannot see or keep sharing after bridge removal.
- A post contains a whisper, hidden post, small-action post, or private message; it is never shared, even if another post in the same topic is bridged.
- An upload uses an unapproved host, redirects beyond the permitted limit, exceeds the configured size limit, or fails to download; it is not fetched from an unapproved destination and the remainder of the post is handled with a visible delivery issue.
- A remote author has no matching user, has a matching but inactive user, or later changes moderator status; the author is represented safely and partner-moderator permissions reflect current status.
- Either side removes the link while the other side has queued pre-removal activity; only activity queued before removal may pass during the 72-hour grace period, and no new activity is generated.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be disabled by default and available only when enabled by a site administrator.
- **FR-002**: The feature MUST support links between Discourse communities only; it MUST NOT share private messages, chat, or entire sites.
- **FR-003**: A site administrator MUST be able to invite a partner using its base address and a display name, and the invitation MUST be single-use and expire after seven days.
- **FR-004**: The invited site's administrator MUST be able to review the partner's community identity and confirm or reject the invitation before the link becomes active.
- **FR-005**: The site MUST enforce a configurable maximum of ten community links by default and show each link's partner, status, bridge count, and most recent successful delivery by direction.
- **FR-006**: Site administrators MUST be able to remove a link or rotate its shared secret. Following rotation, the previous secret MUST remain valid for 24 hours.
- **FR-007**: Site administrators MUST be able to configure the maximum number of links, upload size limit, and number of topics backfilled. The defaults MUST be 10 links, 25 MB per upload, and 30 topics; the upload limit MUST NOT exceed 100 MB, and setting backfill to zero MUST disable backfill.
- **FR-008**: A moderator of a category, or a site administrator, MUST be able to propose, accept, pause, and remove bridges only for categories they are authorized to manage.
- **FR-009**: A bridge proposal MUST identify a category visible to the proposer on the partner community, require acceptance by the partner's authorized category manager, and define two-way, receive-only, or send-only sharing. Two-way MUST be the default.
- **FR-010**: A bridge MUST cover its category and all current and future subcategories. Corresponding subcategories MUST be created or represented on the partner side as needed.
- **FR-011**: Upon bridge acceptance, the communities MUST backfill the configured number of recent topics with their posts, in the selected direction or directions. Backfill MUST include closed topics.
- **FR-012**: Each topic MUST be associated with no more than one bridge at a time.
- **FR-013**: Active bridges MUST share new topics, replies, edits to title, post content, category within the bridged tree and tags, supported topic status changes, post deletions and recoveries, and moves into or out of the bridged tree, respecting bridge direction.
- **FR-014**: A reply to a mirrored conversation MUST be added to that conversation on the receiving community, regardless of which community originated the topic.
- **FR-015**: The feature MUST NOT share whispers, hidden posts, small-action posts, or private messages. It MUST NOT synchronize likes, reactions, poll votes, solved status, or interactive poll state in v1.
- **FR-016**: The receiving community MUST process incoming post content using its own safety and formatting rules, and MUST NOT rely on partner-rendered content.
- **FR-017**: Mirrored content MUST be discoverable through normal topic lists, search, digests, and notifications, subject to local category access and each member's existing notification preferences.
- **FR-018**: The receiving community MUST NOT reapply local member posting limits or approval steps to content already accepted by the origin community; this MUST NOT grant remote authors login access or unrelated local group membership.
- **FR-019**: When a remote author matches an active local account through a privacy-preserving comparison of primary email addresses, the mirrored content MUST be attributed to that local user. The email address itself MUST NOT be exchanged between communities.
- **FR-020**: When no active local account matches, the receiving community MUST represent the remote author with a non-login identity tied to that partner and remote author, displaying the partner identity, avatar, profile link, and origin badge.
- **FR-021**: Matched and remote authors MUST be visibly identified as posting via their partner community.
- **FR-022**: Each bridge MUST give partner moderators the category moderation permissions required by the feature. Membership MUST follow the partner's current moderation status and MUST be limited to that bridged category.
- **FR-023**: Supported moderation actions on mirrored topics and posts MUST be reflected on the partner side. A flag on a mirrored post MUST appear for review on both sides, and resolving it on either side MUST resolve it on both.
- **FR-024**: Uploads in mirrored posts MUST be downloaded and hosted locally when they meet the configured size limit and come from the partner base host or a host listed by that partner. The receiving copy MUST use the local upload so it remains usable if the partner site or its storage becomes unavailable.
- **FR-025**: Media retrieval MUST be limited to the partner's announced hosts, including partner-approved hosts on private networks. Failed imports MUST leave the rest of the post available and be reported to administrators.
- **FR-026**: Bridge managers MUST be able to pause bridges. While paused, no new events may be sent or applied; queued events MUST be held for up to seven days and then expire.
- **FR-027**: Removing a community link MUST stop new sharing immediately, end all bridges on that link, preserve mirrored topics, and show both communities the sharing end date. Deliveries created before removal MAY be accepted for up to 72 hours after removal; no post-removal activity may be generated.
- **FR-028**: Administrators MUST be able to review delivery activity per link, including daily inbound and outbound volume, failures and their reason, and median delivery latency.
- **FR-029**: Link and bridge invitations, acceptances, removals, pauses, and secret rotations MUST be recorded in the site's staff activity history.
- **FR-030**: Changes to a mirrored conversation MUST appear in conversation order, and repeated delivery attempts MUST NOT create duplicate posts or topics.

### Key Entities *(include if feature involves data)*

- **Community link**: An administrator-approved relationship between two Discourse communities, including partner identity, status, sharing credentials, delivery health, and its bridges.
- **Category bridge**: A mutually accepted sharing agreement between categories on linked communities, including direction, status, and the authorized category managers.
- **Mirrored conversation**: A topic and its posts as represented on each linked community, retaining a stable origin and association as it is edited, moderated, moved, or recovered.
- **Remote author identity**: The partner identity for a person whose content is mirrored, represented by a matching active local account when possible or a non-login partner identity otherwise.
- **Delivery activity**: A record of a conversation change shared between communities, including its direction, outcome, timing, and any failure visible to administrators.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At design-partner operating volume, at least 95% of eligible topic and post changes appear on the other community within 10 seconds of acceptance for delivery.
- **SC-002**: In usability validation, at least 90% of participating site administrators can complete a link invitation and acceptance without assistance on the first attempt.
- **SC-003**: In usability validation, at least 90% of participating category managers can propose and accept a bridge, set its direction, and identify what content will be shared without assistance.
- **SC-004**: For 100% of tested eligible attachments within the configured limit, the receiving copy remains usable after the partner-hosted copy is made unavailable; no upload from an unapproved host is downloaded.
- **SC-005**: After link removal, 100% of tested activity created after removal is blocked, while eligible pre-removal deliveries are accepted only within the documented 72-hour grace period.
- **SC-006**: Within 90 days of general availability, at least 150 sites have an active community link, and cross-community replies account for at least 30% of replies on Northwind's bridged categories.
- **SC-007**: Within 90 days of general availability, support tickets tagged `cross-post` or `mirror-category` are reduced by at least 50% from the pre-launch baseline.

## Assumptions

- v1 links only two Discourse sites at a time; non-Discourse services, multi-site rings, private messages, chat, and site-wide mirroring are outside scope.
- Closed topics are included in the configured recent-topic backfill. The PRD's conflicting partner preferences are resolved in favor of including all recent topics, with a configurable count.
- Remote shadow usernames use the form `<partner-username>.<link-handle>` to avoid the mention ambiguity of an `@` form. Partner-origin badge wording uses the partner's display name and is not customizable in v1.
- Mirrored-topic counts are not added to category lists in v1.
- A link removal immediately prevents newly generated sharing. Deliveries queued before removal can still be received for up to 72 hours; already mirrored conversations remain on each site, and local members retain the site's ordinary permissions to participate in their local copy.
- The specified 10-second delivery target is an operational interpretation of “within seconds” for acceptance measurement; the PRD does not define an exact latency percentile.
- The privacy-preserving comparison of primary email addresses for matching users is permitted by participating communities' administrators. Neither community shares the email address itself.
- Partner base hosts and the partner's declared upload hosts may be on private networks when explicitly approved for that link. The receiving site still limits upload retrieval to those declared hosts.
- The feature depends on category group moderation being enabled. If it is not enabled, the administrator must enable it before Community Links can be used.
- Existing local category permissions remain in effect for readers. The bridge itself does not grant remote authors interactive login access.
