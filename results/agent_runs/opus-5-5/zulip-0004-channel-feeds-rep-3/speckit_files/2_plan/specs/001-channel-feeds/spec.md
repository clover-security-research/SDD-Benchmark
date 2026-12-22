# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Channel Feeds': bring RSS, Atom and JSON Feed updates into Zulip topics without running a script, and give every Zulip view a feed link that can be followed from an external feed reader."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a feed to a channel topic (Priority: P1)

An organization member who is allowed to add feeds pastes the address of an RSS, Atom or JSON Feed, picks a channel and topic, previews what the messages will look like, and saves. The three newest items are posted to the topic right away, and from then on every new item arrives as a message from the organization's Feed Bot, without anyone running a script or holding a bot API key.

**Why this priority**: This is the core "feeds in" value (G1) and replaces the `zulip_rss` script that generates most of the support load. Everything else in the feature builds on a feed existing.

**Independent Test**: As a member, add a public feed address to a channel topic, check the preview, save, and confirm that exactly three messages appear; publish a new item on the source feed and confirm that exactly one new message appears after the next polling interval.

**Acceptance Scenarios**:

1. **Given** a member in the "Who can add feeds" group and a valid public RSS address, **When** they open **⋮ → Add a feed** on a channel, enter the address and click **Preview**, **Then** they see the three newest items rendered as they will appear as messages, and the name and topic default to the feed's title.
2. **Given** a completed preview, **When** they click **Save**, **Then** the three newest items are posted to the chosen topic by the Feed Bot, older items are recorded as already seen, and no older item is ever posted later.
3. **Given** a saved feed with a 15-minute interval, **When** the source publishes two new items, **Then** within one interval (plus scheduling delay) exactly two new messages appear in the topic, in publication order, and no previously posted item is reposted.
4. **Given** an address that returns an HTML login page instead of a feed, **When** the user clicks **Preview**, **Then** the preview shows the HTTP status and the first 2,000 characters of the response body as plain text, and the feed is not saved.
5. **Given** a feed that requires a login, **When** the user chooses *Basic* or *Header token* authentication and enters credentials, **Then** the preview and subsequent fetches succeed, and after saving, the credentials are never shown again to anyone.
6. **Given** a member who is not allowed to post in the chosen channel (for example, an announcement channel limited to administrators), **When** they try to save a feed into it, **Then** the save is refused with an explanation.
7. **Given** a source feed whose item text contains `@**all**`, a user mention, or a user group mention, **When** the item is posted, **Then** the text appears as plain text and nobody is notified.
8. **Given** a source that publishes 25 new items between two fetches, **When** the feed is fetched, **Then** 10 item messages are posted followed by one "and 15 more" message.

---

### User Story 2 - Follow any Zulip view in a feed reader (Priority: P1)

A user opens any view they can read — a channel, a topic, their @-mentions, starred messages, a direct message conversation, or a search — and chooses **⋮ → Copy feed link** from the view menu. They paste the link into Outlook, Feedly or another reader, which then shows the 50 newest messages of that view and keeps updating. The link keeps working through renames, topic moves and changes to the user's profile, and stops only when the user resets their feed links or their account is deactivated.

**Why this priority**: This is the "feeds out" value (G4), requested directly by design partners (Copperleaf Health, Ostara Foundation), and ships in the same beta as feeds in. It is independent of User Story 1.

**Independent Test**: Copy the feed link for the @-mentions view, request it without any Zulip session (as a feed reader would), and confirm a valid Atom document listing the user's 50 newest mentions; rename the channel of a topic link and confirm the topic link still returns the same messages.

**Acceptance Scenarios**:

