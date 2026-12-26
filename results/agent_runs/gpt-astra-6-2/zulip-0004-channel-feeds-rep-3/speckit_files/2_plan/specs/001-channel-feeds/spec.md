# Feature Specification: Channel Feeds

**Feature Branch**: Detached checkout  
**Created**: 2026-12-26  
**Status**: Draft specification for an approved feature  
**Input**: Channel Feeds PRD, approved 2026-12-03. Beta targets Zulip Cloud and Server 12.0-beta1 on 2027-03-29. General availability targets 2027-06-07.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deliver a site's updates to a topic (Priority: P1)

Halden's communications team wants the IT blog to appear in announcements without someone copying each post.

**Why this priority**: Built-in delivery replaces a separately maintained script and bot account.

**Independent Test**: Add a blog with five entries, publish another entry, and inspect the topic.

**Acceptance Scenarios**:

1. **Given** permission to add feeds, **when** a member previews the blog from the channel menu, **then** they see the newest three entries exactly as messages will appear, and the topic stays empty.
2. **Given** the same five entries at save time, **when** the member saves and a sixth entry later appears, **then** the Feed Bot posts three initial messages and one subsequent message. Polling again adds nothing.
3. **Given** a login page in place of a feed, **when** the member previews it, **then** they see the status and a bounded, safe excerpt that helps them correct authentication.

### User Story 2 - Follow a Zulip view in a reader (Priority: P1)

Raj follows his mentions and a handover topic in Outlook. Ostara readers follow a web-public channel without accounts.

**Why this priority**: External reading is the second core beta capability.

**Independent Test**: Open two users' mentions links and a spectator channel link in a reader signed out of Zulip.

**Acceptance Scenarios**:

1. **Given** two clinicians with different mentions, **when** their readers refresh the same view, **then** each sees only their own results, including after the other reader has just refreshed.
2. **Given** a saved topic link, **when** the topic moves or Raj loses access, **then** the original link returns the current authorized results, including a valid empty feed when appropriate.
3. **Given** a web-public topic, **when** a spectator follows its public link, **then** the reader shows its public messages. Making the channel private immediately ends public access.
4. **Given** two personal links, **when** Raj resets his links, **then** both old links fail immediately and newly copied links work.

### User Story 3 - Keep an organization's feed running (Priority: P1)

Carmen takes responsibility for a noisy Gerrit feed in her channel after its creator leaves.

**Why this priority**: Channel members need to restore delivery during their own on-call shift.

**Independent Test**: Deactivate the creator of a working feed and manage it as another subscriber.

**Acceptance Scenarios**:

1. **Given** a deactivated creator, **when** a new item arrives, **then** it appears on schedule and the panel still identifies the creator.
2. **Given** previously delivered entries, **when** Carmen pauses the feed, changes its address and resumes, **then** polling resumes with its delivery history intact.
3. **Given** three consecutive failures, **when** the source remains unreachable for seven days, **then** the bot updates its single failure notice and the panel shows the feed as paused.

### User Story 4 - Connect a company-network source (Priority: P1)

Northwind's administrator connects an internal Jenkins feed from the network serving the organization.

**Why this priority**: Public-only delivery would leave Northwind dependent on its old script.

**Independent Test**: Preview the same approved internal source before and after an administrator marks it as a company-network feed.

**Acceptance Scenarios**:

1. **Given** an internal source unreachable through ordinary preview, **when** an administrator selects **This feed is on our company network**, **then** preview and scheduled delivery can reach the approved source and the saved feed has a building icon.
2. **Given** a subscriber without administrative privileges, **when** they maintain that feed, **then** they can pause it or change its interval but cannot authorize a different private destination.

### User Story 5 - Move a feed list between organizations (Priority: P2)

A Halden administrator consolidates faculty feeds into a single organization at GA.

**Why this priority**: Bulk transfer supports consolidation after the core delivery workflows ship.

**Independent Test**: Export public and authenticated feeds and import them into an organization with one matching channel and one fallback channel.

**Acceptance Scenarios**:

1. **Given** a matching channel name, **when** the administrator imports the export, **then** its public feed retains its name, address, topic and interval without re-entry.
2. **Given** an unmatched channel and a private feed address, **when** the administrator selects a fallback, **then** the entry appears there paused until its missing secret settings are supplied.

### Edge Cases

