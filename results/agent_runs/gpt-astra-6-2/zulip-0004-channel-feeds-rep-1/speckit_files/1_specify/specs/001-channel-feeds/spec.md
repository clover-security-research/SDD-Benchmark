# Feature Specification: Channel Feeds

**Feature Branch**: Detached checkout (feature directory `001-channel-feeds`)

**Created**: 2026-12-24

**Status**: Draft

**Input**: Channel Feeds PRD, approved in design review on 2026-12-03. Teams want external updates delivered into topics without maintaining a script, and a way to follow their Zulip views in an ordinary feed reader.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bring a news feed into a topic (Priority: P1)

Halden's communications team wants each IT bulletin to appear in the announcements channel. This replaces a daily manual posting task.

**Independent Test**: Add a five-item blog from the channel menu, publish another bulletin, and inspect the topic after the next poll.

**Acceptance Scenarios**:

1. **Given** a member allowed to add feeds, **when** they preview the blog, **then** they see the three newest bulletins as messages and the topic remains empty.
2. **Given** that preview, **when** they save and the blog later publishes another bulletin, **then** the Feed Bot delivers the three previewed bulletins and the new bulletin once each, assuming the source was unchanged at save time.

### User Story 2 - Follow a Zulip view outside the app (Priority: P1)

Raj follows handovers and personal mentions in Outlook. Public contributors follow project discussions without creating Zulip accounts. Both need durable links.

**Independent Test**: Compare feeds in a cookie-free reader with the corresponding views as Raj, another user, and a visitor.

**Acceptance Scenarios**:

1. **Given** two people with different mentions, **when** their readers refresh the mentions feed, **then** each sees only their own matching messages, including on repeated requests.
2. **Given** a handover topic link, **when** the topic moves, **then** the original link follows it. When Raj loses access, the reader can still refresh successfully and receives no inaccessible items.
3. **Given** a web-public topic, **when** a visitor follows its unsigned link, **then** they see its public messages. Making the channel private disables that public link immediately.

### User Story 3 - Keep a team feed running (Priority: P1)

Carmen maintains the Gerrit feed during her on-call shift. The organization needs the feed to outlast its original owner.

**Independent Test**: Deactivate the creator of an existing feed, then pause it, change its public address and resume it as another channel subscriber.

**Acceptance Scenarios**:

1. **Given** a deactivated creator, **when** new items arrive, **then** delivery continues and the channel panel still identifies the creator.
2. **Given** a replacement source containing old and new items, **when** Carmen resumes delivery, **then** only unseen items appear.
3. **Given** a failing source, **when** failures reach the notice and pause thresholds, **then** subscribers see one notice updated to show the pause.

### User Story 4 - Connect an internal service (Priority: P1)

Northwind needs Jenkins updates from its company network. An administrator authorizes the connection once for the team.

**Independent Test**: Preview a reachable company-only feed before and after an administrator marks it as being on the company network.

**Acceptance Scenarios**:

1. **Given** a failed ordinary preview, **when** an administrator selects **This feed is on our company network**, **then** the preview succeeds and saving enables scheduled delivery with the same reach.
2. **Given** that saved feed, **when** a subscriber opens its panel, **then** a building icon identifies it and the subscriber can pause delivery without seeing its stored credentials.

### User Story 5 - Consolidate organizations (Priority: P2)

A Halden administrator needs to transfer feed subscriptions without recreating every topic and schedule. This is the additional GA workflow.

**Independent Test**: Export feeds and import them into an organization containing one matching channel and one designated fallback channel.

**Acceptance Scenarios**:

1. **Given** matching and missing channel names, **when** the administrator imports the file, **then** each feed lands in the matching or fallback channel with its portable settings.
2. **Given** a private feed, **when** the administrator exports and imports it, **then** the file identifies the authentication needed and the imported feed waits for missing secrets before fetching.

### Edge Cases

