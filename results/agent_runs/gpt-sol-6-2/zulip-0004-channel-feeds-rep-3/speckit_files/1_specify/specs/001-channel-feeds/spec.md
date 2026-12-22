# Feature Specification: Channel Feeds

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Channel Feeds PRD, design review 2026-12-03.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Subscribe a topic to an external feed (Priority: P1)

An authorized member adds release notes or status updates to a topic from the channel menu or organization settings.

**Why this priority**: Teams can replace scripts and personal bot credentials with an organization-owned subscription.

**Independent Test**: Preview and save a test feed containing five items, add one item, and observe the destination topic through the next poll.

**Acceptance Scenarios**

1. **Given** an eligible member and a readable source, **when** they preview and save it, **then** the preview shows the newest three items without posting and Save posts those three through Feed Bot.
2. **Given** an active feed whose creator leaves, **when** a new item appears, **then** the bot posts it on the next successful scheduled fetch and older items stay suppressed.
3. **Given** a malformed response, **when** the member previews it, **then** they see the status and permitted diagnostic text and no posts are created.

### User Story 2 - Follow a Zulip view in a reader (Priority: P1)

A user, including a guest, copies a feed link from a view they can open. A public reader can follow a web-public channel or topic.

**Why this priority**: People can follow conversations and personal views from tools they already use.

**Independent Test**: Open a copied link in a reader with no Zulip session and compare the resulting items with the source view.

**Acceptance Scenarios**

1. **Given** two users with different mentions or starred messages, **when** readers refresh their respective links in either order, **then** each sees only that user's eligible messages.
2. **Given** a copied topic link, **when** the topic is renamed or moved in full, **then** the original link follows it and shows only messages the user can currently read.
3. **Given** an active user who loses private channel access, **when** their reader refreshes, **then** the link returns a valid empty feed. Resetting links or deactivating the account instead makes the previous personal link return 404.
4. **Given** a web-public topic, **when** an anonymous reader opens its public link, **then** it sees that topic's public messages. If public access is removed, the link returns 404.

### User Story 3 - Maintain a feed as a channel subscriber (Priority: P1)

An on-call subscriber finds a noisy feed, pauses it, changes its address, and resumes it without relying on the creator.

**Why this priority**: The people responsible for the channel can restore delivery themselves.

**Independent Test**: Use a non-creator subscriber to update a feed whose old and new sources share item identifiers.

**Acceptance Scenarios**

1. **Given** a subscribed maintainer, **when** they open Channel settings → Feeds, **then** they see the source host, topic, creator, and latest fetch status for every feed posting there.
2. **Given** a paused feed, **when** the maintainer changes its address and resumes it, **then** previously seen items remain suppressed and new items arrive.
3. **Given** three consecutive failures followed by seven days of continuous failure, **when** checks continue, **then** one health notice is posted at the threshold, updated at auto-pause, and contains only permitted diagnostic text.

### User Story 4 - Add a company-network feed (Priority: P1)

An administrator enables a feed from an approved internal source reachable from their Zulip deployment.

**Why this priority**: Teams can subscribe to internal tools without maintaining a separate relay script.

**Independent Test**: Preview and save a feed from a reachable, operator-approved internal source, then confirm scheduled delivery.

**Acceptance Scenarios**

1. **Given** an approved internal source, **when** an administrator marks it as on the company network, **then** preview and scheduled delivery can reach it and the panel shows a building icon.
2. **Given** an unapproved destination or a non-administrator, **when** a request attempts to use company-network access, **then** the destination is left unfetched or the setting change is denied, respectively.

### User Story 5 - Transfer feed definitions between organizations (Priority: P2, GA)

An administrator consolidates organizations by transferring feed definitions and mapping their destination channels.

**Why this priority**: Teams can preserve subscription settings during a move without recreating each feed.

**Independent Test**: Export an organization with public and authenticated sources, then import into one with a matching channel and an unmatched channel.

**Acceptance Scenarios**

1. **Given** an export, **when** an administrator imports it into another organization, **then** matches use channel names and unmatched entries go to the destination selected at import.
2. **Given** an entry requiring credentials or company-network access, **when** imported, **then** it remains paused until the required settings are supplied and authorized locally. The export contains no credentials.

### Edge Cases

