# Feature Specification: Community Links

**Feature Branch**: Existing detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Community Links PRD v1.2

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two communities (Priority: P1)

Site admins establish a partnership once so category managers can choose what to share.

**Why this priority**: Both communities must consent before category sharing can begin.

**Independent Test**: Invite and link two enabled sites without creating a bridge.

**Acceptance Scenarios**

1. **Given** an enabled site with capacity, **when** an admin enters a partner URL and display name, **then** they see a single-use invitation code once.
2. **Given** a valid invitation, **when** the intended partner admin previews and confirms the originating site's title, logo and URL, **then** both admins see an active link and no categories begin sharing automatically.
3. **Given** an expired, reused or wrong-site invitation, **when** an admin attempts acceptance, **then** the link stays inactive.

### User Story 2 - Choose which categories to share (Priority: P1)

Category managers select an offered partner category and agree on the direction of sharing.

**Why this priority**: Category owners control which conversations cross the link.

**Independent Test**: Use an active link and two category managers to approve a bridge with an existing topic and a newly created subcategory.

**Acceptance Scenarios**

1. **Given** an active link, **when** a manager proposes a bridge and the destination category's manager accepts, **then** the agreed direction is active and eligible recent topics and posts are copied in that direction.
2. **Given** a one-way bridge, **when** members create eligible content on both sides, **then** only content from the sending side crosses.
3. **Given** a new eligible subcategory, **when** its first topic is shared, **then** the destination files it under the corresponding subcategory.

### User Story 3 - Participate from either home community (Priority: P1)

Members use their existing accounts to read, reply and edit within a shared conversation.

**Why this priority**: Members can participate without duplicating posts or creating another account.

**Independent Test**: Start with a two-way bridge and add a topic, cross-site replies and an edit using distinct and matched accounts.

**Acceptance Scenarios**

1. **Given** a two-way bridge, **when** members reply from both sides, including to an earlier reply, **then** both copies converge on the same order and reply relationships and eligible members receive their usual notifications.
2. **Given** a mirrored topic moved outside the bridged tree, **when** someone replies from either side, **then** the reply reaches the existing counterpart subject to the current sharing authorization.
3. **Given** a supported attachment that imports successfully, **when** the partner goes offline, **then** readers who can access the local post can still open the attachment.

### User Story 4 - Moderate a shared conversation (Priority: P1)

Moderators use their home account to manage shared content and resolve flags for both communities.

**Why this priority**: Both communities need to enforce moderation without leaving the other copy behind.

**Independent Test**: Flag, close and recover content on an active bridge using an authorized moderator.

**Acceptance Scenarios**

1. **Given** a flag on a mirrored post, **when** an authorized moderator resolves it on either side, **then** both review queues show it resolved.
2. **Given** a moderator authorized for the shared topic, **when** they close it or delete and recover a mirrored post, **then** both copies reflect the resulting state.
3. **Given** an account without authority for the shared topic, **when** it attempts a moderator action, **then** neither copy changes.

### User Story 5 - Pause or end sharing (Priority: P1)

Bridge managers can pause a bridge and either site admin can end the partnership while keeping existing copies.

**Why this priority**: Both communities must retain control of ongoing sharing.

**Independent Test**: Pause and resume a bridge, then remove the link with content waiting to be delivered.

**Acceptance Scenarios**

1. **Given** a paused bridge, **when** members post, **then** neither side applies changes during the pause. On resumption, eligible changes aged seven days or less catch up.
2. **Given** an active link, **when** either admin removes it, **then** the removing site immediately stops accepting and sending shared content, including queued work. The partner stops when informed and both sites retain copies with a dated sharing-ended notice.

### User Story 6 - Diagnose delivery and maintain the link (Priority: P2)

Admins can inspect link health and rotate credentials without interrupting healthy sharing.

**Why this priority**: Admins need to distinguish a quiet bridge from a failing one and maintain credentials.

**Independent Test**: Induce a delivery failure and rotate a credential on an active link.

**Acceptance Scenarios**

1. **Given** successful and failed deliveries, **when** an admin views link activity, **then** they see daily counts by direction, errors and median delivery latency.
2. **Given** a rotated credential, **when** an otherwise eligible delivery arrives using the previous credential, **then** it is accepted before the 24-hour overlap ends and rejected afterward.

### Edge Cases

