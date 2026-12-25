# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds` (feature identifier)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Channel Feeds PRD approved December 3, 2026. Teams can bring updates into topics without maintaining scripts and follow Zulip conversations in external readers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Subscribe a topic to updates (Priority: P1)

A communications officer wants news delivered to announcements without copying articles each morning.

**Why this priority**: This replaces the recurring work of operating a separate bot.

**Independent Test**: Add a five-item blog, then publish another article and observe the topic.

**Acceptance Scenarios**:

1. **Given** permission to add feeds, **When** the officer previews the blog, **Then** the three newest articles appear as prospective messages and nothing posts.
2. **Given** that preview, **When** the officer saves and the feed later refreshes, **Then** Feed Bot posts the three articles once and subsequently only the new article.
3. **Given** a login page instead of news, **When** preview runs, **Then** the officer sees a safe diagnostic and can retry with authentication.

### User Story 2 - Follow a view outside Zulip (Priority: P1)

A clinician follows mentions and a handover topic in Outlook. A contributor follows public announcements without an account.

**Why this priority**: Readers need reliable updates without losing the privacy of conversations.

**Independent Test**: Open copied links in a reader signed out of Zulip and compare results with each source view.

**Acceptance Scenarios**:

1. **Given** two users with different mentions, **When** each reads their own link repeatedly, **Then** each sees only their own results.
2. **Given** a saved topic link, **When** the topic moves and the reader later loses access, **Then** the link follows the move while authorized and returns an empty valid feed after all access is lost.
3. **Given** personal and public links, **When** the user resets links, **Then** old personal links fail immediately and public links still work until publication ends.

### User Story 3 - Maintain a shared feed (Priority: P1)

An on-call subscriber needs to repair a noisy feed after its creator leaves.

**Why this priority**: Organization ownership prevents abandoned integrations.

**Independent Test**: Deactivate a creator and have a different subscriber manage an existing feed.

**Acceptance Scenarios**:

1. **Given** a departed creator, **When** new items arrive, **Then** delivery continues and the original creator remains credited.
2. **Given** a paused feed, **When** a subscriber replaces its address and resumes, **Then** previously seen items stay suppressed and unseen items resume delivery.
3. **Given** repeated failures, **When** the third failure occurs and failures continue for seven days, **Then** one notice appears and later changes to report automatic pausing.

### User Story 4 - Connect an internal source (Priority: P1)

An administrator needs Jenkins updates from the organization's network.

**Why this priority**: Internal tools are a primary reason teams maintain separate infrastructure.

**Independent Test**: Preview the same approved internal source as a member and an administrator.

**Acceptance Scenarios**:

1. **Given** ordinary preview cannot reach Jenkins, **When** an administrator marks it as internal and retries, **Then** preview and delivery work where network access permits and the panel shows a building icon.
2. **Given** an internal subscription, **When** a subscriber attempts to redirect its privileged access to another host, **Then** the change requires administrator approval and no saved login transfers.

### User Story 5 - Consolidate subscriptions (Priority: P2)

An administrator moves faculty feeds into one organization at general availability.

**Why this priority**: Bulk migration saves repeated setup once routine delivery is available.

**Independent Test**: Transfer a list containing matching, unmatched and authenticated entries between organizations.

**Acceptance Scenarios**:

1. **Given** an exported list, **When** imported, **Then** matching destinations retain names and settings, unmatched entries use the selected fallback and protected entries await fresh credentials.
2. **Given** an ordinary reader export, **When** an administrator imports it, **Then** valid entries use standard defaults and invalid entries are identified individually.

### Edge Cases

