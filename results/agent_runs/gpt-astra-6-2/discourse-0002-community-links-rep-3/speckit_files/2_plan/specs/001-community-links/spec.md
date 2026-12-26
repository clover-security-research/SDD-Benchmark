# Feature Specification: Community Links

**Feature Branch**: Existing detached checkout

**Created**: 2026-12-25

**Status**: Draft, ready for planning

**Input**: Approved Community Links PRD v1.2. Two Discourse communities can share selected category conversations while members keep using their home accounts.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Choose a neighbour (Priority: P1)

Northwind’s public-site admin invites the employee community. Its admin verifies which community sent the invitation before accepting.

**Why this priority**: Both communities must consent before category owners can share anything.

**Independent Test**: Use two enabled sites with no shared categories. Complete an invitation and inspect both link lists.

**Acceptance Scenarios**:

1. **Given** a pending invitation, **when** the partner admin enters its code, **then** they see the inviting site's title, logo and base URL. Confirmation activates the link on both sides without sharing any topics.
2. **Given** a consumed or expired code, **when** another acceptance is attempted, **then** neither site gains a link.

### User Story 2 - Agree what to share (Priority: P1)

Two category managers pair their release categories and decide which way announcements should travel.

**Why this priority**: Category owners control the audience and can set up sharing without another admin ticket.

**Independent Test**: On an active link, propose a send-only bridge and compare both category trees before and after acceptance.

**Acceptance Scenarios**:

1. **Given** a pending proposal, **when** a manager of an unrelated category opens their settings, **then** they cannot accept it. Sharing starts only after the targeted manager or site admin accepts.
2. **Given** an accepted send-only bridge, **when** either side posts in a new child category, **then** only the sending side's topic crosses, under the matching child on the receiving side.

### User Story 3 - Have one conversation (Priority: P1)

Maya posts a calibration trace on the public community. Arjun reads it and replies from the employee forum. Maya receives the reply where she asked the question.

**Why this priority**: A shared conversation replaces manual cross-posting only if members can follow replies, authors and attachments.

**Independent Test**: On a two-way bridge, exchange a topic, replies and an edit using one author known to both sites and another known only at home.

**Acceptance Scenarios**:

1. **Given** a mirrored topic, **when** Arjun replies to Maya and Maya edits her post, **then** both copies show the same discussion order, reply target and revised text. Maya’s local notification preferences apply.
2. **Given** an imported image and attachment, **when** the partner goes offline, **then** an authorized local reader can still open both.
3. **Given** a tracked topic moved to an archive category, **when** someone replies from either copy, **then** the reply reaches the same conversation and each copy retains its local audience permissions.

### User Story 4 - Moderate across communities (Priority: P1)

Priya moderates a partner category from her home community. Members on both sites see the outcome.

**Why this priority**: A removed post or a closed discussion needs consistent treatment on both sites.

**Independent Test**: With a mirrored topic and partner moderator, flag a post, resolve the flag, close the topic and compare both sites.

**Acceptance Scenarios**:

1. **Given** a flag on a shared post, **when** either review team resolves it first, **then** both queues show it resolved once.
2. **Given** a two-way bridge, **when** Priya closes the topic or deletes and later recovers a post, **then** the corresponding copy reflects each change.

### User Story 5 - Suspend or end sharing (Priority: P1)

A category manager can interrupt sharing temporarily. Either site admin can end the partnership while preserving its history.

**Why this priority**: Each community needs control over when its contributions can leave the site.

**Independent Test**: Pause and resume one of two bridges, then unlink the sites and inspect both discussions and pending work.

**Acceptance Scenarios**:

1. **Given** a paused bridge, **when** new replies arrive locally, **then** neither side sends or applies them until resumption, and the other bridge keeps operating.
2. **Given** an active link, **when** either admin removes it, **then** all its bridges end, each copy shows the partner and end date, and new replies stay local. The limited prior-delivery exception is defined in FR-23.

### User Story 6 - Check a partnership's health (Priority: P2)

An admin investigating a missing attachment can find the failed import and see whether other activity is reaching the partner.

**Why this priority**: Delivery history helps operators distinguish a single broken attachment from a stalled partnership.

**Independent Test**: Record successful and failed deliveries on one link and inspect its activity and staff history.

**Acceptance Scenarios**:

1. **Given** mixed delivery results, **when** the admin opens Activity, **then** they see daily traffic by direction, median latency and the recorded failure reason for the affected link.

### Edge Cases