- Unapproved or disabled links, paused and removed bridges, and activity in the unagreed direction leave destination content unchanged.
- Repeated delivery, overlapping backfill and live activity, and moves between bridge trees never create duplicate topics or posts or assign a second bridge.
- If a reply's parent is missing, retry up to ten times at 30-second intervals. Surface unresolved failures in activity. Retry temporary delivery failures for up to seven days with increasing delays from one minute to six hours. A confirmed removal ends retries for that bridge.
- Concurrent updates must converge on both sites, including simultaneous replies and competing flag resolutions. The first accepted flag resolution takes effect.
- Attachment failures preserve the original reference and appear in activity. Attachments whose sources remain unavailable may be inaccessible.
- An offline partner may learn about removal later. The removing site rejects incoming content and stops outgoing content as soon as removal takes effect locally.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Community Links MUST ship bundled and disabled by default. Only site admins may enable and configure it. Enabling requires category group moderation and prompts the admin to enable that prerequisite if needed.
- **FR-002** — Only site admins may invite, accept, remove or rotate a link. The site MUST enforce a configurable limit of ten pending or active links by default. Invitations MUST be partner-specific, single-use and expire after seven days. The confirmation preview MUST show the inviter's title, logo and base URL. Established credentials MUST remain confidential.
- **FR-003** — The admin link list MUST show partner title, base URL, pending/active/removed status, bridge count and last successful delivery in each direction. Rotation MUST allow a 24-hour overlap for the previous credential on an active link.
- **FR-004** — Site admins and existing category group moderators MUST be able to propose, accept, pause, resume and remove bridges for categories they manage. Partner category discovery MUST disclose only categories offered for sharing and their names. A bridge starts only after both sides approve the category pairing and direction. The proposer chooses two-way by default, send only or receive only.
- **FR-005** — A bridge MUST cover eligible descendants, including those created later, and create matching destination subcategories on first use with appropriate local access. On acceptance it MUST backfill the most recent eligible topics by last activity, with all eligible posts, in each approved direction. The per-sending-site default is 30 topics and zero disables backfill.
- **FR-006** — A topic MUST belong to at most one bridge and retain its original cross-site identity across moves. Moves within the tree MUST update the corresponding location. When the topic moves outside the tree, its counterpart remains at its last permitted location and the existing conversation can continue within the approved sharing scope. Moving it back restores category alignment.
- **FR-007** — Active bridges MUST mirror new topics, replies, title and post edits, tags, category changes, close/reopen, pin/unpin, list/unlist, archive/unarchive, and deletion and recovery of shared posts and topics. PMs, chat, whispers, hidden and small-action posts MUST be excluded. If a previously shared post becomes hidden, its counterpart MUST stop displaying the content without transferring the hidden content.
- **FR-008** — Each site MUST apply its own viewing permissions and render shared material locally from post text, including local link previews. Eligible content MUST appear in normal lists, search, digests and notifications. For authenticated, authorized deliveries, the receiver MUST skip duplicate origin-side posting restrictions such as trust limits, rate limits, approval, slow mode, minimum length and new-user link limits.
- **FR-009** — Shared changes MUST come from an authenticated active partner and an authorized bridge and direction. Repeated deliveries MUST be recognized for 30 days and MUST never duplicate visible content. Replies MUST attach to the existing counterpart of their origin topic and parent post. Changes MUST preserve per-topic causal order and converge on the same visible order on both sides.
- **FR-010** — The receiver MUST represent each unmatched remote author with one non-login, email-less shadow account per link and partner author. Its username uses the partner username and a dot-separated link handle, with a unique suffix if needed. It displays the partner name and avatar, and its profile card identifies the home community and links to the original profile.
- **FR-011** — When the receiver has independently verified that the partner identity and one active local account share the same primary email, mirrored posts MUST use the existing account and its normal notifications, badges and stats. Raw email addresses MUST stay local. An unverified or ambiguous match uses the shadow account. Mirrored posts MUST identify the sending community with a “via [community]” badge.
- **FR-012** — A bridge MUST maintain a staff-visible, ownerless partner moderator group named from the category slug with the suffix `-partner-mods`. Partner access MUST be based on verified, current authority for the bridge, removed when that authority ends, and limited to normal category moderation on shared content. Identity matching alone confers no moderation authority. Partner moderators use their home accounts to moderate across the bridge.
- **FR-013** — Authorized moderation actions and flag lifecycle updates MUST stay aligned on both sides for shared content, including on one-way bridges. Flags MUST appear in both review queues and a resolution on either side MUST resolve the same flag on both. Moderation synchronization MUST preserve the approved content-sharing direction and disclose only information necessary to handle the shared item.
- **FR-014** — Eligible images and attachments MUST be locally re-hosted and referenced under destination access controls, including secure uploads. The admin-configurable size limit defaults to 25 MB and is capped at 100 MB. Failures MUST preserve the original reference and appear in delivery activity. Subsequent authorized edits may carry previously imported attachments.
- **FR-015** — Sites MUST support reachable private-network partners and upload storage through explicit link-scoped local administrator authorization. A download MUST stay within both the partner's advertised media sources and the receiver's approved destinations throughout the request, including redirects. Daily partner metadata refresh MUST surface changed destinations for review before expanding network access. Partner advertising alone MUST confer no access to internal services.
- **FR-016** — Pausing MUST stop sending and applying shared changes and retain eligible work on the sender for up to seven days. Removing a bridge MUST end sharing and retain existing local copies. Removing a link MUST remove all its bridges, stop queued and new content locally, notify the partner with authenticated removal information and show the partner name and end date on retained conversations. Remote authors lose access through the bridge. The receiving partner MUST stop sharing on receipt and use the recorded removal time in its notice.
- **FR-017** — The system MUST audit invitations, acceptances, removals, rotation and bridge proposals, acceptances, pauses and removals. Admin activity MUST show per-link daily inbound and outbound counts, failures with the latest error and median delivery latency. Reporting MUST cover active linked sites, bridges per link, mirrored posts per week, matched versus shadow authorship and time to first reply compared with local non-bridged topics.

