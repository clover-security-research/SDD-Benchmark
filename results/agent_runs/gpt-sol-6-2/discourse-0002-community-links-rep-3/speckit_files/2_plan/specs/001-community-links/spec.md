# Feature Specification: Community Links

**Feature Branch**: Current checkout (detached HEAD)

**Created**: 2026-12-08  
**Status**: Draft  
**Input**: Community Links PRD v1.2, approved for build

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link two communities (Priority: P1)

Site admins establish a relationship once so category managers can decide which conversations to share.

**Why this priority** — Both sites must consent before sharing can begin.

**Independent Test** — Use two enabled sites with separate admins and no bridges.

**Acceptance Scenarios**

1. **Given** an admin creates an invitation using a partner URL and display name, **when** the partner admin enters the code, reviews the title, logo and URL, and confirms, **then** both sites show the link as active.
2. **Given** a used or expired code, mismatched partner site, or a non-admin, **when** acceptance is attempted, **then** no link is activated.
3. **Given** an active link, **when** an admin rotates its credentials, **then** legitimate deliveries using the previous credentials still work during the 24-hour transition and are rejected afterward.

### User Story 2 - Share a category and keep the conversation together (Priority: P1)

Category managers agree to share a category tree. Members post, reply and edit using their own accounts and usual notification settings.

**Why this priority** — A shared conversation eliminates manual cross-posting.

**Independent Test** — Start with linked sites, seeded topics and a category manager on each side.

**Acceptance Scenarios**

1. **Given** a proposed bridge, **when** the other category's manager accepts, **then** the agreed directions take effect and eligible recent topics and posts appear on the receiving side.
2. **Given** a two-way bridge, **when** one member creates a topic and a member on the other site replies, **then** both see the same thread and the original author receives their usual reply notification.
3. **Given** an established mirrored topic, **when** it moves out of its bridged tree and a permitted member replies, **then** the reply still joins the original conversation. Moving the topic back does not create a second copy.
4. **Given** a new source subcategory or a one-way bridge, **when** eligible activity occurs, **then** the receiving site creates the corresponding subcategory as needed and only activity in the permitted direction crosses.

### User Story 3 - Recognize authors and keep attachments usable (Priority: P1)

Members recognize partner authors and can open locally permitted attachments after the partner site becomes unavailable.

**Why this priority** — Attribution and readable posts make the mirrored conversation usable on either site.

**Independent Test** — Mirror posts by a partner-only user and a verified dual member, with an image and an attachment, then take the source offline.

**Acceptance Scenarios**

1. **Given** a partner-only author and a verified dual member, **when** their posts arrive, **then** the first has a partner profile and the second receives local attribution and normal account credit. Both posts identify the partner site.
2. **Given** an eligible attachment, **when** the receiving site imports it successfully and the partner goes offline, **then** locally authorized readers can still open it.
3. **Given** an oversized or unreachable attachment, **when** the post arrives, **then** the post appears with its original media reference and the activity page records the failure.

### User Story 4 - Moderate a shared conversation (Priority: P2)

Moderators can handle mirrored conversations from their home site without creating a second account.

**Why this priority** — Removing spam or closing a thread should take a single action.

**Independent Test** — Seed a mirrored conversation and give one person moderation authority on just one site.

**Acceptance Scenarios**

1. **Given** a mirrored topic, **when** its authorized moderator closes, pins, unlists, archives or deletes it, **then** the corresponding state appears on the other site wherever the direction permits it. Recovery also propagates.
2. **Given** a shared flag on a two-way bridge, **when** either site's authorized reviewer resolves it, **then** both review queues show it resolved.
3. **Given** a partner moderator with a matched local account, **when** they act locally outside the bridge's shared conversations, **then** their ordinary local authority determines the outcome.

### User Story 5 - Pause or end sharing and inspect health (Priority: P2)

Managers control when sharing happens and admins can diagnose delivery failures.

**Why this priority** — Communities need predictable boundaries when a partnership changes.

**Independent Test** — Pause and resume a bridge with queued changes, then remove the link while further changes are pending.

**Acceptance Scenarios**

