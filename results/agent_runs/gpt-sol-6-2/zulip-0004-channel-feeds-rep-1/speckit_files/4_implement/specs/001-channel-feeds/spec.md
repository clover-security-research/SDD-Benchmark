# Feature Specification: Channel Feeds

**Feature Branch**: Detached HEAD

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Channel Feeds PRD covering inbound subscriptions, outbound view feeds, and feed migration.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bring an external feed into a topic (Priority: P1)

A permitted member subscribes a topic to release notes or status updates that the team currently copies by hand.

**Why this priority** — Teams can follow updates without operating a script or depending on its owner.

**Independent Test** — Use a feed fixture with five items, save it from the channel menu, add an item at the source, and observe the next poll.

**Acceptance Scenarios**

1. Given five items, when the member previews the subscription, then Zulip shows three rendered messages and posts nothing. Saving posts the three newest items as the Feed Bot.
2. Given a saved feed and a deactivated creator, when the next poll sees a new item and previously seen items, then only the new item is posted.
3. Given a login page instead of a feed, when a member previews it, then they see the HTTP status and a bounded, sanitized diagnostic.

### User Story 2 - Maintain a channel feed (Priority: P1)

A channel subscriber pauses a noisy feed, changes its address and resumes updates without needing its creator.

**Why this priority** — The people receiving the messages can manage the subscription during an incident.

**Independent Test** — Use an existing subscription and sign in as a channel subscriber who did not create it.

**Acceptance Scenarios**

1. Given a subscriber, when they pause, edit, and resume a feed, then the edited settings take effect and previously seen items remain suppressed.
2. Given consecutive fetch failures, when the third failure occurs and the failure streak later reaches seven days, then Zulip posts one notice, pauses the feed, and updates that notice.

### User Story 3 - Follow a Zulip view in a reader (Priority: P1)

A member or guest copies a feed link for a view they can open. An outside reader follows a web-public topic anonymously.

**Why this priority** — Users can follow Zulip from their existing readers, and public communities can stop relying on scraping.

**Independent Test** — Open signed and anonymous links in a reader with no Zulip session and compare entries with the corresponding views.

**Acceptance Scenarios**

1. Given two users with different mentions, when each opens their own feed for the same view, then each sees only their own matching messages.
2. Given a previously issued topic link, when the topic moves or is renamed, then the original link follows the topic subject to the reader's current access.
3. Given a signed link whose owner loses channel access, when the reader polls, then the request succeeds with an empty feed. Resetting links or deactivating the owner invalidates the signed link.
4. Given an unsigned web-public link, when a reader opens it without signing in, then the reader receives only spectator-visible messages.

### User Story 4 - Subscribe to a company-network feed (Priority: P2)

An organization administrator subscribes a topic to a feed hosted on the organization's network.

**Why this priority** — Teams can follow internal tooling directly from Zulip.

**Independent Test** — Use an operator-authorized internal feed host and compare administrator and regular member permissions.

**Acceptance Scenarios**

1. Given an approved and reachable company-network host, when an administrator marks, previews, and saves the feed, then the preview and scheduled fetch both work and the feeds panel shows a building icon.
2. Given a non-administrator, when they try to set the company-network mark, then Zulip rejects the change.

### User Story 5 - Move subscriptions between organizations (Priority: P3)

An administrator exports subscriptions from one organization and imports them into another at GA.

**Why this priority** — Organizations can consolidate feed configuration without copying each subscription by hand.

**Independent Test** — Round-trip a Zulip OPML file and import a generic reader OPML file.

**Acceptance Scenarios**

1. Given matching and unmatched channel names, when the administrator imports the file, then matching channels are mapped by name and unmatched entries use the selected destination.
2. Given a credential-bearing subscription, when it is exported and imported, then portable settings survive and the imported subscription waits for credentials before fetching.

### Edge Cases

