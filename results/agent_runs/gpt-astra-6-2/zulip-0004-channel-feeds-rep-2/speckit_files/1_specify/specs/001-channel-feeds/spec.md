# Feature Specification: Channel Feeds

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Channel Feeds PRD approved on 2026-12-03. Teams want external updates delivered to Zulip topics and Zulip conversations available in existing feed readers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deliver a publication to a topic (Priority: P1)

Halden's communications team wants each new IT news item to arrive in announcements without someone copying it or operating a bot.

**Why this priority**: This replaces the daily manual task and the separately maintained RSS script.

**Independent Test**: Connect a test publication with six articles, publish a seventh, and inspect the destination topic.

**Acceptance Scenarios**:

1. **Given** a permitted member and six articles, **when** the member previews the feed, **then** they see the newest three formatted messages and the topic stays unchanged.
2. **Given** that preview, **when** the member saves and the publication subsequently adds an article, **then** the Feed Bot posts three initial messages and one new message at the next poll. Later polls produce no duplicates.
3. **Given** a source that returns a login page, **when** the member previews it, **then** the preview explains the failure and the member can supply replacement credentials.

### User Story 2 - Follow a Zulip view outside Zulip (Priority: P1)

A clinician follows mentions and a handover topic in Outlook. A community contributor follows a web-public topic without a Zulip account.

**Why this priority**: Both readers need a supported alternative to checking Zulip manually.

**Independent Test**: Open copied links in a reader without browser cookies, using two clinicians with different mentions and a spectator.

**Acceptance Scenarios**:

1. **Given** different mentions for the two clinicians, **when** both refresh their feeds in either format, **then** each sees exactly their own matching messages.
2. **Given** a saved private topic link, **when** the topic moves or the clinician loses access, **then** the same link returns the currently visible history, including a valid empty feed when none is visible.
3. **Given** a public topic link, **when** a spectator opens it, **then** they see only its web-public history. Removing web-public access ends anonymous delivery.

### User Story 3 - Keep a channel feed running (Priority: P1)

An on-call subscriber can take over a noisy feed even after its creator leaves.

**Why this priority**: Routine maintenance must survive staff turnover.

**Independent Test**: Deactivate the creator of an existing feed and have another subscriber pause, edit and resume it.

**Acceptance Scenarios**:

1. **Given** an inactive creator, **when** an item arrives, **then** delivery continues and the original creator remains listed.
2. **Given** a paused feed, **when** a subscriber changes its address and resumes it, **then** previously seen items stay suppressed and new items resume delivery.
3. **Given** repeated failures, **when** the failure thresholds are reached, **then** subscribers see one notice followed by an update announcing the automatic pause.

### User Story 4 - Connect an internal publication (Priority: P1)

Northwind's administrator connects an internal Jenkins publication using the same preview and delivery flow as a public feed.

**Why this priority**: Intranet reachability determines whether Northwind can retire its RSS host.

**Independent Test**: Preview and save an approved internal source reachable from the installation.

**Acceptance Scenarios**:

1. **Given** a failed ordinary preview, **when** an administrator selects **This feed is on our company network**, **then** preview and delivery can reach the approved internal publication and its listing shows the building icon.
2. **Given** a regular subscriber, **when** they propose a different internal destination, **then** that address needs administrator approval before any internal fetch.

### User Story 5 - Transfer a feed list (Priority: P2)

A faculty administrator consolidates subscriptions into a new organization at general availability.

**Why this priority**: Bulk transfer supports reorganizations after the beta delivery flows are available.

**Independent Test**: Transfer a list containing a public feed and an authenticated feed into an organization with one matching channel name.

**Acceptance Scenarios**:

1. **Given** an exported list, **when** the administrator imports it and chooses a fallback channel, **then** matching entries use their named channels and unmatched entries use the fallback.
2. **Given** an entry requiring private connection details, **when** imported, **then** its nonsecret configuration survives and it awaits replacement credentials before delivery.

### Edge Cases