1. **Given** a logged-in user viewing their @-mentions, **When** they choose **Copy feed link**, **Then** a link of the form `https://<org>/feed/is/mentioned.atom?u=<user id>&sig=<signature>` is copied, and requesting it without a session returns their 50 newest mentions, newest first, each with rendered content, sender name and avatar, timestamp and a link to the message in Zulip.
2. **Given** a feed link ending in `.atom`, **When** the same link is requested with `.json` instead, **Then** an equivalent JSON Feed 1.1 document is returned.
3. **Given** a topic feed link, **When** the channel is renamed, the channel is archived and unarchived, or the user changes their name, email or settings, **Then** the link continues to return a valid feed of that topic.
4. **Given** a topic feed link, **When** the whole topic is moved or renamed, **Then** the link continues to return the topic's messages at their new location (as long as the user can still read them there).
5. **Given** a user who unsubscribes from a public channel whose history is visible to them, **When** their reader requests that channel's feed link, **Then** the feed still returns the channel's messages.
6. **Given** a user who loses access to a private channel (removed, or unsubscribed from a channel they can only read while subscribed), **When** their reader requests that channel's feed link, **Then** the response is a valid feed that contains no messages from that channel — only a single informational item saying the user no longer has access to this view — and never an error and never the channel's content.
7. **Given** two users A and B who both copy the `is/mentioned` or `dm/12-raj` link, **When** each requests their own link, **Then** each sees only their own messages, even when the requests are made seconds apart.
8. **Given** a feed link whose `sig` was altered, whose `u` was changed to another user, or whose path was changed while keeping the signature, **When** it is requested, **Then** the response is 404.
9. **Given** a user who clicks **Reset my feed links** in **Personal settings → Feeds**, **When** any previously copied link is requested, **Then** it returns 404, and newly copied links work.
10. **Given** a deactivated user, **When** any of their feed links is requested, **Then** it returns 404.
11. **Given** a reader that sends `If-None-Match` with the value from the previous response and the feed has not changed, **When** it polls, **Then** it receives "304 Not Modified".

---

### User Story 3 - Channel members maintain feeds (Priority: P2)

Carmen is on call in #infra. A feed added by someone in another team last year is posting duplicates. Without contacting the creator, she opens **#infra → ⋮ → Channel feeds**, sees every feed posting into the channel, pauses the noisy one, updates its address to the new host, and resumes it. The feed continues where it left off and nothing already posted is reposted.

**Why this priority**: G2 ("feeds keep flowing when people change") depends on feeds being maintainable by the people who live with them; it is the direct answer to the "who owns this bot?" tickets.

**Independent Test**: As a channel subscriber who did not create a feed, pause, edit and resume that feed from the channel's feeds panel, and confirm that no previously posted item is reposted after the address change.

**Acceptance Scenarios**:

1. **Given** a channel with two feeds, **When** a subscriber opens **Channel settings → Feeds**, **Then** they see each feed's name, address host, topic, last fetch status, creator and (if applicable) the company-network icon.
2. **Given** a subscriber who is allowed to add feeds and to post in the channel, **When** they pause, edit (name, address, topic, interval, authentication) or delete a feed they did not create, **Then** the change succeeds and is recorded in the organization's audit log with the fields that changed.
3. **Given** a feed whose address is changed to a new host that serves the same items, **When** the feed is next fetched, **Then** none of the items already posted are posted again.
4. **Given** a feed with saved credentials, **When** anyone changes its address to a different site (scheme, host or port) without entering new credentials, **Then** the saved credentials are discarded and are never sent to the new site.
5. **Given** a feed moved to another channel, **When** it is next fetched, **Then** it posts only new items into the new channel, and users who can access only the old channel stop seeing the feed in their lists.
6. **Given** a feed whose creator has since been deactivated, changed role, or unsubscribed from the channel, **When** the polling interval passes, **Then** the feed keeps posting, and the panel still shows the original creator.
7. **Given** a user who is not subscribed to the channel, did not create the feed (or created it but can no longer access the channel) and is not an administrator, **When** they try to edit, pause or delete the feed, **Then** the action is refused.

---

### User Story 4 - Feed health is visible in the channel (Priority: P2)

When a feed stops working, the people in the channel find out from the channel itself, see what the site returned, and the feed stops trying after a week rather than failing silently forever.

**Why this priority**: "The bot stopped posting" is the top `zulip_rss` support cause (71 tickets); visible health is what makes self-service maintenance (User Story 3) possible.

**Independent Test**: Point a feed at an address that returns HTTP 500, let three fetches fail, and confirm a single notice appears in the feed's topic; simulate seven days of failures and confirm the feed is paused and the notice updated.

**Acceptance Scenarios**:

1. **Given** a feed that fails three consecutive fetches, **When** the third failure occurs, **Then** the Feed Bot posts exactly one notice in the feed's topic with the HTTP status (or connection error) and the first 500 characters of the response body, shown as plain text.
2. **Given** a feed that keeps failing, **When** the fourth and later fetches fail, **Then** no further notices are posted.
3. **Given** a feed that has failed continuously for 7 days, **When** the next failure occurs, **Then** the feed is paused and the existing notice is edited to say it has been paused and how to resume it.
4. **Given** a failing feed that recovers, **When** a fetch succeeds, **Then** the failure count resets and a later run of failures produces a new notice.

---

### User Story 5 - Intranet feeds (Priority: P2)

Mikkel, an administrator at a self-hosted organization, adds the Jenkins feed `http://jenkins.corp.northwind.local/rssLatest`. The preview fails because public-internet fetching can't reach that host. Because he is an administrator and the server operator has allowed company-network feeds, the preview offers **This feed is on our company network**. He ticks it, the preview succeeds, and he saves.

**Why this priority**: G3; "can't reach our intranet feed" is the second-largest `zulip_rss` ticket cause (48 tickets). It depends on User Story 1.

**Independent Test**: On a server where the operator has enabled company-network feeds, as an administrator add a feed on a private-network host, mark it as company network, and confirm it fetches; confirm that the same address fails for an unmarked feed and that a non-administrator is never offered the option.

**Acceptance Scenarios**:

1. **Given** an administrator, a server that allows company-network feeds, and a feed address on a private-network host, **When** the preview fails as unreachable, **Then** the preview offers **This feed is on our company network**; after ticking it, the preview and later fetches reach the host.
2. **Given** a member who is not an administrator, **When** they preview or save any feed, **Then** they are never offered the company-network option, and an API request setting it is refused.
3. **Given** a company-network feed, **When** a non-administrator changes its address to a different host, **Then** the company-network mark is removed, the feed is fetched as a public-internet feed from then on, and the change is recorded in the audit log.
4. **Given** a company-network feed, **When** its address is changed only in path or query on the same host, **Then** the mark is kept.
5. **Given** a company-network feed whose address (or a redirect from it) resolves to the server's own loopback interface, a link-local address (including cloud metadata services), or a different host than the one that was marked, **When** it is fetched, **Then** the fetch is refused and reported as a failed fetch.
6. **Given** a server whose operator has not enabled company-network feeds (the default, and always the case on Zulip Cloud), **When** an administrator previews a feed, **Then** the option is not offered and the API refuses to set it.
7. **Given** a marked feed, **When** the feeds panel is shown, **Then** a small building icon appears next to it.

---

### User Story 6 - Web-public channel feeds for anyone (Priority: P3)

Jo's organization has web-public channels. A contributor without a Zulip account copies a feed link for a web-public channel or topic and follows it in their reader.

**Why this priority**: Requested by Ostara Foundation; useful but limited to organizations with web-public channels.

**Independent Test**: In an organization with web-public channels enabled, copy the feed link of a web-public topic, confirm it has no `u`/`sig` parameters, and request it without a session.

**Acceptance Scenarios**:

1. **Given** a web-public channel, **When** a user opens **Copy feed link** on it or one of its topics, **Then** they are offered a link with no `u` or `sig` parameters that returns the channel's or topic's 50 newest messages, as a logged-out visitor would see them.
2. **Given** an unsigned link for a channel that is no longer web-public, or for an organization that has turned off web-public access, **When** it is requested, **Then** the response is 404.
3. **Given** an unsigned link for any view that is not a web-public channel or topic (for example `is/mentioned` or a private channel), **When** it is requested, **Then** the response is 404.

---

### User Story 7 - Organization settings and personal feed links (Priority: P3)

Owners and administrators choose who can add feeds, and can turn feed links off for the organization. Each user can reset their own feed links.

**Why this priority**: Required governance around Stories 1 and 2, but defaults are usable without anyone changing them.

**Independent Test**: Change **Who can add feeds** to administrators only and confirm a member can no longer add or preview a feed; disable feed links and confirm existing links return 404 and **Copy feed link** disappears.

**Acceptance Scenarios**:

1. **Given** the default setting, **When** a member (not a guest) opens **Add a feed**, **Then** they can add a feed; a guest cannot.
2. **Given** **Who can add feeds** set to administrators only, **When** a member tries to add or preview a feed, **Then** the action is refused.
3. **Given** an administrator turns off feed links for the organization, **When** any signed or unsigned feed link of that organization is requested, **Then** it returns 404, and **Copy feed link** is not shown; turning the setting back on restores existing links.