- Empty feeds post zero messages on save. Feeds with fewer than three items post only the available items. Items without a usable ID or link are skipped.
- A source returning an unchanged response produces no posts and clears any consecutive failure streak. Repeated or overlapping fetches cannot post the same item twice.
- Changes to an address start fresh response validation while preserving item history. A failed or disallowed redirect leaves the previous saved address intact.
- A moved topic that merges into another follows the merged topic. Signed links with no currently accessible content return a valid empty feed. Invalid signatures, partial authentication parameters, and unsigned links to content that is no longer web-public return 404.
- A restricted destination blocks new delivery until access is restored or the destination is corrected. Feed bot membership alone never grants a maintainer permission to redirect posts.
- Invalid OPML is rejected before subscriptions are created. Exact duplicates are skipped and reported.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Zulip MUST accept RSS 0.9x/2.0, Atom 1.0, and JSON Feed 1.0/1.1 over HTTP or HTTPS. Items MUST be identified by GUID or ID, with the item link as fallback.
- **FR-002** — Users in **Who can add feeds** MUST be able to add feeds from the channel menu or **Organization settings → Channel feeds**. Owners and administrators MUST be able to configure this group, which defaults to Members and cannot be set to Everyone.
- **FR-003** — A feed MUST support a name, address, visible eligible channel, topic, 5/15/30/60-minute polling interval, and no authentication, Basic authentication, or a named header token. Name and topic default to the feed title, and interval defaults to 15 minutes. Topic templates support `{feed}` and `{author}`. Private feed addresses with embedded tokens MUST be accepted.
- **FR-004** — Preview MUST immediately fetch with the entered settings and show up to the three newest items as rendered messages without posting. Unparseable responses MUST show the HTTP status and up to the first 2,000 characters of the sanitized response body as plain text.
- **FR-005** — Saving MUST subscribe the Feed Bot to the private destination if needed, post up to the three newest items as the Feed Bot, and record older items as seen.
- **FR-006** — Active feeds MUST poll on their selected interval, reuse response validators when available, and follow at most five permitted redirects. A verified permanent redirect (301 or 308) MUST update the stored address. Fetches MUST have a 10-second timeout and a 2 MB response limit.
- **FR-007** — Each delivered item MUST be one message with a bold linked title, an author and UTC date line when available, and a summary converted to Zulip Markdown and limited to 1,000 characters. Each regular poll MUST post at most ten item messages plus one “and N more” notice for overflow. Overflow items count as seen.
- **FR-008** — At three consecutive failures the Feed Bot MUST post one notice in the feed topic with the status or connection error and up to 500 characters of the sanitized response body. After seven days of continuous failures, Zulip MUST pause the feed and update the notice.
- **FR-009** — Subscriptions MUST belong to their organization and continue when the creator changes roles, deactivates, or unsubscribes. The creator remains visible to authorized viewers.
- **FR-010** — Creators, organization administrators, and current destination subscribers MUST be able to edit, pause, resume, and delete feeds subject to current channel access. Editing MUST support the creation fields, destination and pause state. A move requires permission to use the new destination. Edits MUST preserve creator and item history.
- **FR-011** — **Channel settings → Feeds**, reachable from the channel menu, MUST show every feed posting there with its name, address host, topic, last fetch status and creator. Organization feed listings and feed change notifications MUST respect channel access, including after a move.
- **FR-012** — Only owners and administrators MUST be able to set or clear **On our company network** in preview and edit settings. The panel MUST show a building icon for marked feeds. Preview and polling MUST apply the same destination rules and reach operator-authorized internal hosts that are reachable from the server.
- **FR-013** — Credentials MUST be write-only and encrypted at rest. This applies to usernames, passwords, header values, and secrets embedded in addresses. Saved credentials MUST be excluded from display, returned settings, events, diagnostics, logs, and exports. Blank fields on edit retain credentials unless explicitly cleared. Zulip MUST reject credential-bearing feeds when credential protection is unavailable and prevent credentials from being forwarded to another origin without explicit replacement.
- **FR-014** — Every currently accessible narrow in the web app MUST offer **Copy feed link**, including channels, topics, mentions, starred messages, DMs, group DMs and searches. Guests MUST be able to copy links for views they can open.
- **FR-015** — Feed links MUST work without a Zulip session, using an organization-scoped URL with the view's narrow path, a format suffix and, for signed links, the user ID and a signature bound to the user and path. Atom is the default and JSON Feed 1.1 is available via the JSON suffix. Web-public channels and topics MUST also offer unsigned links that expose only spectator-visible messages.
- **FR-016** — Signed links MUST remain usable through channel and topic renames, topic moves, archiving, unarchiving, subscription changes and user profile/settings changes. Each request MUST enforce current message access. **Personal settings → Feeds → Reset my feed links** MUST invalidate all of that account's existing signed links and allow new ones to be copied. Deactivation MUST invalidate existing signed links.
- **FR-017** — Feed responses MUST contain up to 50 newest matching messages, newest first, with rendered message HTML, sender name and avatar, timestamp and Zulip permalink. Edits update existing entries and deletions remove them.
- **FR-018** — Rendered feeds MUST support conditional retrieval and reuse for up to five minutes. Responses and conditional validation MUST remain scoped to the organization and to the reader's authorized content. Access changes and revocation take effect on the next request, including requests with a previously valid validator.
- **FR-019** — At GA, owners and administrators MUST be able to export OPML 2.0 containing name, portable address, channel name, topic, interval and authentication mode. Export MUST omit credentials and company-network approval.
- **FR-020** — At GA, owners and administrators MUST be able to import Zulip or generic reader OPML, map channel names to permitted destinations, and choose a fallback channel. Missing optional settings use creation defaults. Entries needing replacement credentials or an address MUST remain paused pending completion.
- **FR-021** — The instance operator MUST be able to disable Channel Feeds server-wide. The feature defaults to enabled and is available on Cloud Standard and Plus and all self-hosted plans. Inbound subscriptions and outbound links ship together in the March 29, 2027 beta, with OPML scheduled for June 7, 2027 GA.
- **FR-022** — The RSS integration help page MUST offer eligible organizations with an active `zulip_rss` bot a migration action that opens a replacement feed setup for review and confirmation.
- **FR-023** — Zulip MUST audit feed creation, edits (changed field names only), deletion, company-network status changes and link resets. Reporting MUST count feeds per organization, items posted per day, failures by cause, feed-link requests per day, and response reuse rate.