- An empty publication saves without posting. An item without an identifier or link is skipped. A retry, repeated identifier or overlapping poll must never cause a second delivery.
- An unchanged response counts as a successful fetch. A success ends the failure streak. Paused feeds produce no scheduled messages.
- A credential or private response cannot be exposed through a diagnostic, redirect, event, export or change of destination. Show a redaction or safe error description when an excerpt would disclose restricted content.
- Revoking visibility applies on the next reader request, including requests for unchanged or recently served content. A reader's locally downloaded copies are outside Zulip's control.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Accept RSS 0.9x and 2.0, Atom 1.0 and JSON Feed 1.0 and 1.1. Identify items within each feed by GUID or ID, falling back to the item link. |
| FR-002 | Offer **Add a feed** in the channel menu and **Add feed** in Organization settings → Channel feeds. Accept an HTTP or HTTPS address including private token addresses, name, channel, topic, interval and authentication (none, Basic username/password, or named header/token). Default name and topic to the feed title. Expand `{feed}` and `{author}` in topics. Offer 5, 15, 30 and 60 minutes, default 15. |
| FR-003 | Preview immediately with the proposed settings and show up to three newest items as messages. For unparseable responses show status and up to the first 2,000 characters as inert text subject to diagnostic confidentiality. Explain connection failures without a response. |
| FR-004 | Populate the picker from visible channels in the current organization. Respect destination posting restrictions when configuring delivery. Subscribe the Feed Bot to a private destination on successful save. |
| FR-005 | On first save post only the three newest available items and remember all older items in that fetch. |
| FR-006 | Poll on the chosen interval using the previous response's change validators when available. Follow up to five permitted redirects and persist the new address on a permanent redirect (301 or 308). Limit fetches including previews to ten seconds and 2 MB of response data. |
| FR-007 | Post each new item as a Feed Bot message with a bold linked title, an italic author and UTC date line, then the feed summary converted to Zulip Markdown and limited to 1,000 characters. |
| FR-008 | Deliver at most ten individual items per poll. Count remaining new items in one “and N more” message and mark them seen. |
| FR-009 | After three consecutive failures post one notice in the destination topic with status or connection error and up to 500 characters of safe response text. After seven continuous days of failures pause the feed and update that notice. |
| FR-010 | Organization-owned delivery continues through creator role, subscription and account changes. Preserve creator attribution. |
| FR-011 | Permit the creator, owners, administrators and current destination subscribers to edit, pause, resume and delete a feed, subject to destination visibility and the network and credential restrictions below. Deletion stops future delivery. |
| FR-012 | Support the same editable configuration fields on creation and update, including paused state. Preserve omitted settings. Credentials are write-only, including usernames and embedded address tokens. Protect stored credentials and accept replacements without revealing prior values to any user. |
| FR-013 | Preserve feed identity, creator and seen-item history across edits, moves, pauses and resumes. Changing the destination or address must preserve unrelated settings. |
| FR-014 | Channel settings → Feeds and the channel menu give access to the list for that channel, showing name, address host, topic, last fetch status and creator. |
| FR-015 | Only owners and administrators may authorize company-network access in preview, edit or programmatic configuration. Apply ordinary public-address restrictions by default. Apply approved reachability to both preview and polling, checking each redirect before connection. |
| FR-016 | Display the building icon for approved company-network feeds with an accessible label describing its meaning. |
| FR-017 | Offer **Copy feed link** in the web view menu for every currently accessible narrow, including channels, topics, mentions, stars, one-to-one and group DMs, and searches. Members and guests can follow their own accessible views without a browser session. |
| FR-018 | Personal links use the organization's HTTPS address, `/feed/<narrow path>.atom?u=<user id>&sig=<signature>`, with the same encoded path as the view after `#narrow/`. The signature binds the user and path. Changing the suffix to `.json` returns JSON Feed 1.1. Reject invalid personal links with 404. |
| FR-019 | Preserve personal links through channel renames, topic moves and renames, archive cycles and changes to subscription, name, email or settings. Evaluate current message access on every request. **Personal settings → Feeds → Reset my feed links** invalidates all that user's old links immediately. Deactivation also returns 404. |
| FR-020 | Return up to 50 newest visible matching messages, newest first, with rendered HTML, sender name and avatar, timestamp and Zulip permalink. Edits update the same entry and deleted messages disappear. Support conditional refresh with a 304 only for an unchanged authorized result. Reuse identical authorized output for up to five minutes. |
| FR-021 | Offer unsigned links without user or signature for web-public channel and topic views. Evaluate as a spectator on each request and return 404 for any other unsigned view. |
| FR-022 | At GA let owners and administrators export OPML 2.0 with feed name, transferable address, channel name, topic, interval and authentication method. Exclude all credential values, including those embedded in addresses. |
| FR-023 | At GA accept Zulip and ordinary reader OPML. Match destination channels by name, with an administrator-selected fallback. Apply ordinary creation defaults for missing metadata. Identify entries requiring a replacement private address or login and keep them paused until configured. |
| FR-024 | Owners and administrators manage **Who can add feeds**, default Members, excluding the everyone group. Apply it to adding and previewing. Provide documented, feature-levelled programmatic listing (optionally filtered by channel), creation, preview, update, deletion, administrator export/import and personal reset with the same permissions as the UI. Deliver add/update/remove notifications only within the appropriate channel visibility. |
| FR-025 | Enable Channel Feeds by default on Cloud Standard and Plus and all self-hosted plans. Support an installation-wide off switch. Generate the installation credential key during setup and refuse authenticated setup without it. Link active RSS bot organizations from RSS integration help to a one-click replacement flow. |
| FR-026 | Audit creation, changed field names, deletion, company-network approval changes and personal link resets. Measure feeds per organization, daily items and reader requests, failures by cause and feed response reuse. Logs and analytics must exclude credentials and signed links. |

