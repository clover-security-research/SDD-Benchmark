# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Channel Feeds: bring the web's updates (RSS, Atom, JSON Feed) into channel topics as messages, and give every Zulip view a feed link that can be pasted into a feed reader. Approved for build; beta 2027-03-29, GA 2027-06-07 (OPML export/import at GA)."

## Overview

Channel Feeds has two halves:

- **Feeds in**: an organization subscribes a channel topic to an external RSS, Atom or JSON Feed address. New items arrive as messages posted by a dedicated, organization-owned Feed Bot, so a feed keeps flowing when the person who added it changes role or leaves.
- **Feeds out**: every view a user can open (channel, topic, @-mentions, starred messages, DM conversation, search) has a personal feed link that can be pasted into a feed reader. Links are durable: they survive renames, moves, archiving and subscription changes, and stop only on explicit reset or account deactivation. Web-public channels get a link anyone can use.

Phasing: feeds in and feed links ship together in beta; OPML export/import ships at GA.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a feed to a channel topic (Priority: P1)

A user allowed to add feeds pastes a feed address, optionally supplies credentials, chooses a channel and topic, previews the three newest items, and saves. The three newest items are posted, and from then on only new items are posted.

**Why this priority**: This is the core of "feeds in" and removes the need for the external `zulip_rss` script (212 tickets/year).

**Independent Test**: With a test feed server, add a feed through the UI or API, preview, save, then publish a new item and confirm exactly one new message appears in the topic.

**Acceptance Scenarios**:

1. **Given** a user in the "who can add feeds" group and a valid Atom feed with 20 items, **When** they preview, **Then** they see the three newest items rendered as they would appear as messages.
2. **Given** the same feed, **When** they save, **Then** exactly the three newest items are posted and the other 17 are remembered and never posted.
3. **Given** a saved feed, **When** the feed publishes a new item and the next poll occurs, **Then** one message is posted for it, from the Feed Bot, with a bold linked title, an author/date line, and a summary converted to Zulip Markdown and truncated at 1,000 characters.
4. **Given** an address that returns a login page instead of a feed, **When** the user clicks Preview, **Then** the preview shows the HTTP status and the first 2,000 characters of the response, not just a generic error.
5. **Given** a feed that needs a login, **When** the user chooses Basic (username, password) or Header token (header name, value) authentication and saves, **Then** the feed fetches with those credentials, and the credentials are never displayed again anywhere.
6. **Given** a user not in the "who can add feeds" group, **When** they try to add or preview a feed (UI or API), **Then** the request is refused.
7. **Given** a private channel selected as destination, **When** the feed is saved, **Then** the Feed Bot is able to post to that channel.

---

### User Story 2 - Feeds keep running when people change (Priority: P1)

A feed belongs to the organization. When its creator is deactivated, changes role or unsubscribes from the channel, the feed continues unchanged, and the creator is still shown on it for reference.

**Why this priority**: "The bot stopped posting" and "who owns this bot?" are 104 of the 212 tickets; this is goal G2.

**Independent Test**: Create a feed, then deactivate its creator / demote them / unsubscribe them; confirm the next poll still posts new items.

**Acceptance Scenarios**:

1. **Given** a running feed, **When** the creator is deactivated, **Then** subsequent polls still post new items and the feed still lists the creator.
2. **Given** a running feed, **When** the creator unsubscribes from the channel or loses the right to add feeds, **Then** the feed is unaffected.
3. **Given** any feed, **When** it posts, **Then** the sender is always the Feed Bot, never a person.

---

### User Story 3 - Channel members maintain a feed (Priority: P1)

Any channel subscriber, the creator, or an administrator can edit, pause, resume or delete a feed posting into that channel. Editing keeps the feed's identity so nothing already posted is reposted.

**Why this priority**: Directly requested by the on-call persona; without it feeds again depend on the creator.

**Independent Test**: As a plain subscriber who is not the creator, pause a feed, change its address, resume it, and confirm no previously posted item is reposted.

**Acceptance Scenarios**:

1. **Given** a subscriber who did not create the feed, **When** they open Channel settings → Feeds, **Then** they see each feed with name, address host, topic, last fetch status and creator.
2. **Given** that subscriber, **When** they pause the feed, change its address, and resume it, **Then** it continues where it left off with no reposts.
3. **Given** a feed, **When** it is moved to another channel or its address changes, **Then** items already posted are not posted again, and its history, settings and creator are retained.
4. **Given** a user who is not subscribed to the channel, not the creator, and not an administrator, **When** they try to edit, pause, resume or delete the feed, **Then** the request is refused.
5. **Given** a feed with stored credentials, **When** a non-administrator changes its address, **Then** the stored credentials are discarded unless new credentials are supplied (so a changed address never receives old credentials).

---

### User Story 4 - Follow any view in a feed reader (Priority: P1)

A user opens the view menu of any narrow and chooses **Copy feed link**; pasting the link into a feed reader shows the 50 newest messages of that view, newest first.

**Why this priority**: This is the "feeds out" half (G4) and the primary ask of two design partners.

**Independent Test**: Copy the link for @-mentions, fetch it with a client that has no session, and confirm it returns that user's 50 newest mentions as a valid feed in Atom and JSON Feed form.

**Acceptance Scenarios**:

1. **Given** a user viewing any of channel, topic, @-mentions, starred, DM conversation, group DM or search, **When** they open the view menu, **Then** **Copy feed link** is offered.
2. **Given** a copied link, **When** it is requested without any login session, **Then** it returns the 50 newest messages in the view, each with rendered content, sender name and avatar, timestamp and a link to the message in Zulip.
3. **Given** the `.json` variant of a link, **When** requested, **Then** it returns the same content as a JSON Feed.
4. **Given** a message in the view is edited, **When** the feed is next refreshed, **Then** the item shows the edited content; **Given** a message is deleted, **Then** it is no longer in the feed.
5. **Given** a link with a missing, altered or wrong signature, or for a deactivated user, **When** requested, **Then** it is answered as "not found" and reveals nothing about the view.
6. **Given** a link signed for one view, **When** the view path in the link is changed to another view, **Then** it is refused.
7. **Given** a reader that polls with the validators from its previous response and nothing changed, **When** it polls again, **Then** it is told nothing changed rather than re-sent the content.

---

### User Story 5 - Feed links don't break (Priority: P1)

A user's links keep working through channel renames, topic moves and renames, archiving/unarchiving, and changes to the user's subscriptions, name, email and settings. They stop only when the user resets their feed links or the account is deactivated.

**Why this priority**: Readers silently drop a feed that errors once; a broken link means weeks of silently missed messages.

**Independent Test**: Copy a link for a channel topic, then rename the channel, rename and move the topic, archive and unarchive the channel, unsubscribe the user, change the user's name and email; after each, the link still returns a valid feed (never an error).

**Acceptance Scenarios**:

1. **Given** a copied link, **When** the channel is renamed, the topic is renamed or moved, or the user's name or email changes, **Then** the same link still returns a valid feed.
2. **Given** a copied link for a channel, **When** the channel is archived and later unarchived, **Then** the link returns a valid feed throughout.
3. **Given** a user who unsubscribes from a private channel (or otherwise loses access to a view's content), **When** their old link is requested, **Then** it still returns a valid feed but contains **only messages the user can currently access** (empty if none), never an error and never content they cannot see.
4. **Given** a user clicks **Reset my feed links** (Personal settings → Feeds), **When** any previously copied link is requested, **Then** it is refused, and newly copied links work.
5. **Given** a deactivated user, **When** their link is requested, **Then** it is refused.

---

### User Story 6 - Intranet feeds via the company-network mark (Priority: P2)

An organization owner or administrator can mark a feed as being on the company network, so the server fetches it from its own network and reaches intranet-only hosts (Jenkins, Confluence, Gerrit). When a preview fails, administrators are offered this option.

**Why this priority**: Goal G3 and the largest single ticket cause for the manual workaround (48 tickets), but it depends on Story 1.

**Independent Test**: As an administrator, add a feed for a host only reachable from the server's own network; preview fails; tick the mark; preview and save succeed.

**Acceptance Scenarios**:

1. **Given** an administrator whose preview fails because the host is unreachable by the normal outbound route, **When** the preview result is shown, **Then** it offers **This feed is on our company network**, and after ticking it the preview succeeds.
2. **Given** a non-administrator, **When** they add or edit a feed, **Then** they cannot set or clear the company-network mark, and the option is not offered.
3. **Given** a marked feed, **When** shown in the feeds panel, **Then** a small building icon appears next to it.
4. **Given** a company-network feed, **When** a non-administrator edits its address or moves its channel, **Then** the change is refused. (Otherwise any channel member could aim an internal-network fetch at arbitrary internal hosts; see Assumptions.)
5. **Given** a company-network feed fails or is previewed, **When** a notice or preview is shown to non-administrators, **Then** it never includes any part of the response body (only status or error category).

---

### User Story 7 - Feed health is visible to the channel (Priority: P2)

When a feed fails repeatedly, the channel sees why without asking an administrator to look at logs.

**Why this priority**: Prevents silent failure, but is secondary to basic ingestion.

**Independent Test**: Point a feed at an endpoint that returns errors; after the third consecutive failure one notice appears in the topic; after seven days of failures the feed is paused and the notice updated.

**Acceptance Scenarios**:

1. **Given** a feed with 2 consecutive failures, **When** a third occurs, **Then** the Feed Bot posts exactly one notice in the feed's topic with the HTTP status or connection error and (subject to the privacy rule below) the first 500 characters of the response.
2. **Given** further failures after the notice, **When** they occur, **Then** no additional notices are posted.
3. **Given** failures persisting for 7 days, **When** the limit is reached, **Then** the feed is paused and the existing notice is updated to say so.
4. **Given** a successful fetch after failures, **When** it occurs, **Then** the failure count resets and the feed shows a healthy status.
5. **Given** a feed that uses authentication or is marked company-network, **When** a failure notice is composed, **Then** it contains only the status or error category, not response body text.

---

### User Story 8 - Public feed links for web-public channels (Priority: P2)

For a channel or topic that is web-public, **Copy feed link** offers a link that anyone on the internet can use without signing in.

**Why this priority**: Fulfils the community-organization ask; contained scope.

**Independent Test**: Request the unsigned link for a web-public topic with no credentials and receive the feed; request an unsigned link for a non-web-public channel and receive "not found".

**Acceptance Scenarios**:

1. **Given** a web-public channel, **When** a user copies its feed link, **Then** they are offered a link without user identity or signature.
2. **Given** that link, **When** requested by anyone, **Then** it returns the same kind of feed as a signed link, containing only web-public content.
3. **Given** a channel that is not web-public, **When** an unsigned link is requested for it, **Then** it is answered "not found".
4. **Given** a channel that stops being web-public, **When** its old unsigned link is requested, **Then** it is answered "not found" (see Assumptions).

---

### User Story 9 - Export and import feeds as OPML (Priority: P3, GA)

Administrators can export an organization's feeds as OPML and import an OPML file (from Zulip or any feed reader) into the same or another organization, matching channels by name.

**Why this priority**: Ships at GA, not beta; serves the multi-organization consolidation flow.

**Independent Test**: Export from organization A, import into organization B with matching channel names, and confirm the same feeds exist with the same name, address, topic and interval.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they export, **Then** they download an OPML 2.0 file with one outline per feed containing name, address, channel name, topic, interval and authentication type.
2. **Given** feeds with credentials, **When** exported, **Then** the file contains **no** username, password, token, or header name/value; only the type of authentication.
3. **Given** an OPML file, **When** an administrator imports it, **Then** each entry is created as a feed in the channel whose name matches, and entries with no matching channel go to the channel chosen at import time.
4. **Given** imported entries that had authentication, **When** import completes, **Then** those feeds are created paused with a clear indication that credentials must be re-entered before they run.
5. **Given** a non-administrator, **When** they try to export or import, **Then** it is refused.
6. **Given** an OPML file from a generic feed reader, **When** imported, **Then** valid `http`/`https` entries are imported and others are skipped with a reported reason.

---

### User Story 10 - Administrator and operator controls (Priority: P2)

Owners and administrators choose who can add feeds (default: Members) and can edit, pause or delete any feed. Instance operators can enable or disable the feature server-wide and provide the key used to protect stored credentials.

**Why this priority**: Required for safe rollout, but small.

**Independent Test**: Change the "who can add feeds" setting to Administrators and confirm a member can no longer add feeds; disable the feature server-wide and confirm no feeds are polled and no feed UI is offered.

**Acceptance Scenarios**:

1. **Given** the setting is changed, **When** a user outside the new group tries to add a feed, **Then** it is refused; existing feeds keep running.
2. **Given** the instance has no credential-protection key configured, **When** a user tries to save a feed with authentication, **Then** it is refused with an explanation; feeds without authentication still work.
3. **Given** the feature is disabled server-wide, **When** time passes, **Then** no feeds are fetched, no feed management UI or feed links are offered or served, and all feed data is retained for re-enabling.
4. **Given** any feed create/edit/delete, company-network change, or feed-link reset, **When** it happens, **Then** an audit record is written (for edits, the names of the changed fields only, never values of credentials).

---

### Edge Cases

- **Untrusted feed content**: item titles and summaries may contain Markdown, HTML, `@**all**`, `@everyone`-style mentions, or links with unsafe schemes. Posted messages MUST NOT trigger mentions or notifications from feed text and MUST NOT contain unsafe links.
- **Feed with more than 10 new items in one fetch**: 10 messages are posted and one "and N more" summary message covers the rest; all are marked seen.
- **Items without a guid/id**: identified by the item link; items with neither are skipped with a recorded reason.
- **Topic templates**: `{feed}` and `{author}` expand per item; results longer than the topic length limit are truncated; an empty expansion falls back to the feed name. Unknown placeholders are rejected on save.
- **Permanent redirect (301/308)**: the stored address is updated; temporary redirects are followed (up to 5) without updating it. More than 5 redirects counts as a failure.
- **Oversized or slow responses**: a response over 2 MB or taking over 10 seconds counts as a failed fetch.
- **Destination channel archived or deleted**: the feed stops posting, is shown as paused/needing attention, and does not accumulate failures against the source.
- **Feed changes address or channel while a fetch is in progress**: the fetch completes against a consistent version; no duplicates result.
- **Two administrators edit the same feed concurrently**: last write wins, with no loss of the feed's posted-item history.
- **Narrow with no messages / user with no access**: a valid, empty feed.
- **Searches in feed links**: search terms are part of the link; a link is valid only for the exact search it was signed for.
- **Cache staleness**: edits and deletions may appear in feed links up to 5 minutes late; access changes are enforced on every request, so a user who loses access never receives newly cached content they could not see.
- **Cached content shared across users**: content personalised to one user (mentions, starred, DMs, search, history-restricted channels) is never served to a different user.
- **Guest users**: can copy feed links for views they can open; cannot add feeds unless a future setting allows it.
- **Reactivated user**: links signed before deactivation work again unless the user reset them.
- **Unreachable host for non-company-network feeds**: fails with a clear "could not reach" reason, and administrators are offered the company-network option.
- **Company-network feeds aimed at server-local sensitive endpoints** (cloud metadata addresses, the server's own local services): refused even when marked company-network.
- **OPML import**: very large files, duplicate entries (same address and channel), or malformed XML are rejected or skipped with a report; nothing partially corrupts existing feeds.
- **Server settings**: if the feature is disabled and re-enabled, feeds resume without reposting items seen before and without flooding the channel with items missed during the gap beyond the 10-per-fetch limit.

## Requirements *(mandatory)*

### Functional Requirements

**Adding and previewing feeds**

- **FR-001**: System MUST support RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1 feeds, identifying items by their unique identifier, falling back to the item link.
- **FR-002**: Users in the "who can add feeds" group MUST be able to create a feed with: name (defaults to the feed's title), address (`http` or `https` only), channel, topic (defaults to the feed's title; may contain `{feed}` and `{author}`), polling interval (5, 15, 30 or 60 minutes; default 15), and authentication (none, Basic, or Header token).
- **FR-003**: Preview MUST fetch the address immediately using the entered settings, via the same fetching behaviour as scheduled fetches, and show the three newest items rendered as messages.
- **FR-004**: When a response cannot be read as a feed, preview MUST show the HTTP status and the first 2,000 characters of the response, subject to FR-029.
- **FR-005**: Any channel the user can see MUST be selectable as destination. When the destination is private, the Feed Bot MUST be able to post there from the moment the feed is saved.
- **FR-006**: On save, exactly the three newest items MUST be posted; all older items MUST be recorded as seen and never posted.

**Running feeds**

- **FR-007**: Each feed MUST be fetched at its interval using conditional requests based on the previous response; up to 5 redirects MUST be followed; on a permanent redirect the stored address MUST be updated.
- **FR-008**: One message per new item MUST be posted by the Feed Bot: bold linked title, author and date line, then the summary converted to Zulip Markdown and truncated at 1,000 characters (see the PRD's Appendix B example).
- **FR-009**: At most 10 messages per feed per fetch MUST be posted; any remaining new items MUST be summarised in a single "and N more" message and recorded as seen.
- **FR-010**: After 3 consecutive failed fetches the Feed Bot MUST post exactly one notice in the feed's topic with the status or connection error and, subject to FR-029, the first 500 characters of the response. After 7 days of continuous failure the feed MUST be paused and that notice updated.
- **FR-011**: A feed MUST continue running when its creator is deactivated, changes role or unsubscribes from the channel; the creator MUST remain shown on the feed.
- **FR-012**: Each fetch MUST time out after 10 seconds and read at most 2 MB; either limit counts as a failed fetch.
- **FR-013**: Feed text MUST be treated as untrusted: it MUST NOT cause mentions, notifications or unsafe links in posted messages.

**Maintaining feeds**

- **FR-014**: A feed MUST be editable, pausable, resumable and deletable by its creator, by organization administrators, and by any user subscribed to its channel, and by no one else.
- **FR-015**: Name, address, channel, topic, interval, authentication and paused state MUST be changeable, through both the web interface and the programmatic interface, which accept the same fields as creation.
- **FR-016**: Editing a feed MUST preserve its identity: posted-item history, settings and creator persist, and changing the address or channel MUST NOT repost items already posted.
- **FR-017**: Channel settings MUST include a Feeds panel listing every feed posting into the channel with name, address host, topic, last fetch status, creator, and the company-network icon where applicable.
- **FR-018**: Deleting a feed MUST stop all further fetches and posts; previously posted messages remain.
- **FR-019**: When a user other than an administrator changes a feed's address, any stored credentials MUST be discarded unless new credentials are supplied in the same change.

**Company-network feeds**

- **FR-020**: Only owners and administrators MUST be able to set or clear the company-network mark, in the preview, the edit form, or the programmatic interface.
- **FR-021**: Company-network feeds MUST be fetched from the server's own network so that they reach hosts the server can reach; all other feeds MUST be fetched through the server's protected outbound route. The route MUST be determined at fetch time from the feed's current mark, and preview MUST use the same route as scheduled fetches.
- **FR-022**: The company-network mark MUST be shown as a small building icon beside the feed in the feeds panel.
- **FR-023**: Only administrators MUST be able to change the address or channel of a company-network feed; non-administrators MAY still pause, resume, rename, change topic and interval, or delete it.
- **FR-024**: Company-network fetching MUST still refuse addresses that expose server-local sensitive services (e.g. cloud instance metadata and loopback addresses).

**Feed credentials**

- **FR-025**: Credentials (usernames, passwords, tokens, header names and values) MUST be write-only: after saving, they MUST NOT appear in any interface, programmatic response, event, export, log or audit record, for any user including administrators. Interfaces MAY show only whether credentials are set.
- **FR-026**: Changing a credential MUST require entering a new value; an edit that leaves credentials blank keeps the stored ones (unless FR-019 applies).
- **FR-027**: Credentials MUST be stored encrypted and only used at the moment of the outgoing request.
- **FR-028**: Authenticated feeds MUST NOT be saveable when the instance has no credential-protection key.
- **FR-029**: Response excerpts in previews and failure notices MUST be omitted (status or error category only) for feeds using authentication or marked company-network, when the viewer is not an administrator. Failure notices, which are visible to the whole channel, MUST omit excerpts for such feeds always.

**Feed links**

- **FR-030**: **Copy feed link** MUST be offered in the view menu of every view type (channel, topic, @-mentions, starred, DM conversation, group DM, search), only for views the user can currently open.
- **FR-031**: Links MUST have the form `https://<org>/feed/<view path>.atom?u=<user id>&sig=<signature>`, where `<view path>` is the same path used in the view's address after `#narrow/`, and the signature binds the user and the view using a per-user secret; `.json` instead of `.atom` yields JSON Feed 1.1.
- **FR-032**: Links MUST work without a Zulip login session.
- **FR-033**: Links MUST remain valid through channel renames, topic renames and moves, archiving and unarchiving, and changes to the user's subscriptions, name, email and settings. In particular, a change in the name part of a path segment (for example `42-ward-7` after a rename) MUST NOT invalidate the signature.
- **FR-034**: A user's links MUST stop working only when they use **Reset my feed links** (Personal settings → Feeds) or their account is deactivated. All of that user's links MUST be invalidated by a reset and no one else's.
- **FR-035**: Each request MUST evaluate the requesting user's current access; the response MUST contain only messages that user can currently access, and a user with no access MUST receive a valid empty feed, not an error.
- **FR-036**: A feed MUST contain the 50 newest messages in the view, newest first, each with rendered content, sender name and avatar, timestamp and a link to the message in Zulip; edits update the item and deleted messages are removed.
- **FR-037**: For web-public channels and topics, an unsigned link MUST be offered and served; unsigned requests for anything not web-public MUST be answered "not found".
- **FR-038**: Invalid signatures, unknown users, deactivated users and malformed paths MUST be answered identically ("not found") so the responses reveal nothing.
- **FR-039**: Signature comparison MUST be constant-time.

**Performance**

- **FR-040**: Rendered links MUST be reused for up to 5 minutes across all readers who are entitled to the same content, and readers sending their previous validator MUST receive a "not modified" answer when nothing changed. Content specific to one user MUST NOT be shared with another user.
- **FR-041**: Scheduled fetching MUST remain light for organizations with hundreds of feeds: due feeds are processed in the background, in bounded batches, and one slow or failing feed MUST NOT delay others.

**Export and import (GA)**

- **FR-042**: Administrators MUST be able to export all feeds as an OPML 2.0 file containing, per feed, name, address, channel name, topic, interval and authentication type only (never credentials, per FR-025).
- **FR-043**: Administrators MUST be able to import an OPML file, matching channels by name and placing unmatched entries in a channel chosen at import time; imported feeds MUST NOT be company-network, MUST be attributed to the importing administrator, and feeds that had authentication MUST be created paused pending credentials.
- **FR-044**: Import MUST validate addresses (`http`/`https`), reject files that are malformed or too large, skip duplicates, and report what was imported and what was skipped and why.

**Administration, audit and configuration**

- **FR-045**: The "who can add feeds" setting MUST be configurable by owners and administrators, default Members; it MUST NOT be assignable to "everyone" (including guests and unauthenticated users).
- **FR-046**: Instance operators MUST be able to enable or disable the feature server-wide (default enabled). When disabled, no feeds are fetched and no feed management or feed links are available; data is retained.
- **FR-047**: Audit records MUST be written for feed creation, update (names of changed fields only), deletion, company-network mark changes, and feed-link resets.
- **FR-048**: Real-time updates MUST be sent when a feed is added, changed or removed, to users who can access the feed's channel, and MUST NOT contain credentials.
- **FR-049**: Feed listing MUST be available to any member, limited to feeds in channels they can access.
- **FR-050**: The feature MUST be available on all self-hosted plans and on Zulip Cloud Standard and Plus.
- **FR-051**: The programmatic interface MUST be documented, with a versioned changelog entry, and user-facing help documentation MUST cover adding, maintaining and following feeds, including the replacement of an existing `zulip_rss` bot with a channel feed.

### Key Entities

- **Channel Feed**: an organization-owned subscription of one external feed address to one channel topic. Has name, address, destination channel, topic template, polling interval, authentication type (and write-only credentials), company-network mark, creator (display only), paused state, fetch status (last status, failure count, last fetch time, conditional-request validators), creation date. Belongs to exactly one organization.
- **Feed Item Record**: the record that an item (identified by its unique identifier or link) has been seen for a feed, and which message, if any, it produced. Unique per feed and item; prevents reposting.
- **Feed Bot**: the organization-wide system sender for all feed messages and notices.
- **Feed Link Secret**: a per-user secret from which that user's feed-link signatures are derived; replaced when the user resets their feed links.
- **Feed Link**: a signed (or, for web-public, unsigned) address representing one view for one user in Atom or JSON Feed form; not stored.
- **Who-can-add-feeds setting**: an organization-level group setting controlling feed creation.
- **Audit entries**: records of feed management and link resets.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can add a working feed (paste, preview, save) in under 2 minutes without running any script or external machine.
- **SC-002**: 100% of items published to a feed after saving appear exactly once in the topic (no duplicates, including after edits to address or channel, pauses, and restarts), within one polling interval plus 2 minutes.
- **SC-003**: 100% of feeds continue to post after their creator is deactivated, demoted or unsubscribed.
- **SC-004**: A channel subscriber who did not create a feed can pause, repair and resume it in under 2 minutes without administrator help.
- **SC-005**: An administrator can bring an intranet-only feed online in under 3 minutes from first failed preview.
- **SC-006**: 100% of view types (channel, topic, @-mentions, starred, DM, group DM, search) offer a feed link that loads in a standard feed reader.
- **SC-007**: Across the full set of listed disruptions (renames, moves, archive/unarchive, subscription, name, email and settings changes), 0 previously valid feed links return an error; they stop only on reset or deactivation.
- **SC-008**: 0 credentials of any kind are visible in any interface, response, event, export, notice, log or audit record, for any user including administrators.
- **SC-009**: 0 messages are exposed through a feed link to a user who cannot currently access them, including during the 5-minute reuse window.
- **SC-010**: A feed link followed by hundreds of readers polling every 1–5 minutes causes no perceptible slowdown for other users, and at least 90% of feed-link requests are served without rebuilding the content.
- **SC-011**: An organization with several hundred feeds sees every due feed polled within its interval plus 2 minutes, with no perceptible slowdown for interactive users.
- **SC-012**: A feed failing repeatedly produces exactly one visible notice in its topic, within one polling interval of the third consecutive failure.
- **SC-013**: By 90 days after general availability: 25% of Standard/Plus organizations have at least one active feed; support tickets mentioning `zulip_rss` fall by 70%.
- **SC-014**: Exporting feeds from one organization and importing into another with matching channel names recreates 100% of valid feeds without re-entering anything except credentials.

## Assumptions

- **Credentials vs. export (resolves a PRD conflict)**: The PRD states credentials are never in any export (G5) but also that import needs no re-entry and that exports carry "authentication". G5 takes priority: exports carry only the authentication *type*; imported authenticated feeds are created paused until credentials are re-entered. The "without re-entering anything" promise therefore applies to everything except credentials.
- **Write-only includes usernames and header names**: G5 covers "usernames, passwords and tokens"; the stored username and header name are treated as credentials and are also never displayed; the UI may only show that credentials are set.
- **Response excerpts (resolves a PRD risk)**: The PRD shows response bodies in failure notices visible to the whole channel and lets channel members repoint feeds. For authenticated or company-network feeds that could expose private or internal content to people who should not see it, so excerpts are suppressed for them (FR-029), and non-administrators cannot repoint company-network feeds (FR-023).
- **Credentials follow the address**: A non-administrator editing a feed's address cannot redirect stored credentials to a new host (FR-019). Administrators may.
- **Company-network safety**: Company-network fetches reach the server's network but still refuse cloud metadata, loopback and similar server-local sensitive targets (FR-024). The precise list is a planning decision.
- **Access at read time (resolves a PRD risk)**: The PRD wants links to "keep working" after a user loses channel access and also describes channel feeds as the same for every reader. We resolve this by always checking current access per request and returning a valid but filtered/empty feed, so links never error yet never leak.
- **Links are bound to views, not names**: The slug part of a path segment (e.g. channel name after the ID) is not signed, so renames do not break links. Topic-based links follow the topic name as written; if a topic is renamed, the old link keeps working but shows whatever currently matches that topic name (possibly nothing).
- **Unsigned links and web-public changes**: An unsigned link is valid only while the channel is web-public; if it stops being so, the link is refused. This is a deliberate exception to link durability because the alternative would expose non-public content.
- **Feature disabled server-wide** disables both feeds in and feed-link serving, retaining data.
- **Destination channel permissions**: A user may choose as destination only channels they can see; posting restrictions on the channel do not apply to the Feed Bot, as the feed is an organization-level, administrator-visible subscription. Guests cannot add feeds under the default setting.
- **Archived destination channels** pause the feed's posting but do not count as source failures.
- **Item identity changes**: if a source republishes an item with a new identifier, it is treated as new.
- **Open questions in the PRD are out of scope for this release**: `{category}` topic placeholder, digest mode, reactions in JSON Feed, and mobile "Copy feed link" are deferred; web app only for beta.
- **Scale expectations**: hundreds of feeds per organization and hundreds of readers per link are the design targets (G6).
- **Notice update on pause**: "the notice is updated" means the existing notice message is edited, not a second notice posted.
- **Non-goals**: posting to external sites, full-article scraping, media enclosures beyond a link, an in-app feed reader, and cross-organization feeds.
- **Existing systems reused**: user and group permissions, audit logging, real-time events, the system-bot mechanism, and the server's protected outbound-request facility already exist and are relied upon.