- An empty or short feed previews and posts up to three items. Items with no GUID, ID, or usable link are skipped. Ties in item dates use source order, and undated items follow dated items in source order.
- Repeated or overlapping polls cannot cause duplicate posts. A successful unchanged response resets consecutive failures and creates no posts. An uninterrupted failure period starts with the first failed fetch.
- A malformed, oversized, timed-out, or disallowed response counts as a failed fetch. An unsuccessful redirect leaves the saved address intact.
- Moving selected messages leaves the link attached to the original topic. A complete topic move follows the destination, and a merge follows the resulting topic subject to current permissions.
- Deleted messages disappear without changing the identifiers of remaining items. Empty personal views return a valid feed. Readers may retain copies they already downloaded.
- Imported entries with missing destinations or invalid settings report entry-specific errors. A destination name is matched case-insensitively using Zulip channel naming rules.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Accept RSS 0.9x and 2.0, Atom 1.0, and JSON Feed 1.0 and 1.1. Deduplicate within a subscription using GUID or ID, falling back to item link.
- **FR-002** — Let owners and administrators configure **Who can add feeds**, defaulting to Members with no Everyone option. Eligible creators can add feeds from a channel menu or Organization settings → Channel feeds. The picker lists channels the actor can access. Saving to a private channel subscribes Feed Bot under Zulip's channel permission rules.
- **FR-003** — Allow a name and topic defaulting to the feed title, an HTTP or HTTPS address, destination channel, and a 5-, 15-, 30-, or 60-minute interval with 15 minutes as default. Expand `{feed}` to the configured feed name and `{author}` to the item author, using the feed name when the author is missing.
- **FR-004** — Accept sources without authentication, with credentials embedded in the address, or with Basic or a named header token. Protect credentials at rest and make Basic usernames, passwords, token values, and credential-bearing address data write-only. Treat saved query values as confidential. Accept replacement values and keep existing credentials when omitted. Displays, diagnostics, events, logs, and exports must omit secrets.
- **FR-005** — Preview immediately using the entered fetch settings and the same destination restrictions as scheduled fetches. Show the three newest rendered items. On an unparseable response, show the HTTP status and up to 2,000 characters of safe, plain-text diagnostic content.
- **FR-006** — On save, post the three newest items at most and record all observed identifiers. Thereafter fetch on the selected interval, use source validators when available, apply a 10-second timeout and a 2 MB response cap, and follow at most five redirects. Save an accepted 301 or 308 destination after a successful fetch. Apply the destination policy throughout and confine configured credentials to authorized destinations.
- **FR-007** — Post as the organization's Feed Bot. Each item has a bold linked title, an author and date line with dates shown in UTC when available, and a feed-provided summary converted to Zulip Markdown and capped at 1,000 characters. Omit unavailable author or date details and use an unlinked title if an item link is unavailable. Limit each scheduled fetch to ten item posts plus one “and N more” post, with excess items marked seen.
- **FR-008** — After three consecutive failures, post one notice in the feed topic containing the HTTP status or connection error and up to 500 characters of safe, plain-text diagnostic content. Auto-pause at seven days of uninterrupted failure and update that notice. A successful fetch or manual resume starts a new failure streak.
- **FR-009** — Let the creator, owners or administrators, and current destination channel subscribers edit or delete a feed and pause or resume it. Editable settings are name, address, destination channel, topic, interval, authentication, and pause state. A move requires access to the new destination and permission to establish Feed Bot delivery there. Preserve subscription identity, creator, and deduplication history through changes. Creator deactivation, role changes, and unsubscribe leave delivery running.
- **FR-010** — Show feed name, source host, topic, last fetch status, and creator in Channel settings → Feeds. Ordinary organization members can list feeds only for channels they can access. Feed additions, updates, and removals are reflected in open views for authorized users. Changes of destination remove the entry from the old channel view and expose it in the new channel view only to eligible viewers.
- **FR-011** — Let only owners and administrators set or clear **On our company network** in preview or edit. Show a building icon for marked feeds. Ordinary sources use public destinations. Company-network sources can reach explicitly operator-approved internal feed destinations reachable from the server. Enforce destination restrictions on both preview and polling irrespective of the requesting user's role.
- **FR-012** — Offer **Copy feed link** in every message view the user can open on the web, including channels, topics, mentions, starred messages, direct and group messages, and searches. Provide an Atom link by default and support JSON Feed 1.1. Personal links are scoped to one view, user, and organization and work without a Zulip session. Invalid, altered, or revoked links return 404.
- **FR-013** — Preserve personal links through channel renames, full topic moves and renames, archives and restores, subscription changes, and profile or settings changes. Evaluate current message visibility on every refresh, including conditional refreshes. A personal link remains valid with no items if all matched messages become inaccessible. **Personal settings → Feeds → Reset my feed links** invalidates all previously issued personal links, as does account deactivation.
- **FR-014** — Return up to 50 newest currently visible messages, newest first, with stable item identities, rendered message HTML, sender name and avatar, timestamp, and the Zulip message link. Edited messages update their existing items and deleted messages disappear by the next refresh after the five-minute reuse window.
- **FR-015** — Offer a public link for web-public channel and topic views. Anonymous requests receive only web-public content and return 404 if the view ceases to qualify. Apply format and message-visibility boundaries when reusing results, and isolate personal results by user. Support conditional refreshes returning 304 for unchanged eligible results and reuse equivalent authorized results for up to five minutes.
- **FR-016** — At GA allow owners and administrators to export feed definitions as OPML 2.0 with name, safe address, channel name, topic, interval, and authentication method. Include an indication when private settings must be supplied again. Import Zulip or standard feed-reader OPML, matching channels by name with an administrator-selected fallback. Keep imported subscriptions within the destination organization.
- **FR-017** — Provide an operator-wide on/off setting, enabled by default. Disable creation and replacement of credentials when protected credential storage is unavailable. Offer inbound and outbound feeds together in beta on Cloud Standard and Plus and all self-hosted plans. Target beta on 2027-03-29 and GA on 2027-06-07, with OPML at GA. Offer eligible organizations with an active RSS bot a help center entry point to replace it with a channel feed, validating the new feed before handing over delivery.
- **FR-018** — Record auditable creation, updates with changed field names, deletion, company-network setting changes, and personal link resets. Measure feeds per organization, items posted daily, failures by cause, daily feed-link requests, and reuse rate without recording credentials or private feed-link access values.
- **FR-019** — Provide documented, versioned programmatic equivalents for list, create, preview, update, delete, import, export, and link reset, using the same field validation, access rules, and output redaction as web actions. Permit authorized maintainers to preview edits to an existing feed even without feed creation permission.

