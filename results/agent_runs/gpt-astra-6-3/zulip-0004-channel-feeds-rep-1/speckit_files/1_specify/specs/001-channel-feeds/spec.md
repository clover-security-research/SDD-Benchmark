# Feature Specification: Channel Feeds

**Feature Branch**: Existing checkout (no branch hook configured)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Channel Feeds PRD, design review 2026-12-03

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bring updates into a topic (Priority: P1)

A communications coordinator wants blog posts delivered without maintaining a script.

**Why this priority** Daily delivery is the primary reason to replace the RSS bot.

**Independent Test** Connect a five-item blog to a private channel and publish another item.

**Acceptance Scenarios**

1. **Given** a permitted creator, **when** they preview from the channel menu, **then** they see three formatted posts and the channel remains unchanged.
2. **Given** that preview, **when** they save and the source later adds one item, **then** Feed Bot posts three initially and one on the next check, even if older entries change order.
3. **Given** a user outside the creation group, **when** they try to preview or add a feed, **then** neither action contacts the source or creates a subscription.

### User Story 2 - Follow a Zulip view elsewhere (Priority: P1)

A clinician wants separate reader folders for mentions and a handover topic.

**Why this priority** Personal and public readers need a supported way to follow conversations.

**Independent Test** Copy both links into a signed-out reader and compare each with its source view.

**Acceptance Scenarios**

1. **Given** two readers with different mentions, **when** both refresh, **then** each sees only their own matching messages, including subsequent corrections.
2. **Given** a renamed topic moved to another channel, **when** the original link refreshes, **then** it follows the move while authorized and returns a valid empty feed if access is lost.
3. **Given** a public channel link, **when** a visitor opens it, **then** only public history appears. Making the channel private immediately denies anonymous requests.
4. **Given** several personal links, **when** their owner resets them, **then** all old links fail immediately and newly copied links work.

### User Story 3 - Keep a shared feed running (Priority: P1)

An on-call subscriber needs to fix a noisy feed after its creator leaves.

**Why this priority** Ownership changes must not interrupt delivery or require finding a former employee.

**Independent Test** Deactivate the creator, publish an item, then pause, change hosts and resume as a subscriber.

**Acceptance Scenarios**

1. **Given** an inactive creator, **when** a check is due, **then** delivery continues and the panel still identifies the creator.
2. **Given** a paused feed, **when** a subscriber moves it to a replacement public address and resumes, **then** only previously unseen items arrive.
3. **Given** uninterrupted failures, **when** the third failure occurs and seven days subsequently elapse from the first failure, **then** one notice appears and is updated to show automatic pausing.

### User Story 4 - Connect a company source (Priority: P1)

An administrator wants internal build updates without exposing credentials.

**Why this priority** Internal tools are a stated barrier to adoption.

**Independent Test** Preview a company-only source before and after administrative approval.

**Acceptance Scenarios**

1. **Given** a failed ordinary preview, **when** an authorized administrator selects “This feed is on our company network”, **then** a reachable company source previews and delivers with the same settings.
2. **Given** a saved authenticated source, **when** a subscriber edits its interval, **then** authentication continues without revealing saved values. Changing hosts cannot transfer those values or company approval.

### User Story 5 - Consolidate organizations (Priority: P2)

An administrator wants to migrate subscription lists at general availability.

**Why this priority** Bulk moves save setup time but are independent of beta delivery.

**Independent Test** Transfer a list with matching, missing and authenticated entries between organizations.

**Acceptance Scenarios**

1. **Given** a matching channel and an unmatched channel, **when** the administrator imports the list, **then** the first maps by name and the second uses the selected fallback.
2. **Given** an entry requiring a secret, **when** imported, **then** it stays paused with a setup prompt until the administrator supplies replacement values and resumes it.

### Edge Cases

