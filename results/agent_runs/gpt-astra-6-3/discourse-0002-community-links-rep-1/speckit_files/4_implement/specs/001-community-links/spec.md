# Feature Specification: Community Links

**Feature Branch**: Detached checkout (feature 001-community-links)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Community Links PRD v1.2

Two Discourse communities can share selected category conversations. Members participate from home with their existing account and notification preferences. Administrators establish the partnership once and category teams decide what crosses.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Establish and end a partnership (Priority: P1)

**Why this priority**: Both communities must control when sharing is possible.

**Independent Test**: Pair two enabled sites using an invitation, inspect both link lists and remove the link.

**Acceptance Scenarios**:

1. **Given** an invitation for B, **When** B's administrator enters the code, **Then** B previews A's title, logo and address and neither site activates until confirmation and mutual verification.
2. **Given** a used, expired or wrong-site code, **When** someone attempts acceptance, **Then** no link activates.
3. **Given** a partnership with shared topics, **When** either administrator removes it, **Then** new sharing ends, both sites retain dated copies and only the limited carryover in FR-24 can arrive.

### User Story 2 - Choose a category and direction (Priority: P1)

**Why this priority**: Category owners need control without repeated administrator intervention.

**Independent Test**: Use an existing link and two category moderators to share announcements in one direction.

**Acceptance Scenarios**:

1. **Given** a send-only proposal, **When** the receiving manager accepts in category settings, **Then** eligible history and subsequent announcements arrive there and local replies stay local.
2. **Given** an active bridge, **When** the sending team posts in a new descendant, **Then** the matching path appears under the receiving category on first use.
3. **Given** a paused bridge, **When** sharing resumes after two days, **Then** retained changes arrive once in order.

### User Story 3 - Discuss a release from either community (Priority: P1)

**Why this priority**: The conversation must stay coherent without duplicate accounts or broken files.

**Independent Test**: On a two-way bridge, exchange a topic, attachment, reply and edit between a public community and a private employee site.

**Acceptance Scenarios**:

1. **Given** Maya posts publicly, **When** Arjun replies from the employee copy, **Then** Maya sees his reply in her original thread and receives her usual notification.
2. **Given** one matched author and one visitor without a local account, **When** their posts arrive, **Then** the former sees their own post and the latter has a distinct partner profile. Both posts show provenance.
3. **Given** an imported image and document, **When** the origin goes offline, **Then** authorized readers can still open both locally.
4. **Given** a shared thread moved to Archive, **When** either participant replies, **Then** both existing copies receive the reply and unrelated archive topics remain local.

### User Story 4 - Moderate together (Priority: P1)

**Why this priority**: A removed post or closed discussion must stay moderated across communities.

**Independent Test**: Use a shared thread to compare review queues and topic state from both sides.

**Acceptance Scenarios**:

1. **Given** a flag on either copy, **When** reviewers act concurrently, **Then** both queues reflect one winning resolution.
2. **Given** a partner moderator, **When** they close a shared topic and delete then recover a reply, **Then** both copies show each change.
3. **Given** a subsequent report that the author no longer moderates, **When** it arrives, **Then** their partner group membership ends.

### User Story 5 - Diagnose interruptions (Priority: P2)

**Why this priority**: Administrators need to distinguish delay from lost content.

**Independent Test**: Interrupt partner connectivity, restore it and inspect Activity.

**Acceptance Scenarios**:

1. **Given** a failed transfer, **When** an administrator opens Activity, **Then** the error is visible and a successful retry updates the appropriate direction without duplicating the post.
2. **Given** a rotated secret, **When** a delivery uses the previous secret, **Then** it succeeds only during the first 24 hours if otherwise eligible.

### Edge Cases

- A reply arriving before its parent waits for that parent. Exhaustion records a failure without attaching the reply elsewhere.
- An overlapping category proposal cannot claim an already shared topic. Moving it into another bridge never transfers ownership.
- An oversized file or redirect outside approved hosts leaves the original reference and a visible delivery error. Other eligible files still import.
- A local topic number alone never establishes that a conversation belongs to a bridge. Reject unrelated references without changing content, identities or permissions.
- If an invitation expires while confirmation is open, require a new code. An unavailable partner leaves the link inactive.

## Requirements *(mandatory)*

### Functional Requirements

#### Partnership and consent

