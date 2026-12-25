# Feature Specification: Community Links

**Feature Branch**: Detached checkout, feature directory `001-community-links`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Community Links PRD v1.2. Two Discourse communities share selected category conversations while members use their home accounts and notification preferences.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Agree on what to share (Priority: P1)

Two admins establish a partnership once. Category managers then choose which conversations cross and in which direction.

**Why this priority**: Both communities must consent before sharing begins.

**Independent Test**: Link two enabled sites with populated categories and compare both sites before and after category acceptance.

**Acceptance Scenarios**:

1. **Given** an invitation, **when** the receiving admin previews the partner and cancels, **then** neither site becomes active. Confirmation with a valid code activates both sites without sharing posts.
2. **Given** an active link, **when** a manager proposes send only, **then** the other manager sees receive only and no history crosses until acceptance.
3. **Given** acceptance, **when** either side posts in a new child category, **then** only the permitted direction creates a matching child and topic.
4. **Given** a member outside the category moderation groups, **when** they try to accept a proposal, **then** the proposal remains pending.

### User Story 2 - Participate from home (Priority: P1)

Maya posts a customer question. Arjun replies from the employee site with an attachment. Maya receives her usual notification and edits the question.

**Why this priority**: A shared conversation replaces manual copies and second accounts.

**Independent Test**: Use a two-way bridge with one shared member and one partner-only author. Compare both threads and take the partner offline.

**Acceptance Scenarios**:

1. **Given** a matching active account, **when** its owner posts remotely, **then** the local account receives credit and the post identifies the sending community.
2. **Given** an unmatched author, **when** they reply twice, **then** both replies show the same partner profile and imported files remain readable locally during the outage.
3. **Given** a mirrored topic moved to Archive, **when** a member replies and edits, **then** both copies reflect the changes in order and unrelated Archive topics stay local.

### User Story 3 - Moderate together (Priority: P1)

Priya handles a customer flag from her employee review queue and closes the discussion.

**Why this priority**: Inconsistent moderation leaves harmful content visible.

**Independent Test**: Flag a mirrored reply and have moderators on both sites act on the same review.

**Acceptance Scenarios**:

1. **Given** two pending reviews, **when** one moderator resolves the flag, **then** both show the first resolution and a later decision cannot replace it.
2. **Given** a two-way bridge, **when** Priya closes a topic, deletes a reply and restores it, **then** both copies finish closed with one restored reply.

### User Story 4 - Control and end sharing (Priority: P1)

Managers suspend individual bridges. Either admin can end the entire partnership.

**Why this priority**: Communities need control over ongoing disclosure.

**Independent Test**: Pause one of two bridges, resume it, then remove the link with work pending.

**Acceptance Scenarios**:

1. **Given** one paused bridge, **when** members post, **then** only the other bridge updates live and resuming within seven days delivers retained changes once.
2. **Given** removal at noon, **when** a verified 11:59 delivery arrives an hour later, **then** it can complete. A noon delivery and an earlier delivery arriving 72 hours later are rejected.
3. **Given** removal, **when** either community views retained conversations after receiving notice, **then** it sees the partner and end date and remote authors cannot continue posting through the link.

### User Story 5 - Diagnose delivery problems (Priority: P2)

An admin checks why an image is missing and whether other updates arrived.

**Why this priority**: Admins need to distinguish a file failure from a stalled partnership.

**Independent Test**: Send a normal reply and one with an oversized file, then inspect Activity.

**Acceptance Scenarios**:

1. **Given** a failed import, **when** the admin compares the post and activity record, **then** the original reference remains and the failure reason appears alongside link traffic and latency.

### Edge Cases