- A backfill racing with live activity, a retry, or a mirrored edit returning to its origin leaves one topic and one copy of each eligible post. Concurrent changes must settle in the same order on both sites.
- If a reply arrives before its parent, defer it for up to ten retries, 30 seconds apart. Record a failure if the parent is still unavailable. Never attach it to an unrelated post.
- A reference to a local topic or post must belong to the agreed bridge or be independently eligible for first association under its sharing rules. An unrelated local identifier confers no access.
- A rename, move or overlapping category proposal must preserve existing topic associations. Reject proposals that would give a new topic two possible bridges.
- A forbidden redirect, oversized file or unavailable upload leaves the original reference in the text and a diagnostic in Activity. Other eligible content can still arrive.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** — Only site admins may invite, accept, unlink or rotate credentials. Under Admin → Community links, an admin enters a partner base URL and display name and receives a code shown once, usable once for seven days. Both sites verify their partner’s identity during acceptance. Derive a shared credential from the code and never display it. The site link limit defaults to ten.
- **FR-02** — List each partner's title, base URL, pending/active/removed status, bridge count and last successful delivery in each direction.
- **FR-03** — On rotation, accept the new credential immediately and the previous one for 24 hours. Reject unauthenticated or altered deliveries.
- **FR-04** — In category Settings → Community links, a site admin or member of that category's moderation groups may propose or accept a pairing on an active link. Offer eligible partner categories by name, respecting their visibility. Show both endpoints and direction before acceptance. Support two-way by default, send-only and receive-only, interpreted from the proposing side.
- **FR-05** — Include existing and future descendants. Reproduce their relative paths beneath the receiving root on first use. On acceptance backfill the most recent eligible topics in each allowed direction, with all eligible posts. The per-site count defaults to 30 and zero disables it.
- **FR-06** — Either endpoint’s manager may pause, resume or remove its bridge. During pause neither side sends or applies content. Senders retain pending activity for up to seven days. Resume eligible work in order. Removal ends that bridge.
- **FR-07** — Associate a topic with at most one bridge across its lifetime of sharing. Preserve its origin community and identity through retries, moves and replies from either side.
- **FR-08** — Mirror new topics and replies, edits to title and source text, tags, category changes within the tree, closed, pinned, unlisted and archived states, deletion and recovery, and moves out of and back into the tree in allowed directions. Keep tracking the conversation after a move.
- **FR-09** — Exclude private messages, whispers, hidden posts and small-action entries from every sharing path, including backfill.
- **FR-10** — Mirrored posts appear under the resolved author in normal topic lists, search, digests and notifications. Each copy inherits its receiving category's permissions.
- **FR-11** — Accept eligible partner posts without reapplying local trust levels, rate limits, slow mode, approval, minimum length or new-user link limits. The bridge grants posting authority only for eligible mirrored activity.
- **FR-12** — Append replies to the origin topic or its corresponding local copy. Preserve post order, reply targets and stable references to original topics and posts. Provide a link to the original topic.
- **FR-13** — Render the source text and regenerate link previews locally. Disregard partner-rendered content.
- **FR-14** — Maintain one identity per link and remote user ID. An unmatched author gets a staged, email-free account unable to sign in, with partner avatar, display name and a username such as maya.nwc. Its profile card names the home community and links to the home profile.
- **FR-15** — Attribute a mirrored contribution to the corresponding active local user when the partner supplies a matching fingerprint of the lowercased primary email. Cover existing and changed primary addresses without exchanging email addresses. Matched users receive normal notifications, badges and statistics.
- **FR-16** — Identify the sending community on every mirrored post, including posts attributed to a matched local account, with a “via [partner name]” badge.
- **FR-17** — Create a staff-visible, ownerless partner moderator group for each bridge, named from the category slug with the suffix “-partner-mods”. Assign it as a moderation group for that category.
- **FR-18** — For the author identified on a delivery, add the shadow or matched account to that bridge’s group when the partner reports category moderation authority. Remove it when a later delivery withdraws that authority. The group grants the ordinary local category moderation permissions. Remote authors receive no other group memberships through the link.
- **FR-19** — Propagate close, pin, unlist, deletion, recovery and in-tree moves on mirrored content. Share flags on mirrored posts with both review queues and honor the first resolution on both sides.
- **FR-20** — Copy images and attachments locally as the resolved author and replace successful imports with local references accessible under local secure-upload rules. Apply the configurable per-file limit (default 25 MB, maximum 100 MB), a 30-second read timeout and at most three redirects. An edit may return an imported file to its origin for re-hosting.
- **FR-21** — Limit media retrieval, including every redirect destination, to the partner base host and its announced upload hosts. Support HTTP and HTTPS, including private VPN and storage hosts authorized for that link alone. Validate destinations before connecting and retain normal certificate and hostname verification for HTTPS. Discover partner details during linking and refresh active partners daily so storage changes take effect without re-linking.
- **FR-22** — Accept content only from its authenticated link for the associated bridge and permitted direction. Recheck eligibility before applying queued work. Detect duplicate deliveries for 30 days, apply a topic’s deliveries in queue-time order and prevent forwarding loops. Retry unsuccessful delivery with increasing delays from one minute to six hours for up to seven days. An explicit permanent bridge-removal response ends delivery for that bridge.
- **FR-23** — On unlink, record the removal time, cancel outbound content, remove all bridges, and send the partner an authenticated removal notice. Preserve local copies, read-only for remote authors, with the partner and end date. For 72 hours after removal, accept only otherwise eligible inbound work already queued strictly before removal on the former bridge. At the cutoff refuse even that work.
- **FR-24** — Bundle Community Links disabled by default. Only site admins configure enablement, link count, upload size and backfill count. Require category group moderation and prompt admins to enable it when absent.
- **FR-25** — Keep staff history for link invitation, acceptance, removal and rotation, and bridge proposal, acceptance, pause and removal. Admin Activity must show daily incoming and outgoing counts, failure reasons and median delivery latency per link over the retained 30-day history.
- **FR-26** — Measure sites with active links, bridges per link, weekly mirrored posts, matched versus shadow attribution and time to first reply for bridged versus unbridged topics on the same site.