1. **Given** a pause, **when** either side attempts to exchange changes, **then** no change is sent or applied and eligible changes up to seven days old can catch up after resume.
2. **Given** pending and accepted-but-unapplied changes, **when** an admin removes the link, **then** sharing stops at that site immediately, the partner stops on learning of removal, and both preserve their local copies with a dated notice.
3. **Given** successful and failed deliveries, **when** an admin opens Activity, **then** they can inspect daily inbound and outbound volume, errors and median latency.

### Edge Cases

- A temporary outage or out-of-order reply must leave one correctly ordered conversation after recovery. Duplicate deliveries must have no duplicate effect.
- A removed link or bridge takes precedence over a pause, retry, backfill or previously accepted unprocessed change.
- Overlapping category trees and subsequent topic moves must respect the one-bridge limit. Existing association takes precedence.
- A destination category can have different visibility. Managers on both sides review the destination audience before acceptance. Automatic subcategories inherit destination access restrictions and local topic moves follow local category permissions.
- Host changes, redirects, failed media imports and unavailable private-network partners must be handled within each link's authorized destinations.
- A missing, ambiguous or unverified identity match uses a shadow profile. Username collisions must still produce a unique local name.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Ship as a bundled Discourse add-on, disabled by default. Enabling requires category group moderation, with an admin prompt if it is off. Only enabled Discourse sites may participate.
- **FR-002** — Only site admins can invite, accept, remove and rotate a link. Enforce a configurable limit of 10 pending or active links by default. Show the single-use invitation only once and expire it after seven days. Both sites must verify the intended partner and establish private delivery credentials upon confirmation.
- **FR-003** — Show each link's partner title, URL, pending/active/removed state, bridge count and last successful delivery by direction. Allow credential rotation with a 24-hour grace period for the previous credentials while the link remains active.
- **FR-004** — Site admins and existing category-group moderators may propose, accept, pause, resume and remove bridges for categories they manage. Show offered category names only to authorized managers, with approval from both category owners required before sharing. Direction defaults to two-way. Send-only and receive-only are complementary views of the same agreement.
- **FR-005** — Backfill the most recent eligible topics across the selected category tree in each permitted direction, including their eligible posts. The sending site's limit defaults to 30 and zero disables backfill. Include existing and future subcategories and create the corresponding destination path on first use.
- **FR-006** — Mirror topics, replies, title and body edits, tags, category changes, closed/pinned/unlisted/archived states, deletions and recoveries. Keep each topic on at most one bridge. Continue synchronizing tracked topics across moves out of and back into the tree, and preserve their origin references and reply relationships.
- **FR-007** — Exclude whispers, hidden posts, small actions, PMs and chat from shared content. Apply the receiving category's permissions to reading and local participation. Show mirrored posts in normal lists, search, digests and notifications according to those permissions and user preferences.
- **FR-008** — Apply authenticated mirrored posts without repeating local author eligibility, rate, slow-mode, approval, length or new-user link checks. Restrict this exception to eligible bridge deliveries. Render and sanitize the post and generate previews locally from its source text.
- **FR-009** — Maintain one shadow profile per link and partner user where verified matching is unavailable. Use the partner name and avatar, a unique username based on `partner-username.link-handle`, and a profile card linking to the partner profile. Shadow users have no local email, login or ordinary group memberships.
- **FR-010** — Automatically attribute posts to an active local account when the two sites can verify ownership of the same primary email without exchanging the address. Partner assertions alone do not establish ownership. Apply normal local account credit and notifications to verified matches. Display a partner badge for both matched and shadow authors.
- **FR-011** — Maintain a staff-visible, ownerless partner moderation group per bridge. Add and remove bridge moderation eligibility as verified partner authority changes. Apply partner moderation permissions only to shared conversations within the local category moderation scope. Ordinary local permissions govern other actions. Bridge-derived authority ends on pause or removal.
- **FR-012** — Share supported moderation changes on mirrored content in the permitted directions. On two-way bridges, share flags with corresponding review items and propagate the first authorized resolution to both sites. Local authorization is required to initiate moderation, and partner actions must be independently authorized for the bridge.
- **FR-013** — Re-host eligible media under receiving-site access controls and rewrite the post to reference the local copy. Default limit 25 MB per file, configurable up to 100 MB. On failure, retain the original reference and record the error. Successfully re-hosted files can travel with later edits under the same import rules.
- **FR-014** — Refresh partner connection and upload location information daily. Allow private-network partners and media through explicitly authorized link destinations, subject to the receiving site's outbound access controls. Check those restrictions on initial requests and every redirect. A partner announcement may identify a destination, but authorization is determined locally.
- **FR-015** — Accept authenticated changes only for authorized links, bridges and directions. Deduplicate deliveries for 30 days, preserve per-topic ordering and retry temporary failures for up to seven days. During pause, hold changes on the sender within the same retention window and check authorization again before applying them.
- **FR-016** — On bridge removal, stop sharing for that bridge. On link removal, stop all its bridges and authenticate the notice to the partner. Reject content arriving or awaiting application at a site once removal takes effect there, regardless of when it was queued. Preserve local copies, remove bridge-derived remote participation, and show both sites a notice naming the partner and end date when removal is known.
- **FR-017** — Record staff actions for inviting, accepting, removing and rotating links and proposing, accepting, pausing and removing bridges. Give admins 30 days of per-link delivery activity with daily counts by direction, failure reasons and median latency. Track active sites, bridges per link, weekly mirrored posts, matched versus shadow attribution and time to first reply versus local non-bridged topics.
- **FR-018** — Target design-partner beta on 8 February 2027 and GA on 22 March 2027 with Discourse 3.7 for hosted Business and Enterprise and self-hosted sites. V1 scope is bilateral category bridging between Discourse sites. Whole-site and tag bridging, multi-site relaying, account merges, likes, reactions, poll votes and solved status are out of scope.

