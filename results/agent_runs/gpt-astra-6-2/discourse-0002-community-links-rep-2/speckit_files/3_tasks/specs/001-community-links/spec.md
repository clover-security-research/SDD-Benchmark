# Feature Specification: Community Links

**Feature Branch**: Existing checkout (detached HEAD)

**Created**: 2026-12-25

**Status**: Draft for planning

**Input**: Approved Community Links PRD v1.2. Two Discourse communities can share a category while members use their home accounts and moderators work from either site.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Agree on what to share (Priority: P1)

Two admins establish a partnership. The people who moderate a category then decide which conversations to share, with whom and in which direction.

**Why this priority**: Both communities must consent before the first post crosses.

**Independent Test**: Pair two enabled sites, then propose and accept a receive-only bridge as category managers. Inspect both categories before and after acceptance.

**Acceptance Scenarios**:

1. **Given** an unused invitation, **when** the invited admin pastes it, **then** they see the inviting site's title, logo and address before confirming. Confirmation activates the link on both sites and shares no posts.
2. **Given** an active link, **when** a manager proposes a bridge, **then** the partner category's manager sees the proposal and its direction from their own perspective. A member outside its moderation groups cannot accept.
3. **Given** 35 eligible topics on each side, **when** the partner accepts the receive-only proposal with default settings, **then** the proposing site receives the partner's 30 most recent topics and their eligible posts. Its own topics stay local.

### User Story 2 - Follow one conversation from home (Priority: P1)

Maya posts a question with a photo. Arjun replies from the employee forum. Maya reads his reply and corrects the question without leaving her community.

**Why this priority**: A shared thread replaces manual cross-posting only if members can follow the same conversation on both sites.

**Independent Test**: On an active two-way bridge, exchange posts from a matched member and a partner-only member, then edit, move the topic and take the media source offline.

**Acceptance Scenarios**:

1. **Given** a matching active account, **when** its owner posts from the other site, **then** their post appears under their own account with partner attribution. A partner-only author's replies show their partner name and profile.
2. **Given** a mirrored thread, **when** a member replies, edits the text and adds a tag, **then** both copies agree and the recipient gets the reply notification their preferences allow.
3. **Given** a tracked topic moved outside the shared tree, **when** someone replies, **then** the reply joins the existing conversation on both sites. Unrelated topics in the destination category stay local.
4. **Given** a successfully copied attachment, **when** the original becomes unavailable, **then** a reader with access can still open the local copy.

### User Story 3 - Moderate a shared thread (Priority: P1)

Priya closes a thread and handles a flag from her own review queue without signing into the partner community.

**Why this priority**: An open copy of a closed thread or an unresolved copy of a handled flag gives members conflicting signals.

**Independent Test**: Close and reopen a mirrored topic, delete and recover a post, and resolve a shared flag from the partner side.

**Acceptance Scenarios**:

1. **Given** a two-way bridge, **when** a moderator closes the topic or recovers a deleted reply, **then** both copies reflect that decision.
2. **Given** a flag visible in both review queues, **when** moderators act concurrently, **then** the first accepted resolution closes both items with the same outcome.
3. **Given** a partner moderator who loses their role, **when** the next author update reports the change, **then** their local account loses the moderation membership for that bridge.

### User Story 4 - Interrupt or end sharing (Priority: P1)

A category manager can suspend sharing. Either admin can end the partnership and retain a readable record of what was shared.

**Why this priority**: Each community needs control over both current sharing and its historical copies.

**Independent Test**: Pause and resume a bridge with pending replies, then unlink while an earlier reply is in transit.

**Acceptance Scenarios**:

1. **Given** a paused bridge, **when** a member replies, **then** neither site sends or applies that change during the pause. Resuming within seven days delivers it once.
2. **Given** a removed link, **when** members view its topics, **then** both sites show the partner and end date once notified. New activity stays local and remote authors cannot change the retained copies.
3. **Given** an authenticated reply queued before removal, **when** it arrives within the 72-hour grace period, **then** it can complete the existing conversation once. A reply queued at or after removal is rejected.

### User Story 5 - Understand link health (Priority: P2)

An admin investigating a missing attachment or delayed reply can identify the affected partner and see what failed.

**Why this priority**: Admins need to distinguish a quiet bridge from a failing one.

**Independent Test**: Complete a delivery in each direction and fail one attachment download. Compare the link overview, daily activity and staff log.

**Acceptance Scenarios**:

1. **Given** successful and failed activity, **when** the admin opens the link, **then** they see directional delivery times, volume, latency and the recorded error.
2. **Given** an admin rotates a secret, **when** they inspect the staff log, **then** the action is attributable without disclosing the secret.

### Edge Cases

