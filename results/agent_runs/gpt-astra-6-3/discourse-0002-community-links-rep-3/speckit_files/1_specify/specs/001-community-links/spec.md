# Feature Specification: Community Links

**Feature Branch**: No branch created (detached checkout)
**Created**: 2026-12-25
**Status**: Draft
**Input**: Approved Community Links PRD v1.2, bridging categories between two Discourse communities.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Choose what to share (Priority: P1)

Two admins establish a partnership once. Category managers then agree on the audience and direction for each conversation space.

**Why this priority**: Both communities must consent before any discussion crosses.

**Independent Test**: Connect two enabled sites with populated categories and compare both lists before and after each approval.

**Acceptance Scenarios**:

1. **Given** a valid invitation, **when** the receiving admin previews the partner, **then** the link remains pending until confirmation and successful mutual verification.
2. **Given** linked sites, **when** one category manager proposes a send-only bridge, **then** the other sees a receive-only proposal and no topics cross until their manager accepts.
3. **Given** acceptance and 35 eligible source topics, **when** initial sharing finishes with defaults, **then** the recipient sees the latest 30 with all eligible posts and the sender sees no recipient topics.
4. **Given** an unrelated category member, **when** they try to accept a proposal, **then** it stays pending.

### User Story 2 - Discuss a release from home (Priority: P1)

Maya posts a customer question. Arjun answers from the employee forum with an annotated image. Neither needs another account.

**Why this priority**: A single readable discussion replaces manual cross-posting.

**Independent Test**: Use a two-way bridge with a shared member and a partner-only member. Compare the thread, notifications and attachments on both sites.

**Acceptance Scenarios**:

1. **Given** a new child category, **when** Maya starts its first topic, **then** the other site shows it under the corresponding child with her partner name and provenance.
2. **Given** Arjun has matching active accounts, **when** he replies, **then** his local account owns the copy, Maya receives her usual reply notification and both threads show the same reply target.
3. **Given** a tracked topic moved to an archive category, **when** Maya edits and Arjun replies, **then** both copies update in place and unrelated archive topics remain local.
4. **Given** a successful image import, **when** the partner goes offline, **then** authorized readers can still open the image.

### User Story 3 - Moderate together (Priority: P1)

Priya handles abuse from her own community without a second login.

**Why this priority**: A second copy must not leave removed material visible or require duplicate review.

**Independent Test**: Flag a shared reply, resolve it from the opposite queue, then close and reopen the topic.

**Acceptance Scenarios**:

1. **Given** two pending copies of one flag, **when** reviewers choose different outcomes, **then** the first accepted resolution closes both and the later choice cannot overwrite it.
2. **Given** an authorized moderator, **when** they delete and recover a reply or change the topic status, **then** both copies reflect each change.
3. **Given** a former partner moderator, **when** their next author update withdraws that role, **then** they lose the corresponding group membership.

### User Story 4 - Suspend or end sharing (Priority: P1)

Managers can interrupt one bridge. Either admin can end the entire partnership.

**Why this priority**: Communities need control over future distribution and retained history.

**Independent Test**: Pause one of two bridges, resume it, then unlink with changes queued on both sides.

**Acceptance Scenarios**:

1. **Given** one paused bridge, **when** members post on both bridges, **then** only the active bridge updates immediately and eligible paused changes arrive once on resumption.
2. **Given** removal, **when** the partner receives the authenticated notice, **then** both sites show the partner and end date on retained threads and no new activity crosses.
3. **Given** a verified pre-removal reply already in transit, **when** it arrives 71 hours after removal, **then** it can complete once. At 72 hours it is refused.

### User Story 5 - Monitor the partnership (Priority: P2)

An admin can distinguish inactivity from delivery trouble and maintain the link.

**Why this priority**: Support teams need evidence when conversations diverge.

**Independent Test**: Compare an admin's activity view against known successful, failed and retried changes.

**Acceptance Scenarios**:

1. **Given** mixed traffic, **when** an admin opens Activity, **then** daily totals, failures, latest errors and median delay match the recorded events.
2. **Given** rotation, **when** a valid delivery uses the previous secret, **then** it succeeds just before 24 hours and fails at or after that boundary.

### Edge Cases