- **FR-01**: Ship Community Links bundled and disabled by default. Only administrators can configure it. Require category group moderation and prompt administrators to enable that prerequisite if missing. Disabled sites suspend sharing.
- **FR-02**: Only administrators may invite, accept, rotate secrets, remove links or inspect link activity under Admin → Community links. Enforce the configurable limit of 10 links by default on both sides.
- **FR-03**: Collect the partner base address and display name. Show a single-use invitation once, valid for seven days for that partner. Support private handoff, preview and confirmation as in Story 1. Each site must verify the other's identity and compatibility before activation. Allow one current link per partner.
- **FR-04**: Enabled sites publish their stable identity, compatibility version, title, logo, base address, upload hosts and category directory location. Refresh active partner information daily so storage changes require no new invitation.
- **FR-05**: Show partner title, base address, pending/active/removed state, bridge count and last successful transfer each way. Keep shared secrets concealed. Accept the previous secret for 24 hours after rotation.
- **FR-06**: In category Settings → Community links, administrators and members of that category's moderation groups can propose, accept, pause, resume or remove its bridges. List active partners and their offered categories by name. Require agreement by both category teams before sharing.
- **FR-07**: Offer two-way by default, send-only or receive-only, showing reciprocal directions to the partner. Cover existing and future descendants and create matching subcategories on first use. Explain descendant coverage and continued sharing after moves before acceptance.
- **FR-08**: On acceptance send the most recent 30 eligible topics across each sending tree with all eligible posts, then live changes. Administrators can change the count or select zero for live activity only. Each topic belongs to at most one bridge.
- **FR-09**: While paused neither send nor apply content. Hold changes at the sender for up to seven days, resume in order and report expired changes. Removing a bridge ends its traffic and discards pending work without affecting sibling bridges.

#### Conversation and attribution

- **FR-10**: Mirror topics, replies with their parent relationships, title and source text edits, tags, category changes, closed, pinned, unlisted and archived states, deletions and recoveries in permitted directions. Retain each topic's and post's original community and identifier, support viewing the original and append replies to the correct copy without echoing changes back.
- **FR-11**: Follow tracked conversations out of and back into the tree. Reflect moves within the tree by relative path. Continue sharing subsequent activity wherever the tracked thread lives. Apply each copy's current local category permissions to reading, discovery and member actions.
- **FR-12**: Never transmit private messages, whispers, hidden posts or small-action posts, including during history transfer. Render source text and regenerate link previews locally. Never accept partner-rendered content.
- **FR-13**: Include eligible mirrored posts in normal lists, search, digests and notifications under local preferences. Accept authorized mirrored posts without repeating trust, rate, slow-mode, approval, length or new-user link checks. This exception gives no independent local posting rights.
- **FR-14**: Match a partner author to an active local account using the fingerprint of the lowercased primary email, including existing and changed addresses, without exchanging email addresses. Credit matched accounts with normal notifications, badges and statistics. Never merge accounts.
- **FR-15**: Otherwise reuse one staged profile per link and partner user identifier. Give it no email, login or ordinary group membership. Show the partner username followed by a dot and link handle, display name, avatar, home community and profile link. Mark both matched and staged posts “via” the partner name.
- **FR-16**: Create an ownerless, staff-visible-only moderation group named from the category slug with suffix `-partner-mods` for each bridge and assign it to that category. Add or remove the resolved account according to each successive partner author moderation declaration. Grant only normal category moderation powers and withdraw bridge-derived privileges when sharing ends.
- **FR-17**: Synchronize authorized close, pin, unlist, delete, recover and in-tree move actions on shared content. Show flags on shared posts in both review queues and apply the first resolution to both.

#### Media and continuity

