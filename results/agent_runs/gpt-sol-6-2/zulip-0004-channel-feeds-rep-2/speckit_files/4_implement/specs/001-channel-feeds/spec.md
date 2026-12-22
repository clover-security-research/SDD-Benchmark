# Feature Specification: Channel Feeds

**Feature Branch**: Unassigned (detached checkout)

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Channel Feeds PRD, design review 2026-12-03.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Subscribe a topic to an external feed (Priority: P1)

An eligible user sets up release notes or status updates to arrive as topic messages.

**Why this priority**: Teams can retire personal scripts and keep updates flowing when staff change.

**Independent Test**: Add a controlled feed containing five items, then publish an update and deactivate the creator.

**Acceptance Scenarios**

1. **Given** a valid address and eligible destination, **when** the user previews and saves, **then** preview shows the three newest items and saving posts those three once.
2. **Given** the creator has been deactivated, **when** the source publishes a new item, **then** the Feed Bot posts it on the next successful scheduled fetch.
3. **Given** an invalid feed response, **when** the user previews it, **then** they see the status and a safe, bounded diagnostic that helps them identify the problem.

### User Story 2 - Follow a Zulip view in a feed reader (Priority: P1)

A user copies a link for a view they can open and follows it in a feed reader.

**Why this priority**: Readers can follow work from tools they already use.

**Independent Test**: Copy links for a private topic and a personal view, then poll them from a reader without a Zulip session.

**Acceptance Scenarios**

1. **Given** an accessible view, **when** the user opens its copied link, **then** it returns up to 50 newest matching messages in the requested format.
2. **Given** a copied topic link, **when** the topic moves or is renamed, **then** the original link follows it and reflects the reader's current access.
3. **Given** lost access to a private view, **when** a reader polls the existing link, **then** it gets a valid empty feed. Resetting links or deactivating the account makes the link return 404.
4. **Given** a web-public topic, **when** an anonymous reader opens its public link, **then** it receives only web-public content.

### User Story 3 - Maintain an existing feed (Priority: P2)

A channel subscriber pauses a noisy feed, updates the source and resumes delivery.

**Why this priority**: The team affected by a feed can maintain it even after its creator leaves.

**Independent Test**: Seed an existing feed, then pause, edit and resume it as a subscribed non-creator.

**Acceptance Scenarios**

1. **Given** the replacement source includes identifiers already seen, **when** polling resumes, **then** only unseen items are eligible to post.
2. **Given** a source fails repeatedly, **when** it reaches three consecutive failures and then seven days of continuous failure, **then** one notice is posted and later updated when the feed pauses.

### User Story 4 - Subscribe to a company-network feed (Priority: P2)

An administrator sets up a feed published by an approved internal service.

**Why this priority**: Teams can follow internal tools without keeping a separate feed script running.

**Independent Test**: Configure an approved internal source and exercise preview and scheduled fetching as well as an attempted designation by a regular member.

**Acceptance Scenarios**

1. **Given** a reachable, approved company-network source, **when** an administrator marks, previews and saves it, **then** preview and polling can read it and the panel shows a building icon.
2. **Given** a user without administrator privileges, **when** they try to designate an internal source or change the approved address, **then** the change is rejected.

### User Story 5 - Transfer feed subscriptions (Priority: P3)

An administrator exports one organization's feed subscriptions and imports them into another at GA.

**Why this priority**: Consolidating organizations can preserve routing and polling settings with limited manual work.

**Independent Test**: Round-trip an OPML file containing matching and unmatched destination names and a credential-bearing source.

**Acceptance Scenarios**

1. **Given** an export or a third-party OPML file, **when** an administrator imports it, **then** matching channels are mapped by name and unmatched entries use the selected destination.
2. **Given** a source requires credentials, **when** its subscription is transferred, **then** credentials are absent from the file and the imported subscription waits for replacement credentials before polling.

### Edge Cases

