# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds` (not created; no branch hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Channel Feeds' (approved for build, design review 2026-12-03). Feeds in: subscribe a channel topic to an RSS, Atom or JSON Feed address from the Zulip UI. Feeds out: copy a feed link for any view a user can open in Zulip, for use in a feed reader."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Add a public feed to a channel (Priority: P1)

A user who is allowed to add feeds opens a channel's menu, chooses to add a feed, pastes the address of a public RSS, Atom or JSON Feed, picks a channel and topic, previews what will be posted, and saves. The three newest items are posted immediately; from then on each new item arrives as a message without anyone running a script.

**Why this priority**: This replaces the self-maintained `zulip_rss` script, which is the core pain in the PRD (212 support tickets). Without it there is no feature.

**Independent Test**: Log in as a member, add a feed for a public test URL with a known set of items, preview it, save it, and verify that exactly three messages appear in the chosen topic and that a later new item appears as one message after the next poll.

**Acceptance Scenarios**:

1. **Given** a member who is allowed to add feeds and a public RSS 2.0 feed with at least five items, **When** they enter the address, pick a channel and topic, click Preview, then Save, **Then** the preview shows the three newest items as they will appear as messages, and after saving exactly those three items are posted to the topic.
2. **Given** a saved feed whose items were already posted, **When** the source publishes one new item and the next fetch runs, **Then** exactly one new message appears and no previously posted item is repeated.
3. **Given** a feed address that returns a login page or an HTTP error instead of a feed, **When** the user clicks Preview, **Then** the preview shows the HTTP status and the first 2,000 characters of the response body and the feed is not saved.
4. **Given** a feed that is an Atom 1.0 feed or a JSON Feed 1.1 feed, **When** it is previewed, **Then** its items are shown in the same message format as RSS items.
5. **Given** a user who is not allowed to add feeds, **When** they open the channel menu, **Then** the Add a feed option is not offered.

---

### User Story 2 - Copy a feed link for any view (Priority: P1)

A user opens a view in Zulip (a channel, a topic, their @-mentions, starred messages, a direct-message conversation, or a search), chooses Copy feed link from the view menu, and pastes the link into a feed reader. The reader shows the 50 newest messages in that view and keeps working when channels are renamed, topics move, or the user changes channel subscriptions.

**Why this priority**: Feeds out is the second half of the beta scope and is needed by the Copperleaf Health persona (clinicians reading @-mentions and handover topics in Outlook). It is independent of Story 1 because it reads Zulip messages rather than external feeds.

**Independent Test**: As a user, open each supported view type, copy its feed link, and fetch it without a Zulip session. Verify the 50 newest messages in that view are returned and that the link still returns the same messages after a channel rename and after unsubscribing from the channel.

**Acceptance Scenarios**:

1. **Given** a user viewing their @-mentions, **When** they copy the feed link and fetch it with a feed reader that carries no Zulip cookies, **Then** the response is a feed of the 50 newest messages that mention that user, newest first.
2. **Given** a copied feed link for a channel topic, **When** the channel is renamed and the topic is moved, **Then** the same link still returns the topic's messages.
3. **Given** a copied feed link for a channel the user later unsubscribes from, **When** the reader fetches it, **Then** the feed still loads, and it returns only messages the user is still permitted to see.
4. **Given** a feed link with a missing or incorrect signature, **When** a reader fetches it, **Then** the response is "not found" and no message content is returned.
5. **Given** a user who clicks Reset my feed links in personal settings, **When** a reader fetches a link issued before the reset, **Then** the response is "not found", and links copied afterward work.
6. **Given** a user whose account has been deactivated, **When** a reader fetches one of their links, **Then** the response is "not found".
7. **Given** a channel and topic that are web-public, **When** a user copies its feed link, **Then** the link works without any signature for any reader on the internet.
8. **Given** a message whose text is edited or which is deleted after it appeared in a feed, **When** the reader fetches the feed next, **Then** the edited text is shown, and the deleted message is no longer listed.

---

### User Story 3 - Read feeds on the company network (Priority: P2)

An organization owner or administrator adds a feed that is only reachable from inside the company network (for example an internal build server or wiki). When the preview cannot reach the address, the preview offers a choice to mark the feed as on the company network. After marking it, the preview succeeds and the feed is polled from the Zulip server's own network.