- Empty sources post nothing. A source with one or two items previews and initially posts only those items. Entries without an identifier or usable link are skipped.
- Repeated entries, overlapping polls, retries, and items previously counted in an overflow summary produce no duplicate posts.
- An unchanged source produces no messages. A successful fetch ends a failure streak. A later streak gets its own notice.
- A revoked personal link fails even when its previous response is still fresh. Anonymous readers cannot use a personal narrow or request a different organization’s messages.
- An archived destination receives no new posts while archived. Existing reader links continue to show accessible history. Unarchiving permits delivery to resume.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Owners and administrators set **Who can add feeds** under **Organization settings → Channel feeds**. It defaults to Members and excludes the Everyone group as a setting value. Authorized users can preview and add from there or from **Add a feed** in the channel menu. |
| FR-002 | Accept HTTP and HTTPS sources in RSS 0.9x or 2.0, Atom 1.0, and JSON Feed 1.0 or 1.1. Accept a token-bearing address, Basic username/password, a named token header, or no authentication. |
| FR-003 | Let the creator select a visible destination channel, name, topic and interval. Name and topic default to the feed title. Support topic substitutions for feed name and item author. Offer 5, 15, 30 and 60 minutes, defaulting to 15. |
| FR-004 | Preview immediately using the entered settings and show up to three newest items with final formatting. For unparseable responses show status and up to the first 2,000 characters of safe response text. Report a connection error when no response exists. Preview has no posting or subscription side effects. |
| FR-005 | On save, subscribe the Feed Bot to a private destination as needed. Post at most the three newest items and remember every older item. Identify entries within a feed by GUID or ID, falling back to the item link. |
| FR-006 | Poll at the selected interval, using the source’s previous entity tag and last modification time when available. Follow at most five redirects and adopt the destination of a permanent redirect (301 or 308) within the approved network and credential scope. Apply a ten-second timeout and a 2 MB response limit to preview and scheduled reads. |
| FR-007 | Post each new item as the Feed Bot in the designated topic. Show a bold linked title, an italic author and UTC date/time line, then the feed summary converted to Zulip Markdown and limited to 1,000 characters. For more than ten new items per poll post ten individual messages and one “and N more” message counting the remainder. |
| FR-008 | After three consecutive failures post one notice in the topic with HTTP status or connection error and up to the first 500 characters of safe response text. After seven days of continuous failure pause the feed and update that notice. |
| FR-009 | Each feed belongs to one organization. Creator role changes, departure and unsubscription preserve its operation and attribution. The creator, organization administrators (including owners), and current destination subscribers may edit, pause, resume or delete it. Preserve its identity, creator, unmodified settings and seen-item history across edits and moves. |
| FR-010 | Support edits to name, address, channel, topic, interval, authentication and paused state through both the form and programmatic interface. Restrict destination selection to eligible visible channels. Channel settings → Feeds shows name, address host, topic, last fetch status and creator for each destination feed. List and change notifications respect channel access, including after a move. |
| FR-011 | Only owners and administrators may designate a company-network feed in preview, edit or programmatic management. Show the option to administrators after an unreachable preview. Ordinary fetches use the instance’s approved public access policy. A designated feed can reach an approved company service reachable from the instance. Show the building icon in its panel. Changing a company-network source or moving its output requires administrator approval before fetching or posting to the new destination. |
| FR-012 | Treat saved usernames, passwords, token values and secret-bearing addresses as write-only, including for administrators. Allow replacement without revealing old values. Protect secrets in storage and transit to the intended service. Exclude secrets from lists, events, diagnostics, logs and exports. Never reuse a saved secret at a different origin without fresh authorization. |
| FR-013 | Offer **Copy feed link** in the web view menu for every currently accessible narrow, including channel, topic, mentions, starred, direct and group conversations, and search. Members and guests can use their personal links in readers without signing into Zulip there. |
| FR-014 | Personal links use the organization's HTTPS address, /feed/ followed by the view’s narrow path, an .atom suffix, and user and signature parameters named u and sig. Substituting .json returns JSON Feed 1.1. Authenticate the user/path pairing before serving any content or unchanged response. Invalid, incomplete, cross-organization and deactivated-account links return 404. |
| FR-015 | Preserve personal link validity across channel renames, topic moves or renames, archive changes, subscription changes and user name, email or settings changes. Apply the user’s current access on every read. **Personal settings → Feeds → Reset my feed links** invalidates all that user’s earlier links immediately and allows new links to be copied. |
| FR-016 | Serve the 50 newest visible matching messages, newest first, with rendered HTML, sender name and avatar, timestamp and Zulip permalink. Edits update the same item and deletions remove it. For web-public channels and topics also offer an unsigned link restricted to spectator-visible content. Reject unsigned requests outside that scope with 404. |
| FR-017 | Readers polling an unchanged representation can receive an unchanged response (304). Reuse identical results for up to five minutes only among readers entitled to the same content. Changes that withdraw access take effect before any response is reused. |
| FR-018 | At GA, owners and administrators may export OPML 2.0 and import Zulip or standard reader OPML. Transfer name, nonsecret address, channel name, topic, interval and authentication method. Match channels by name and let the importer choose a fallback. Flag incomplete entries, preserve transferable settings and allow missing private details to be supplied before activation. |
| FR-019 | Provide documented, feature-level-versioned programmatic operations for list (optionally by channel), create, preview, update, delete, export, import and personal link reset with the same authorization and secrecy as the web app. Report add, update and remove events to eligible viewers. |
| FR-020 | Operators can disable Channel Feeds instance-wide. Enable by default on all self-hosted plans and offer on Cloud Standard and Plus. Installation provisions credential protection. Without it reject additions requiring stored credentials. Link eligible organizations with an active zulip_rss bot from the RSS integration help page to a one-click replacement flow. |
| FR-021 | Audit creation, updates (changed field names), deletion, changes to company-network designation and personal link resets. Measure feeds per organization, items posted daily, failures by cause, daily reader requests and the share served from reusable results. |