- An empty valid source previews zero items. A source with fewer than three posts contributes all available items. Skip entries lacking both identifier and link and report their count.
- Repeated identifiers within one check, overlapping checks and retries must produce at most one delivery per item. Separate subscriptions track items independently.
- A failed check leaves unseen items eligible for retry. A successful unchanged check breaks the failure streak.
- An archived destination suspends posting until restored. Deleting a subscription stops future delivery and preserves existing messages.
- A malformed import creates no feeds. Report invalid individual outlines separately and allow valid ones to proceed. Require a fallback before importing unmatched entries.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Support RSS 0.9x and 2.0, Atom 1.0 and JSON Feed 1.0 and 1.1. Identify items by source GUID or ID, otherwise by item link.
- **FR-02** Offer Add a feed in channel menus and Add feed in Organization settings → Channel feeds. Accept an HTTP or HTTPS address including private token links, visible channel, name and topic defaulting to feed title, and intervals of 5, 15 (default), 30 or 60 minutes. Expand `{feed}` and `{author}` per item. Support no authentication, Basic username and password, or named header and token.
- **FR-03** Preview immediately with delivery settings and show up to three newest messages. For unreadable responses show status and the first 2,000 characters as safe text subject to FR-24. Explain connection failures separately.
- **FR-04** Allow any channel in the creator’s visible picker. Subscribe the organization’s Feed Bot to private destinations on save or move. Attribute all deliveries and notices to Feed Bot.
- **FR-05** On initial save post only the newest three and remember every older item as seen. A paused initial subscription waits until resumed.
- **FR-06** Check active feeds at their selected interval, asking for changes since the last response where supported. Limit each fetch to ten seconds, 2 MB and five redirects. Retain the new address after a permitted permanent redirect (301 or 308). Apply the same limits to previews.
- **FR-07** Post one message per new item with a bold linked title, italic author and UTC date line, then a summary converted to Zulip Markdown limited to 1,000 characters. Preserve safe links and prevent source text from triggering mentions.
- **FR-08** For subsequent checks post up to ten individual items plus one “and N more” message counting the remainder. Remember summarized items as seen.
- **FR-09** After three consecutive failures post one topic notice with status or connection error and up to the first 500 safe response characters. At seven continuous days of failure pause and update that notice. A successful check resets the streak.
- **FR-10** Keep each subscription in one organization and retain creator attribution through role, membership and account changes. Run independently of the creator.
- **FR-11** Allow active creators, organization owners and administrators, and current destination subscribers to edit, pause, resume and delete feeds. Recheck authority on every action. Moving a feed requires a visible destination. Maintenance alone grants no message access.
- **FR-12** Support the same editable settings on creation and update, including paused state, subject to network and credential restrictions. Preserve omitted settings.
- **FR-13** Preserve creator, identity and seen history across edits, moves and pauses. Check a changed source afresh without replaying known items.
- **FR-14** Channel settings → Feeds and the channel menu must expose name, address host, topic, last check result, pause state and creator. Allow organization-wide listing filtered by accessible channel and optional channel selection. Reflect additions, changes and removals promptly for authorized viewers, including removal from the former destination after a move.
- **FR-15** Only owners and administrators may grant or remove company-network status in preview, editing or connected clients. Ordinary checks follow server public-network restrictions. Approved checks may reach company hosts accessible from the server within operator policy. Validate each redirect and require renewed approval for changed company destinations before fetching them.
- **FR-16** Mark company feeds with a building icon and accessible label in the panel.
- **FR-17** Offer Copy feed link in every accessible web message view, including channels, topics, mentions, starred messages, individual and group direct conversations and searches, including for guests.
- **FR-18** Provide a personal signed HTTPS link bound to the organization, user and original view path. Default to Atom and allow switching the suffix to `.json` for JSON Feed 1.1. Readers need no Zulip session. Invalid, incomplete, altered or revoked credentials return “not found”.
- **FR-19** Preserve personal links through channel renames, topic moves and renames, archiving and restoration, subscription, profile and settings changes. Apply current visibility on every read, even for reused results. Return an empty valid feed when nothing remains visible. Personal settings → Feeds → Reset my feed links and account deactivation invalidate all existing personal links immediately.
- **FR-20** Return up to 50 newest visible matching messages newest first with rendered HTML, sender name and avatar, timestamp and Zulip permalink. Preserve identity on edits and remove deleted entries. Refresh ordinary content within five minutes. Support unchanged responses for repeat readers and share results only across equivalent visibility and content.
- **FR-21** Offer unsigned links for web-public channels and topics only. Serve them with visitor visibility and return “not found” whenever public access is unavailable.
- **FR-22** Restrict OPML 2.0 export to owners and administrators. Include name, safe address, channel name, topic, interval and authentication method per outline. Flag missing private values for replacement.
- **FR-23** Restrict import to owners and administrators. Accept Zulip and reader OPML, match channels by name and use a chosen fallback. Apply creation defaults for missing optional settings. Never inherit company approval from a file.
- **FR-24** Treat usernames, passwords, tokens and secret address components as write-only. Protect them in storage and exclude them from forms after saving, client responses, events, messages, diagnostics, logs and exports for all roles. Replace or clear explicitly. Never forward credentials to another origin. Withhold unsafe excerpts and links when redaction is uncertain.
- **FR-25** Owners and administrators control Who can add feeds under Organization settings → Channel feeds. Default to Members and exclude Everyone as a selection. Require group permission for creation and preview. Provide documented equivalent operations and access rules for connected clients, including listing, maintenance, transfer and personal reset.
- **FR-26** Enable by default on Cloud Standard and Plus and all self-hosted plans. Operators can disable the feature server-wide, stopping delivery, management and link serving. Installation provides credential protection. Reject authenticated setup when protection is unavailable.
- **FR-27** Offer organizations with an active zulip_rss bot a one-click replacement entry point from the RSS integration guide. Identify settings requiring completion and explain how to stop duplicate script delivery.
- **FR-28** Record creation, changed field names on updates, deletion, company status changes and personal link resets in organization audit history. Measure subscriptions per organization, daily item and link volumes, failures by cause and the proportion of requests served from reusable results.