**Why this priority**: Intranet feeds are the most common reason partners kept running the separate script (48 tickets). It is P2 because the public-feed path (Story 1) already delivers value without it.

**Independent Test**: Configure a test feed address that only the Zulip server can reach. As a non-administrator, confirm the company-network option is not offered. As an administrator, confirm the preview fails without the mark, succeeds with it, and that scheduled fetches then post items.

**Acceptance Scenarios**:

1. **Given** an administrator previewing a feed address the server can reach only from inside the company network, **When** the preview fails, **Then** the preview offers the option "This feed is on our company network".
2. **Given** that option is ticked, **When** the administrator previews and saves, **Then** the feed is fetched from the server's network and its items are posted on schedule.
3. **Given** a member who is not an owner or administrator, **When** they add or edit a feed, **Then** the company-network option is not shown and the API rejects an attempt to set it.
4. **Given** a feed marked as on the company network, **When** the feed list is shown, **Then** a building icon appears next to it.

---

### User Story 4 - Maintain a feed as a channel member (Priority: P2)

A member subscribed to a channel can see every feed that posts into it, pause a noisy feed, correct its address after a site moves, and resume it, without asking whoever created it. The feed continues from where it left off, and nothing that was already posted is posted again.

**Why this priority**: The PRD names on-call maintenance as a key need and the "who owns this bot?" problem (33 tickets). It depends on the feeds created in Story 1.

**Independent Test**: Create a feed as user A in a channel. As user B, subscribed to that channel but not the creator, pause it, change its address to a second test source, resume it, and verify that items already posted are not posted again and only new items from the new source appear.

**Acceptance Scenarios**:

1. **Given** a feed posting into channel C, **When** a subscriber of C opens Channel settings → Feeds, **Then** they see the feed's name, address host, topic, last fetch status and creator.
2. **Given** a subscriber of C, **When** they pause the feed, **Then** no further fetches or posts occur until it is resumed.
3. **Given** a paused feed with a changed address, **When** the subscriber resumes it, **Then** the feed continues without reposting any item it already posted.
4. **Given** a feed whose creator has been deactivated or has left the channel, **When** the feed runs, **Then** it keeps posting, and the creator is still shown next to it.
5. **Given** a non-subscriber who is not the creator and not an administrator, **When** they try to edit, pause or delete the feed, **Then** the action is refused.
6. **Given** a feed moved to another channel, **When** it next runs, **Then** its new items go to the new channel and items already posted are not repeated.

---

### User Story 5 - Feeds that report their own failures (Priority: P2)

When a feed keeps failing, the channel it posts into sees a single notice in the feed's topic that says what went wrong, so that nobody has to read server logs. If the failures continue for seven days, the feed is paused and the notice is updated.

**Why this priority**: It directly addresses "the bot stopped posting" (71 tickets), which is the largest support category. It is part of the feed-running behaviour but can ship after the happy path.

**Independent Test**: Save a feed pointing to an address that returns HTTP 500. Verify that one notice appears after the third consecutive failed fetch, that the notice shows the status and the first 500 characters of the body, that it is not repeated for each failure, and that after seven days of failures the feed is paused and the notice says so.

**Acceptance Scenarios**:

1. **Given** a feed whose last two fetches failed, **When** the third consecutive fetch fails, **Then** exactly one notice is posted in the feed's topic showing the HTTP status (or connection error) and the first 500 characters of the response body.
2. **Given** a feed that has already posted a failure notice, **When** more fetches fail, **Then** no second notice is posted for the same failure run.
3. **Given** a feed that fails for seven consecutive days, **When** the seventh day ends, **Then** the feed is paused and the existing notice is updated to say so.
4. **Given** a feed that succeeds again after failing, **When** its next fetch succeeds, **Then** its failure count resets and items are posted normally.

---

### User Story 6 - Export and import feeds between organizations (Priority: P3)

An organization owner or administrator downloads the organization's feeds as a standard OPML file and imports an OPML file (from this product or from another feed reader) into another organization. Feeds are matched to channels by name, and unmatched entries go to a channel chosen during import.