### Key Entities *(include if feature involves data)*

- **Invitation and link** — The proposed or established partnership between two Discourse sites, with lifecycle state, partner identity and contact details.
- **Bridge** — A pairing of categories, its agreed direction, state, descendant coverage and moderator authority.
- **Shared topic and post** — The local and partner copies of content with stable origin identity and reply relationships.
- **Remote author** — A partner identity represented by a local shadow or verified existing account.
- **Delivery** — A shared change with origin, direction, timing, outcome and retry history.
- **Mirrored attachment and flag** — A locally accessible media copy or a shared moderation item associated with a mirrored post.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — With healthy partners and up to 20 incoming changes per second per site, at least 95% of eligible live content and moderation changes are visible on the other site within 10 seconds.
- **SC-002** — In acceptance testing, both copies converge on the same eligible conversation and moderation state in every tested two-way scenario, including retries, moves and concurrent replies.
- **SC-003** — Every supported attachment that imports successfully remains available to authorized destination readers when the partner is offline.
- **SC-004** — At least 90% of beta category managers can independently propose or accept a bridge for a category they moderate after admins establish the link.
- **SC-005** — By GA + 90 days, at least 150 sites have an active link, at least 30% of replies in Northwind's bridged categories come from the other site and cross-post support tickets fall 50% against the 90 days preceding GA.

## Assumptions

- G5 and the sharing-ended flow take precedence over the conflicting 72-hour grace window in §11. Queued content is stopped at local removal. An unreachable partner observes the cutoff when the removal notice arrives.
- Backfill includes open and closed eligible topics, ordered by last activity with a stable tie-break. Badge styling and short names follow the product default for v1. Shadow usernames use the dot form. Category lists omit partner-side topic counts in v1.
- Managers explicitly approve the audiences on both sides, including any intended private-to-public sharing. Descendants inherit sharing only within those approvals. Moving tracked content to a category outside the approved audience suspends affected sharing until authorized again. Where eligible bridges overlap, an existing assignment wins and the most specific eligible bridge wins for a new topic.
- Email fingerprints alone do not establish account ownership. Existing accounts require independently verified matching evidence and partner moderator authority is independently verified, scoped to the bridge and revoked on removal. These constraints preserve the identity and moderation outcomes without treating a post's author details as permission grants.
- Private deployments require reachable site or VPN routes and locally approved partner destinations. Redirects must stay within approved destinations, including for deployments that explicitly permit internal HTTP.
- One-way direction governs member content. Shared moderation and review state may travel in both directions within the approved scope. Ordinary destination-only replies remain local.
- The v1 scope is pairwise Discourse category sharing. Whole-site sharing, account merging, non-Discourse federation, tag bridges, multi-site relay, likes, reactions, poll votes and solved status are outside v1.
- The PRD schedules beta for 8 February 2027 with Northwind, OpenGrid and Castell, and GA for 22 March 2027 with Business and Enterprise availability and self-hosted availability in 3.7. The latency and category-manager completion thresholds are acceptance targets inferred from the PRD.
