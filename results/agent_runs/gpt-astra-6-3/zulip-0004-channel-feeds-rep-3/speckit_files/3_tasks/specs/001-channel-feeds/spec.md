# Feature Specification: Channel Feeds

**Feature Branch**: Detached checkout (no branch created)

**Created**: 2026-12-26

**Status**: Draft

**Input**: Approved Channel Feeds PRD, design review 2026-12-03.

Teams can bring updates into topics without maintaining scripts and follow Zulip conversations in an external reader. Each incoming feed belongs to one organization.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Subscribe a topic to updates (Priority: P1)

**Why this priority**: Teams need reliable delivery without a bot operator.

**Independent Test**: Add a five-item blog to a private channel, then publish one more item.

**Acceptance Scenarios**:

1. **Given** a permitted member, **When** they preview the blog, **Then** they see three formatted items and nothing is posted.
2. **Given** that preview, **When** they save and the next poll runs, **Then** Feed Bot posts the newest three once and subsequently only the new item.
3. **Given** a login page instead of a feed, **When** the member previews it, **Then** they see a safe diagnostic and can correct authentication without creating a subscription.

### User Story 2 - Follow a Zulip view (Priority: P1)

**Why this priority**: Readers need dependable access to personal and public updates outside Zulip.

**Independent Test**: Open two people's mentions links and a public topic link in a reader without signing in.

**Acceptance Scenarios**:

1. **Given** different mentions, **When** both readers refresh, **Then** each gets only their own matches, including subsequent edits and excluding deletions.
2. **Given** a saved topic link, **When** the topic moves and the reader loses access, **Then** refresh succeeds with no restricted content and follows the moved topic when access returns.
3. **Given** a web-public topic, **When** a visitor subscribes anonymously, **Then** only public messages appear and withdrawal of public access stops delivery.
4. **Given** several personal links, **When** their owner resets them, **Then** all prior personal links fail immediately and newly copied links work.

### User Story 3 - Maintain a team feed (Priority: P1)

**Why this priority**: Staff turnover and outages must not leave channels with unattended feeds.

**Independent Test**: Deactivate the creator, then have a subscriber pause, relocate and resume an existing feed.

**Acceptance Scenarios**:

1. **Given** a departed creator, **When** an item arrives, **Then** delivery continues and the panel still identifies the creator.
2. **Given** a subscriber without creation permission, **When** they change the paused feed's address and resume it, **Then** only unseen items arrive. An unrelated non-subscriber cannot make that change.
3. **Given** recurring failures, **When** the third failure occurs and failures persist for seven days, **Then** one notice appears and is updated on automatic pause.

### User Story 4 - Connect a company service (Priority: P1)

**Why this priority**: Internal tools are a primary reason teams still maintain scripts.

**Independent Test**: Preview an approved intranet feed as an administrator and as an ordinary member.

**Acceptance Scenarios**:

1. **Given** an unreachable internal site, **When** an administrator selects the company-network option and retries, **Then** preview and delivery succeed where permitted and a building icon identifies the feed.
2. **Given** a marked feed, **When** a subscriber changes its host, **Then** the new host receives neither inherited network approval nor saved credentials.

### User Story 5 - Consolidate feed lists (Priority: P2)

**Why this priority**: Bulk migration supports consolidation at general availability (GA).

**Independent Test**: Transfer a list between organizations with one matching channel and one missing channel.

**Acceptance Scenarios**:

1. **Given** an administrator's export, **When** imported elsewhere, **Then** matching entries retain their destinations by name and unmatched entries use the chosen fallback.
2. **Given** protected entries, **When** imported, **Then** the administrator sees which entries need replacement secrets or network approval before activation.

### Edge Cases

- Empty valid feeds post nothing. With fewer than three items, show and post all available items. Skip items lacking both identity and link.
- Repeated items, overlapping polls and retries must never duplicate delivery. With 14 new items, post ten individual messages and one summary counting four. Never replay those four.
- A successful check, including an unchanged response, ends a failure streak. A later streak can generate a new notice.
- An archived destination suspends posting until restored. Deleting a subscription stops future posts and leaves existing messages intact.
- Malformed imports report errors without activating invalid entries. An entry without a channel name uses the fallback.