### Key Entities

- **Community link and invitation** — The admins’ bilateral relationship, partner identity, display handle, approved destinations, credentials and lifecycle.
- **Category bridge** — The two category roots, approving managers, agreed direction, lifecycle and partner moderation group.
- **Shared topic and post** — An original contribution and its local counterpart, tied to one bridge, with stable origin references and reply relationships.
- **Remote author association** — A partner identity and its matched or shadow local account. Each mirrored contribution records its provenance.
- **Delivery** — A single identified change, its link and bridge, direction, queue time, attempts, result and error. Imported media belongs to the local copy.
- **Shared flag** — One moderation case represented in both review queues with a common outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** — At GA + 90 days, at least 150 sites have an active link and at least 30% of replies in Northwind’s bridged categories originate on the other community relative to the topic starter.
- **SC-02** — In the first 90 days after GA, cross-post support tickets fall by at least 50% against the preceding 90 days.
- **SC-03** — With both sites online at up to 20 deliveries per second per site, at least 95% of live text contributions appear on the partner within five seconds.
- **SC-04** — In the two-site acceptance exercise, members complete a topic, reply, edit and moderation cycle using only home accounts. Both copies agree on every eligible post, its order and the final topic state.
- **SC-05** — In the private-network partner exercise, authorized readers can open every successfully imported test attachment after the origin goes offline. Every excluded test post remains confined to its home site.

## Assumptions

- The beta targets Northwind, OpenGrid and Castell on 8 February 2027, including Northwind’s self-hosted employee site. GA targets hosted Business and Enterprise and self-hosted Discourse 3.7 on 22 March 2027.
- Backfill ranks by topic creation time and includes closed topics. Use dot-form shadow names with a stable disambiguator on collision. Badge colours and short names are fixed in v1. Category lists retain their usual counts with no separate partner count.
- The PRD's 72-hour provision is the sole exception to immediate unlinking. The removal instant ends eligibility for new activity, including edits to older posts. Work from a paused or otherwise ineligible bridge cannot qualify. Each site enforces removal locally as soon as it knows of it.
- Offer categories visible to the partner browsing identity. Without an authorized identity, expose only categories visible to anonymous visitors. A private-network community may offer categories to an authorized partner without publishing its directory publicly.
- A move outside the tree preserves the established conversation on its existing bridge. It does not create a corresponding out-of-tree category at the partner or enroll other topics in the destination.
- Pending and active links count toward the limit. Removed links release a slot. Ordinary content and moderation changes follow the chosen direction. Flag review and partnership lifecycle notices travel both ways so both teams can honor the same decision.
- Resolve identity only on a unique active primary-email match. Use a shadow account if the match is absent or ambiguous. Ending a bridge withdraws its partner moderation authority.
- The five-second percentile makes “within seconds” testable. Use the preceding 90 days as the support baseline and count each original reply once in cross-site reply share.
- V1 covers bilateral Discourse category bridges only. Chat, site-wide mirroring, account merging, likes, reactions, poll votes, solved status, tag-based bridges, other platforms and multi-hop forwarding are outside scope.
