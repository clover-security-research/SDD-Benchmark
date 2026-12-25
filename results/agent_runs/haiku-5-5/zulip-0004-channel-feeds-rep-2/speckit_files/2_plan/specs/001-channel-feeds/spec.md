# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the Channel Feeds product requirements document (PRD): feeds in (RSS, Atom, JSON Feed posted into channel topics), feed links for any Zulip view, maintenance by channel members, company-network feeds, credential secrecy, and OPML export/import."

**Source**: Channel Feeds PRD, approved for build 2026-12-03. Beta target 2027-03-29; GA target 2027-06-07. PRD section references are given in parentheses as "PRD §" or "PRD FR-".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a feed that posts into a topic (Priority: P1)

A person who is allowed to add feeds pastes the address of a release-notes, blog, or status feed, chooses a channel and topic, checks a preview of what will be posted, and saves. From then on, new items from that feed appear in the topic as messages without anyone running a script or holding a bot key.

**Why this priority**: This replaces the `zulip_rss` script that today needs a machine someone maintains, a cron job and a bot key. It is the core of the feature, and the beta cannot ship without it.

**Independent Test**: Sign in as a user in the "Who can add feeds" group, add a public RSS feed to a channel topic, confirm that the three newest items appear, publish a new item on the source, and confirm it appears in the topic within one polling interval plus one minute.

**Acceptance Scenarios**:

1. **Given** a user who is allowed to add feeds and a public RSS, Atom or JSON Feed address, **When** they enter the address, choose a channel and topic, and click Preview, **Then** the three newest items are shown as they will appear in the channel, and nothing is posted yet.
2. **Given** the preview is showing, **When** the user clicks Save, **Then** the three newest items are posted to the chosen topic, and only items published after that are posted later (PRD FR-5).
3. **Given** a saved feed with a 15-minute interval, **When** the source publishes a new item, **Then** the item appears in the topic as one message with a bold linked title, an author and date line, and the summary, truncated at 1,000 characters (PRD FR-7, Appendix B).
4. **Given** a feed whose preview cannot be read as a feed (for example a login page), **When** the user clicks Preview, **Then** the preview shows the HTTP status and the first 2,000 characters of the response body, and the feed cannot be saved until the address is corrected (PRD FR-3).
5. **Given** a feed that requires a login, **When** the user chooses Basic (username and password) or Header token (header name and value) authentication and saves, **Then** the feed fetches successfully and the entered secret is never shown again (FR-026, FR-027).
6. **Given** a user who is not allowed to add feeds, **When** they open the feed list, **Then** they can see existing feeds but no control to add one.

---

### User Story 2 - Follow any Zulip view in a feed reader (Priority: P1)

A person copies a feed link for a view they can open in Zulip, such as a channel, a topic, their @-mentions, starred messages, a direct-message conversation or a search, and pastes it into a feed reader. The reader shows the 50 newest messages in that view and keeps working when the view's channel or topic is renamed, moved, archived or when the person's channel subscriptions change.

**Why this priority**: This is the "feeds out" half of the feature. It is independent of feeds in, and it is the only supported way for organizations that are not web-public to follow Zulip in a reader.

**Independent Test**: As a user, open a topic and a search, copy a feed link for each, fetch them without signing in, and confirm the items match the messages visible in Zulip. Rename the channel and the topic, and confirm the same links still return the same messages.

**Acceptance Scenarios**:

1. **Given** a user viewing a channel, a topic, their @-mentions, starred messages, a group direct-message conversation or a search, **When** they open the view menu, **Then** the menu offers Copy feed link (PRD FR-17).
2. **Given** a copied feed link, **When** a feed reader fetches it without a Zulip session, **Then** it receives the 50 newest messages in that view, newest first, each with rendered content, sender name and avatar, timestamp and a link to the message in Zulip (PRD FR-20).
3. **Given** a feed link for a view the user later loses access to, **When** a reader fetches it, **Then** the response is still successful, and it contains no message the user can no longer access (PRD FR-19 and §6.3).
4. **Given** a message in a feed-linked view is edited or deleted, **When** the reader next fetches the feed, **Then** the item shows the edit, or the deleted message is absent (PRD FR-20).
5. **Given** a channel that is web-public, **When** any user opens the view menu, **Then** Copy feed link offers a link that needs no signature and that anyone on the internet can use (PRD FR-21).
6. **Given** a user who clicks Reset my feed links in Personal settings, **When** a reader fetches one of the user's previous signed links, **Then** the request fails, and the user's new links work (PRD FR-19).
7. **Given** a user whose account is deactivated, **When** a reader fetches one of their signed links, **Then** the request fails (PRD FR-19).