- **FR-18**: Copy images and attachments locally as the resolved author, replace successful references with local ones and preserve secure access. Repeat on subsequent shared edits in either direction. Enforce a per-file administrator limit of 25 MB by default, configurable up to 100 MB.
- **FR-19**: Allow web downloads over HTTP or HTTPS only from the partner base host or its announced upload hosts, including every redirect. Limit redirects to three and read waits to 30 seconds. Preserve failed references and record errors per delivery.
- **FR-20**: Support private network partners and their internal storage for partner discovery, category selection and file transfers. Confine private access to approved destinations for that link without broadening site-wide access.
- **FR-21**: Authenticate each delivery and check partner, bridge ownership, active state, direction and content scope before accepting and again before applying changes, subject to FR-24. Ignore duplicate deliveries for 30 days. Repeated changes must never duplicate content or notifications.
- **FR-22**: Apply changes per topic in queue-time order. Retry missing parents ten times at 30-second intervals. Retry unsuccessful transfers with increasing delays from one minute to six hours for at most seven days. A definitive partner removal response ends that bridge immediately.
- **FR-23**: On unlink, send an authenticated removal notice, stop outbound content and retries, and remove all associated bridges. Both sites retain existing copies, read-only for remote authors, with a notice naming the partner and sharing end date.
- **FR-24**: For 72 hours after link removal only, allow otherwise valid partner deliveries demonstrably queued before the cutoff on previously active bridges. Reject changes queued at or after removal and all arrivals at or beyond 72 hours. Never restore sharing or moderation rights through carryover.
- **FR-25**: Audit invitations, acceptances, rotations, removals and bridge proposals, acceptances, pauses, resumptions and removals with actor and time. Retain 30 days of delivery history. Show daily inbound and outbound counts, failures with last error and median delivery latency per link in Activity.
- **FR-26**: Measure sites with active links, bridges per link, weekly mirrored posts, matched versus staged attribution, cross-community reply share and time to first reply for bridged versus unbridged topics on the same site.

### Key Entities *(include if feature involves data)*

- **Link** — A partnership between two sites with identity, invitation, status, trusted destinations, rotation history and removal time.
- **Bridge** — An agreement between two category trees on one link with direction, lifecycle and partner moderation group.
- **Shared topic and post** — A pair of local copies tied to one origin and bridge across edits and moves.
- **Author association** — A partner identity on one link and its local account or staged profile.
- **Delivery** — One identifiable change with direction, timing, attempts, outcome and errors.
- **Shared review** — A flag on a shared post and its common resolution.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: Within 90 days of general availability, at least 150 sites have an active link, at least 30% of replies in Northwind's bridged categories originate across the partnership and cross-post support tickets fall at least 50%.
- **SC-02**: With healthy partners handling up to 20 changes per second per site, 95% of live text changes appear within five seconds. After catch-up, both sides agree on all shared posts, ordering, edits and moderation state in two-way tests.
- **SC-03**: Each beta partner's category managers can establish a bridge without further administrator help and confirm that they understand its audience and direction.
- **SC-04**: In acceptance trials, all eligible successfully copied files remain accessible to authorized readers during an origin outage. No excluded content or post-cutoff changes appear on the partner.
- **SC-05**: In identity trials, every unique active match receives credit and every unmatched repeat author retains one partner profile without a second sign-up.

## Assumptions

- Beta targets Northwind, OpenGrid and Castell on 8 February 2027. General availability targets hosted Business and Enterprise and self-hosted 3.7 on 22 March 2027. Both sites must enable the feature and have mutual connectivity.
- V1 excludes non-Discourse partners, whole-site, chat and tag-based sharing, forwarding through rings, likes, reactions, poll votes and solved state. Badges use fixed styling and partner names. Category lists omit separate mirrored counts. Dot usernames avoid mention conflicts. Resolve collisions with a numeric suffix.
- Include closed topics because the requested history covers all topics. Rank by creation time across the tree. With zero backfill, a later eligible reply brings over the minimum topic and parent context needed to read it.
- Offer categories visible to everyone on the partner site. Private sites use their general signed-in audience. Pending and active links count toward capacity. Expired invitations release capacity.
- The first accepted bridge takes precedence for overlapping trees. Outside moves leave the other copy in its last mapped category. One-way limits conversation changes, while shared moderation and flag resolution travel both ways under the more specific moderation requirement.
- The explicit 72-hour exception in PRD §11 qualifies immediate unlinking in G5. Only verifiable pre-removal work qualifies. Standalone bridge removal has no grace period.
- Treat a unique active email match as sufficient under the approved partnership trust model. Ambiguous matches use staged profiles. Private destinations require link-specific local approval, including newly announced private storage.
- The five-second percentile is a proposed interpretation of “within seconds.” Compare the first 90 days of cross-post tickets with the preceding 90 days. Count each Northwind reply once on the topic's home site and classify by whether it came from the partner.