- Empty feeds post nothing. Entries without an identifier or link are skipped and counted in the fetch result. Undated items retain source order after dated items.
- Concurrent retries, repeated identifiers and articles returning after disappearing must never duplicate messages. Pausing or deleting stops pending delivery.
- An archived destination suspends posting until restored. A deleted destination requires reassignment. Neither condition redirects posts elsewhere.
- A partial or invalid personal link never falls back to anonymous access. A public channel becoming private immediately ends anonymous delivery, including previously prepared results.
- A missing template value falls back to the feed name. If a destination disallows the resulting topic, report the failure without posting elsewhere.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Offer Channel Feeds by default on Cloud Standard and Plus and every self-hosted plan. Operators can disable both directions server-wide, stopping delivery and reader access without deleting configuration.
- **FR-002**: Owners and administrators manage **Who can add feeds** in **Organization settings → Channel feeds**. Default to Members and disallow Everyone. Only authorized creators can add or preview from there or via **Add a feed** in a channel menu.
- **FR-003**: Accept HTTP and HTTPS sources in RSS 0.9x and 2.0, Atom 1.0 and JSON Feed 1.0 and 1.1. Offer all visible channels, enforce destination posting permissions, and subscribe Feed Bot to private destinations on save or move.
- **FR-004**: Default name and topic to the source title, requiring explicit values when absent. Expand `{feed}` and `{author}` per item. Offer intervals of 5, 15 (default), 30 and 60 minutes.
- **FR-005**: Support no login, pasted token-bearing addresses, Basic username and password, or a named header and token. Protect saved credentials with encryption and require an operator key for protected sources, provisioned on installation. Allow replacement or removal only. Never reveal saved usernames, passwords or tokens through forms, messages, diagnostics, logs, exports or client responses.
- **FR-006**: Preview immediately with the same settings and limits as delivery. Show up to three newest messages. For unreadable responses show status and up to the first 2,000 characters as inert text after removing sensitive content. Report connection errors separately and omit unsafe excerpts.
- **FR-007**: Restrict ordinary fetches to permitted public destinations. Only owners and administrators can mark **On our company network** during preview, editing or programmatic management. Offer this choice after reachability failure. Permit only organization-authorized internal sources reachable from the server. Recheck every redirect and address change. Never transfer saved credentials to a different origin.
- **FR-008**: Check due feeds every minute. Limit each fetch to 10 seconds, 2 MB and five redirects. Remember permanent locations (301 or 308), use previous change indicators for conditional refreshes and treat unchanged results as success.
- **FR-009**: On initial active save post only the newest three and remember all items. Identify each by source GUID or ID, falling back to link. Preserve seen history across edits, pauses and moves, including items omitted from individual delivery.
- **FR-010**: Feed Bot posts one message per new item with a bold linked title, italic author and UTC date line, then a summary converted to Zulip Markdown limited to 1,000 characters. Omit missing metadata, use plain bold text without a usable link and prevent source content from triggering mentions. For more than ten new items post the newest ten individually plus one “and N more” message.
- **FR-011**: After three consecutive failures post one topic notice with status or connection error and up to 500 safe response characters under FR-006. After seven continuous days of failure pause and update that notice. Success resets the streak.
- **FR-012**: Keep feeds running through creator role, membership and account changes. The active creator, owners, administrators and current destination subscribers can edit all ordinary fields, pause, resume or delete. Preserve identity, creator and unspecified settings. Require administrator authorization for changes to internal endpoints or expansion of their audience. Require fresh credentials when replacing a protected source.
- **FR-013**: Channel menu **Channel feeds** opens **Channel settings → Feeds** showing name, host, topic, last fetch status, creator, pause state and internal building icon. Support organization lists filtered by channel. Limit lists and live additions, updates and removals to authorized viewers, removing moved entries from the old list.
- **FR-014**: Offer **Copy feed link** for every currently accessible message view, including channels, topics, mentions, starred messages, individual and group direct conversations and searches, including for guests. Provide signed personal links bound to the user, organization and view using the view path, with Atom by default and JSON Feed 1.1 as an alternative. Readers need no Zulip session. Warn that anyone holding a personal link can read its results.
- **FR-015**: Preserve personal links across channel and topic renames, topic moves, archiving and restoration, subscription changes and profile or settings changes. Apply current message visibility on every read. **Personal settings → Feeds → Reset my feed links** revokes all previous personal links immediately. Invalid links and links for deactivated accounts return 404.
- **FR-016**: Offer an unsigned alternative only for web-public channels and topics. Show only current spectator-visible content and return 404 for all other unsigned requests.
- **FR-017**: Return the newest 50 matching messages newest first with rendered HTML, sender name and avatar, timestamp and Zulip permalink. Update edited items in place and remove deleted items. Reuse equivalent results for up to five minutes only within identical visibility and organization boundaries. Honor conditional reads with 304 only for authorized unchanged results.
- **FR-018**: Owners and administrators alone can export and import OPML 2.0 lists, including reader-produced lists. Preserve name, nonsecret address, channel name, topic, interval and authentication method. Flag incomplete addresses and missing logins, keeping affected entries paused. Match channels by name and require a chosen fallback for absent or ambiguous matches. Reconfirm internal access in the receiving organization.
- **FR-019**: Provide documented, versioned client operations for listing, creation, preview, editing, deletion, transfer and personal reset with the same fields, restrictions and outcomes as the web app. Record creation, changed field names, deletion, internal designation changes and resets in organization audit history.
- **FR-020**: Measure feeds per organization, daily posted items and reader requests, failures by cause and cache hit rate without recording credentials or personal links. Offer organizations with an active zulip_rss bot a one-click replacement entry point from RSS integration help.

### Key Entities *(include if feature involves data)*

- **Channel feed** belongs to one organization and connects one source to a channel and topic template. It retains creator attribution, schedule, protected authentication, network designation and health history.
- **Seen item** records a source identity within one feed, when first seen and any resulting message.
- **Reader link** represents a view with either a user's revocable authorization or current web-public visibility.
- **Transfer entry** carries portable subscription settings and destination name without granting access to the original organization.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At GA plus 90 days, at least 25% of Cloud Standard and Plus organizations have an active feed and zulip_rss support tickets are down at least 70% against the preceding comparable 90-day baseline before GA.
- **SC-002**: By that date more than 90% of reader requests reuse prepared results. With 300 active subscriptions and 300 readers polling one shared channel every minute, 95% of healthy checks begin within one minute of becoming due and ordinary message delivery time at the 95th percentile increases by less than 5% over baseline.
- **SC-003**: In acceptance trials at least 9 of 10 authorized participants independently add a working feed and follow a view in a reader within five minutes, and describe the resulting messages as matching their preview.
- **SC-004**: Across all acceptance scenarios, zero previously seen items are reposted, zero saved credentials are disclosed and zero unauthorized messages appear in reader results.

## Assumptions

- Partner review targets January 26, 2027. Incoming feeds and reader links target March 29, 2027 on Cloud and Server 12.0-beta1. OPML targets GA on June 7, 2027.
- Credential secrecy takes precedence over fully automatic transfer. Treat potentially secret address components as credentials and omit the full address when safe separation is uncertain. Only public, credential-free entries can always migrate unattended.
- Link continuity preserves the subscription, never former access rights. Empty results are valid. Internal access depends on operator-approved network reachability isolated to the organization. Administrator designation alone cannot grant access to shared hosting infrastructure.
- The ten-item limit excludes the overflow notice. First activation of a paused import follows initial save rules. Active means enabled, unpaused and successfully checked within the last day.
- Defer category templates, hourly digests, reactions and native mobile menus beyond GA. Exclude external publishing, article scraping, enclosure playback, an in-app reader and live cross-organization feeds.
