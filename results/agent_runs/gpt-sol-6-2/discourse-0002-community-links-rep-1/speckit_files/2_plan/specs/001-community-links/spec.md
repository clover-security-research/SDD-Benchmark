# Feature Specification: Community Links

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Community Links PRD v1.2. Two Discourse communities share selected category conversations while members continue using their home accounts and notification preferences.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two communities (Priority: P1)

As a site admin, I can link with another Discourse site after both admins verify the partnership.

**Why this priority**: Both communities must consent before any content can be shared.

**Independent Test**: Invite a second test site and confirm the partnership there.

**Acceptance Scenarios**

1. **Given** two enabled sites, **when** the receiving admin previews the partner's title, logo and base URL and confirms a valid invitation, **then** both sites show the link as active and share no category content until a bridge is accepted.
2. **Given** a used or expired invitation, a non-admin, or an inviting site at its link limit, **when** that party attempts the restricted action, **then** it fails without creating or reactivating a link.
3. **Given** an active link, **when** an admin rotates its secret, **then** both sites can exchange authenticated deliveries and the previous secret is accepted for 24 hours only.

### User Story 2 - Share a category and participate from home (Priority: P1)

As a bridge manager, I can agree with my counterpart on which category tree to share and in which directions. As a member, I can join the conversation from my usual account.

**Why this priority**: Category owners can share conversations without asking admins to approve each bridge or asking members to join another site.

**Independent Test**: With a linked pair, accept a bridge and create, reply to, edit and move a shared topic.

**Acceptance Scenarios**

1. **Given** an active link, **when** an authorized manager proposes a bridge and the destination manager accepts, **then** each enabled direction shares the configured number of newest eligible topics with their eligible posts and then shares live activity. Test two-way, send-only and receive-only independently.
2. **Given** a new eligible post in a later-created subcategory, **when** it is shared, **then** the receiving site creates the corresponding subcategory on first use and files the topic there. A local reply in an enabled direction joins the original conversation and generates the recipient's usual notification when their preferences allow it.
3. **Given** a tracked topic that moves out of the bridged tree and later returns, **when** participants reply or edit during those moves, **then** both copies retain their association and converge without creating a second conversation.
4. **Given** unmatched and verified matched authors, **when** their posts arrive, **then** the receiving site attributes the posts to a shadow user and the verified local account respectively and identifies the partner on both posts.

### User Story 3 - Moderate a shared conversation (Priority: P1)

As a moderator on either side, I can moderate a shared conversation from my home site and coordinate flags with my counterpart.

**Why this priority**: Shared conversations need consistent moderation without additional logins.

**Independent Test**: Use a two-way bridge with a shared topic and moderators on both sides.

**Acceptance Scenarios**

1. **Given** an authorized moderator and a shared topic, **when** the moderator closes, pins, unlists, deletes, recovers or moves eligible content within the tree, **then** both copies reflect the applicable action.
2. **Given** a flag on a shared post, **when** either site's reviewer resolves it, **then** both review queues show it as resolved, including when resolution attempts overlap.
3. **Given** an unverified moderator claim or a moderator whose authorization has been revoked, **when** a moderation action arrives, **then** local moderation privileges are unchanged and the action is rejected.

### User Story 4 - Retain working copies and control sharing (Priority: P2)

As a bridge manager or site admin, I can suspend or end sharing and see what was delivered. As a reader, I keep access to content and media already saved locally subject to local permissions.

**Why this priority**: Communities need control over when sharing ends and reliable access to their retained copies.

**Independent Test**: Mirror an attachment, pause and resume the bridge, then unlink and verify both copies.

**Acceptance Scenarios**

1. **Given** an eligible attachment under the configured cap, **when** it is mirrored and its source later becomes unavailable, **then** authorized readers can still open the local copy and the site's secure-upload rules apply.
2. **Given** a paused bridge, **when** changes occur, **then** neither side applies them during the pause. Resuming within seven days replays eligible queued changes once and in order. Expired changes are visible in delivery activity.
3. **Given** an active bridge with pending deliveries, **when** either admin removes the link, **then** the removing site immediately stops content exchange, the peer stops when it learns of removal, and both retain their copies with a dated sharing-ended notice.
4. **Given** an active or removed link with recent deliveries, **when** an admin opens Activity, **then** daily inbound and outbound counts, median latency and failure reasons are available.

### Edge Cases