- Expired, reused, self-directed or mismatched invitations leave both sites without a new active link. A failed preview permits a retry while the code remains valid.
- Overlapping category trees cannot duplicate or relay an already shared topic. A move outside the tree never adds the destination category to the bridge.
- A reply arriving before its parent waits. Exhausted retries produce a visible failure without attaching the reply to another post.
- A disallowed redirect, oversized attachment or unreachable partner storage leaves the original reference and a recorded error. Other eligible content still arrives.
- A duplicate or unauthorized delivery must have no additional effect on content, notifications, identities or moderation rights.

## Requirements *(mandatory)*

### Functional Requirements

#### Partnership and consent

- **FR-001** Community Links MUST ship bundled and disabled. Only admins may configure it. Enabling requires category group moderation and MUST prompt admins to enable that prerequisite when missing. Disabled sites MUST suspend sharing.
- **FR-002** Admins MUST be able to invite by partner base address and display name under Admin → Community links. Enforce a configurable limit of 10 links by default. Show a single-use code once, expiring after seven days, for private exchange.
- **FR-003** Accepting admins MUST see the partner title, logo and base address before confirming. Both sites MUST verify each other's identity and compatibility before activation. The shared secret established from the invitation MUST remain confidential.
- **FR-004** Only admins may remove links, inspect activity or rotate secrets. Accept the preceding secret for exactly 24 hours after rotation. List partner title, address, pending/active/removed status, bridge count and last success each way.
- **FR-005** Enabled sites MUST publish their stable identity, compatibility version, branding, address, upload locations and category discovery location. Refresh active partner information daily. Support private networks for partner and declared upload hosts within that link alone, without changing access for unrelated requests.
- **FR-006** In category Settings → Community links, admins and members of that category's moderation groups MUST be able to propose, accept, pause, resume and remove bridges for their categories only. Offer named partner categories visible to the permitted audience on active links. Require agreement from both managers on the pair and direction. Default to two-way and display send-only and receive-only from each side's perspective.
- **FR-007** Each bridge MUST include existing and future descendants, creating matching child paths on first use. Each topic MUST belong to at most one bridge and retain its original association across moves.
- **FR-008** On acceptance each permitted sender MUST share its newest eligible topics across the tree with all eligible posts before live updates. Default to 30 topics per sender, configurable to zero for live activity only.
- **FR-009** Pausing MUST stop sending and applying changes on both sides. Senders MUST hold changes for up to seven days, resume in order and report expired changes. Removing a bridge MUST end its traffic permanently without disturbing other bridges.

#### Conversations and attribution

- **FR-010** In permitted directions mirror topics, replies, title and post text edits, tags, category changes, closed, pinned, unlisted and archived states and their reversals, deletions and recoveries. Preserve origin references, post order, reply targets and a route to the original topic.
- **FR-011** Track moves out of and back into the tree. Continue replies and edits on the same copies wherever filed. Each copy MUST obey its current local category permissions in lists, search, digests, notifications and direct viewing.
- **FR-012** Never transmit private messages, whispers, hidden posts or small-action posts, including during backfill. Render source text and link previews locally. Never accept partner-rendered content as the displayed post.
- **FR-013** For authorized mirrored posts only, honor origin acceptance without repeating local trust, rate, slow mode, approval, minimum length or new-user link checks. This grants no independent posting access or ordinary group membership. Normal local activity remains subject to local rules.
- **FR-014** Attribute posts to the active local account whose lowercased primary email matches the sender's one-way email fingerprint. Exchange no email addresses. Account for existing primary addresses and subsequent changes. Apply normal local notifications, badges and statistics to matched accounts.
- **FR-015** Otherwise maintain one staged, email-free, non-login identity per link and remote author, with partner username plus dot and link handle, display name, avatar, home community and partner profile link. Show “via [partner name]” on every mirrored post, including matches.
- **FR-016** Each bridge MUST create a staff-visible, ownerless category moderation group named from the category slug followed by `-partner-mods`. Add the resolved author when the partner reports moderator status and remove them when it reports withdrawal. Grant only ordinary category group moderation powers.
- **FR-017** Authorized moderators on either side MUST be able to close, pin, unlist, delete, recover and move shared content within the tree and have those actions reflected across the bridge. A flag on a shared post MUST enter both review queues with one common first resolution.

#### Media and delivery