---

### User Story 8 - Export and import feeds as OPML (Priority: P4, GA)

Halden is consolidating three faculty organizations. An administrator exports each organization's feeds as OPML and imports the files into the new organization; feeds are matched to channels by name, and unmatched ones go to a channel chosen during import.

**Why this priority**: Ships at GA, not beta; serves organization consolidation and migration from other feed readers.

**Independent Test**: Export an organization with feeds (some with credentials), import the file into another organization, and confirm feeds are created in channels matched by name, that unmatched feeds go to the selected channel, and that the file contains no credentials.

**Acceptance Scenarios**:

1. **Given** an organization with feeds, **When** an administrator chooses **Channel feeds → Export OPML**, **Then** they download an OPML 2.0 file with, for each feed, its name, address, channel name, topic, interval and authentication type — but no username, password, header value or other secret.
2. **Given** an exported file, **When** an administrator imports it into another organization and chooses a fallback channel, **Then** each feed is created in the channel with the same name if one exists, otherwise in the fallback channel, and the import summary lists which feeds were matched and which used the fallback.
3. **Given** imported feeds that used authentication at the source, **When** the import completes, **Then** those feeds are created paused, marked as needing credentials, and post nothing until someone enters credentials and resumes them.
4. **Given** an OPML file from another feed reader, **When** it is imported, **Then** each feed outline becomes a feed with default settings in the fallback channel (or a matched channel if a channel name is present).
5. **Given** an imported file, **When** it is imported, **Then** no feed is marked as being on the company network, regardless of the file's contents.
6. **Given** a malformed, oversized, or maliciously constructed XML file, **When** it is uploaded, **Then** the import is refused with an error and nothing is created.

---

### Edge Cases

- **Feed with no stable item identifier**: Items without `guid`/`id` are identified by their link; items with neither are identified by a hash of their title and content, so they're not reposted on every fetch.
- **Feed that changes item identifiers**: If a site regenerates identifiers (a common cause of duplicates), items are reposted; the user remedy is to pause/edit (User Story 3). FR-012's 10-item cap bounds the damage per fetch.
- **Feed reordering / backdated items**: New items are determined by "not seen before", not by date; an item first seen with an old date is still posted.
- **Very large feed responses**: Responses over 2 MB are treated as failed fetches with a clear "response too large" status.
- **Slow sites**: Fetches that don't complete within 10 seconds are failed fetches.
- **Redirect loops / long chains**: More than 5 redirects is a failed fetch.
- **Permanent redirect**: The stored address is updated to the final address, except where FR-015 forbids following the redirect; the update is recorded in the audit log.
- **Topic template produces an invalid topic**: `{feed}`/`{author}` values are stripped of control characters and truncated to the organization's maximum topic length; an empty result falls back to the feed name.
- **Item with no title**: The first line of the summary (or the link) is used as the title.
- **Target channel archived**: The feed is paused automatically and shows "channel archived" as its status; unarchiving does not auto-resume it.
- **Target channel deleted / feed's channel becomes inaccessible to the Feed Bot**: The feed is paused with a status explaining why.
- **Private target channel**: Feed Bot is subscribed when the feed is saved or moved into it; if Feed Bot is later unsubscribed, the feed is paused with a status explaining why.
- **Credentials key not configured on the server**: Authentication options are disabled with an explanation; feeds without authentication still work. If the key changes so existing secrets can't be decrypted, affected feeds fail with "credentials unreadable — re-enter credentials" and nothing is sent.
- **Feed-link view references a deleted channel or user**: The link returns a valid empty feed with an informational item, not an error (same as loss of access).
- **Message moved out of a viewed topic or channel**: It disappears from that view's feed; message deletions and edits are reflected within the refresh window (SC-007).
- **Message history protected in private channels**: A user's feed for a private channel includes only messages that user could read in the app (e.g., not messages from before they joined, where history is protected).
- **Search feed links**: A search link returns what that search returns for that user at request time.
- **Feature switched off server-wide**: Feeds stop being fetched (and are not lost), feed management UI is hidden, and feed links return 404; switching back on resumes everything.
- **Preview abuse**: Preview requests are rate-limited per user so that the server can't be used as a general-purpose fetcher or port scanner.
- **Guest in a channel**: Guests can't add feeds by default and therefore can't maintain them (FR-021); they can still use feed links for views they can read.
- **Feed added to a channel the creator can see but not post in**: Refused (FR-005).