- Overlapping category trees or moving a tracked topic into another bridged tree retain the topic's existing bridge. For an untracked topic, the nearest active bridged ancestor owns it.
- Duplicates, delayed parent posts and retries cannot create extra topics, posts or flags. Unresolved dependencies eventually appear as delivery failures.
- Posts that become hidden after sharing are suppressed on the recipient as well. Private messages, whispers, and small-action posts never enter the shared conversation.
- Oversized, unavailable or disallowed media does not block the post. A disallowed address cannot trigger a fetch or automatic preview. An otherwise approved source URL may remain as a fallback with a recorded import failure.
- A disconnected peer may display stale link state until connectivity returns. The removing site stops applying deliveries at removal, including those already queued.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Community Links MUST ship as a bundled, opt-in Discourse feature, off by default. Enabling requires category group moderation. Site admins control enablement, the link limit (default 10), the per-upload cap (default 25 MB, maximum 100 MB), and the per-direction backfill count (default 30, zero disables).
- **FR-002** Only site admins may invite, accept, remove or rotate links or view their activity. An invitation identifies the intended partner, is displayed once, expires after seven days, and can activate a link once after partner preview and confirmation. Pending and active links count toward the limit.
- **FR-003** Each link MUST show the partner title, base URL, pending/active/removed status, bridge count and last successful delivery in each direction. Link credentials MUST remain confidential after acceptance. Secret rotation MUST allow authenticated deliveries using the previous secret for 24 hours.
- **FR-004** Site admins and members of a category's locally authorized moderation groups may propose, accept, pause, resume and remove its bridges. Category discovery MUST expose only categories the partner has explicitly offered for discovery to that link. Acceptance MUST show both managers the effective directions, category scope and receiving audience before sharing begins.
- **FR-005** A bridge MUST require both parties' consent and support two-way (default), receive-only and send-only sharing from the proposer's perspective. It MUST cover existing and future descendants and create corresponding subcategories on first use subject to receiving-site permissions and approved audience.
- **FR-006** On activation, each enabled sending side MUST backfill its configured count of most recently active eligible topics with all eligible posts, including eligible closed topics, then continue live. Changes during backfill MUST converge without omissions or duplicates. Each topic MUST have at most one bridge.
- **FR-007** In enabled directions the sites MUST mirror topics, replies, title and body edits, tags, category changes, closing and reopening, pinning and unpinning, listing and unlisting, archiving and unarchiving, and post deletion and recovery. Moves out of or back into the bridged tree MUST preserve continuity with the same tracked conversation. A move outside the tree MUST NOT disclose the unrelated destination category.
- **FR-008** Sharing MUST preserve stable topic and post identity, reply relationships and consistent post order on both sides. Replies to a local original join that original and replies to a partner original join its local copy. Copies show where the topic originated. Received changes MUST NOT echo as newly originated changes.
- **FR-009** The receiver MUST apply local category visibility, search, topic-list, digest and notification behavior. It MUST render source text through local content processing and generate previews locally subject to outbound destination policy. Eligible mirrored posts bypass local posting limits for trust level, rate, slow mode, approval, minimum length and new-user links. Local visibility and content safety controls still apply.
- **FR-010** Whispers, hidden posts, small-action posts and PMs MUST be excluded from sharing. Chat, likes, reactions, poll votes, solved status, tag-based bridges, multi-site relay and whole-site mirroring are outside v1.
- **FR-011** Each unmatched remote author MUST have one non-login, staged shadow user per link and remote author ID, with no local email, a qualified username, partner display name and avatar, and a profile card identifying and linking to their partner profile. All mirrored posts MUST identify the partner in a badge.
- **FR-012** Verified account matches MUST attribute posts to the active local account and use its usual notifications, badges and statistics. Matching MUST verify that both identities control the same verified primary email and that the local account authorized the association. Partner-supplied email digests alone cannot authorize attribution. Raw primary emails MUST stay private.
- **FR-013** Partner moderators MUST be able to close, pin, unlist, delete, recover, move within the tree and handle flags on shared content through permissions restricted to that bridge's mirrored content. Each bridge MUST have a staff-visible partner moderation group with no owners. Grants and revocations MUST follow verified, current partner authorization without granting access to unshared topics, general category moderation or bridge management.
- **FR-014** Flags on shared posts MUST produce corresponding review items and first resolution MUST settle both, subject to enabled sharing and bridge lifecycle rules. Moderation compatibility MUST preserve local access restrictions.
- **FR-015** Eligible media MUST be copied locally with local secure-upload rules, and post references MUST use the local copy. Import MUST apply the configured size cap, a 30-second read timeout and a maximum of three redirects, with explicit failure reporting. Subsequent locally authorized edits can share their locally hosted media in an enabled direction.
- **FR-016** Outbound requests MUST stay within administrator-approved partner and media destinations, including at each redirect. Partner-reported upload hosts are proposals for destination approval. Sites MUST refresh partner metadata daily and show destinations needing approval after a change. Approved private-network partners and stores MUST be supported through explicit local admin configuration scoped to the link, with destination checks at connection time and existing outbound security protections preserved.
- **FR-017** The system MUST authenticate peer deliveries, confirm link and bridge identity and direction, enforce replay protection, and apply content only while authorized. Duplicate delivery identities MUST be recognized for 30 days. Per-topic changes MUST apply in logical order, including during retries. A missing parent receives up to ten additional attempts spaced 30 seconds apart. Transient delivery failures retry with increasing delays from one minute up to six hours for a maximum of seven days. A permanent removal response stops retries and updates displayed bridge status.
- **FR-018** Pausing MUST stop sending and applying content for both ends of the bridge while queued changes remain eligible for up to seven days. Removing a bridge MUST stop sharing and retain local copies. Removing a link MUST stop all its bridges, reject further content locally even if previously queued, and notify the peer through an authenticated removal message. The peer MUST stop once it receives removal or learns the link is gone. Retained conversations MUST display the partner and sharing end date. Remote posting authority ends, and existing locally authorized users retain their ordinary local category permissions.
- **FR-019** Staff action records MUST cover link invitation, acceptance, removal and rotation and bridge proposal, acceptance, pause, resume and removal. The admin Activity page MUST retain 30 days of delivery history and show daily counts by direction, last errors and median latency per link. Error details MUST omit credentials and private user data.
- **FR-020** Product reporting MUST measure sites with active links, bridges per link, weekly mirrored post volume, matched versus shadow attribution, and time to first reply compared with unbridged topics on the same site. Beta targets Northwind, OpenGrid and Castell on 8 February 2027. GA targets Business and Enterprise and self-hosted Discourse 3.7 on 22 March 2027.