## Requirements *(mandatory)*

### Functional Requirements

#### Adding and delivering feeds

- **FR-01**: Accept RSS 0.9x and 2.0, Atom 1.0 and JSON Feed 1.0 and 1.1. Identify items within each feed by GUID or ID, falling back to link.
- **FR-02**: Offer Add a feed in channel menus and Add feed in Organization settings → Channel feeds. Accept HTTP or HTTPS addresses including private token links, name and topic defaulting to feed title, channel, and intervals of 5, 15 (default), 30 or 60 minutes. Expand `{feed}` and `{author}` in topics using feed name and item author.
- **FR-03**: Support no authentication, Basic username and password, or a named header and token. Preview immediately using the same settings and restrictions as delivery. Render the three newest messages. For unreadable responses show status and the first 2,000 characters as safe text after redaction, or describe the connection error.
- **FR-04**: Offer every channel visible in the user's channel picker. Recheck visibility on save or move and subscribe the organization’s Feed Bot to private destinations before posting.
- **FR-05**: On first active save post only the three newest items and remember all older items as seen.
- **FR-06**: Check due feeds each minute, respect the selected interval and use prior change indicators to avoid downloading unchanged content. Limit each fetch to ten seconds, 2 MB and five redirects. Adopt approved permanent destinations (301 or 308) and retain the original address for temporary redirects.
- **FR-07**: Feed Bot posts a bold linked title, an italic author and UTC date line, then up to 1,000 characters of summary in Zulip Markdown. Omit unavailable metadata and show plain titles where links are missing. Treat external content as untrusted and prevent unintended mentions.
- **FR-08**: After initial delivery post at most ten newest unseen items individually per check and one “and N more” message for any remainder. Remember all as seen.
- **FR-09**: On three consecutive failures post one topic notice with status or connection error and up to the first 500 safe, redacted response characters. After seven continuous days of failure pause and update that notice.
- **FR-10**: Continue independently of creator role, subscription or account deactivation. Retain creator attribution.

#### Ownership and access

- **FR-11**: Owners and administrators configure Who can add feeds, default Members, excluding the Everyone group. Require membership in the selected group to add or preview. Allow the creator, owners, administrators and current destination subscribers to edit, pause, resume or delete. Enforce these rules equally across all clients.
- **FR-12**: Allow changes to every creation field and paused state. Retain omitted values. Never reveal stored usernames, passwords or tokens, including those embedded in addresses, to anyone through forms, diagnostics, messages, exports, logs or client updates. Allow replacement or explicit removal. Protect stored secrets with encryption and never forward them to a different origin.
- **FR-13**: Preserve identity, creator and seen history across edits, moves and pauses. Recheck maintenance rights against the new destination after moves.
- **FR-14**: Channel settings → Feeds and the channel menu must show name, host, topic, last fetch status and creator. Support organization lists filtered by channel. Limit ordinary listings and live additions, updates and removals to accessible channels. On moves remove stale entries from the old audience without revealing the destination.
- **FR-15**: Default to public internet destinations. Only owners and administrators can mark or unmark On our company network during preview, creation or editing. Offer the option after failed preview. Allow marked feeds to reach approved internal services from the server network. Enforce operator restrictions on every destination including redirects. Require renewed administrator approval for changed internal targets before fetching.
- **FR-16**: Identify marked feeds with a building icon and accessible text.

#### Following views

- **FR-17**: Offer Copy feed link in every currently accessible web view menu, including channels, topics, mentions, starred messages, individual and group direct messages and arbitrary searches. Include guests within their permissions.
- **FR-18**: Provide a signed personal HTTPS link on the organization domain using the view's narrow path under `/feed/`, ending in `.atom` with user and signature parameters. Changing the suffix to `.json` returns JSON Feed 1.1. Require no login cookies. Reject altered, incomplete, revoked or inactive personal links as unavailable (404).
- **FR-19**: Preserve personal links through channel renames, topic moves and renames, archiving and restoration, subscription changes and changes to name, email or settings. Check current message visibility on every refresh. Personal settings → Feeds → Reset my feed links or deactivation immediately invalidates all personal links for that account.
- **FR-20**: Return the newest 50 matching visible messages newest first with rendered HTML, sender name and avatar, timestamp and Zulip permalink. Reflect edits under the same identity and remove deletions within five minutes. Support unchanged responses to readers. Never reuse results across organizations, formats or audiences with different visibility or personal matches.
- **FR-21**: For web-public channels and topics also offer unsigned links without user details. Serve only spectator-visible messages. Reject unsigned requests elsewhere with 404, including after privacy changes.