### Key Entities

- **Channel feed** — An organization's subscription connecting one source to one channel and topic template. It retains its creator, schedule, authentication method, network designation, health and paused state.
- **Seen item** — A source entry remembered for one feed, whether delivered individually, summarized or skipped during initial delivery. A delivered entry can refer to its Zulip message.
- **Feed link** — A stable reader subscription to one view, personal to one active account or public for a spectator-visible channel or topic.
- **Portable feed list** — An administrator’s OPML document describing subscriptions and their destinations, with private setup details omitted.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — By GA + 90 days, at least 25% of Cloud Standard and Plus organizations have at least one active feed.
- **SC-002** — In the first 90 days after GA, the daily rate of zulip_rss support tickets falls at least 70% from the preceding twelve-month PRD baseline of 212 tickets per year.
- **SC-003** — By GA + 90 days, more than 90% of feed-link requests reuse an existing result.
- **SC-004** — In a trial with 300 readers polling a common channel every minute and 300 inbound feeds due every 15 minutes, the 95th percentile time to open a Zulip topic increases by at most 5% over the same traffic without feeds.
- **SC-005** — In partner acceptance trials, each of the four partners completes its primary journey without a custom script: Northwind maintains an internal feed, Halden posts IT news, Copperleaf reads personal and topic feeds, and Ostara subscribes as a visitor.

## Assumptions

- The design partner check-in is January 26, 2027. Inbound subscriptions and outbound links ship together in the March 29, 2027 Cloud and Server 12.0-beta1 target. OPML follows at GA on June 7, 2027.
- Write-only secrecy takes precedence over transferring private feeds without re-entry. An address whose nonsecret parts cannot reliably be separated requires replacement on import. Network approvals are local to each organization. Standard reader imports use feature defaults for absent settings.
- Company-network authorization applies to the approved service and audience. Redirects and edits cannot expand that authorization. Omit confidential or indeterminate response text from previews and shared health notices and explain the omission. Render permitted excerpts as inert text.
- A stable link preserves the subscription, subject to current Zulip visibility and history rules. A valid personal link with no accessible results returns a successful empty feed. A topic link follows its moved conversation within those rules. Reader software may retain copies it previously downloaded.
- Use source order if dates do not establish recency. Use the feed name when an author substitution is empty. Defer category substitution, hourly digests, reaction fields and native mobile menu changes beyond GA. The responsive web menu includes the action.
- Full-article scraping, publishing to external sites, embedded media enclosures beyond a link, an in-app feed reader and cross-organization feeds are outside scope.
- The load trial and 5% threshold quantify “noticeable load” for acceptance. The ticket measure uses a daily rate to compare unequal periods. Partner trials depend on representative internal and public sources, ordinary feed readers, and existing Zulip channel visibility and topic-move behavior.