- A source with fewer than three items posts only those available. Items with no identifier or link are skipped.
- An unchanged response counts as a successful poll. An invalid or oversized response counts as a failed fetch.
- Concurrent or retried polls preserve one posting decision per item. Overflow and initial backfill items remain remembered.
- A signed link remains usable during temporary access loss. A public link whose destination stops being web-public returns 404.
- Invalid signatures, mixed or incomplete signing parameters, and links used against a different organization return 404. A cached response follows the same visibility rules as a freshly generated one.
- An archived or otherwise non-postable destination suppresses incoming posts while preserving feed configuration and history.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A user in **Who can add feeds**, defaulting to Members and configurable by owners and administrators, MUST be able to add a feed from a channel menu or organization settings. Destinations MUST be selectable from channels the user can see and the Feed Bot MUST join a private destination at save time.
- **FR-002**: A feed MUST accept HTTP or HTTPS sources in RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1. Editable fields MUST include name, address, destination, topic, polling interval, authentication and paused state. Name and topic default to the source title, topic supports `{feed}` and `{author}`, and intervals are 5, 15, 30 or 60 minutes with 15 as the default.
- **FR-003**: Authentication MUST support none, Basic username and password, a named header and value, and credentials embedded in private addresses. Saved credentials MUST be write-only across interfaces, exports, diagnostics, notices, logs and events, including for administrators. Users MUST be able to replace credentials without seeing the previous values.
- **FR-004**: Preview MUST fetch immediately using the entered settings and show the three newest items in their message format without posting. Unparseable responses MUST show HTTP status and up to the first 2,000 characters as inert text after sensitive content is removed. Connection errors MUST show a safe error description.
- **FR-005**: On save, Zulip MUST post at most the three newest items via the organization-owned Feed Bot and remember the older ones. Scheduled fetches MUST post unseen items only, using GUID or ID, with item link as fallback. Delivery MUST survive creator deactivation, role changes and unsubscribe.
- **FR-006**: Polling MUST honor the selected interval, use conditional requests where the source supports them, apply a 10-second timeout and a 2 MB response cap, and follow up to five redirects subject to the same destination controls. Approved permanent redirects (301 or 308) MUST update the stored address. Credentials MUST stay within their approved origin.
- **FR-007**: Each item MUST appear as a bold linked title, author and date line, and a summary converted to Zulip Markdown and limited to 1,000 characters. A fetch MUST post at most ten item messages and one overflow message stating how many additional items arrived.
- **FR-008**: Three consecutive fetch failures MUST trigger one Feed Bot notice in the destination topic showing status or a connection error and up to 500 characters of safe response text. Seven days of continuous failures MUST pause the feed and update that notice. A successful fetch MUST clear the failure streak.
- **FR-009**: A feed's creator, organization administrators and current destination subscribers MUST be able to edit, pause, resume and delete it subject to destination and network permissions. Editing or moving a feed MUST retain its identity, creator and seen-item history.
- **FR-010**: Channel settings → Feeds MUST list all feeds for the channel with name, safe source host, topic, last fetch status and creator. Feed lists and add, update and removal notifications MUST respect current channel access.
- **FR-011**: Owners and administrators MUST be able to designate approved company-network feeds during preview and editing, with the same controls for scheduled fetches. The server operator MUST control reachable internal destinations. The panel MUST show a building icon for designated feeds.
- **FR-012**: The web view menu MUST offer **Copy feed link** for every view the user can currently open, including channels, topics, mentions, starred messages, one-to-one and group DMs, and searches. Atom and JSON Feed 1.1 MUST be available without a Zulip session using signed personal links. Web-public channel and topic views MUST also offer an unsigned link.
- **FR-013**: Issued personal links MUST survive channel renames, topic moves and renames, archiving and unarchiving, and changes to subscriptions, name, email and settings. Current access rules MUST apply to each request. **Personal settings → Feeds → Reset my feed links** and account deactivation MUST invalidate existing personal links.
- **FR-014**: Each output feed MUST contain up to the 50 newest accessible matching messages, newest first, with stable item identity, rendered message HTML, sender name and avatar, timestamp and Zulip permalink. Edits MUST update entries and deletion MUST remove entries. A reader rechecking an unchanged representation MUST be able to receive a response without re-downloading the feed body.
- **FR-015**: At GA, owners and administrators MUST be able to export OPML 2.0 containing names, safe source addresses, channel names, topics, intervals and authentication modes. Import MUST accept Zulip and third-party OPML, map by channel name or a chosen fallback, and flag subscriptions needing credentials or internal destination approval before activation.
- **FR-016**: The operator MUST be able to disable Channel Feeds server-wide. The feature defaults to enabled and authenticated sources MUST require configured protection for stored credentials. Availability MUST cover Cloud Standard and Plus and all self-hosted plans. Inbound subscriptions and outbound links target beta on 2027-03-29, with OPML at GA on 2027-06-07.
- **FR-017**: The RSS integration help page MUST offer a replacement action for organizations with an active legacy RSS bot, leading to Channel Feed setup.
- **FR-018**: Zulip MUST record audit events for feed creation, update (changed field names), deletion, company-network designation changes and personal link reset. Product reporting MUST count feeds per organization, items posted per day, failures by cause, link requests per day and cache hit rate without retaining credentials.