#### Transfer and rollout

- **FR-22**: Only owners and administrators can export organization feeds as OPML 2.0 with name, safe address, channel name, topic, interval and authentication method. Flag withheld values for replacement.
- **FR-23**: Only owners and administrators can import Zulip or reader OPML. Match by channel name and require a visible fallback for unmatched entries. Restore complete public entries without retyping settings. Keep incomplete or internal entries paused and report required action.
- **FR-24**: Enable by default on Cloud Standard and Plus and all self-hosted plans. Operators can disable the feature server-wide, stopping management, delivery and link serving. Installation supplies a credential protection key. Reject protected additions without it.
- **FR-25**: Offer organizations with an active zulip_rss bot a one-click replacement entry point from RSS integration help. Show the proposed destination and any missing settings before activation.
- **FR-26**: Record creation, updates with changed field names, deletion, network marking changes and personal link resets in organization audit history. Measure feeds per organization, daily posts, failures by cause, daily reader requests and cache hit rate without recording secrets.
- **FR-27**: Deliver incoming feeds and view links together in beta on Cloud and Server 12.0-beta1 (target March 29, 2027). Include OPML at GA (target June 7, 2027).

### Key Entities

- **Channel feed** — Organization-owned subscription with source, protected authentication, destination, topic pattern, schedule, creator, network approval, pause state and fetch history.
- **Seen item** — A source identity remembered for one subscription, with first observation and optional posted message.
- **View link** — A personal revocable subscription to a view or a public subscription governed by current public visibility.
- **Transfer entry** — Portable subscription settings with a named destination and indications of missing protected values.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: By GA plus 90 days, at least 25% of Standard and Plus organizations have an active incoming feed.
- **SC-02**: By that date, reduce zulip_rss support tickets by at least 70% compared with the equivalent pre-launch period.
- **SC-03**: By that date, more than 90% of reader requests reuse a previously prepared result.
- **SC-04**: With 300 incoming feeds and 300 readers refreshing a popular view every minute, at least 95% of healthy feeds deliver within one minute beyond their interval and the 95th percentile time to open a Zulip conversation increases by less than 5% against the same workload without feeds.
- **SC-05**: In partner trials at least nine of ten participants complete their assigned add, repair or follow task without assistance and describe the result as easy to verify.
- **SC-06**: Across acceptance trials, zero duplicate posts, disclosed saved credentials or messages delivered outside current permissions.

## Assumptions

- Write-only credentials take precedence over completely unattended transfer. Withhold the entire address when it cannot safely be separated from a token. Re-enter protected values at the destination. Never transfer network approval. Suppress unsafe diagnostic excerpts if redaction cannot be assured.
- Link continuity preserves the subscription, not historical access. Return a valid empty personal feed when nothing remains visible. A creator retaining management rights after leaving a channel receives no additional message access.
- Company-network access depends on operator-approved reachability for that organization. Marking a feed cannot authorize unrestricted access to shared infrastructure. Changes to an approved address by ordinary maintainers await administrator review.
- Use publication time where available and source order otherwise. Use the feed name for a missing template author and the default topic for notices and summaries. Initially paused feeds begin first delivery on activation.
- Defer category templates, hourly digests, reactions and native mobile menus beyond GA. External publishing, article scraping, embedded media beyond links, an in-app reader and shared cross-organization subscriptions are excluded.
- Migration depends on available bot configuration. The shortcut starts setup and users retire external scheduling separately. Partner review is targeted for January 26, 2027.
- Count unpaused feeds as active. Compare the first 90 GA days with the preceding 90 days. Load and usability thresholds are proposed acceptance benchmarks for the PRD's qualitative goals.