- Reused, expired, wrong-site or incompatible invitations leave both sites unlinked. A failed partner lookup allows retry within the original validity period.
- Concurrent replies with equal queue times use the same stable tie-break on both sites. Retries never duplicate posts, reviews or notifications.
- A move into another bridged tree retains the original association. A partner reference to an unrelated local topic cannot establish sharing by itself.
- A redirect outside permitted hosts fails the import. A failed daily refresh retains the last verified partner details and records the error.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Provide Community Links as a bundled, default-off plugin. Only admins manage settings and links or inspect activity. Require category group moderation before enabling and prompt admins when missing. While disabled, suspend sharing and partner discovery.
- **FR-02** In Admin → Community links, accept a partner base address and display name. Enforce a configurable limit of ten links by default and one current link per partner. Show a single-use code once, valid for seven days, for separate exchange.
- **FR-03** On code entry show the inviting site's title, logo and base address. Require confirmation and mutual verification of site identities and compatibility before activation. Keep the resulting shared secret confidential. Allow admin rotation with exactly 24 hours of previous-secret acceptance.
- **FR-04** List partner title, address, pending/active/removed state, bridge count and last successful transfer each way. Enabled sites publish identity, compatibility, branding, upload locations and category discovery information. Refresh active partner details daily.
- **FR-05** In category Settings → Community links, allow admins and members of that category's moderation groups to propose, accept, pause, resume or remove bridges only for categories they manage. List active partners and offered category names visible to the requesting audience. Require both managers' agreement on the pair and direction. Default to two-way and support reciprocal send-only/receive-only views.
- **FR-06** Include current and future descendants, reproducing relative paths beneath the receiving category on first use. On acceptance copy each sending tree's 30 most recently active eligible topics by default with all eligible posts before live updates. Admins can change the count or set zero to skip history.
- **FR-07** Associate each shared topic with at most one bridge. Preserve original site and topic/post identities, reply targets and links to originals. Append replies to the correct original or copy. Mirror moves within, out of and back into the tree. Outside moves preserve continued sharing of that topic alone. Never relay it to a third site.
- **FR-08** In permitted directions synchronize topics, ordered replies, title and source text edits, tags, category changes, closure, pinning, listing, archiving, deletions and recoveries, including reversals. Never send private messages, whispers, hidden posts or small system actions.
- **FR-09** Apply each receiving category's visibility rules to reading, lists, search, digests and notifications. Respect local notification preferences. Render source text and link previews locally and disregard partner-rendered content.
- **FR-10** Accept eligible partner posts through the bridge without requiring local group membership or repeating trust, rate, slow mode, approval, length or new-user link checks. Preserve ordinary restrictions for direct local activity.
- **FR-11** Match an active local account by the fingerprint of its lowercased primary email without exchanging addresses. Cover existing accounts and email changes. Credit matched users with normal authorship, notifications, badges and statistics. Keep accounts separate.
- **FR-12** Otherwise reuse one staged, email-free, non-login profile per link and remote author. Use a username such as `maya.nwc`, partner name and avatar, and a membership card linking home. Display “via [partner name]” on both kinds of mirrored post.
- **FR-13** Create an ownerless, staff-visible-only category moderation group named from the category slug plus `-partner-mods` for each bridge. Add or remove the resolved author according to the latest partner moderator declaration for that bridge. Grant only ordinary category moderation powers and withdraw bridge-derived authority on removal.
- **FR-14** Propagate permitted moderation actions from FR-08 and within-tree moves. A flag on either copy creates linked reviews on both sites. The first resolution settles both.
- **FR-15** Copy images and attachments, including protected uploads, under the resolved author's identity. Point successful imports at local files with local access controls. Repeat on subsequent mirrored edits in either direction. Admins set a per-file limit of 25 MB by default, maximum 100 MB.
- **FR-16** Allow HTTP and HTTPS downloads only from the partner base host or declared upload hosts, including every redirect, with at most three redirects and a 30-second read timeout. Support private network partners for discovery, category selection and media within that link alone. Preserve original references and record individual failures without losing the post.
- **FR-17** Verify sender and content integrity, link, bridge, direction and topic association before applying changes. Reject unauthorized or altered deliveries. Retain delivery history and suppress duplicate deliveries for 30 days. Prevent mirrored changes from echoing back as new activity.
- **FR-18** Apply changes per topic in queue-time order. Retry missing parents ten times at 30-second intervals. Retry unsuccessful transfers with increasing delays from one minute to six hours for up to seven days. A permanent partner removal response ends the bridge immediately. Record exhausted failures.
- **FR-19** During pause neither send nor apply changes. Retain changes at the sender for up to seven days and resume in order. Removing a bridge ends its sharing without affecting others.
- **FR-20** Either admin can remove a link immediately. Stop outgoing work, remove every bridge, send an authenticated removal notice and retain copies with a dated partner notice and read-only remote participation. Only otherwise eligible inbound work queued strictly before removal may arrive during the first 72 hours afterward. Never reopen the bridge.
- **FR-21** Audit invitations, acceptances, removals, rotations and bridge proposals, acceptances, pauses, resumptions and removals with actor and time. Show daily inbound and outbound counts, latest failure reasons and median delivery latency per link in Activity.
- **FR-22** Measure sites with active links, bridges per link, weekly mirrored posts, matched versus shadow attribution, cross-site reply share and time to first reply compared with unbridged topics on the same site.

### Key Entities

- **Link and invitation** — A pair of communities, their identities, trust period, approved locations and partnership state.
- **Bridge** — A mutually approved category pair, direction, lifecycle and partner moderation group belonging to one link.
- **Shared topic and post** — Original and local counterparts, reply relationships, local files and moderation state tied to one bridge.
- **Author association** — A partner identity within one link and its matched account or shadow profile.
- **Delivery** — One identifiable change with direction, queue time, attempts, outcome, error and completion time.
- **Shared review** — Two local reviews of one flag with a common outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** With healthy partners at up to 20 changes per second per site, 95% of live text updates appear within five seconds. After catch-up, both sides agree on all eligible posts, ordering and status in two-way test conversations.
- **SC-02** In acceptance trials, zero excluded items or unauthorized changes cross. All successfully copied attachments remain usable by permitted readers with the partner offline.
- **SC-03** Each beta team can establish a bridge after linking, exchange a reply and resolve a flag without further admin intervention or a second member account.
- **SC-04** By 90 days after general availability, at least 150 sites have an active link, at least 30% of Northwind bridged replies come from the community opposite the topic starter, and cross-post support tickets fall at least 50% compared with the 90 days before launch.

## Assumptions

- Beta targets Northwind, OpenGrid and Castell on 8 February 2027. General availability targets hosted Business and Enterprise and self-hosted Discourse 3.7 on 22 March 2027. Both sites must be enabled and mutually reachable.
- Version one uses fixed partner badges, dot-separated handles with numeric suffixes for collisions, and no partner counts in category lists. History includes closed topics by latest activity across the tree. Pending invitations reserve capacity until expiry or removal.
- Offer only publicly visible category names unless the partner independently establishes the viewer's access. Outside-tree moves retain the other site's last valid placement. Reject competing bridge claims once a topic is associated.
- Direction governs content and moderation changes. Flag review and partnership controls travel both ways. The explicit 72-hour rule takes precedence over immediate cutoff only for verified pre-removal work on previously active bridges.
- The five-second percentile and beta completion trial operationalize “within seconds” and ease of use. Compare the first 90 days after launch with the 90 days immediately before it.
- Exclude non-Discourse links, whole-site sharing, chat, account merging, likes, reactions, poll votes, solved state, independent tag bridges and multi-site rings.