### Key Entities *(include if feature involves data)*

- **Channel Feed** — Organization-owned subscription with one destination, source configuration, creator reference, polling state and health.
- **Seen Feed Item** — Identity of an item encountered by one subscription, with a message reference if posted.
- **Feed Link** — Public or user-authorized reference to a Zulip view, with a representation format and stable destination identity.
- **Subscription Transfer File** — Portable OPML list of routing and source settings with credentials omitted.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of representative eligible users can preview and save a valid feed or subscribe to a Zulip view in a reader on their first unassisted attempt.
- **SC-002**: In a controlled add, edit, move and retry trial, initial delivery posts at most three items and no previously seen item is reposted.
- **SC-003**: All access tests preserve legitimate link continuity through supported view changes and disclose zero private messages after access is lost, including from warmed responses.
- **SC-004**: With 300 active inbound subscriptions and 300 readers following a popular view, normal messaging's 95th-percentile latency rises by at most 10% compared with the same workload without feeds. At GA + 90 days, feed-link cache hit rate exceeds 90%.
- **SC-005**: At GA + 90 days, 25% of Cloud Standard and Plus organizations have at least one active channel feed, and monthly legacy RSS integration ticket volume falls by 70% against the pre-launch monthly average.

## Assumptions

- Credential secrecy takes precedence over credential-free migration. Exports carry authentication mode only, omit credential-bearing address components, and flag any subscriptions that require new credentials or a new address.
- Link continuity preserves the reader subscription and current view access. When access is lost, an otherwise valid signed link returns an empty feed and resumes serving content if access returns. Account deactivation revokes existing links even if the account is later reactivated.
- The same destination policies apply to preview, polling and redirects. Internal reachability depends on the deployment and operator approval. Changing a designated feed's source requires administrator authorization. Diagnostics omit upstream text when it cannot safely be displayed.
- The rate limit counts ten individual item messages plus one overflow notice. When an author is unavailable, the author line omits it and the topic template uses the feed name for `{author}`.
- Responses may lag eligible new messages by up to five minutes. Access loss and visibility changes take effect immediately, and edits and deletions must be reflected by the next refresh within that window.
- The migration action opens a setup flow and leaves the existing integration active until the administrator retires it.
- Initial scope includes web menus and standard mobile feed readers. Native mobile menu integration, `{category}`, digest mode and reactions in JSON Feed are deferred beyond GA. External publishing, scraping, media enclosure processing beyond links, an in-app reader and cross-organization subscriptions are out of scope.
- The PRD provides the adoption and cache goals. The first-attempt usability and server-load thresholds are specification assumptions for acceptance testing.
