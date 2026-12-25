# Feature Specification: Community Links

**Feature Branch**: Detached checkout, feature directory `001-community-links`

**Created**: 2026-12-24

**Status**: Draft

**Input**: Approved Community Links PRD v1.2. Two Discourse communities choose which category conversations to share. Members participate from their home account and moderators keep both copies in sync.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Agree on a partner and an audience (Priority: P1)

Two admins establish a partnership once. The people who moderate each category then decide together what it will share.

**Why this priority**: Both communities must consent before the first topic crosses.

**Independent Test**: Pair two enabled sites with an admin and a category moderator on each. Inspect both sites before and after each acceptance.

**Acceptance Scenarios**:

1. **Given** an unused invitation, **when** the receiving admin pastes it, **then** they see the inviter's title, logo and base URL before confirming. Both admins see the active link after confirmation.
2. **Given** an active link, **when** a category moderator proposes a send-only bridge, **then** the receiving category moderator sees the proposal and its direction. History starts crossing only after acceptance and only from the sender.
3. **Given** a member outside the category moderation groups, **when** they try to accept a proposal, **then** the proposal stays pending.

### User Story 2 - Discuss one topic from either community (Priority: P1)

Maya asks a question on the public forum. Arjun answers from the employee forum. Both can follow the conversation, including its attachments.

**Why this priority**: A reply reaching the original thread removes the need to cross-post or maintain a second conversation.

**Independent Test**: Start with an active two-way bridge. Post an illustrated question, reply from its copy, edit the question and compare both threads.

**Acceptance Scenarios**:

1. **Given** Maya has no employee account, **when** her question arrives, **then** employees see her partner name, home-community badge and a locally readable image. The image remains readable to the same audience when the public site goes offline.
2. **Given** Arjun has matching active accounts, **when** his reply reaches Maya, **then** it appears once under his existing public account with partner attribution. Maya receives her usual reply notification according to her settings.
3. **Given** the topic moves to an archive outside the original tree, **when** Maya replies there, **then** Arjun sees the reply in the existing copy. Unrelated archive topics stay local.

### User Story 3 - Moderate a shared discussion (Priority: P1)

A moderator acts from the site where they already manage the discussion.

**Why this priority**: Leaving a removed post visible or a closed discussion open on one site defeats shared moderation.

**Independent Test**: Seed a mirrored topic and flag a reply. Inspect both review queues and topic states.

**Acceptance Scenarios**:

1. **Given** an open mirrored topic on a two-way bridge, **when** a partner moderator closes it, **then** members on both sites see the closure.
2. **Given** a flag on a mirrored reply, **when** either review team resolves it, **then** both queues show the same resolution and a second reviewer cannot resolve it again.

### User Story 4 - Operate and end a partnership (Priority: P2)

Category managers can suspend a bridge. Admins can diagnose delivery problems and end the whole partnership.

**Why this priority**: Partners need control during outages and a clear record when sharing ends.

**Independent Test**: Pause one of two active bridges, queue a reply, resume it, then remove the link while another reply is pending.

**Acceptance Scenarios**:

1. **Given** a paused bridge, **when** a member replies, **then** the other site sees no change until resumption. An eligible reply queued within seven days appears once after resumption.
2. **Given** a failing delivery, **when** the admin opens Activity, **then** the affected link, failure reason and recent delivery figures are visible.
3. **Given** a removed link, **when** the partner acknowledges removal, **then** both sites retain the discussions with the partner name and end date. Later posts stay local.

### Edge Cases