### Key Entities *(include if feature involves data)*

- **Invitation and link** — One-time invitation, partner identity, relationship status, authorized destinations and delivery credentials.
- **Bridge** — Bilateral category-tree agreement with direction, lifecycle and scoped moderation authority.
- **Shared topic and post** — Stable origin reference and corresponding local conversation or post, including across moves.
- **Author association** — Partner identity mapped to a shadow profile or verified local account.
- **Shared flag** — Review items linked to a mirrored post and a common resolution.
- **Delivery and media import** — Transfer and attachment outcomes for retries, deduplication and activity reporting.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — On healthy linked sites at up to 20 changes per second per receiving site, at least 95% of eligible live topic and reply changes appear within 10 seconds. After delivery settles, both sides show the same eligible posts in the same order.
- **SC-002** — In acceptance tests, every successfully imported attachment within the configured limit remains accessible to authorized destination readers with the partner offline.
- **SC-003** — In lifecycle tests, zero queued or new content changes are applied on a site after it marks the relationship removed. Both sites preserve their copies and display the end notice once removal is known to both.
- **SC-004** — In beta usability sessions, at least 90% of representative category managers complete a proposal or acceptance without admin assistance on their first attempt after the sites are linked.
- **SC-005** — Within 90 days of GA, at least 150 sites have an active link, at least 30% of replies in Northwind's bridged categories are cross-site, and cross-post support tickets fall by 50% versus the equivalent 90-day period before GA.

## Assumptions

- V1 uses the partner title for a standard badge, uses dotted shadow usernames, includes closed topics in backfill and omits partner topic counts from the category list.
- The PRD's immediate unlinking goal takes precedence over its 72-hour acceptance window. The removing site stops immediately. A disconnected partner learns on authenticated notice or reconnection, and the removed peer rejects further content throughout.
- One-way direction governs backfill, posts, edits and moderation. Two-way bridges support flag resolution initiated from either side. A tracked topic's moves outside the tree preserve each side's local filing and do not create categories outside the agreed destination tree.
- Private-network partners rely on existing authorized network connectivity and local approval of destinations. The PRD's allowance for plain HTTP depends on a protected private transport consistent with local policy. Changes to partner-advertised hosts require local authorization before use.
- Verified account matching and bridge-scoped moderation preserve the product goals while requiring local proof before assigning a user's identity or privileges. Partner authority is limited to the shared category context and never grants ordinary local group membership to a shadow account.
- The latency percentile, first-attempt usability threshold and support-ticket comparison window make the PRD's goals measurable. They are specification targets pending beta validation.