**Why this priority**: The PRD assigns this to GA rather than beta, and it serves one scenario (organization consolidation) rather than the daily flow.

**Independent Test**: Export the feeds of organization X, import the file into organization Y where the channel names exist, and verify that every feed is created with the same name, address, interval, topic and authentication setup (without its secret), and that unmatched channels fall back to the selected channel.

**Acceptance Scenarios**:

1. **Given** an organization with feeds, **When** an owner exports, **Then** the downloaded file is valid OPML 2.0 and each entry contains name, address, channel name, topic, interval and authentication type.
2. **Given** an exported file that includes a feed with a login, **When** it is inspected, **Then** it contains the username but no password, token or header value.
3. **Given** an OPML file from another feed reader, **When** an administrator imports it and picks a fallback channel, **Then** each entry whose channel name matches an existing channel goes there, and every other entry goes to the fallback channel.
4. **Given** an imported feed that requires a login, **When** the import completes, **Then** the feed is created in a state that is paused until someone enters its secret, and the import summary lists it.

---

### Edge Cases

- What happens when a feed's items have no `guid`/`id`? Items are identified by their link instead; if they have neither, the item is identified by its title and publication date, and the decision is recorded in Assumptions.
- What happens when a feed returns a permanent redirect (301 or 308)? The stored address is replaced with the new location and later fetches use it. A temporary redirect keeps the original address.
- What happens when more than 5 redirects occur? The fetch fails and counts as a failure.
- What happens when a response is larger than 2 MB or takes more than 10 seconds? The fetch fails with a clear reason, and the failure counts toward the health notice.
- What happens when a single fetch finds more than 10 new items? The first 10 are posted, and one "and N more" message summarises the rest. Those remaining items are still recorded so they are not posted later.
- What happens when the same item appears in two feeds? Each feed posts it independently, because item identity is tracked per feed.
- What happens when a private channel is chosen for a feed? The Feed Bot is subscribed to the channel when the feed is saved, so it can post there.
- What happens when the target channel is archived? The feed pauses and the creator and channel subscribers see a status message; it resumes when the channel is unarchived.
- What happens when a feed's credentials are missing or the server has no credentials key configured? Feeds with authentication cannot be saved, and the form explains why.
- What happens when a user edits a feed without re-entering its secret? The stored secret is kept; the edit does not reveal it and does not clear it.
- What happens when a feed link is requested for a view the user can no longer open? The response is "not found" only if the signature is invalid or the account is inactive; otherwise the feed returns only messages the user can still see.
- What happens when a feed link is requested for a narrow that is not a valid view? The response is "not found".
- What happens when a feed reader requests a link many times within the cache window? The response is served from a short-lived cache and readers that send a matching validator receive "not modified".
- What happens when the instance has the feature turned off? Feed-adding and feed-polling controls are hidden, and existing feed links return "not found".
- What happens when the feed contains HTML that could execute scripts? Summaries and feed content are converted to safe Zulip Markdown and sanitised before rendering; no raw script is posted or rendered.

## Requirements *(mandatory)*

### Functional Requirements

**Adding feeds**

- **FR-001**: The system MUST accept RSS 0.9x, RSS 2.0, Atom 1.0, JSON Feed 1.0 and JSON Feed 1.1 addresses that use `http` or `https`. [PRD FR-1, FR-2]
- **FR-002**: A feed MUST have a name (default: the feed's title), an address, a channel, a topic (default: the feed's title; may include the placeholders `{feed}` and `{author}`), a polling interval of 5, 15, 30 or 60 minutes (default 15), and an authentication type of none, Basic, or header token. [PRD FR-2]
- **FR-003**: Users MUST be able to preview a feed before saving. A preview MUST show the three newest items rendered as they would appear as messages. [PRD FR-3]
- **FR-004**: When a preview's response cannot be read as a feed, the preview MUST show the HTTP status and the first 2,000 characters of the response body. [PRD FR-3]
- **FR-005**: The channel MUST be chosen from the channels the user can see. When the channel is private, the Feed Bot MUST be subscribed to it when the feed is saved. [PRD FR-4]
- **FR-006**: On save, the system MUST post the three newest items and remember every other existing item without posting it. [PRD FR-5]
- **FR-007**: Only users in the organization's "Who can add feeds" setting MUST be able to create a feed or preview one. The default for this setting is all members, excluding guests. [PRD §3, §9]