- A used or seven-day-old invitation cannot activate a link. Repeating a successful delivery cannot create a second post, notification or review item.
- Overlapping trees cannot claim the same topic. A partner reference to an unrelated local topic cannot start sharing it.
- A reply arriving before its parent waits for the parent. An unresolved reply becomes a visible failure and never attaches to another post.
- Expired pause backlogs and failed imports are visible to admins. A failed attachment retains its source reference and may become unavailable if the source goes away.

## Requirements *(mandatory)*

### Functional Requirements

The first 21 identifiers correspond to the PRD's numbered functional requirements.

- **FR-001** Only site admins may invite or accept links. An invite specifies the partner base address and display name. Show its single-use code once, expire it after seven days, and activate only after both sites identify each other and the invited admin confirms. Derive the shared credential at acceptance and keep it confidential. Enforce the configured link limit (default 10).
- **FR-002** The admin overview shows partner title and base address, pending/active/removed state, bridge count and last successful delivery in each direction.
- **FR-003** Only admins may rotate link credentials. Accept authenticated deliveries using the previous credential for 24 hours after rotation, then reject that credential.
- **FR-004** Admins and members of a category's moderation groups may propose a bridge from that category to a named category offered by the partner. Require acceptance by a manager on each side. Offer two-way by default and complementary send-only/receive-only options. Discoverable category names must respect the offering site's visibility rules.
- **FR-005** Include existing and future descendants. Create corresponding subcategories under the receiving category on first use and preserve their relative paths. Local category permissions govern each copy.
- **FR-006** Managers may pause, resume or remove their category's bridge. A pause stops sending and applying changes on both sides. Retain eligible changes at the sender for up to seven days. Removal ends sharing on that bridge.
- **FR-007** A topic belongs to at most one bridge for its sharing lifetime. Neither backfill nor a move may enroll a tracked topic on another bridge.
- **FR-008** In permitted directions, mirror topics, replies, title and body edits, category changes within the tree, tags, closed, pinned, unlisted and archived states, deletions and recoveries. Track moves out of and back into the tree. Preserve continuity without creating a partner category outside the agreed tree.
- **FR-009** Exclude private messages, whispers, hidden posts and small-action entries from live sharing and backfill.
- **FR-010** Attribute mirrored posts to their resolved authors. Include them in local topic lists, search, digests and notifications under ordinary visibility and notification preferences.
- **FR-011** Eligible posts accepted at origin can arrive without local trust-level, rate, slow-mode, approval, length or new-user link checks. This permission applies solely to authorized bridge activity and requires no ordinary local group membership.
- **FR-012** Preserve each topic's and post's site of origin and original identifier across moves. Append replies under the correct parent on both sites, whether replying to an original or a copy. Provide a link to the original topic.
- **FR-013** Render partner-supplied source text and regenerate link previews locally. Disregard partner-rendered markup.
- **FR-014** Give each unmatched author one staged, email-less, non-login profile per link and partner user ID. Use the partner username followed by a dot and the link handle, partner display name and avatar. The profile card names the home community and links to its profile.
- **FR-015** Attribute a post to the matching active local user when the partner author supplies a matching fingerprint of the lowercased primary email. Keep primary-email matching current when addresses change. Exchange no plaintext email addresses. Matched users receive normal notifications, badges and statistics.
- **FR-016** Display “via [partner name]” on mirrored posts for both matched and shadow authors.
- **FR-017** Create a staff-visible, ownerless partner moderation group for each bridge, named from the category slug with the suffix `-partner-mods`, and assign it to the bridged category.
- **FR-018** Add the resolved author to that group when the partner reports that they moderate its side. Remove them when a subsequent delivery reports that they no longer moderate it. Membership confers ordinary category group moderation powers.
- **FR-019** Mirror authorized close, pin, unlist, delete, recover and within-tree move decisions. A flag on a mirrored post produces one review item per site and the first resolution applies to both.
- **FR-020** Copy eligible images and attachments to local storage as the resolved author and rewrite references to the local copies. Preserve secure upload access. Default limit is 25 MB per upload, configurable to at most 100 MB. On failure retain the original reference and record the error. Rehosting after a later edit is supported.
- **FR-021** Import only from the partner base host or its declared upload hosts, including after redirects. Support HTTP and HTTPS, up to three redirects and a 30-second read timeout. Support approved private-network partners and storage without granting unrelated sites or links private-network access.
- **FR-022** An enabled site publishes its protocol version, stable site identity, title, base address, logo, upload hosts and category directory. Partner information is obtained at pairing and refreshed daily for active links. Public site information may be cached for five minutes.
- **FR-023** On acceptance, each sending side backfills its configured number of most recent eligible topics with all eligible posts before live sharing. Default is 30 and zero disables backfill. Changes during backfill must arrive once.
- **FR-024** Authenticate each delivery against its link. Check the bridge, topic, direction and current sharing state before applying it. Suppress duplicates for 30 days and prevent a mirrored event from echoing back as new activity. Apply a topic's changes in queue-time order. Retry missing parents up to ten times at 30-second intervals.
- **FR-025** Retry failed sends with increasing intervals from one minute up to six hours for at most seven days. A definitive partner response that the bridge is gone ends retries and marks it removed.
- **FR-026** Either admin may remove a link. Immediately mark all its bridges removed, stop outbound content deliveries and send an authenticated removal notice. Both sites retain copies with the partner name and end date. Remote authors have read-only access through the ended relationship. The sole inbound exception is an otherwise eligible pre-removal delivery received less than 72 hours after removal.
- **FR-027** Ship Community Links as a bundled plugin, disabled by default. Admins control enablement, link count, upload size and backfill count. Enabling requires category group moderation and prompts the admin to enable it when necessary.
- **FR-028** Record who invited, accepted, removed or rotated a link and who proposed, accepted, paused or removed a bridge in the staff action log. Show admins 30 days of link activity with daily incoming and outgoing totals, failures and their last errors, and median delivery latency.
- **FR-029** Measure sites with active links, bridges per link, mirrored posts per week, matched versus shadow attribution, and time to first reply on bridged versus unbridged topics on the same site.