### Key Entities *(include if feature involves data)*

- **Channel feed subscription** — Organization-owned source, confidential credentials, destination topic, schedule, creator attribution, pause state, and delivery health.
- **Seen feed item** — Identity scoped to one subscription, with an optional associated message and first-seen time. Includes items skipped during initial catch-up or summarized after the rate limit.
- **Feed link** — Public or user-scoped access to a Zulip message view in a selected feed format, with stable continuity through supported view changes.
- **Feed transfer entry** — Portable subscription settings and an indicator for configuration that must be restored at the destination.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of representative eligible users preview and save a working feed within three minutes on their first attempt. All controlled runs deliver the three-item initial batch at most and deliver new items within one configured interval plus one minute under normal source availability.
- **SC-002** — Across acceptance checks for all listed view types and supported continuity changes, 100% of eligible copied links open without a Zulip session. No response exposes a message outside the reader's current visibility, including after permission changes or link reset.
- **SC-003** — With 300 active inbound feeds and 300 readers polling the same popular channel once per minute, at least 95% of reader refreshes complete within one second and ordinary messaging's 95th-percentile response time rises by no more than 10% versus baseline.
- **SC-004** — At GA plus 90 days, 25% of Cloud Standard and Plus organizations have at least one active inbound feed, RSS-script support tickets are down 70% against the pre-launch daily average, and more than 90% of feed-link requests reuse a previously prepared result.
- **SC-005** — Administrators successfully transfer every credential-free test entry in an OPML round trip, and all test entries with private settings stay paused until the required settings are restored without exposing a stored credential.

## Assumptions

- Write-only credential handling takes precedence over full OPML portability. Exports omit authenticated address components and usernames, passwords, and token values. If a usable safe address cannot be exported, the destination administrator must re-enter it. Generic OPML imports start without company-network permission.
- Diagnostic excerpts are permitted only when safe to disclose. Omit raw bodies from private, authenticated, or company-network sources and omit any excerpt whose sensitivity cannot be established. Status and a generic error explanation remain available.
- Company-network access requires explicit operator approval of destinations and network reachability from the deployment. This limits the PRD's broad server-network access while preserving supported intranet subscriptions.
- Link continuity preserves the address and follows the view subject to current Zulip permissions. Subscription changes can change results, including producing an empty feed. Public links remain usable while the content stays web-public. Account reactivation does not restore previously invalidated links.
- For the initial release, topic templates support `{feed}` and `{author}`, the burst summary covers busy feeds, JSON Feed excludes reactions, and native mobile menus are deferred. Feed links from the web can be used in mobile readers.
- External publishing, cross-organization subscriptions, full article scraping, processing enclosures beyond links, and an in-app reader are outside scope. OPML transfers definitions and starts fresh item history in the destination.
- The ten-message cap counts item posts and permits one additional summary. Errors from a deliberately paused feed do not accumulate while it is paused.
- The timed usability and load thresholds are proposed acceptance targets for the PRD's qualitative ease-of-use and load goals.