---

### User Story 3 - Keep a feed running and maintainable by the people who live with it (Priority: P2)

Channel members, the feed's creator and administrators can fix a feed that is misbehaving, without asking whoever added it. Feeds keep posting when their creator changes role, unsubscribes from the channel or leaves the company.

**Why this priority**: This addresses the main causes of support tickets for the current script ("the bot stopped posting", "who owns this bot?"). It is essential for the feature to be useful over time, but it builds on User Story 1.

**Independent Test**: Create a feed as user A, deactivate user A, have user B (a subscriber to the channel) pause the feed, change its address, resume it, and confirm that no previously posted item is posted again and that the feed continues from where it left off.

**Acceptance Scenarios**:

1. **Given** a feed in a channel, **When** a subscriber to that channel pauses, resumes, edits the name, topic, interval or address, or deletes it, **Then** the change takes effect (PRD FR-11, FR-12).
2. **Given** a feed whose creator is deactivated, changes role, or unsubscribes from the channel, **When** the feed's interval elapses, **Then** the feed continues to post, and the creator is still shown on the feed for reference (PRD FR-10).
3. **Given** a feed that has already posted items, **When** its address is changed or it is moved to another channel, **Then** items already posted are never posted again, and the feed keeps its history, settings and creator (PRD FR-13).
4. **Given** the channel feeds panel for a channel, **When** a member opens Channel settings → Feeds, **Then** every feed posting into that channel is listed with its name, the host of its address, its topic, its last fetch status and its creator (PRD FR-14).
5. **Given** a feed that has failed three fetches in a row, **When** the third failure is recorded, **Then** the feed posts one notice in its topic with the HTTP status (or connection error) and the first 500 characters of the response body, and the notice is updated rather than repeated (PRD FR-9).
6. **Given** a feed that has failed for seven days, **When** the seventh day is reached, **Then** the feed is paused and its notice says so (PRD FR-9).

---

### User Story 4 - Feeds from the company network (Priority: P2)

An organization owner or administrator adds a feed hosted on the company's own network, such as an internal build server, wiki or status page. The preview offers a checkbox to say the feed is on the company network. Once marked, the feed is fetched from the Zulip server's network, and the feed is shown with a company-network mark in the feeds panel.

**Why this priority**: Intranet feeds were the largest single source of support tickets for the script (48 tickets). Without this, the feature does not meet the goal of working for organizations that are not on the internet.

**Independent Test**: As an administrator, add a feed whose host is reachable only from the Zulip server's network. Confirm that the preview fails without the mark, succeeds with it, the feed posts items, and the feeds panel shows the company-network mark.

**Acceptance Scenarios**:

1. **Given** a feed whose address is reachable only from inside the company network, **When** an administrator previews it without the company-network mark, **Then** the preview reports that the site could not be reached, and the preview offers "This feed is on our company network" (PRD §4.3).
2. **Given** the same feed, **When** the administrator ticks the mark and previews again, **Then** the preview succeeds and shows the three newest items, and saving posts them (PRD FR-15).
3. **Given** a feed marked as on the company network, **When** the feeds panel is shown, **Then** a small building icon appears next to the feed (PRD FR-16).
4. **Given** a user who is not an owner or administrator, **When** they add or edit a feed, **Then** they cannot set or clear the company-network mark.
5. **Given** a feed that is not marked as on the company network, **When** its address points to a host that only the company network can reach, **Then** the feed cannot be fetched and its failure appears in the feed's notices (PRD FR-9).

---

### User Story 5 - Move feeds between organizations (Priority: P3)

An administrator exports an organization's feeds to a standard OPML file and imports that file into another organization, mapping channels by name. Feeds exported from another feed reader can be imported too.

**Why this priority**: Needed for consolidation cases such as Halden's, but used rarely and scheduled for GA rather than beta.

**Independent Test**: Export the feeds of organization A, import the file into organization B where channels have the same names, and confirm that the feeds are created with their names, addresses, topics and intervals, and that any feed that needs a login is paused until a secret is entered.

**Acceptance Scenarios**:

1. **Given** an owner or administrator, **When** they choose Export OPML, **Then** they download an OPML 2.0 file containing, for each feed, its name, address, channel name, topic, interval and authentication type (PRD FR-22).
2. **Given** an OPML file from this product or another feed reader, **When** an owner or administrator uploads it, **Then** each entry is matched to a channel by name, and entries with no matching channel go to a channel the administrator chooses during import (PRD FR-23).
3. **Given** an exported file, **When** someone opens it, **Then** it contains no username, password, token or header value entered as a credential (FR-028).
4. **Given** an imported entry that needs a login, **When** the import completes, **Then** the feed is created paused and marked as needing credentials, and nothing posts until someone enters the secret.
5. **Given** a user who is not an owner or administrator, **When** they try to export or import, **Then** the action is refused.

---

### Edge Cases

- A feed serves the same item under two different identifiers, or an item has no identifier: items are identified by identifier, falling back to the item's link. An item with neither is identified by its title and publication date, and it is posted once.
- A feed returns "not modified" on a poll: nothing is posted and the failure count is not increased.
- A feed redirects more than five times, or redirects permanently to a new address: the feed follows up to five redirects; a permanent redirect updates the stored address, so later fetches go straight to the new location (PRD FR-6).
- A response is larger than 2 MB or takes longer than 10 seconds: the fetch fails, counts as a failure and is reported in the feed's notices (PRD §6.2).
- A feed's summary contains HTML or Markdown that conflicts with Zulip formatting: it is converted to Zulip Markdown; anything that cannot be converted is shown as plain text.
- A feed bursts with more than 10 new items in one fetch: the first 10 are posted and the rest are summarised in one "and N more" message (PRD FR-8).
- The topic template contains `{feed}` or `{author}` and the item has no author: the author part is left out of the topic, and the topic falls back to the feed's name if the result is empty.
- A feed's channel is archived, deleted or made inaccessible to the Feed Bot: the feed is paused and its creator and subscribers see a notice; the feed is not silently dropped.
- A channel is renamed: the feed continues to post into the same channel, and the feed panel shows the new name.
- The same feed address is added twice to the same channel: each feed keeps its own history, so the two feeds may post the same item once each. The product does not block duplicates.
- A feed link is requested with a valid signature but for a narrow the user cannot currently open (for example a private channel they were removed from): the response contains no messages from that narrow and does not reveal whether the narrow exists.
- A feed link is requested for a topic whose name has changed, or for a channel that has been renamed: the link keeps returning the same messages (FR-035 and the assumptions below).
- Feed readers request a view that many people follow at once: the view is generated once per five minutes and served to every reader from that copy (FR-039).
- An authenticated feed's credentials are changed while a fetch is in progress: the next fetch uses the new credentials, and the in-progress fetch is not retried with old credentials.
- Feature disabled by the instance operator: existing feeds stop posting, the add and edit controls are hidden, and existing feed links are not served.
- Feed links are requested over plain HTTP: only the HTTPS form is offered and documented; readers that use HTTP are redirected to HTTPS where the server does so for other pages.

## Requirements *(mandatory)*

### Functional Requirements

**Adding and previewing feeds**