### Key Entities

| Entity | Meaning |
| --- | --- |
| Community link and invitation | Agreement between two identified sites, with a display name, handle, permitted hosts, credentials and lifecycle. The invitation establishes that agreement once. |
| Category bridge | Two category roots, their managers' acceptance, permitted directions, current state and partner moderation group. |
| Shared topic and post | Association between an original and its local copy on one bridge, including reply relationships and the topic's current filing location. |
| Remote author | Link-specific association between a partner identity and a shadow or matched account. Post attribution records the authoring community. |
| Delivery | One change on a partnership with an identity, direction, queue time, outcome, attempts and any error. |
| Shared flag and imported upload | A moderation case with one resolution across two review queues, and a local media copy with access governed by its post. |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 90 days of GA, at least 150 sites have an active link and at least 30% of replies on Northwind's bridged categories originate across the bridge.
- **SC-002** In the first 90 days after GA, cross-post support ticket volume falls by at least 50% against the preceding 90 days.
- **SC-003** With healthy partners exchanging up to 20 changes per second per site, readers see at least 95% of live text changes within five seconds. After delivery settles, both copies of every two-way test thread agree on eligible posts, order, edits and status.
- **SC-004** In design-partner acceptance, a manager on each side can establish a bridge after linking without further admin intervention. Members can complete a cross-site question and reply, and moderators can resolve a shared flag, using only their home accounts.
- **SC-005** In acceptance tests, all successfully copied attachments remain readable by authorized local readers after the source is taken offline. No tested private message, excluded post or post-removal change is shared.

## Assumptions

- V1 uses a fixed badge appearance and partner name, dotted shadow usernames and ordinary local category counts. Badge customization and separate partner-side topic counts are deferred. Backfill includes closed topics and preserves their state. “Most recent” means newest topic creation time.
- Immediate unlinking ends new activity. The PRD's explicit 72-hour rule applies only to previously queued changes under the former bridge's direction and scope. Measure the grace period from the removing site's recorded removal time.
- A move outside the tree changes filing locally. The other copy stays in its last mapped category and subsequent eligible replies follow the tracked topic. A return to the tree restores mapped filing. New topics use the most specific accepted bridge covering their category, with acceptance order breaking ties.
- The partner directory offers publicly discoverable category names by default. A restricted root may be offered by explicit choice of its local manager. Acceptance covers descendants, including future ones, and managers must see that scope before consenting.
- On one-way bridges, content and moderation changes follow the agreed direction. Flag creation and resolution travel both ways for already shared posts so either queue can handle a flag once.
- The link limit counts pending and active partnerships. An unavailable or ambiguous active-account match uses a shadow profile. Naming collisions receive a stable distinguishing suffix. Removing a bridge ends the moderation authority it conferred.
- Private-network connectivity is supplied by the operators. Private destinations require receiving-site approval scoped to the link, including newly announced private upload hosts. Ordinary public CDN changes take effect on daily refresh.
- The five-second threshold makes “within seconds” testable for healthy live traffic, excluding backfill, outages and attachment transfer. The ticket comparison period and definition of cross-site reply share in SC-001/002 are measurement assumptions.
- Beta is scheduled for 8 February 2027 with Northwind, OpenGrid and Castell, including Northwind's self-hosted employee site. GA targets 22 March 2027 for Business and Enterprise hosting and self-hosted Discourse 3.7.
- V1 connects pairs of Discourse categories. Independent links from one hub are supported. Whole-site sharing, account merging, chat, tag-based bridges, multi-site relay rings, likes, reactions, poll votes and solved status are outside scope.