## Requirements *(mandatory)*

### Functional Requirements

#### Adding feeds

- **FR-001**: System MUST accept feeds in RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1 formats, and identify each item by its `guid`/`id`, falling back to its link, and then to a hash of its title and content.
- **FR-002**: Users MUST be able to set, for each feed: a name (default: the feed's title), an address (`http` or `https` only), a channel, a topic (default: the feed's title; may contain `{feed}` and `{author}` placeholders), a polling interval (5, 15, 30 or 60 minutes; default 15), and authentication (none, Basic with username and password, or Header token with header name and value).
- **FR-003**: System MUST let users add feeds from a channel's menu (**⋮ → Add a feed**) and from **Organization settings → Channel feeds → Add feed**, and MUST let only users in the organization's **Who can add feeds** group (default: members, never including "everyone"/guests by default) add or preview feeds.
- **FR-004**: **Preview** MUST fetch the address immediately with the entered settings, using exactly the same fetching rules as scheduled fetches, and show the three newest items rendered as they will appear. When the response can't be parsed as a feed, the preview MUST show the HTTP status and the first 2,000 characters of the response body as plain (never rendered) text.
- **FR-005**: The channel picker MUST list only channels the user can post in; saving or moving a feed into a channel MUST be refused if the user saving it is not permitted to post messages in that channel. Feed Bot posting MUST NOT be a way to post into a channel one couldn't post into oneself.
- **FR-006**: If the chosen channel is private, the Feed Bot MUST be subscribed to it when the feed is saved or moved into it.
- **FR-007**: On save, only the three newest items MUST be posted; all other current items MUST be recorded as seen and never posted.

#### Running feeds