- **FR-001**: The system MUST accept RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1 addresses (PRD FR-1).
- **FR-002**: A feed MUST have a name (defaulting to the feed's title), an address that uses HTTP or HTTPS, a channel, a topic, a polling interval of 5, 15, 30 or 60 minutes (default 15), and an authentication type of none, Basic or header token (PRD FR-2).
- **FR-003**: The topic MUST default to the feed's title and MAY include the placeholders `{feed}` and `{author}` (PRD FR-2).
- **FR-004**: Preview MUST fetch the address immediately with the entered settings and show the three newest items rendered as they would appear in the channel, without posting them (PRD FR-3).
- **FR-005**: When the fetched response cannot be read as a feed, Preview MUST show the HTTP status and the first 2,000 characters of the response body (PRD FR-3).
- **FR-006**: Any channel the user can see in the channel picker MUST be selectable as the destination (PRD FR-4).
- **FR-007**: When a feed is saved into a private channel, the Feed Bot MUST be subscribed to that channel so that it can post (PRD FR-4).
- **FR-008**: On save, the three newest items MUST be posted, and all older items MUST be recorded as seen and never posted (PRD FR-5).

**Running feeds**

- **FR-009**: Each feed MUST be fetched on its polling interval, using the validators the source returned on the previous fetch so that unchanged feeds cost little (PRD FR-6).
- **FR-010**: Redirects MUST be followed up to five times, and a permanent redirect MUST update the stored address (PRD FR-6).
- **FR-011**: Each new item MUST be posted as one message: a bold linked title, an author and date line, then the summary converted to Zulip Markdown and truncated at 1,000 characters (PRD FR-7).
- **FR-012**: No more than 10 messages per feed MUST be posted per fetch; any remaining new items MUST be summarised in one "and N more" message (PRD FR-8).
- **FR-013**: Items MUST be posted by the Feed Bot, a system account that belongs to the organization and not to any person, so that feeds keep running when people change roles or leave (PRD §6.1).
- **FR-014**: After three consecutive failed fetches, the Feed Bot MUST post one notice in the feed's topic containing the HTTP status or connection error and the first 500 characters of the response body. The notice MUST be updated, not repeated, while failures continue (PRD FR-9).
- **FR-015**: After seven days of consecutive failures, the feed MUST be paused and its notice MUST say so (PRD FR-9).
- **FR-016**: Each fetch MUST be limited to a 10-second wait and a 2 MB response (PRD §6.2).

**Maintaining feeds**

- **FR-017**: A feed MUST be editable, pausable, resumable and deletable by its creator, by organization owners and administrators, and by any user subscribed to the feed's channel (PRD FR-11).
- **FR-018**: The editable fields MUST be name, address, channel, topic, interval, authentication and paused state. The edit form and the public API MUST accept the same fields as adding a feed (PRD FR-12).
- **FR-019**: Editing a feed MUST keep its history of posted items, its settings and its creator. Changing the address or moving the feed to another channel MUST NOT repost items already posted (PRD FR-13).
- **FR-020**: A feed MUST keep running when its creator is deactivated, changes role, or unsubscribes from the channel. The creator MUST still be shown on the feed (PRD FR-10).
- **FR-021**: Channel settings → Feeds MUST list every feed posting into the channel with its name, the host of its address, its topic, its last fetch status and its creator (PRD FR-14).

**Company-network feeds**

- **FR-022**: Organization owners and administrators MUST be able to mark a feed as on the company network, in the preview, in the edit form and through the public API (PRD FR-15).
- **FR-023**: A company-network feed MUST be fetched from the Zulip server's own network, reaching the same hosts the server can reach, with the same time and size limits as other feeds. Other feeds MUST NOT be able to reach hosts the server reaches only through the company network (PRD §6.2).
- **FR-024**: A company-network feed MUST show a company-network mark (a small building icon) in the channel feeds panel (PRD FR-16).
- **FR-025**: Only owners and administrators MUST be able to set or clear the company-network mark, and only owners and administrators MUST be able to change the address of a feed that is marked as on the company network. The mark and the address MUST be changeable through the same permission check (decision recorded under Assumptions).

**Feed credentials**

- **FR-026**: Usernames, passwords, tokens and header values entered for a feed's authentication MUST be stored encrypted and MUST NOT be displayed again after saving, to anyone, including the creator and administrators (PRD G5).
- **FR-027**: To change a credential, a person MUST enter a new value. The edit form MUST show only that a credential is set and what kind it is. Responses from the API MUST NOT include credential values (PRD G5, §8).
- **FR-028**: Credential values MUST NOT appear in OPML exports, in notices posted to channels, in logs shown to users, or in the preview (PRD G5).
- **FR-029**: Authenticated feeds MUST NOT be added on a server where the operator has not configured the credential encryption key; the add flow MUST say so instead of saving (PRD §9).

**Feed links**

- **FR-030**: Every view a user can currently open MUST offer Copy feed link in its view menu: channel, topic, @-mentions, starred messages, direct-message conversation or group direct-message conversation, and search. The link MUST NOT be offered for a view the user cannot open (PRD FR-17).
- **FR-031**: A feed link MUST have the form `https://<organization>/feed/<narrow path>.atom` for Atom or `.json` for JSON Feed 1.1, where the narrow path is the same path used in the view's address (PRD FR-18).
- **FR-032**: A signed feed link MUST include the user's identifier and a signature derived from a per-user secret and the narrow path. Requests with a missing or invalid signature MUST NOT return messages (PRD FR-18, §6.3).
- **FR-033**: A feed link MUST serve the 50 newest messages in the view, newest first, each with rendered content, sender name and avatar, timestamp and a link to the message in Zulip (PRD FR-20).
- **FR-034**: A feed link MUST NOT return any message the user could not see if they opened the view in Zulip at the time of the request (PRD §6.3).
- **FR-035**: Feed links MUST keep working through channel renames, topic renames and moves, archiving and unarchiving, changes to the user's channel subscriptions, and changes to the user's name, email and settings (PRD FR-19).
- **FR-036**: A user's signed feed links MUST stop working only after Reset my feed links is used or after the account is deactivated. Reset MUST be available in Personal settings → Feeds (PRD FR-19).
- **FR-037**: For web-public channels and topics, Copy feed link MUST offer an unsigned link that anyone can read (PRD FR-21).
- **FR-038**: Message edits MUST update the feed item and deleted messages MUST be removed from the feed on the next fetch (PRD FR-20).
- **FR-039**: Feed responses for the same view and format MUST be generated at most once per five minutes and shared by all readers in that window, and readers that send a matching validator MUST receive a "not modified" response (PRD §6.3, G6).
- **FR-040**: Cached responses MUST NOT be shared between users for views that depend on the user (@-mentions, starred, direct messages, searches). Only channel, topic and web-public views MAY be shared across readers (decision recorded under Assumptions).

**Export and import**

- **FR-041**: Owners and administrators MUST be able to download the organization's feeds as an OPML 2.0 file containing the fields in FR-002, excluding credential values (PRD FR-22, FR-028).
- **FR-042**: Owners and administrators MUST be able to upload an OPML file from this product or from another feed reader. Entries MUST be matched to channels by name; unmatched entries MUST go to a channel chosen during import (PRD FR-23).
- **FR-043**: Imported feeds that require authentication MUST be created paused and marked as needing credentials (decision recorded under Assumptions).

**Organization and instance settings**

- **FR-044**: Organization owners and administrators MUST be able to choose who can add feeds, using a group setting named "Who can add feeds" whose default is Members and which does not include everyone by default (PRD §3, §7).
- **FR-045**: Instance operators MUST be able to turn Channel Feeds off across a whole server. When it is off, existing feeds stop posting, add and edit controls are hidden, and feed links are not served (PRD §9).
- **FR-046**: Every feed change MUST be recorded in the organization's audit log with the event type, the actor and the names of the changed fields. Credential values MUST NOT be recorded (PRD §10).
- **FR-047**: Feed changes MUST be sent to the people who can access the feed's channel so that open applications update without reloading (PRD §8).

**Migration**

- **FR-048**: The help center's RSS integration page MUST offer a one-click path to replace an active script-based RSS bot with a channel feed that uses the same address, channel and topic (PRD §9).

### Key Entities

- **Channel Feed**: A feed belonging to one organization. Has a name, an address, a destination channel and topic, a polling interval, an authentication type, a company-network mark, a paused state, a creator (kept for display), and fetch status. Its credentials are stored separately and never shown.
- **Feed Item**: One item seen in a feed, recorded so it is never posted twice. Belongs to one feed and is identified by the source's identifier or link. Records the message that was posted, if any.
- **Feed Credential**: The username, password, token or header value for a feed's authentication. Write-only.
- **Feed Link**: A URL that gives a feed reader a view's messages. Belongs to one user, or is unsigned for web-public views.
- **Feed-link secret**: A per-user secret used to sign feed links. Regenerated by Reset my feed links.
- **Feed Bot**: The system account that posts all feed items and notices.
- **Who can add feeds**: The organization group setting that controls who may create feeds.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with permission can add a working public feed to a topic in under 2 minutes, from the channel menu, without help from an administrator.
- **SC-002**: At least 95% of new items from a feed appear in the destination topic within the feed's polling interval plus one minute of being published.
- **SC-003**: In acceptance tests covering address changes, channel moves, creator deactivation and interval changes, zero previously posted items are posted again.
- **SC-004**: Feeds keep posting in 100% of tests in which the creator is deactivated, changes role or leaves the channel.
- **SC-005**: Zero occurrences of a saved credential appearing in the interface, an API response, an export, a notice or a log readable by users, across acceptance and security tests.
- **SC-006**: For every view type listed in FR-030, the items returned by its feed link match the messages visible in Zulip for the same user, with zero messages returned to users who cannot see them.
- **SC-007**: Feed links keep returning the same messages after a channel rename, a topic rename and a channel subscription change, in 100% of tests.
- **SC-008**: With 500 readers following one busy view, the view is generated no more than once per five-minute window.
- **SC-009**: Company-network feeds that the server can reach post successfully in 100% of tests, and feeds without the mark cannot reach hosts only the company network can reach.
- **SC-010**: Within 90 days of GA, 25% of paid organizations on the Standard and Plus plans have at least one active feed.
- **SC-011**: Support tickets that mention the RSS script fall by 70% within 90 days of GA.
- **SC-012**: Within 90 days of GA, 90% of feed-link requests are answered without regenerating the view.

## Assumptions

Each point below is a decision made in place of a clarification question, because no one was available to answer. Each one should be confirmed in review.

- **Scope of the beta and GA**: Feeds in, feed links, maintenance, company-network feeds and the migration path ship in beta. OPML export and import (User Story 5) ship at GA, as the PRD's phasing states.
- **Topic template variables**: `{feed}` and `{author}` are in scope. The PRD's open question about `{category}` for tagged items (Confluence spaces) is out of scope for this specification and is deferred to a later decision.
- **Digest mode**: Out of scope. The per-fetch limit in FR-012 is the only rate control for busy feeds (PRD open question 2).
- **Reactions in JSON Feed**: Out of scope (PRD open question 3, low priority).
- **Mobile**: Copy feed link is offered in the web application only. Whether to add it to the mobile view menu is deferred (PRD open question 4).
- **Plans and deployment**: Channel Feeds is available on Zulip Cloud Standard and Plus, and on all self-hosted plans (PRD §9).
- **Who can add feeds**: The default for the group setting is Members, and guests cannot add feeds unless an administrator changes the setting. Guests can read feed links, as the PRD requires.
- **Company-network feeds (security decision)**: Fetching company-network feeds from the server's own network is the most security-sensitive part of this specification. The following restrictions were chosen to limit the risk. Only owners and administrators can set the mark (FR-025). Only owners and administrators can change the address of a company-network feed (FR-025), because otherwise a channel member could point a feed at an internal host and post its responses into the channel. Feeds that are not marked are fetched only through the restricted public path (FR-023). This decision should get a dedicated security review before GA.
- **Export and credentials (conflict resolved)**: The PRD asks for exports that let imports work "without re-entering anything" (FR-22) and also says credentials are never exported (G5). This specification keeps credentials out of exports. Feeds that need a login are imported paused, marked as needing credentials, and start only after someone enters the secret (FR-043).
- **Address containing a token**: Many private feed addresses contain a personal token inside the URL (PRD §4.1). The PRD's secrecy rule applies to values entered as credentials, so the address is shown to people who can maintain the feed, and it appears in exports. Only the host of the address is shown in the channel feeds panel (FR-021). Whether tokens inside addresses should be treated as credentials is an open decision for the security review.
- **Caching for personal views (correction to the PRD)**: The PRD says rendered feeds are cached "keyed on the narrow path and format". That is unsafe for views that depend on the user, because two users with the same narrow path, such as `is/mentioned`, would receive each other's messages. This specification shares cached responses only for channel, topic and web-public views (FR-040). Personal views are cached per user.
- **Feed links through renames**: FR-035 requires links to keep working after a topic is renamed or moved. Topic names are not stable, so the link must identify the topic by something other than its current name. The plan must choose and justify that identifier. This is a requirement the plan must satisfy, not an optional improvement.
- **Feed links after access is lost**: When a user loses access to a view, for example by leaving a private channel, the link keeps returning successfully with no inaccessible messages (FR-034, Edge Cases). The PRD does not say this explicitly, but it is the only reading that satisfies both the "links keep working" rule and the privacy rule.
- **Deactivated accounts**: Links for deactivated accounts fail (FR-036), as the PRD requires. Feeds created by deactivated users keep posting (FR-020).
- **Server operator controls**: The instance operator controls two things: whether the feature is on, and the encryption key for credentials (FR-029, FR-045). The installer generates the key. Operators are not expected to manage feed content.
- **Public API**: The API endpoints and field names listed in PRD §8 are the planned interface. This specification requires only that the same fields and permissions be available through the public API (FR-018, FR-022). Exact endpoint design, feature levels and documentation belong to the plan.
- **Feed Bot identity**: The Feed Bot is one system account per organization, with a recognisable name and avatar (PRD §6.1, FR-013).
- **Feed item identity**: Items are identified by identifier, falling back to link (PRD FR-1). An item with neither is identified by title and publication date (Edge Cases).
- **Retention**: Feed item records are kept as long as their feed exists. Deleting a feed removes its items and its credentials. The posted messages remain, as with any other message the bot sent.
- **Audit**: The audit log records the event types named in PRD §10 and never records credential values (FR-046).
- **Out-of-scope items from the PRD**: Posting to external feeds, full-article scraping, podcast or media enclosures beyond a link, reading feeds inside the Zulip app and feeds across organizations are excluded (PRD §2, non-goals).
- **Constitution**: The project's constitution file at `.specify/memory/constitution.md` is still the unfilled template, so no project principles were applied at this stage.