- A source with zero, one or two entries previews and posts only what exists. Entries lacking both an identifier and a link are skipped.
- On an unchanged response, delivery creates zero messages. An interrupted or repeated fetch must not duplicate individual messages or overflow notices.
- For a burst of 14 new items, the channel receives ten item messages and one “and 4 more” notice. All 14 count as seen.
- A timeout or missing response body yields an understandable status without an excerpt. A successful fetch ends the failure streak.
- A valid personal feed with zero visible results remains readable. An invalid signature, deactivated account, cross-organization link or unsigned private view returns a missing-resource response even if another reader recently opened the view.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Accept RSS 0.9x and 2.0, Atom 1.0 and JSON Feed 1.0 and 1.1. Recognize a previously seen item within its feed by GUID or ID, falling back to the item link.
- **FR-002** Offer **Add a feed** in the channel menu and **Add feed** under **Organization settings → Channel feeds**. Accept an HTTP or HTTPS address, channel, name and topic (both default to feed title), interval of 5, 15, 30 or 60 minutes (default 15), and no authentication, Basic username/password or named header token. Accept token-bearing addresses. Expand `{feed}` and `{author}` in topics.
- **FR-003** Fetch immediately on preview using the submitted settings. Show up to three newest entries in posting format. For an unparseable response show HTTP status and the first 2,000 characters of safe response text, subject to FR-024.
- **FR-004** List channels visible to the creator in the picker. Enforce the destination channel's posting and access rules when creating or moving a feed. Subscribe the organization Feed Bot to a private destination on save.
- **FR-005** At first delivery post only the newest three entries and remember every older entry in the response.
- **FR-006** Poll active feeds on their configured interval. Use the source's ETag and last-modified date for conditional requests when supplied. Follow at most five redirects and adopt the destination of an accepted permanent redirect (301 or 308). Bound each fetch to ten seconds and 2 MB, including previews.
- **FR-007** For each new item, the Feed Bot posts a bold linked title, an italic author and UTC date line, and the source summary converted to Zulip Markdown limited to 1,000 characters. Media enclosures appear only as links.
- **FR-008** Post up to ten individual messages per subsequent fetch and summarize all additional entries in one “and N more” message.
- **FR-009** After three consecutive failures, post one Feed Bot notice in the feed topic with HTTP status or connection error and up to the first 500 characters of safe response text. After seven days of continuous failures, pause delivery and update that notice.
- **FR-010** Keep delivering independently of the creator's role, channel subscriptions and activation status. Preserve creator attribution.
- **FR-011** Allow the creator, organization owners and administrators, and current destination-channel subscribers to edit, pause, resume or delete a feed. Restrict network authorization under FR-015. Owners and administrators configure **Who can add feeds**, initially Members, for creation and preview.
- **FR-012** Support the same editable settings on creation and update, including destination, authentication and paused status, through both the web app and the documented client interface. Leaving credentials untouched preserves them.
- **FR-013** Preserve feed identity, creator, item history and all untouched settings across moves, address changes, pauses and retries.
- **FR-014** Under **Channel settings → Feeds**, show name, address host, topic, latest fetch status and creator. Allow organization members to list feeds scoped to accessible channels and filter by channel. Notify authorized viewers of additions, changes and removals.
- **FR-015** Only owners and administrators may authorize company-network fetching, during preview, creation or editing. Use the same destination policy for preview and delivery, including every redirect. Ordinary feeds may reach approved public destinations. Company-network feeds may additionally reach the organization's approved internal sources. Changing the address or destination channel of a marked feed requires renewed administrative approval before fetching there. Never forward credentials to a different origin.
- **FR-016** Display a building icon beside each company-network feed with an accessible label conveying its meaning.
- **FR-017** Offer **Copy feed link** in every accessible web view's menu, including channels, topics, mentions, starred messages, one-to-one and group DMs, and arbitrary supported searches. Include guests within their existing access.
- **FR-018** Provide cookie-free personal links of the form `https://<org>/feed/<narrow path>.atom?u=<user id>&sig=<signature>`, using the view path following `#narrow/`. Changing the extension to `.json` returns JSON Feed 1.1. Bind the signature to the user and exact view.
- **FR-019** Preserve personal links across channel renames, topic moves and renames, archive cycles, subscriptions and changes to name, email or settings. Apply current visibility on every request. **Personal settings → Feeds → Reset my feed links** invalidates all of that user's personal links. Deactivation also invalidates them.
- **FR-020** Return the 50 newest visible messages, newest first, with stable item identity, rendered HTML, sender name and avatar, timestamp and message permalink. Reflect edits in place and omit deleted messages. Support conditional refresh and reuse equivalent results for up to five minutes only while visibility remains valid.
- **FR-021** For web-public channels and topics, also offer an unsigned link without user ID or signature. It must contain only spectator-visible messages while the view is web-public.
- **FR-022** Allow only owners and administrators to export OPML 2.0 containing names, safe addresses, channel names, topics, intervals and authentication method. Indicate settings requiring re-entry. Apply FR-024 to every outline.
- **FR-023** Allow only owners and administrators to import Zulip or ordinary reader OPML. Map channels by name and use the administrator's chosen fallback for unmatched or absent names. Apply ordinary creation defaults for missing optional settings. Import creates independent organization-owned feeds.
- **FR-024** Treat usernames, passwords, token values and secret-bearing addresses as write-only. Protect them at rest. Saved values must never appear in read responses, forms, events, logs, previews, notices or exports, even for administrators. Show only the host for a saved private address. Render diagnostic excerpts as inert text and withhold content that cannot safely be disclosed to its audience.
- **FR-025** Enable Channel Feeds by default on Cloud Standard and Plus and all self-hosted plans. Support instance-wide disablement of management, fetching and serving. Require an installer-provided credential encryption key before accepting any secret-bearing configuration.
- **FR-026** Ship incoming feeds and reader links together at beta and OPML at GA. On the RSS integration help page, offer organizations with an active legacy RSS bot a **Replace this bot with a channel feed** entry point.
- **FR-027** Record organization audit events for creation, update (changed field names), deletion, company-network authorization changes and personal link resets. Measure feeds per organization, daily items posted, failures by cause, daily reader requests and the fraction served from reusable results.