- **FR-008**: Each active feed MUST be fetched once per its interval, sending the previous response's validators (`If-None-Match`, `If-Modified-Since`) so unchanged feeds cost little. A "not modified" response is a successful fetch.
- **FR-009**: Fetches MUST time out after 10 seconds, MUST stop reading after 2 MB, and MUST follow at most 5 redirects. On a permanent redirect (301/308), the stored address MUST be updated to the new location, subject to FR-015 and FR-027.
- **FR-010**: Each new item MUST be posted as one message by the Feed Bot: a bold linked title, an italic line with author and date (UTC), then the summary converted to Zulip Markdown and truncated at 1,000 characters (see Appendix B of the PRD).
- **FR-011**: Content taken from a feed (title, author, summary, topic placeholders) MUST NOT trigger user, user group, channel-wide or topic-wide mentions, MUST NOT produce widgets or slash-command effects, and MUST NOT inject raw HTML; it is displayed, but neutralized.
- **FR-012**: At most 10 item messages MUST be posted per feed per fetch; if there are more new items, one additional message MUST say "and N more" (with a link to the feed's site where available). All of them MUST be recorded as seen.
- **FR-013**: After 3 consecutive failed fetches, the Feed Bot MUST post exactly one notice in the feed's topic with the HTTP status (or connection error) and the first 500 characters of the response body as plain text. After 7 days of continuous failure, the feed MUST be paused and the same notice edited to say so. A successful fetch MUST reset the failure count.
- **FR-014**: A feed MUST keep running when its creator is deactivated, changes role, or unsubscribes from the channel; posts MUST NOT depend on any person's account. The creator MUST remain displayed on the feed.

#### Outbound fetching safety

- **FR-015**: Feeds not marked as on the company network MUST be fetched with the server's standard outbound-request protections, which only reach public internet addresses (unless the operator has configured exceptions for all outbound requests); every redirect hop is subject to the same protections.
- **FR-016**: Credentials MUST be decrypted only immediately before the fetch that uses them, and MUST be sent only to the origin (scheme, host, port) of the feed's configured address — never forwarded across a redirect to a different origin. Header-token header names MUST be restricted to ordinary request header names (not `Host`, `Cookie`, `Content-Length`, `Transfer-Encoding`, `Connection`, or any `Proxy-*` header).
- **FR-017**: Preview requests MUST be rate-limited per user.

#### Maintaining feeds

- **FR-018**: Users who can access a channel MUST be able to list the feeds posting into it (**Channel settings → Feeds** and the API), seeing each feed's name, address host, topic, interval, paused state, last fetch status, authentication type, company-network mark and creator. Users who cannot access a channel MUST NOT learn anything about its feeds, including via real-time events.
- **FR-019**: Full feed addresses (which may embed personal tokens) MUST be shown only to users who can maintain the feed (FR-021); others see only the host.
- **FR-020**: Users who can maintain a feed MUST be able to change its name, address, channel, topic, interval, authentication and paused state; the edit form and API MUST accept the same fields as adding a feed.
- **FR-021**: A feed MUST be maintainable (edit, pause, resume, delete) by: organization owners and administrators; its creator, while the creator can still access the feed's channel and is allowed to post in it; and any subscriber of the feed's channel who is in the **Who can add feeds** group and allowed to post in the channel. Moving a feed to another channel additionally requires FR-005 for the target channel.
- **FR-022**: Editing a feed MUST preserve its identity: its history of seen items, settings and creator stay with it, so changing the address or channel MUST NOT repost items already seen.
- **FR-023**: Changing a feed's address to a different origin MUST discard its stored credentials unless new credentials are entered in the same edit.
- **FR-024**: Feed credentials (Basic username and password, Header token value) MUST be write-only: once saved, no screen, API response, event, export or audit log entry may include them. Only the authentication type and, for Header token, the header name are shown. To change credentials, users enter new ones.
- **FR-025**: When the server's credentials encryption key is not configured, adding or editing a feed to use authentication MUST be refused with an explanation.
- **FR-026**: Creation, edits (with the names of changed fields, never values of secrets), deletion, company-network mark changes, automatic address updates from redirects, and automatic pausing MUST be recorded in the organization's audit log.

#### Company-network feeds

- **FR-027**: Organization owners and administrators MUST be able to mark a feed as **On our company network** (from the preview, the edit form, or the API), but only when the server operator has enabled company-network feeds; this is off by default and is never enabled on Zulip Cloud. Marked feeds are fetched from the server's own network so they reach hosts the server can reach, except that such fetches MUST NOT connect to loopback addresses, link-local addresses (including cloud metadata services), or the server's own internal services, checked against the actual address connected to; and MUST NOT follow redirects to a different host.
- **FR-028**: A non-administrator changing the host of a marked feed MUST remove the mark; changes to path or query on the same host keep it.
- **FR-029**: Marked feeds MUST show a small building icon in the feeds panel.

#### Feed links

- **FR-030**: The view menu of every view — channel, topic, @-mentions, starred, direct message conversation or group direct message conversation, search — MUST offer **Copy feed link**, only for views the user can currently open, and only when feed links are enabled for the organization.
- **FR-031**: Feed links MUST have the form `https://<org>/feed/<narrow path>.atom?u=<user id>&sig=<signature>`, where `<narrow path>` is the path after `#narrow/` in the view's URL and the signature is a keyed hash of the user ID and narrow path using a secret unique to the user that never leaves the server. `.json` instead of `.atom` MUST return JSON Feed 1.1. Topic links MUST identify the topic so that they follow the topic when it is moved or renamed.
- **FR-032**: Feed links MUST be served without a Zulip login session. A request with `u`/`sig` MUST be verified in constant time; an unknown user, deactivated user, deactivated organization, wrong signature, or organization with feed links turned off MUST return 404.
- **FR-033**: On every request, the server MUST determine what the user can currently read in the view using the same access rules as the app (channel access, protected history, guest restrictions, direct message participation), and MUST return only those messages. Cached content MUST never be served to a reader who isn't allowed to see it, and personal views (mentions, starred, direct messages, searches) MUST never be shared between users.
- **FR-034**: Signed links MUST keep returning a valid feed (never an error) through channel renames, topic moves and renames, archiving and unarchiving, and changes to the user's subscriptions, name, email and settings. When the user can no longer read a view, the link MUST return a valid feed with one informational item explaining that access was lost, and no messages from the view.
- **FR-035**: A user's links MUST stop working only when they click **Reset my feed links** (**Personal settings → Feeds**), when their account or organization is deactivated, or when feed links are turned off for the organization.
- **FR-036**: A feed MUST contain the 50 newest messages in the view that the reader can read, newest first, each with rendered message content, sender name and avatar, timestamp and a link to the message in Zulip, presented no more revealingly than the app would show that reader (e.g., respecting email address visibility). Edited messages MUST show their current content; deleted messages MUST be removed.
- **FR-037**: For web-public channels and topics, **Copy feed link** MUST offer a link without `u` and `sig` that anyone can use; it MUST return 404 unless the organization allows web-public access and the channel is currently web-public, and MUST show only what a logged-out visitor would see.
- **FR-038**: Feed responses MUST carry a validator so readers sending `If-None-Match` for unchanged content receive 304, and identical feeds requested by many readers MUST be produced at most once per 5 minutes.
- **FR-039**: Organization owners and administrators MUST be able to turn feed links off for the organization (default: on).

#### Export and import (GA)

- **FR-040**: Owners and administrators MUST be able to download the organization's feeds as an OPML 2.0 file containing, per feed, its name, address, channel name, topic, interval and authentication type, and no credential values.
- **FR-041**: Owners and administrators MUST be able to upload an OPML file (Zulip's or any feed reader's); feeds MUST be matched to channels by name, with unmatched entries going to a channel chosen at import time. Imported feeds that need credentials MUST be created paused. Imported feeds MUST never be marked as company-network. Imports MUST be bounded in file size and number of feeds and MUST reject unsafe XML constructs.

#### Configuration

- **FR-042**: The server operator MUST be able to turn Channel Feeds (feeds in and feed links) off server-wide (default: on), to enable company-network feeds (default: off), and to configure the credentials encryption key (generated at installation).

### Key Entities

- **Channel feed**: An external feed belonging to one organization that posts into one channel topic. Attributes: name, address, channel, topic template, interval, authentication type plus encrypted credentials, company-network mark, paused state, creator (for display), creation date, and fetch state (validators, last fetch time and status, consecutive failures, time of first failure, health notice reference).
- **Seen feed item**: A record that a given item (by identifier) of a feed has been seen, with the message it was posted as (if any) and when it was seen. Unique per feed and item; it is what prevents reposting across edits.
- **Feed link secret**: A per-user random secret used to sign that user's feed links; regenerated by **Reset my feed links**.
- **Organization settings**: **Who can add feeds** (group setting, default members, cannot be "everyone") and **Feed links enabled** (default on).
- **Feed Bot**: A system bot that is the sender of all feed messages and health notices in every organization.
- **Audit log entries**: Feed created, updated (changed field names), deleted, company-network mark changed, address updated by redirect, auto-paused, and user feed links reset.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can add a working feed (paste address, preview, save) in under 1 minute, with no software installed outside Zulip.
- **SC-002**: New feed items appear in the topic within the feed's interval plus 2 minutes in 99% of fetches, and an item already posted is never reposted by an edit, move, or address change.
- **SC-003**: A feed keeps posting with zero intervention after its creator is deactivated or leaves the channel.
- **SC-004**: 100% of feed failures persisting across 3 fetches are visible in the feed's topic without needing an administrator or logs.
- **SC-005**: In security testing, no credential value appears in any screen, API response, event, export or audit log; no feed link returns a message the requesting user couldn't read in the app at that moment; and no non-administrator can make the server fetch a private-network or loopback address.
- **SC-006**: A channel feed link followed by 500 readers polling every minute causes the feed to be produced at most once per 5 minutes, and an organization with 500 feeds at the 5-minute interval adds no user-noticeable slowdown to the app.
- **SC-007**: Message edits and deletions appear in feed links within 5 minutes; loss of access takes effect on the very next request.
- **SC-008**: Feed links survive channel renames, topic moves and renames, archive/unarchive, and profile changes with zero reader errors in testing.
- **SC-009**: Business outcomes at GA + 90 days: 25% of Standard/Plus organizations have at least one active feed; `zulip_rss` support tickets are down 70%; more than 90% of feed-link requests are answered without regenerating the feed.

## Assumptions

Decisions made where the PRD was silent, ambiguous, or in tension with its own goals (no stakeholder was available to ask):

- **Feed-link access is checked on every request (resolves FR-19 vs. G5/privacy).** The PRD says channel/topic feeds are "the same for every reader" and keep working after subscription changes, and that the cache is keyed only on narrow path and format. Taken literally, a user removed from a private channel (or one who never had access but obtained a signed link) would keep reading it, and a cached `is/mentioned` or `dm/…` feed of one user would be served to another. We keep the "links don't break" intent by returning a valid feed with an informational item when access is lost (FR-034), but never content the user can't read now (FR-033). In the PRD's own example, Raj unsubscribing from #ward-7 keeps an error-free Outlook folder; if #ward-7 is private, it stops receiving new messages.
- **The signing secret never leaves the server**; links are generated by the server for views the user can open. Signatures alone never grant access (FR-033 still applies).
- **Topic links follow moved topics** using the topic's message anchor, as current Zulip topic URLs do; channel links are resolved by channel ID so renames don't matter.
- **Channel posting permissions apply to feeds (FR-005, FR-021).** The PRD lets anyone in the picker's visible channels add feeds, and any subscriber maintain them; since Feed Bot posts bypass the channel's "who can post" setting, we require the person saving/moving a feed to be allowed to post there.
- **Maintainers must also be allowed to add feeds (FR-021).** "Any subscriber" would include guests and users the organization deliberately excluded from adding feeds; we require **Who can add feeds** membership in addition to subscription. The creator keeps maintenance rights only while they can still access and post in the channel.
- **Changing a credentialed feed's site discards its credentials (FR-023)** and credentials are never forwarded to another origin (FR-016); otherwise a channel member could redirect another person's password to a site they control, violating G5.
- **G5 vs. FR-22 (export).** G5 says credentials appear in no export; FR-22 says the export contains "authentication". We export only the authentication type; imported credentialed feeds are paused until credentials are re-entered. The username is also treated as a write-only credential, per G5's wording.
- **Company-network feeds require operator opt-in and keep core protections (FR-027, FR-028).** Bypassing the server's outbound protections lets an organization administrator reach the server's own network, and the preview and health notice display response bodies. On a multi-organization server (including Zulip Cloud) an organization administrator is not trusted with the operator's network, and loopback/metadata addresses expose the server's own internal services and cloud credentials. So: off by default and never on Zulip Cloud; loopback, link-local and internal-service addresses always blocked; no cross-host redirects; and a non-administrator changing the host removes the mark. This modifies flow 4.2 for intranet feeds: if Carmen moves a company-network feed to a new host, an administrator must re-mark it.
- **Full feed addresses are shown only to those who can maintain the feed (FR-019)**, because tools like GitLab embed personal tokens in feed addresses; others see the host, as in the PRD's panel. Help-center docs will recommend Header-token authentication over token-bearing addresses where the site supports it.
- **Feed content is neutralized for mentions and widgets (FR-011)**, since an external feed could otherwise notify a whole organization.
- **Organization-level switch for feed links (FR-039) is added.** Signed feed links are long-lived bearer links that let content (including direct messages) be read outside the organization's login requirements (SSO, two-factor); organizations with compliance needs must be able to turn them off. Default on, matching the PRD.
- **Per-user preview rate limit (FR-017)** and bounded OPML imports (FR-041) are added to prevent abuse; exact limits are set in planning.
- **Server-wide switch covers both halves** of the feature (feeds in and feed links).
- **Feed-link content refresh (SC-007):** edits and deletions may take up to the 5-minute cache window to appear; access changes are immediate because access is checked before any cached content is served.
- **No per-organization cap on the number of feeds** in this release; load is bounded by intervals, size/time limits and the 10-message cap.
- **Open questions from the PRD are out of scope for this specification:** `{category}` topic placeholder (deferred to GA planning), digest mode (FR-012 is the beta behavior), reactions in JSON Feed (not included), and **Copy feed link** on mobile (web app only in this release).
- **Plans:** available on Zulip Cloud Standard and Plus and all self-hosted plans; Zulip Cloud Free organizations don't see the feature.
- **Phasing:** User Stories 1–7 ship in beta (2027-03-29); User Story 8 (OPML) ships at GA (2027-06-07). The help center's RSS integration page links to a "Replace this bot with a channel feed" helper for organizations with an active `zulip_rss` bot; its exact behavior is a planning detail.
- **Non-goals (from the PRD):** posting to external feeds, full-article scraping, media enclosures beyond a link, an in-app reader UI, and cross-organization feeds.
- **Dependencies:** the existing channel access and message visibility rules, web-public/spectator access, the system-bot infrastructure, the server's outbound-request protections, the audit log, and the real-time event system.