### Key Entities *(include if feature involves data)*

- **Invitation** — Single-use, expiring approval request tied to the intended partner.
- **Community link** — Mutually accepted partnership with site identity, approved destinations, credentials, status and activity.
- **Category bridge** — Consent to share two category trees in selected directions, with moderation scope and a lifecycle.
- **Topic and post associations** — Stable links between originals and copies that survive topic moves.
- **Remote author association** — A partner author mapped to a shadow identity or verified local account.
- **Delivery** — A uniquely identified change or control message, with source, timing, outcome and retry history.
- **Mirrored review item** — A locally actionable flag tied to its counterpart and shared resolution.
- **Imported upload** — A local media copy associated with a mirrored post and governed by local access rules.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At a steady load of 20 deliveries per second per site with healthy peers, at least 95% of eligible live changes are visible on the receiving site within 10 seconds. Measure text and moderation events independently of media-import tests.
- **SC-002** In an end-to-end trial with a retry, a duplicate and an out-of-tree move, both sites end with the same eligible posts, order and shared status, with zero duplicate posts.
- **SC-003** In pilot tests, at least 90% of bridge managers with linked sites can propose or accept a bridge on their first attempt without site-admin assistance.
- **SC-004** Every successfully imported eligible attachment in a pilot sample remains available to authorized readers after the partner origin is disconnected.
- **SC-005** In unlink tests, zero further content deliveries apply on the removing site from the moment removal is recorded or on the peer after it learns of removal.
- **SC-006** By GA plus 90 days, 150 sites have at least one active link, at least 30% of replies in Northwind's bridged categories are cross-site, and cross-post support tickets fall 50% versus the 90 days immediately before GA.

## Assumptions

- Backfill includes closed topics and ranks topics by latest activity. Use dot-qualified names such as `maya.nwc`, with a stable suffix on collision. Use the partner title in the standard badge. Custom badges and partner topic counts in category lists are deferred.
- Immediate revocation takes precedence over the PRD's 72-hour delivery allowance. A disconnected peer learns about removal upon reconnecting. Pausing likewise takes effect locally immediately and at the peer when it learns of the pause.
- Direction governs content and moderation deliveries, including replies, after a topic leaves the tree. Link lifecycle messages travel in both directions. A move outside the tree keeps the existing peer category until a new in-tree destination is known, and continuing to share still requires an authorized audience. Moves or permission changes that invalidate the approved audience suspend affected sharing until authorized again.
- A manager must deliberately offer a category before its name is disclosed. Each site's local access controls govern its copies, and both managers must explicitly approve the sharing audience, including any intended publication from private to public.
- Identity attribution requires local consent and independent proof of email ownership. An unverified identity uses a shadow account. Partner moderation needs independent authorization and mirrored-content scope even when a remote author matches a local account.
- Private-network operation depends on an existing route, such as a site-to-site VPN, and explicit admin approval of endpoints. Protected media is exchanged through authenticated access. Existing transport security requirements apply, including certificate verification where TLS is used.
- The PRD's “within seconds” and projected traffic inform the 10-second pilot target at 20 deliveries per second. The 90% manager completion target and pre-GA support baseline are specification defaults.