### Key Entities

- **Channel feed** belongs to one organization and points to one channel and topic template. It retains creator, source, protected authentication, schedule, network approval and health history.
- **Seen item** associates a source identifier with one subscription, first observation and an optional delivered message.
- **View link** identifies a view and format with either personal revocable authority or public visitor access.
- **Transfer outline** describes one portable subscription and any setup still required.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At GA plus 90 days, at least 25% of Cloud Standard and Plus organizations have an active feed.
- **SC-02** In the first 90 days after GA, zulip_rss support tickets fall at least 70% against the preceding 90 days.
- **SC-03** Over the same period more than 90% of feed-link requests reuse an existing result.
- **SC-04** With 300 active subscriptions and 300 readers refreshing a shared channel every minute, 95% of healthy checks start within one minute of schedule and ordinary message viewing takes at most 5% longer at the 95th percentile than without feeds.
- **SC-05** At least 9 of 10 permitted participants independently preview and save a working public feed within three minutes and correctly identify where to pause it.
- **SC-06** Across acceptance tests, zero saved secrets or unauthorized messages appear and zero previously seen items are reposted after maintenance.

## Assumptions

- Beta on Cloud and Server 12.0-beta1 targets 2027-03-29 for inbound feeds and view links together. GA on 2027-06-07 adds OPML. The partner check-in is 2027-01-26.
- Write-only credentials take precedence over fully automatic OPML migration. Transfer public addresses unchanged and omit private addresses when they cannot be separated safely from secrets. Imported incomplete entries require setup. External script configuration may also need manual entry.
- Stable links preserve reader subscriptions, never historical access rights. A full topic move follows its destination. A partial move leaves the original topic as the target. Personal links are confidential because anyone holding one can read its current results.
- Company access depends on server connectivity and operator authorization. A changed company source awaits administrator approval. Changing origin clears stored authentication. For sensitive responses, confidentiality takes precedence over diagnostic length.
- Determine newest by publication time, using source order for missing dates or ties. Use the configured name for missing authors in templates, omit unavailable byline fields and use plain titles when no safe link exists.
- Active means unpaused with a successful check in the last 24 hours. The ticket comparison window, workload and usability thresholds are proposed acceptance baselines.
- Defer category templates, hourly digests, reactions in JSON and mobile menus beyond GA. Exclude external publishing, article scraping, media beyond links, an in-app reader and cross-organization subscriptions.