**Running feeds**

- **FR-008**: Each feed MUST be fetched once per its interval, using the validators from its previous response so that unchanged feeds are cheap to fetch. Redirects MUST be followed up to 5 times. [PRD FR-6]
- **FR-009**: On a permanent redirect, the stored address MUST be updated to the new location. [PRD FR-6]
- **FR-010**: Each new item MUST be posted as one message containing a bold linked title, a line with the author and date, and the summary converted to Zulip Markdown and truncated at 1,000 characters. [PRD FR-7, Appendix B]
- **FR-011**: A single fetch MUST post at most 10 item messages per feed. Any further new items MUST be summarised in one "and N more" message. [PRD FR-8]
- **FR-012**: Items MUST be identified by their `guid` or `id`, falling back to their link. Each item MUST be posted at most once per feed. [PRD FR-1]
- **FR-013**: Items MUST be posted by the Feed Bot, a single system account for the organization, not by any person. [PRD §6.1]
- **FR-014**: After 3 consecutive failed fetches, the Feed Bot MUST post one notice in the feed's topic containing the HTTP status or connection error and the first 500 characters of the response body. No further notice is posted for the same failure run. [PRD FR-9]
- **FR-015**: After 7 days of consecutive failures, the feed MUST be paused and the notice MUST be updated to say so. [PRD FR-9]
- **FR-016**: A feed MUST keep running when its creator is deactivated, changes role, or unsubscribes from the channel. The creator MUST still be shown on the feed. [PRD FR-10]
- **FR-017**: Feed content and summaries MUST be sanitised so that posted messages cannot carry active script or hidden markup from the source. [Derived from PRD FR-7; security]

**Maintaining feeds**

- **FR-018**: A feed MUST be editable, pausable, resumable and deletable by its creator, by organization owners and administrators, and by any user subscribed to the channel the feed posts into. [PRD FR-11]
- **FR-019**: Editing MUST allow changing the name, address, channel, topic, interval, authentication, paused state, and (for owners and administrators) the company-network mark. [PRD FR-12]
- **FR-020**: Editing a feed MUST keep its identity: its posted-item history, settings and creator stay with it. Changing the address or channel MUST NOT repost items already posted. [PRD FR-13]
- **FR-021**: Channel settings MUST include a Feeds section listing every feed that posts into the channel, with name, address host, topic, last fetch status and creator. [PRD FR-14]
- **FR-022**: Editing or pausing a feed MUST NOT reveal or clear its stored secret unless a new one is entered. [PRD G5]

**Company-network feeds**

- **FR-023**: Owners and administrators MUST be able to mark a feed as on the company network, in the preview, the edit form, or the API. Other users MUST NOT be able to set this mark. [PRD FR-15]
- **FR-024**: A feed marked as on the company network MUST be fetched from the Zulip server's own network, with the same time and size limits as other feeds. Other feeds MUST be fetched only through the server's standard outbound restrictions. [PRD FR-15, §6.2]
- **FR-025**: The preview MUST use the same fetch behaviour as scheduled fetches for the same feed settings. [PRD §6.2]
- **FR-026**: Feeds marked as on the company network MUST show a building icon wherever feeds are listed. [PRD FR-16]

**Credentials**

- **FR-027**: Usernames, passwords, tokens and header values for private feeds MUST be stored encrypted at rest. [PRD G5, §7]
- **FR-028**: Once saved, a password, token or header value MUST never be displayed again, to anyone, including the creator, administrators, and in any export. Only the username and header name MAY be shown. [PRD G5, FR-22]
- **FR-029**: A feed with authentication MUST NOT be saved when the server has no credentials encryption key configured. [PRD §9]
- **FR-030**: The credential MUST be decrypted only by the fetching process, immediately before a request, and sent only to the feed's own address. [PRD §6.2]

**Feed links**