### Key Entities

- **Channel feed** — one organization's subscription, destination channel and topic template, source, authentication method, creator, schedule, network approval, delivery state and health history.
- **Seen feed item** — an identity within one subscription, time first seen and optional delivered message. Initial backlog and summarized items also have identities.
- **Feed link** — an organization and view in a reader-friendly format. Personal links belong to one account and share its reset lifecycle. Public links follow spectator access.
- **Transfer entry** — portable nonsecret feed configuration, including the destination channel name for matching.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At GA + 90 days, at least 25% of Cloud Standard and Plus organizations have at least one active feed.
- **SC-002** — By GA + 90 days, the rate of RSS script support tickets falls at least 70% from the prelaunch baseline of 212 in twelve months, comparing equal-length periods or normalized rates.
- **SC-003** — At GA + 90 days, more than 90% of feed-link requests reuse a previously prepared result. In a trial with 300 readers of one web-public channel, unchanged content needs preparation at most once per five minutes.
- **SC-004** — In partner acceptance testing, a communications team member delivers news without operating a script, an on-call subscriber resumes delivery after creator departure without duplicate posts, and a clinician follows mentions in Outlook. Each completes the journey without operator assistance after setup.
- **SC-005** — In a trial with 300 healthy feeds, each publishes a new item by its next scheduled poll plus one minute for dispatch. Under the combined feed and reader workload, the 95th-percentile time to open a channel increases by at most 5% against the same installation without that workload.

## Assumptions

- The partner check-in is 2027-01-26. Inbound feeds and reader links target Cloud and Server 12.0-beta1 on 2027-03-29. OPML targets GA on 2027-06-07. The scale trial sizes, dispatch tolerance and 5% latency threshold make “no noticeable load” testable.
- Stable links preserve the reader subscription through access changes. Current Zulip history permissions determine its contents. A move follows the logical topic only to the extent visible to the reader.
- Credential confidentiality takes precedence over a completely unattended transfer. Export authentication method and nonsecret settings. Omit a private address in full if its secret cannot be reliably separated. A changed source origin requires fresh credentials and renewed company-network approval where applicable. Internal error responses shared in a channel use a safe description when their contents cannot be safely disclosed.
- Company-network access depends on administrator approval and operator-authorized destinations reachable from the installation. Moving delivery requires permission to configure the new destination. Imports require local approval for internal sources.
- Resolve the open scope choices by supporting only feed and author topic substitutions through GA. Defer category substitution, hourly digests, reactions in JSON feeds and native mobile menu actions. An absent author expands to an empty string, with the feed title as fallback for an empty resulting topic.
- The migration helper can reuse discoverable bot and channel information. An externally managed script's unavailable connection details must be supplied by the operator, who must retire the old posting job to avoid duplicate delivery.
- The scope covers reading published entries, linking media and delivering messages within one organization. Article scraping, enclosure playback, publishing to external sites, cross-organization subscriptions and an in-app feed reader are outside scope.