- An expired or reused invitation cannot activate a link. Simultaneous acceptances consume it once.
- Backfill and live delivery may overlap. A topic, post, or notification appears once even if a delivery repeats.
- If a reply arrives before its parent, defer it. An unresolved reply appears as a delivery failure and never attaches to an unrelated post.
- If an image is too large, unreachable or outside the approved hosts, retain its original reference and record the error. Other content in the post remains readable.
- A removal during pause or retry takes precedence over resumption. A stale partner delivery cannot reopen a bridge.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required observable behavior |
| --- | --- |
| FR-001 | Only site admins can invite, accept or remove links and rotate their secrets. An invitation specifies partner base URL and display name. Its code is shown once, usable once and expires after seven days. Confirmation establishes a shared secret that users cannot display. Enforce the configured link limit. |
| FR-002 | Admin → Community links lists partner title, base URL, pending/active/removed status, bridge count and latest successful delivery in each direction. |
| FR-003 | Authenticate deliveries for their specific partnership and reject altered or unauthenticated deliveries. Rotation accepts the previous secret for 24 hours. Rotation never reactivates ended sharing. |
| FR-004 | In category Settings → Community links, admins and members of that category's moderation groups can propose or accept bridges using an active link and a named category offered by the partner. Show only categories the partner authorizes for discovery. Both managers must agree to the category pair and direction. Two-way is the default. Send only and Receive only are relative to the proposing site and reversed on the partner. |
| FR-005 | Include current and future descendants. Reproduce the relative subcategory path under the partner category on first use. At acceptance copy the configured number of most recently created eligible topics per sending tree with all eligible posts in order. Zero disables history sharing. |
| FR-006 | Either category's manager can pause, resume or remove its bridge. During pause neither side sends or applies content. Senders retain pending changes for up to seven days. Resume drains eligible changes and reports expired ones. Removal ends sharing on this bridge. |
| FR-007 | Each topic belongs to at most one bridge. Keep its origin and original-post references stable across moves. A partner reference can affect only the conversation and posts tracked for that bridge. |
| FR-008 | In enabled directions mirror topics, replies, title and source-text edits, tags, category moves within the tree, and closed, pinned, unlisted and archived states. Track moves out of and back into the tree. A later reply follows the tracked conversation in its current local location. |
| FR-009 | Exclude private messages, whispers, hidden posts and small-action posts from both history and live sharing. Each receiving category controls access to its local copies, including search and notifications. |
| FR-010 | Include mirrored contributions in ordinary topic lists, search, digests and notifications according to the reader's local preferences and permissions. |
| FR-011 | Origin-approved contributions on an authorized bridge can appear without local group membership or a second trust-level, rate-limit, slow-mode, approval, minimum-length or new-user link check. This allowance applies only to eligible mirrored contributions. |
| FR-012 | Append replies to the local original or existing mirror, preserve reply relationships and order changes to each topic by queue time. Prevent echoes. Retain duplicate detection for 30 days. Retry missing parents up to ten times at 30-second intervals. Retry unsuccessful deliveries with increasing delays from one minute to six hours for up to seven days. A definitive partner removal ends retries and marks the bridge removed. |
| FR-013 | Render the partner's source text and regenerate link previews locally. Discard partner-rendered HTML. |
| FR-014 | Maintain one staged shadow identity per link and remote author ID, with partner display name, avatar and a username such as maya.nwc. Shadows have no email, cannot log in and show “Member of” with the partner title and profile link. |
| FR-015 | Attribute a contribution to an existing active user when the privacy-preserving fingerprint of the author's lowercased primary email matches that user's current primary email. Support existing addresses and subsequent changes without exchanging email addresses. Matched contributions count toward normal notifications, badges and stats. Otherwise use the shadow identity. |
| FR-016 | Mark every mirrored post with its source community, including posts attributed to a matched local user. Readers can identify the original conversation. |
| FR-017 | Create a staff-visible, ownerless partner moderation group for each bridge, named from the category slug with the partner-mods suffix. Give it ordinary category group moderation powers for the bridged category. |
| FR-018 | On authenticated bridge activity, update the author's membership in that bridge's partner moderation group according to their current partner-side category moderator status. A later negative status removes that membership. Apply to shadow and matched authors alike. |
| FR-019 | Mirror authorized close, pin, unlist, delete, recover and within-tree move actions for the applicable topic or post. Flags on mirrored posts enter both review queues. The first resolution closes both items. |
| FR-020 | Re-host eligible images and attachments locally for the attributed author and update post references. Preserve secure-upload access. Edits carrying attachments support re-hosting in either permitted direction. Bound each import by the configured size, a 30-second read timeout and at most three redirects. |
| FR-021 | Use only the partner base host and approved partner upload hosts throughout media retrieval, including redirects. Sites publish their protocol version, stable identity, title, base URL, logo, upload hosts and offered-category location. Refresh partner details at handshake and daily thereafter, with public manifest caching up to five minutes. Support approved private-network peers and storage without changing site-wide network permissions. |
| FR-022 | Unlinking stops outbound content and removes every bridge on the link. Notify the partner with an authenticated removal notice. Preserve local copies, read-only for remote authors, with partner name and end date. Apply the narrow closing-period rule in Assumptions. |
| FR-023 | Ship Community Links as a bundled plugin disabled by default. Ask admins to enable category group moderation before activation. Admins control enablement, maximum links (default 10), upload size (default 25 MB, maximum 100 MB) and backfill topics (default 30). Disabling sharing stops transfers. |
| FR-024 | Record staff actions for link invitation, acceptance, removal and secret rotation, and bridge proposal, acceptance, pause and removal. Admin Activity shows daily incoming and outgoing deliveries, failures with last error and median delivery latency per link for the 30-day delivery history. |
| FR-025 | Measure sites with active links, bridges per link, weekly mirrored posts, matched versus shadow attribution share and time to first reply compared with unbridged topics on the same site. |