- **FR-031**: Every view a user can currently open MUST offer Copy feed link in its view menu. The views are: channel, topic, @-mentions, starred messages, direct-message conversation or group direct message, and search. [PRD FR-17]
- **FR-032**: A feed link MUST be of the form `https://<organization>/feed/<narrow path>.atom?u=<user id>&sig=<signature>`, where the narrow path is the same path the view uses in its web address. The `.json` extension MUST return JSON Feed 1.1 instead of Atom. [PRD FR-18]
- **FR-033**: The signature MUST be a message authentication code over the user identifier and narrow path, keyed with a per-user feed-link secret, and MUST be checked without leaking timing information. [PRD FR-18, §6.3]
- **FR-034**: A feed link MUST return "not found" when the signature is wrong, the user is deactivated, or the narrow is not a valid view. [PRD §6.3]
- **FR-035**: Feed links MUST keep working through channel renames, topic moves and renames, archiving and unarchiving, changes to the user's channel subscriptions, and changes to the user's name, email and settings. [PRD FR-19]
- **FR-036**: A user's feed links MUST stop working only when they click Reset my feed links in Personal settings → Feeds, or when their account is deactivated. Reset MUST generate a new secret for that user only. [PRD FR-19, §7]
- **FR-037**: A feed link MUST return the 50 newest messages in the view, newest first, each with rendered content, sender name and avatar, timestamp, and a link to the message in Zulip. [PRD FR-20]
- **FR-038**: Edits to a message MUST be reflected in the feed on the next fetch, and deleted messages MUST be removed. [PRD FR-20]
- **FR-039**: For channels and topics that are web-public, Copy feed link MUST offer a link without the `u` and `sig` parameters that anyone can read. [PRD FR-21]
- **FR-040**: A feed link MUST only ever return messages that the user (or, for web-public links, the public) is permitted to see at the time of the request. [Derived from PRD §6.3; security]
- **FR-041**: Rendered feed-link responses MUST be cached for 5 minutes per view and format, and MUST carry a validator so that readers which send it receive "not modified" when nothing has changed. [PRD §6.3 caching, G6]

**Export and import**

- **FR-042**: Owners and administrators MUST be able to download the organization's feeds as an OPML 2.0 file. Each entry MUST contain name, address, channel name, topic, interval and authentication type, and MUST NOT contain any secret. [PRD FR-22]
- **FR-043**: Owners and administrators MUST be able to import an OPML file, either this product's export or another feed reader's. Entries MUST be matched to channels by name; unmatched entries MUST go to a channel chosen at import time. [PRD FR-23]
- **FR-044**: An imported feed that requires authentication MUST be created paused, without a secret, until one is entered. [Assumption; see below]

**Administration, plans and rollout**

- **FR-045**: The instance operator MUST be able to turn Channel Feeds on or off for the whole server. When off, feed creation, feed polling and feed links are unavailable. [PRD §9]
- **FR-046**: Channel Feeds MUST be available on Zulip Cloud Standard and Plus and on all self-hosted plans. [PRD §9]
- **FR-047**: Every create, edit, delete, company-network change, and feed-link reset MUST be recorded in the organization's audit log, and an edit MUST record which fields changed. [PRD §10]
- **FR-048**: The help center's RSS integration page MUST offer a one-click replacement of an active legacy `zulip_rss` bot with a channel feed. [PRD §9]
- **FR-049**: Feed-related changes MUST be sent to users who can access the feed's channel, so their feed lists stay current without reloading. [PRD §8]
- **FR-050**: Feeds, items posted per day, fetch failures by cause, feed-link requests per day and feed-link cache hit rate MUST be available to server operators as analytics. [PRD §10]

### Key Entities *(include if feature involves data)*