### Key Entities

- **Organization** — Owns subscriptions and their creation permission.
- **Channel Feed** — Subscription with source, destination, schedule, write-only credentials, creator reference and fetch health.
- **Seen Feed Item** — A source identity scoped to one feed, optionally associated with a posted message.
- **Feed Link** — Portable reference to a Zulip view with either account-bound access or spectator access.
- **OPML Entry** — Portable subscription settings with channel mapping and credential requirements.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In an acceptance run, every supported format with five initial items previews and posts exactly three, and a new item appears within one polling interval plus one minute.
- **SC-002** — At least 90% of representative design-partner participants can preview and save a supplied feed and follow a permitted view in a reader without assistance on their first attempt.
- **SC-003** — With 300 active subscriptions polling on a five-minute interval and 300 readers polling one stable view every minute, 95% of feed reads finish within one second and 95% of due feeds fetch within one minute of their scheduled time.
- **SC-004** — More than 90% of eligible repeated feed-link requests reuse an existing rendered response by GA plus 90 days.
- **SC-005** — By GA plus 90 days, 25% of Cloud Standard and Plus organizations have at least one active feed, and `zulip_rss` support tickets fall by 70% against the preceding comparable 90-day baseline.
- **SC-006** — Acceptance checks expose zero credentials in settings, exports, events, logs and diagnostics, and zero unauthorized messages in feed responses, including after permission changes and link resets.

## Assumptions

- The first release supports `{feed}` and `{author}` only. Category templates, hourly digests, reactions in JSON Feed and native mobile menu actions are deferred. Native readers can use links copied from the web.
- Current access takes precedence over link continuity. Signed links remain valid and eligible to show content again after permissions are restored. Channel output may be shared only when authorized message content is identical. Personal views are scoped to the account. Message edits and deletions appear within five minutes.
- Treat the complete URL as write-only when it contains credentials or has an opaque credential-bearing portion that cannot be safely separated. Diagnostics prioritize secrecy and may omit response content when it cannot be safely displayed. Company-network access assumes operator-authorized destinations.
- Credential secrecy takes precedence over seamless OPML migration. An address omitted for privacy and authentication fields must be re-entered. Company-network approval must be re-established at the destination.
- The creation group controls new subscriptions. Authorized maintainers can preview edits to their existing subscriptions, subject to the same destination and credential restrictions. The creator role alone does not extend current channel access.
- Items use source publication time for newest-first ordering, with source order as fallback. Missing authors use the feed name for the topic substitution. A manual resume starts a fresh failure streak.
- The migration action prefills source and destination when known and leaves the existing bot active until a user confirms a replacement and handles the old polling job.
- Scope excludes publishing to external sites, full-article scraping, media enclosure handling beyond links, an in-app feed reader, and shared subscriptions across organizations.