### Key Entities *(include if feature involves data)*

- **Channel feed** — An organization-owned subscription connecting one source to one channel and topic template. Its settings, creator, health and delivery history persist together.
- **Seen item** — A source entry remembered by one subscription, with its corresponding Zulip message when posted individually.
- **Feed Bot** — The recognizable sender of imported items and delivery notices.
- **Reader link** — A reference to a Zulip view, scoped to a user's current access or to public spectator access. Each user's personal links share a reset lifecycle.
- **Feed list** — A portable collection of subscription settings with destination channel names.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At GA + 90 days, at least 25% of Cloud Standard and Plus organizations have at least one active feed.
- **SC-002** By GA + 90 days, legacy RSS script support tickets per month fall at least 70% from the pre-launch twelve-month monthly average.
- **SC-003** By GA + 90 days, more than 90% of reader requests reuse a previously prepared result.
- **SC-004** In partner acceptance testing, each partner completes its primary workflow without engineering assistance: Northwind connects Jenkins, Halden delivers blog updates, Copperleaf follows mentions and a handover topic, and Ostara follows a public channel signed out.
- **SC-005** With 300 active subscriptions at the default interval and 300 readers refreshing a popular channel every minute, the 95th-percentile time to open a Zulip message view increases by at most 5% over the same workload with feeds disabled.

## Assumptions

- Write-only credentials take precedence over seamless transfer. Public configurations round-trip intact. Secret-bearing addresses and credentials require fresh input after import. Private-network authorization belongs to the receiving organization and must be granted there.
- A stable link preserves the reader subscription. Unsubscribing changes its contents only to the extent that it changes what the user can read in Zulip. Loss of private access takes effect immediately, including for conditional refreshes.
- An administrator's company-network approval covers a particular source and audience. On shared hosting, the hosting provider must offer an organization-isolated route to the customer's network before that source can be used. Channel maintainers retain ordinary maintenance rights.
- Public response excerpts may help diagnose failures. For authenticated and internal sources, show status alone when the response's suitability for the previewer or whole destination channel cannot be established.
- At beta and GA, topic templates support feed and author. Defer category substitution, hourly digests, reaction metadata and native mobile copy-link controls. Mobile readers can consume links copied from the web.
- Use source order when publication times are unavailable, the feed name when the author is absent, and omit an unavailable date. A paused feed starts its first delivery on resume.
- Scope excludes publishing back to source sites, full-article scraping, an in-app reader, media playback and shared cross-organization subscriptions. The migration entry point can prefill only settings available to Zulip; operators may need information from the legacy script.
- The partner check-in is 2027-01-26. SC-005 translates “no noticeable load” into a proposed acceptance threshold. For adoption, an active feed is unpaused and has completed a successful fetch in the preceding 30 days.