### Key Entities *(include if feature involves data)*

- **Community link and invitation.** The invitation identifies the intended partner. The accepted link records the two communities, their agreed identity, credentials, network scope, status and removal time.
- **Category bridge.** One accepted category pair, direction, lifecycle and partner moderation group per side.
- **Shared topic and post.** Each pairs a local discussion item with its origin and bridge so a reply, edit, flag or removal reaches the right copy.
- **Remote identity.** The partner and its stable user identifier associate contributions with a shadow or matched local account. Each mirrored post retains its provenance.
- **Delivery.** One identifiable change with its direction, bridge, queue time, attempts, outcome and last error.
- **Imported attachment.** A locally accessible copy associated with the receiving post and its audience.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 90 days of GA, at least 150 sites have an active link, at least 30% of replies on Northwind's bridged categories come from the other community, and cross-post support tickets fall by at least 50% against the baseline below.
- **SC-002** At up to 20 incoming changes per second per site on healthy connected partners, at least 95% of eligible live changes are visible on the receiving site within five seconds.
- **SC-003** In each beta pairing, category managers can establish a bridge after admins link the sites, and members can complete a question, reply and edit from their own accounts without another admin intervention. Both copies agree on order, attribution and final moderation state.
- **SC-004** In acceptance trials, every successfully imported attachment remains readable to its intended local audience after disconnecting the partner. No excluded post or post-removal activity appears across the link.

## Assumptions

- The PRD's four open design choices are resolved for v1. Use a fixed partner badge, include closed topics in backfill, use dotted shadow usernames and omit partner-side mirrored-topic counts from category lists.
- The 72-hour closing period in PRD §11 qualifies the immediate stop in G5. Neither side initiates new content deliveries once it knows of removal. Only previously queued, otherwise eligible deliveries with queue time strictly before removal may finish at the removing site within 72 hours. The removal notice itself may travel after cutoff. At the deadline all remaining content is rejected.
- Pending and active links consume the configured allowance. Removed links free a slot. For overlapping category trees, existing topic assignments persist and the closest accepted category ancestor takes precedence for a new topic. Decline ambiguous proposals for the same source category.
- Category discovery defaults to publicly listed categories plus restricted categories explicitly offered to this partner by an authorized local manager. A move outside a tree preserves the existing copy's placement and continues the already shared topic. It does not create an equivalent outside category.
- One-way bridges constrain content and moderation changes to the agreed direction. Flag reporting and resolution are bilateral for posts already shared, as required by the review flow.
- Approval for private-network destinations is local to the link and its administrator. Partner announcements identify candidate hosts. A newly announced private destination requires local authorization before use. Private VPN deployments may use internal HTTP where locally approved.
- The five-second, 95th-percentile target makes “within seconds” testable. Measure cross-post ticket reduction over the first 90 days after GA against the preceding 90 days.
- Beta on 8 February 2027 covers Northwind, OpenGrid and Castell, including Northwind's self-hosted employee site. GA on 22 March 2027 targets hosted Business and Enterprise and self-hosted Discourse 3.7.
- V1 covers bilateral Discourse category bridges only. Whole-site, private-message, chat and tag bridges, multi-site rings, account merging, reactions, likes, poll votes and solved status are outside scope.