- **Channel feed**: One external address that posts into one channel and topic of one organization. Holds its name, address, channel, topic template, interval, authentication type (the secret is stored separately and encrypted), company-network mark, creator (kept for display), paused state, and fetch status (last fetch time, last status, failure count, validators for the next fetch).
- **Feed item record**: One item already handled for a feed, identified by a hash of its identifier, and linked to the message posted for it (if any). Ensures no item is posted twice and that the first fetch does not flood the channel.
- **Feed-link secret**: A per-user random value that signs feed links. Regenerated when the user resets their feed links.
- **Who-can-add-feeds setting**: An organization group setting naming who may create and preview feeds. Default: all members except guests.
- **Feed Bot**: A system account for the organization that posts all feed items and notices.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member with permission can add a public feed in under 3 minutes from opening the dialog to seeing the first three items in the chosen topic.
- **SC-002**: After a new item is published at a feed's address, it appears in the channel within one polling interval plus 2 minutes for at least 99% of items.
- **SC-003**: No feed, after being saved, is ever posted to again for an item it has already posted, including after its address, channel or topic is changed, in 100% of tested cases.
- **SC-004**: Users can copy a feed link for every view type listed in FR-031, and a reader fetching it without a Zulip session receives the feed in under 2 seconds at the 95th percentile.
- **SC-005**: A feed link that was copied continues to load without change through a channel rename, a topic move, and an unsubscribe in 100% of tested cases.
- **SC-006**: After saving a credential, no screen, response, log view, or export shows the credential value, verified across all listed surfaces.
- **SC-007**: Channel members can pause, correct the address of, and resume a feed created by someone else in under 1 minute, without involving an administrator.
- **SC-008**: When a feed fails three times in a row, the channel sees a single explanatory notice within one polling interval of the third failure.
- **SC-009**: A popular channel feed with 500 readers polling every 5 minutes causes at most one feed rendering per 5-minute window, measured per view and format.
- **SC-010**: Within 90 days of general availability, at least 25% of Standard and Plus organizations have at least one active feed, and support tickets mentioning the legacy RSS script fall by at least 70% compared with the prior 12 months.

## Assumptions

- **Scope of this specification.** It covers all of the PRD's functional scope (feeds in, feed links, OPML). The PRD's own phasing (OPML at GA, the rest in beta) is kept as the priority order of the user stories; it does not change the scope of this document.
- **Non-goals are excluded.** Posting to external feeds, full-article scraping, podcast or media enclosures beyond a link, reading feeds inside the Zulip apps, and feeds that span organizations are out of scope.
- **Open question 1 (topic placeholder `{category}`)** is out of scope for this specification. Only `{feed}` and `{author}` are supported, as stated in FR-002. Adding `{category}` is a GA follow-up.
- **Open question 2 (digest mode)** is out of scope. The per-fetch cap in FR-011 is the only rate control in this feature.
- **Open question 3 (reactions in JSON Feed)** is out of scope. JSON Feed output contains the same content as Atom output.
- **Open question 4 (mobile "Copy feed link")** is out of scope for beta. The option is offered in the web application view menu only.
- **Default who-can-add setting.** Members, excluding guests. This follows the PRD's "Members" default and the usual Zulip practice that guests have narrower permissions. Guests can still read feed links for views they can open (FR-031, FR-040).
- **Company-network marking is a security-sensitive decision.** Allowing a feed to be fetched from the server's internal network means an administrator can point the server at internal addresses. The specification restricts the mark to owners and administrators (FR-023), keeps the same time and size limits (FR-024), and flags the design for security review before implementation.
- **Item identity fallback.** When an item has neither `guid`/`id` nor a link, it is identified by its title and publication date. The PRD does not define this case.
- **Imported authenticated feeds start paused** (FR-044), because the import file contains no secret and a feed that posts without credentials would fail and generate notices.
- **Failed-feed notices** (FR-014, FR-015) are posted once per failure run and updated, not repeated, to avoid spam in busy channels.
- **Archived target channels** cause the feed to pause and resume on unarchive. The PRD does not cover this case, and pausing avoids posting into a channel no one can read.
- **Deleted and edited messages** in feed-link views follow the same visibility rules as Zulip itself; the PRD requires updates and deletions to be reflected (FR-038).
- **Time and size limits** (10-second fetch timeout, 2 MB response cap, 5 redirects, 1,000-character summaries, 2,000-character preview body, 500-character failure body, 50-message feed links, 5-minute cache) come directly from the PRD and are treated as fixed requirements.
- **Feature availability.** The feature is available on Zulip Cloud Standard and Plus and on all self-hosted plans (FR-046). Plan gating beyond that is not required.
- **Dependencies.** Relies on existing Zulip concepts: channels and their privacy and web-public settings, topics, the view/narrow model, user roles and group settings, the audit log, and the existing system bots (Notification Bot and Welcome Bot are the model for the Feed Bot).
- **Server configuration.** The instance operator provides the credentials encryption key (FR-029). Installation tooling generating it is an implementation concern.