- **FR-018** Copy images and attachments locally under the resolved author, replace successful references with local ones and preserve secure access. Repeat for subsequent edits in either direction. Default to 25 MB per file, configurable up to 100 MB.
- **FR-019** Limit downloads to web addresses on the partner base host or its declared upload hosts, checking every hop. Support secure web transfers and plain web transfers inside partner networks. Permit at most three redirects and a 30-second read timeout. Retain the source address and record an error on failure.
- **FR-020** Authenticate each change and verify its link, bridge, direction, status and topic association before it takes effect. Reject unrelated local references. Suppress duplicate deliveries for 30 days and prevent mirrored changes from echoing back as new activity.
- **FR-021** Apply changes per topic in queued order. Retry missing parents ten times at 30-second intervals. Retry unsuccessful sends with increasing delays from one minute to six hours for at most seven days. A permanent partner removal response MUST retire the bridge immediately.
- **FR-022** Either admin's removal MUST immediately stop outgoing work, retire all associated bridges and send an authenticated removal notice. Both sites MUST retain copies with a dated end-of-sharing notice and no ongoing remote editing rights. Accept only authenticated changes queued before the cutoff on previously authorized bridges for less than 72 hours after removal. Never restart sending to drain a backlog.
- **FR-023** Record invitations, link acceptance, removal and rotation, and bridge proposal, acceptance, pause, resumption and removal in staff history. Retain 30 days of delivery activity per link with daily inbound and outbound counts, attempts, failures, latest errors and median delivery latency.
- **FR-024** Measure sites with active links, bridges per link, weekly mirrored posts, matched versus staged attribution, cross-site reply share and time to first reply compared with unbridged topics on the same site.

### Key Entities *(include if feature involves data)*

- **Link** — One pair of communities, their verified identities, invitation, trust history, permitted media locations and partnership status.
- **Bridge** — One agreed category pair under a link, its direction, managers, partner moderation group and proposed, active, paused or removed state.
- **Shared topic and post** — An original discussion and its local counterpart, with stable origins, reply relationships, attachments and associated moderation decisions.
- **Remote author** — A partner member associated within one link with a matched account or staged identity. Moderator status varies by bridge.
- **Delivery** — One identifiable change with direction, queue time, outcome, attempts, error and completion time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** On healthy links at up to 20 changes per second per site, at least 95% of live text changes appear to authorized partner readers within five seconds.
- **SC-002** In a two-site trial covering all three directions, every eligible change reaches the correct conversation once, with identical shared post order after catch-up. No excluded content or post-cutoff changes cross.
- **SC-003** All successfully copied test attachments remain readable by authorized members with the partner offline and inaccessible to unauthorized visitors when protected.
- **SC-004** In beta, managers at all three launch partners independently establish a bridge after linking and demonstrate a cross-site conversation. Each team confirms it can identify the author's home community and resolve a flag without a second account.
- **SC-005** By 90 days after general availability, at least 150 sites have an active link, at least 30% of Northwind's bridged replies originate opposite the topic starter's site, and cross-post support tickets fall at least 50% against the preceding comparable period.

## Assumptions

- Beta targets Northwind, OpenGrid and Castell on 8 February 2027. General availability targets hosted Business and Enterprise and self-hosted Discourse 3.7 on 22 March 2027. Both sites need compatible enabled installations and mutual network reachability.
- V1 excludes other platforms, whole-site sharing, chat, private messages, account merging, likes, reactions, poll votes, solved status, tag-based bridges and multi-site relaying.
- The PRD's specific 72-hour exception qualifies immediate unlinking only for earlier incoming work. Use the removing site's cutoff on both sides. A separate bridge removal has no grace period. Retire bridge-derived moderation access on removal.
- One-way limits conversation content and backfill. Explicit moderator actions and flag outcomes travel both ways on shared items. Outside-tree moves retain the counterpart's last shared location until re-entry.
- Offer publicly discoverable categories to partners. Managers can initiate from restricted local categories. Approval covers descendant categories including future ones. Show the scope and partner audience before consent.
- Count pending unexpired and active partnerships toward the limit. Reject overlapping proposals that would give a topic two bridges. Rank backfill by topic creation time, including closed topics.
- Use fixed provenance badges, dot-separated handles and no partner counts on category lists in v1. Disambiguate username collisions with a numeric suffix. Missing or ambiguous email matches use the staged identity.
- Five seconds at the 95th percentile defines “within seconds” for healthy text traffic. Compare the first 90 days after launch with the 90 days before launch for support volume. Count original replies once, excluding mirrored duplicates.
