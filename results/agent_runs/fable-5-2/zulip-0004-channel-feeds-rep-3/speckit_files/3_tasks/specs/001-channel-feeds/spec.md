# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Channel Feeds: bring the web's updates into your topics (RSS, Atom and JSON Feed addresses polled by the server and posted as messages by an organization-owned Feed Bot), and take any Zulip view with you to your feed reader (a signed feed link for every view a user can open, plus open links for web-public channels). Includes feed credentials, company-network feeds, channel-level feed maintenance, OPML export/import, and server and organization settings." (Full PRD supplied with the `/speckit-specify` invocation; PRD requirement numbers are cited below as "PRD FR-n".)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a feed to a channel topic (Priority: P1)

A user who is allowed to add feeds opens a channel's menu (or the organization's Channel feeds settings), pastes a feed address, picks a channel and topic, previews the three newest items exactly as they will appear, and saves. The three newest items are posted by the Feed Bot; from then on only new items arrive, on the chosen interval, with no script, cron job or bot key to maintain.

**Why this priority**: This is the core "feeds in" value (PRD G1) and replaces the externally run RSS script that generates most support tickets. Everything else about incoming feeds builds on it.

**Independent Test**: With a test feed address, add a feed to a channel, confirm the preview, save, and verify that exactly three messages appear and that a newly published item appears within one polling interval.

**Acceptance Scenarios**:

1. **Given** a user who is allowed to add feeds and may post in channel #announcements, **When** they paste a valid RSS, Atom or JSON Feed address and click Preview, **Then** the three newest items are shown rendered as they will appear as messages, and the name and topic fields default to the feed's title.
2. **Given** a successful preview, **When** the user saves, **Then** the three newest items are posted to the chosen topic by the Feed Bot, all older items are remembered as already seen, and they are never posted later.
3. **Given** a saved feed with a 15-minute interval, **When** the source publishes a new item, **Then** one message for that item appears in the topic within one interval, formatted with a bold linked title, an author and date line, and the summary truncated at 1,000 characters.
4. **Given** an address that does not return a feed (for example a login page), **When** the user clicks Preview, **Then** the preview shows the response status and the first 2,000 characters of what the site returned, displayed as inert plain text, and Save is not offered until a preview succeeds.
5. **Given** a user who is not allowed to add feeds, **When** they open a channel's menu, **Then** "Add a feed" is not offered, and a direct request to add or preview a feed is refused.
6. **Given** a channel in which the user is not permitted to post (for example an announcement channel restricted to administrators), **When** they try to add a feed posting into it, **Then** the request is refused, even though the channel is visible to them.
7. **Given** a private channel the user is subscribed to, **When** they save a feed posting into it, **Then** the Feed Bot gains the ability to post there and nobody else gains access to the channel as a result.

---

### User Story 2 - Follow any view in a feed reader (Priority: P1)

A user opens any view they can see in Zulip — a channel, a topic, their @-mentions, starred messages, a direct message conversation, a search — chooses "Copy feed link" from the view menu and pastes the link into a feed reader such as Outlook or Feedly. The reader shows the 50 newest messages of that view and keeps working over time without the user having to sign in.

**Why this priority**: This is the core "feeds out" value (PRD G4) and ships together with incoming feeds in beta. It is independently valuable to organizations that never add an incoming feed.

**Independent Test**: Copy the feed link for a topic and for the @-mentions view, fetch each without any login session, and verify that the content matches what the same user sees in the app; then change the user's access and verify that the feed content changes accordingly without the reader seeing an error.

**Acceptance Scenarios**:

1. **Given** a user viewing their @-mentions, **When** they choose Copy feed link and fetch the link with no login session, **Then** they receive a valid feed with the 50 newest messages in that view, newest first, each with rendered content, sender name and avatar, timestamp and a link back to the message.
2. **Given** a feed link, **When** `.json` is used in place of `.atom`, **Then** the same content is returned as JSON Feed.
3. **Given** a feed link for a topic, **When** a message in it is edited or deleted, **Then** the edit is reflected and the deleted message disappears from the feed within 5 minutes.
4. **Given** a user with a feed link for a topic in a public channel, **When** they unsubscribe from the channel, **Then** the link keeps returning the topic's messages, because they can still read that channel in Zulip.
5. **Given** a user with a feed link for a private channel, **When** they are removed from that channel, **Then** the next request returns a valid, successful feed containing none of the channel's messages (and a single notice item explaining that the view is no longer available to them), and the reader sees no error.
6. **Given** two users with feed links for their own @-mentions, **When** both fetch their links repeatedly, **Then** neither ever receives the other's messages.
7. **Given** a valid feed link for one view, **When** anyone alters the view path, the user identifier or the signature, **Then** the request fails in the same way as a request for a link that never existed.
8. **Given** a user who clicks "Reset my feed links", **When** any of their previously copied links is fetched, **Then** it no longer works; newly copied links work.
9. **Given** a deactivated user or a deactivated organization, **When** one of that user's feed links is fetched, **Then** it does not work.
10. **Given** a channel that is renamed, archived or unarchived, or a user whose name, email or settings change, **When** an existing feed link is fetched, **Then** it continues to return a valid feed.

---

### User Story 3 - Fix a noisy or broken feed without finding its creator (Priority: P2)

A person on call in a channel sees a feed posting duplicates. They open the channel's feeds panel, see every feed posting into the channel, pause the offending one, correct its address or topic, and resume it. The feed continues where it left off and nothing is reposted.

**Why this priority**: Feeds that only their creator can fix are the "who owns this bot?" problem again (PRD G2, FR-11–14). It depends on Story 1.

**Independent Test**: As a channel subscriber who did not create a feed, pause it, change its topic and address, resume it, and verify that no previously posted item is posted again.

**Acceptance Scenarios**:

1. **Given** a feed posting into #infra, **When** any subscriber of #infra who may post there opens the channel's feeds panel, **Then** they see the feed's name, address host, topic, last fetch status and creator, and can pause, resume, rename it, change its topic or interval, or delete it.
2. **Given** a paused feed, **When** it is resumed after its address is changed to a new host serving the same items, **Then** items already posted are not posted again.
3. **Given** a subscriber who is not allowed to add feeds in this organization, **When** they try to change a feed's address, channel or authentication, **Then** the change is refused, while pausing, resuming and deleting remain available.
4. **Given** a feed with saved credentials, **When** someone changes its address to a different site, **Then** the saved credentials are discarded and are never sent to the new site; the editor must enter credentials for the new site if it needs them.
5. **Given** a feed, **When** someone moves it to another channel, **Then** the move succeeds only if that person could have added a feed to the destination channel, and no already-posted items are reposted there.
6. **Given** a user who is neither an administrator nor currently able to access the feed's channel (including the feed's creator after being removed from a private channel), **When** they try to view or change the feed, **Then** they cannot.
7. **Given** a guest subscribed to the channel, **When** they open the feeds panel, **Then** they can see the feeds but cannot change them.

---

### User Story 4 - Feeds keep flowing and report their own health (Priority: P2)

A feed belongs to the organization, not to the person who set it up. It keeps running when that person changes role, leaves the channel or leaves the company. When a feed starts failing, the channel is told once, in the feed's topic, and a feed that stays broken for a week pauses itself.

**Why this priority**: "The bot stopped posting" is the top support cause (PRD G2, FR-9, FR-10). It depends on Story 1.

**Independent Test**: Deactivate a feed's creator and verify new items keep arriving; make the source fail and verify one notice after three failures and an automatic pause after seven days.

**Acceptance Scenarios**:

1. **Given** a running feed, **When** its creator is deactivated, changes role or unsubscribes from the channel, **Then** the feed keeps posting and still shows the creator for reference.
2. **Given** a running feed, **When** three consecutive fetches fail, **Then** the Feed Bot posts exactly one notice in the feed's topic stating the kind of failure (response status or connection error category) and how to fix or pause the feed.
3. **Given** a feed that has failed continuously for 7 days, **When** the next fetch fails, **Then** the feed is paused and the notice is updated to say so.
4. **Given** a failing feed, **When** a fetch succeeds again, **Then** the failure count resets and posting resumes without duplicates.
5. **Given** a fetch that finds 25 new items, **When** it is processed, **Then** 10 item messages and one "and 15 more" message are posted.
6. **Given** a source that permanently redirects to a new address, **When** the feed is fetched, **Then** the stored address is updated to the new location, subject to the credential and company-network rules below.

---

### User Story 5 - Private feeds with write-only credentials (Priority: P2)

A user adds a feed that needs a login by choosing Basic (username and password) or Header token (header name and value). Once saved, the username, password and token are never shown again to anyone — not the person who entered them, not administrators, not in exports, notices or logs — and are only ever sent to the site they were entered for.

**Why this priority**: Many valuable feeds (issue trackers, CI, wikis) require a login, and mishandled credentials would be a serious breach of trust (PRD G5).

**Independent Test**: Add a feed with Basic credentials, then inspect every place feed data appears (panel, edit form, API responses, change notifications, audit records, exports, failure notices) and confirm the credentials appear nowhere; point the source at a redirect to another host and confirm that host receives no credentials.

**Acceptance Scenarios**:

1. **Given** a feed saved with credentials, **When** anyone opens its edit form or retrieves it by any means, **Then** only the authentication type and the fact that credentials are set are shown; replacing them requires entering new ones.
2. **Given** a feed with saved credentials, **When** the source redirects to a different site, or the stored address changes to a different site by any means (edit, permanent redirect, import), **Then** the credentials are not sent to the other site.
3. **Given** a server on which no credentials key has been configured, **When** a user tries to save a feed with authentication, **Then** the save is refused with an explanation, and feeds without authentication still work.
4. **Given** a Header token feed, **When** the user enters a header name that would interfere with how the request is routed or secured, or that contains line breaks, **Then** it is rejected.
5. **Given** an address with a username and password embedded in it, **When** the user tries to save it, **Then** it is rejected with guidance to use the Authentication section instead.

---

### User Story 6 - Feeds from the company network (Priority: P3)

On a self-hosted server whose operator has enabled it, an organization administrator adding an intranet feed (for example a Jenkins or Confluence feed) sees the preview fail, ticks "This feed is on our company network", and the preview succeeds. The feed is shown with a building icon in feeds panels.

**Why this priority**: Unreachable intranet feeds are the second largest support cause (PRD G3), but this capability lets the server make requests into a private network on a user's behalf, so it needs the tightest controls and is only relevant to self-hosted installations.

**Independent Test**: With the operator setting enabled, mark a feed as company-network as an administrator and verify it is fetched; verify that the same request by a non-administrator, on a server where the operator has not enabled it, or to an address outside the operator's permitted scope, is refused.

**Acceptance Scenarios**:

1. **Given** a server whose operator has enabled company-network feeds, **When** an administrator's preview of an intranet address fails, **Then** the preview offers "This feed is on our company network"; ticking it and previewing again succeeds.
2. **Given** a non-administrator, **When** they preview, add or edit a feed with the company-network mark set (in the UI or through the API), **Then** the request is refused and no request is made to the address.
3. **Given** a company-network feed, **When** a non-administrator who could otherwise maintain it tries to change its address or authentication, **Then** the change is refused; they can still pause, resume, retopic or delete it.
4. **Given** a feed that is not marked company-network, **When** its address, or any redirect from it, leads to a non-public address, **Then** the fetch fails and nothing from the response is disclosed.
5. **Given** a server where the operator has not enabled company-network feeds (including every multi-tenant hosted service such as Zulip Cloud), **When** anyone, including an organization owner, tries to mark a feed, **Then** the option is not offered and the API refuses it.
6. **Given** a company-network feed, **When** its address or a redirect leads to the Zulip server itself, to a loopback or link-local address (such as a cloud metadata service), or outside the scope the operator permitted, **Then** the fetch fails.
7. **Given** a company-network feed that fails, **When** the health notice is posted, **Then** it contains no part of the response received from the internal site.

---

### User Story 7 - Open feeds for web-public channels (Priority: P3)

For a web-public channel or topic, "Copy feed link" also offers a link with no personal signature that anyone on the internet can use, replacing today's scraping.

**Why this priority**: Serves open communities (PRD FR-21); it builds on Story 2 and reuses the existing web-public access rules.

**Independent Test**: Fetch the open link for a web-public topic with no session and confirm content; make the channel non-web-public and confirm the link stops returning its messages on the next request.

**Acceptance Scenarios**:

1. **Given** a web-public channel in an organization that allows web-public access, **When** anyone fetches its open feed link, **Then** they receive the 50 newest messages exactly as a logged-out visitor could see them on the web.
2. **Given** a channel that is not web-public, **When** an unsigned link for it is fetched, **Then** the response is indistinguishable from that for a channel that does not exist.
3. **Given** a channel that stops being web-public, **When** its open link is next fetched, **Then** none of its messages are returned, including any copy prepared for earlier requests.
4. **Given** a non-web-public view (mentions, starred, direct messages, search, non-public channels), **When** the user opens Copy feed link, **Then** no open link is offered.

---

### User Story 8 - Control who can add feeds and whether the feature is on (Priority: P3)

Organization owners and administrators choose who can add feeds ("Who can add feeds", default: Members) and can edit, pause or delete any feed from Organization settings → Channel feeds. An instance operator can turn Channel Feeds off for the whole server and controls the credentials key and the company-network capability.

**Why this priority**: Governance controls are required for rollout but are not the user-facing value.

**Independent Test**: Restrict "Who can add feeds" to administrators and verify members can no longer add feeds or change feed addresses; turn the server setting off and verify no feeds are fetched or served.

**Acceptance Scenarios**:

1. **Given** "Who can add feeds" set to administrators only, **When** a member tries to add or preview a feed, or to change an existing feed's address, channel or authentication, **Then** it is refused.
2. **Given** an administrator in Organization settings → Channel feeds, **When** they view the list, **Then** they see every feed in the organization and can pause or delete any of them.
3. **Given** the server-wide setting turned off, **When** time passes, **Then** no feeds are fetched, feed management is unavailable, and feed links are not served.
4. **Given** any feed being created, edited (with the names of the changed fields), deleted, having its company-network mark changed, or a user resetting their feed links, **When** the action completes, **Then** an audit record exists that names the actor and contains no credential, no feed-link secret and no feed address beyond its host.

---

### User Story 9 - Move feeds between organizations with OPML (Priority: P4)

An owner or administrator downloads the organization's feeds as an OPML file and uploads it (or any feed reader's OPML file) into another organization, with feeds matched to channels by name and unmatched entries sent to a channel chosen at import time.

**Why this priority**: Planned for GA rather than beta (PRD §9); useful mainly for consolidations.

**Independent Test**: Export from one organization, import into another, and verify feeds are recreated against same-named channels; verify the file contains no secrets and that feeds needing credentials arrive paused awaiting them.

**Acceptance Scenarios**:

1. **Given** an organization with feeds, **When** an administrator exports, **Then** the file lists each feed's name, address, channel name, topic, interval and authentication type, and contains no username, password or token.
2. **Given** an exported file, **When** an administrator of another organization imports it, **Then** each feed is created in the channel of the same name, entries with no matching channel go to the channel chosen at import, and feeds that need credentials are created paused and flagged "needs credentials".
3. **Given** an OPML file from a third-party feed reader, **When** it is imported, **Then** its feeds are created with default topic and interval in the chosen channel.
4. **Given** an import, **When** it creates feeds, **Then** every rule that applies to adding a feed by hand applies to each entry (including the importer's permission to post in each target channel), and no entry is ever created with the company-network mark.
5. **Given** a malformed, oversized or maliciously constructed file, **When** it is uploaded, **Then** it is rejected with a clear error and without harming the server or revealing server-side information.

---

### User Story 10 - Replace the RSS script bot (Priority: P4)

From the help center's RSS integration page, an administrator of an organization with an active RSS-script bot follows a "Replace this bot with a channel feed" link that opens the Add feed form pre-filled with the channel and topic that bot posts to, so they only need to paste the feed address.

**Why this priority**: A migration convenience; the feature is fully usable without it.

**Independent Test**: In an organization with a bot that recently posted via the RSS integration, follow the link and verify the form opens pre-filled with that bot's channel and topic.

**Acceptance Scenarios**:

1. **Given** an organization with an RSS-script bot that posted in the last 30 days, **When** a user who may add feeds follows the link, **Then** the Add feed form opens with that bot's most recent channel and topic pre-filled.
2. **Given** a feed saved through this flow, **When** saving completes, **Then** the user is offered (not forced) to deactivate the old bot, and only if they are permitted to manage that bot.

---

### Edge Cases

- **Feed content that tries to notify people**: an item whose title or summary contains user, group or wildcard mention syntax must be posted so that nobody is mentioned or notified by it.
- **Feed content that tries to break formatting**: titles and summaries containing Markdown link syntax, code fences or HTML must not change the structure of the message, hide the real link target, or produce active content; item links other than `http`/`https` are not made clickable.
- **Items with no identifier and no link**: identified by a stable fingerprint of title and date so they are not reposted on every fetch.
- **Source rewrites identifiers of old items**: bounded by the 10-messages-per-fetch rule; the rest are summarised, not posted.
- **Oversized or slow responses**: a response larger than 2 MB (after decompression) or slower than 10 seconds counts as a failed fetch; nothing is posted from it.
- **Hostile feed documents**: deeply nested or entity-expanding documents, and documents referencing external or local resources, must not exhaust server resources or cause the server to read local files or contact other hosts.
- **Topic templates**: `{author}` missing from an item falls back to the feed name; the resulting topic is trimmed to the organization's topic length limit and must be a topic the channel accepts.
- **Feed's channel is archived or deleted**: the feed is paused (archived) or removed (deleted); unarchiving does not silently resume it.
- **Posting into the channel becomes impossible** (for example the Feed Bot is removed from a private channel): counts as a failure for health purposes, with no notice posted elsewhere.
- **Same address added twice to one channel and topic**: allowed, with a warning in the form.
- **Organization reaches its feed limit**: adding or importing further feeds is refused with a clear message.
- **Topic renamed or moved after a feed link was copied**: the link keeps returning a valid feed of whatever messages currently match the original view and that the user may see; it never returns an error and never follows messages into a place the user cannot access.
- **Search feed links**: return only messages the user could find with the same search in the app at the time of the request.
- **Private channels with protected history**: a channel feed link shows a user only the messages that user can see in the app.
- **Guests and limited user visibility**: feed links show guests only what they can see in the app, including which senders' details they may see.
- **Feed link requested with a stale validator**: readers that already hold the current version receive "not modified" only after passing the same access checks as a full request.
- **High-volume polling or guessing**: excessive requests to feed links, previews or imports are rate limited without affecting other users.
- **Server credentials key lost or rotated**: affected feeds fail with a "credentials need to be re-entered" status rather than sending anything.

## Requirements *(mandatory)*

### Functional Requirements

#### Adding feeds

- **FR-001**: The system MUST accept feeds in RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1, identifying items by their `guid`/`id`, falling back to the item link. (PRD FR-1)
- **FR-002**: A feed MUST have a name (default: the feed's title), an address (`http` or `https` only, with no embedded username or password), a channel, a topic (default: the feed's title; may contain `{feed}` and `{author}`), a polling interval of 5, 15, 30 or 60 minutes (default 15) and an authentication type of none, Basic or Header token. (PRD FR-2)
- **FR-003**: Only users in the organization's "Who can add feeds" setting MUST be able to add or preview feeds. The setting defaults to Members and cannot include guests or anonymous users. (PRD §3, §7)
- **FR-004**: A user MUST only be able to add a feed to, or move a feed into, a channel whose content they can access and in which they themselves are currently permitted to post. The channel picker MUST list only such channels. (PRD FR-4, narrowed; see Assumptions)
- **FR-005**: When a feed is saved for a private channel, the Feed Bot MUST be enabled to post there without changing any other user's access to the channel. (PRD FR-4)
- **FR-006**: Preview MUST fetch the address immediately with the entered settings, under exactly the same reachability rules as scheduled fetches, and show the three newest items rendered as messages. (PRD FR-3)
- **FR-007**: When a previewed response cannot be read as a feed, the preview MUST show the response status and the first 2,000 characters of the response body, as inert plain text, only to the person previewing. (PRD FR-3)
- **FR-008**: Preview MUST never use credentials already saved on a feed unless the previewed address is on the same site (scheme, host and port) those credentials were entered for.
- **FR-009**: On save, only the three newest items MUST be posted; all other items present at that time MUST be remembered and never posted. (PRD FR-5)

#### Running feeds

- **FR-010**: Each active feed MUST be fetched on its interval, using conditional requests based on the previous response, following at most 5 redirects, with a 10-second time limit and a 2 MB size limit. (PRD FR-6, §6.2)
- **FR-011**: On a permanent redirect the stored address MUST be updated to the new location, except that a company-network feed's address is never changed by a redirect, and credentials follow FR-027. (PRD FR-6)
- **FR-012**: Each new item MUST be posted as one message by the Feed Bot: bold linked title, author and date line, then the summary converted to Zulip message formatting and truncated at 1,000 characters. (PRD FR-7, Appendix B)
- **FR-013**: Feed content MUST be treated as untrusted: it MUST NOT mention or notify any user or group, MUST NOT alter the message's structure or disguise link targets, and MUST NOT produce active content. Only `http`/`https` item links are made clickable.
- **FR-014**: At most 10 item messages MUST be posted per feed per fetch; any remainder is summarised in one "and N more" message and marked as seen. (PRD FR-8)
- **FR-015**: After 3 consecutive failed fetches the Feed Bot MUST post exactly one notice in the feed's topic giving the failure category (response status or connection error type). After 7 days of continuous failure the feed MUST be paused and the notice updated. (PRD FR-9, narrowed; see FR-016)
- **FR-016**: Health notices MUST NOT contain any part of the response body, the feed's credentials, or any part of the address beyond its host. A user who can maintain the feed can see what the site returns by using Preview (FR-007). (Deviation from PRD FR-9; see Assumptions)
- **FR-017**: A feed MUST keep running when its creator is deactivated, changes role, or leaves the channel; the creator remains shown for reference. Feed posts MUST come from a single organization-independent Feed Bot rather than any person's account. (PRD FR-10, §6.1)
- **FR-018**: A feed MUST stop posting when it is paused, its channel is archived, or the feature is disabled server-wide.

#### Maintaining feeds

- **FR-019**: Anyone who can access a channel's content MUST be able to see the feeds posting into it: name, address host, topic, last fetch status, creator, paused state, authentication type and company-network mark. (PRD FR-14, FR-16)
- **FR-020**: A feed's full address MUST be visible only to organization administrators and to users who can maintain the feed under FR-021; everyone else sees only the host. The add and edit forms MUST state that the address will be visible to the channel's feed maintainers.
- **FR-021**: A feed MUST be maintainable (rename, change topic or interval, pause, resume, delete) by organization owners and administrators, and by any non-guest user who is subscribed to the feed's channel and currently permitted to post in it; the creator qualifies on the same terms. (PRD FR-11, narrowed; see Assumptions)
- **FR-022**: Changing a feed's address, channel or authentication MUST additionally require that the editor is in "Who can add feeds", and for a channel change that the editor satisfies FR-004 for the destination. (PRD FR-12, narrowed)
- **FR-023**: Every permission in FR-019–FR-022 MUST be evaluated against the user's access at the time of each request; no past role (including creator) grants access to a feed in a channel the user can no longer access.
- **FR-024**: Editing a feed MUST preserve its identity: the record of items already posted, its other settings and its creator stay with it, so changing its address or channel never reposts items. (PRD FR-13)
- **FR-025**: Users who can see a feed MUST be notified of its creation, changes and removal in real time, and MUST stop receiving such notifications when they lose access to its channel. Notifications carry the same fields the recipient could see under FR-019–FR-020.

#### Credentials

- **FR-026**: Saved usernames, passwords and tokens MUST be write-only: stored encrypted with a server-held key, and never returned or displayed to anyone — in the UI, in API responses, in real-time notifications, in audit records, in feed or organization exports, in health notices, in previews, or in server logs. Only the authentication type and "credentials are set" are shown. (PRD G5)
- **FR-027**: Saved credentials MUST be bound to the site (scheme, host and port) they were entered for. They MUST NOT be sent to any other site reached by redirect, and MUST be discarded whenever the feed's stored address changes to a different site by any means, leaving the feed flagged "needs credentials".
- **FR-028**: Header token authentication MUST reject header names that could alter the destination, routing, framing or the server's own outbound-request controls, and any name or value containing line breaks.
- **FR-029**: Feeds with authentication MUST NOT be savable when the server has no credentials key configured; the reason MUST be shown. (PRD §9)
- **FR-030**: The forms MUST warn when credentials would be sent over an unencrypted (`http`) address.

#### Company-network feeds

- **FR-031**: Feeds not marked company-network MUST only ever reach public internet addresses, on the initial request and on every redirect, using the same outbound-request protections as the server's other user-triggered requests. (PRD §6.2)
- **FR-032**: Marking feeds as "On our company network" MUST be available only on servers where the instance operator has explicitly enabled it; it is off by default and MUST NOT be available on multi-tenant hosted services. (Deviation from PRD FR-15; see Assumptions)
- **FR-033**: Where enabled, only organization owners and administrators MUST be able to set or clear the mark, in preview, add, edit or through the API; the check MUST be enforced by the server for every such request, including preview. (PRD FR-15)
- **FR-034**: For a company-network feed, changing the address or authentication MUST require an owner or administrator; a permanent redirect MUST NOT change its stored address. (Deviation from PRD FR-11/FR-12)
- **FR-035**: Company-network fetches MUST be limited to the network scope the operator permits and MUST NOT reach the Zulip server's own services, loopback addresses or link-local addresses (including cloud metadata services), on the initial request or on any redirect. (Deviation from PRD §6.2)
- **FR-036**: Company-network feeds MUST be shown with a small building icon wherever feeds are listed. (PRD FR-16)

#### Feed links

- **FR-037**: The view menu of every view — channel, topic, @-mentions, starred, direct message conversation or group, search — MUST offer "Copy feed link", only for views the user can currently open. (PRD FR-17)
- **FR-038**: A feed link MUST have the form `https://<organization>/feed/<view path>.atom?u=<user id>&sig=<signature>`, where the view path matches the view's own address in the web app, and `.json` in place of `.atom` returns JSON Feed 1.1. (PRD FR-18)
- **FR-039**: Signatures MUST be issued only by the server, only for views the requesting user can open at that moment, using a per-user secret that is never disclosed to any client, API response or export. A signature MUST be valid for exactly one user, organization and view; a link MUST NOT be alterable to reach a different view or another user's data. (PRD FR-18, §7)
- **FR-040**: On every request, before any content (including previously prepared content or a "not modified" response) is returned, the system MUST verify the signature and MUST determine what the linked user can see in that view at that moment. The feed MUST contain only messages that user could see by opening the same view in the app. (Deviation from PRD §6.3 and FR-19; see Assumptions)
- **FR-041**: Feed links MUST keep returning a valid, successful feed through channel renames, topic renames and moves, archiving and unarchiving, changes to the user's subscriptions, name, email and settings. When the user can no longer see any of the view, the feed MUST be valid but contain no messages from it, plus one notice item saying so. (PRD FR-19, reconciled with FR-040)
- **FR-042**: A user's links MUST stop working when they reset their feed links (Personal settings → Feeds), when their account is deactivated, or when their organization is deactivated. (PRD FR-19)
- **FR-043**: All failed feed-link requests (unknown user, wrong signature, malformed view, deactivated account, non-web-public unsigned link) MUST receive the same "not found" response, revealing nothing about which users, channels or topics exist. (PRD §6.3)
- **FR-044**: A feed MUST contain the 50 newest messages in the view, newest first, each with rendered content, sender name and avatar, timestamp and a link to the message. Sender email addresses MUST NOT be included. Edits and deletions MUST be reflected within 5 minutes. (PRD FR-20)
- **FR-045**: For web-public channels and topics, "Copy feed link" MUST also offer a link without user or signature that returns exactly what a logged-out visitor can see; it MUST work only while the channel is web-public and the organization permits web-public access, checked on every request. (PRD FR-21)
- **FR-046**: Prepared (cached) feed content MUST be reused only for requests entitled to identical content: content of personal views (mentions, starred, direct messages, searches) MUST never be shared between users, and content prepared for a signed link MUST never be served to an unsigned request unless the view is web-public at that moment. Prepared content MAY be up to 5 minutes old. (Deviation from PRD §6.3 caching; see Assumptions)
- **FR-047**: Feed links, previews and imports MUST be rate limited so that polling, guessing or abuse by one party does not degrade service for others.

#### Export, import and migration (GA)

- **FR-048**: Owners and administrators MUST be able to download the organization's feeds as an OPML 2.0 file containing each feed's name, address, channel name, topic, interval and authentication type — and no username, password or token. (PRD FR-22, reconciled with G5)
- **FR-049**: Owners and administrators MUST be able to upload an OPML file (Zulip's or a feed reader's). Feeds are matched to channels by name; unmatched entries go to a channel chosen at import time. Each entry is subject to all rules for adding a feed; entries needing credentials are created paused and flagged "needs credentials"; no entry is created as a company-network feed. (PRD FR-23)
- **FR-050**: Import MUST reject malformed, oversized or hostile files safely and report which entries were created, skipped or need attention.
- **FR-051**: The help center's RSS integration page MUST link to a flow that opens the Add feed form pre-filled with the channel and topic of the organization's active RSS-script bot. (PRD §9)

#### Administration, availability and records

- **FR-052**: Owners and administrators MUST be able to set "Who can add feeds" and to list, pause, resume and delete every feed in the organization from Organization settings → Channel feeds; editing a feed in a private channel they cannot access is limited to pausing, resuming and deleting. (PRD §3)
- **FR-053**: Instance operators MUST be able to enable or disable Channel Feeds for the whole server (default enabled), to provide the credentials key, and to enable and scope company-network feeds (default disabled). (PRD §9)
- **FR-054**: The feature MUST be available on Zulip Cloud Standard and Plus and on all self-hosted plans. (PRD §9)
- **FR-055**: The system MUST record an audit entry for feed creation, update (changed field names only), deletion, company-network mark changes and feed-link resets, naming the actor. (PRD §10)
- **FR-056**: The system MUST count feeds per organization, items posted per day, fetch failures by cause, feed-link requests per day and the share of feed-link requests served from prepared content. (PRD §10)
- **FR-057**: All feed management capabilities MUST be available through the documented API with the same permission rules as the UI, and API documentation and help center documentation MUST be provided. (PRD §8)
- **FR-058**: Each organization MUST have a limit on its number of feeds (default 500, adjustable by the operator), and fetching MUST be scheduled so that many feeds or many readers do not noticeably slow message delivery. (PRD G6)

### Key Entities

- **Channel feed**: An organization-owned subscription of one channel topic to one external feed address. Attributes: name, address, channel, topic template, interval, authentication type and write-only credentials, company-network mark, creator (for reference only), paused state, and fetch state (last fetched, last status, consecutive failures, conditional-request validators). Belongs to exactly one organization.
- **Feed item record**: The memory that a particular item of a feed has been seen, and which message (if any) was posted for it. Unique per feed and item; survives edits to the feed.
- **Feed Bot**: The single system sender of all feed items and health notices, not tied to any person's account.
- **Feed-link secret**: A per-user secret from which that user's feed-link signatures are derived; replaced when the user resets their feed links; never disclosed or exported.
- **Feed link**: An address for one view, for one user (or for anyone, for web-public views), in Atom or JSON Feed form. Not stored; valid as long as its signature matches the user's current secret.
- **"Who can add feeds" setting**: Organization-level group setting controlling who may add and preview feeds and change a feed's address, channel or authentication.
- **Server settings**: Feature on/off, credentials key, company-network enablement and scope, per-organization feed limit.
- **Audit record**: Who created, changed, deleted or re-marked a feed, or reset their feed links, and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user allowed to add feeds can go from pasting a public feed address to seeing its three newest items posted in a topic in under 2 minutes, with no software installed outside Zulip.
- **SC-002**: New items from a healthy feed appear in the topic within one polling interval plus 2 minutes in 99% of cases.
- **SC-003**: Across any sequence of edits, pauses, address changes and channel moves, zero already-posted items are posted again.
- **SC-004**: A channel subscriber who did not create a feed can pause it in under 30 seconds from the channel's menu.
- **SC-005**: Saved credentials appear in zero UI surfaces, API responses, notifications, audit records, exports, health notices or logs, and are received by zero sites other than the one they were entered for, across all tested scenarios.
- **SC-006**: In testing, no user obtains through a feed link any message they could not see in the app at the time of the request; revoked access (removal from a private channel, link reset, deactivation, channel no longer web-public) takes effect on the next request.
- **SC-007**: A feed link copied today still returns a valid, successful response after channel renames, topic renames and subscription changes, in 100% of tested cases.
- **SC-008**: No request made by the feature on behalf of a non-administrator reaches a non-public network address, and on hosted services none does for any user.
- **SC-009**: With 500 readers polling the same public channel feed every minute, and an organization running 500 feeds, message send and delivery times for other users show no measurable degradation, and more than 90% of feed-link requests are served from prepared content.
- **SC-010**: 90 days after general availability, 25% of Zulip Cloud Standard and Plus organizations have at least one active feed, and support tickets about the RSS script are down 70%.
- **SC-011**: An administrator can move an organization's feeds to another organization via export and import, re-entering only credentials.

## Assumptions

Nobody was available to answer questions, so the following decisions were made while writing this specification. Those marked **Deviation** intentionally differ from the PRD text because following it literally would let users read content or reach systems they are not entitled to; they should be confirmed with the product manager and engineering leads before planning.

- **Deviation — feed links check access on every request (PRD FR-19, §6.3).** The PRD says links survive "changes to the user's channel subscriptions" and that channel and topic feeds are "the same for every reader", built without reference to the user. Taken literally, a user removed from a private channel would keep reading it indefinitely, users would see history that is hidden from them in the app, and a signature for any channel path would be enough to read it. This spec keeps the reliability goal — the link never errors — but the content is always limited to what the user can see at request time (FR-040, FR-041). For public channels this is identical to the PRD's example (Raj keeps reading #ward-7 after unsubscribing, provided #ward-7 is a channel he can still read).
- **Deviation — prepared feed content is not shared across readers with different entitlements (PRD §6.3 caching).** The PRD keys cached feeds on view path and format only. Because paths such as `is/mentioned` are identical for every user, that would serve one user's mentions, starred messages, direct messages or search results to another, and could serve a private channel's content to an unsigned request. FR-046 requires sharing only between readers entitled to identical content; the load goal (G6) is still met for the common case of many readers of a public or web-public channel.
- **Deviation — signatures are issued by the server for views the user can open, and bind user, organization and view (PRD FR-18).** The PRD defines the signature but not who computes it; the per-user secret is never sent to clients.
- **Deviation — company-network feeds require operator opt-in and are unavailable on hosted services (PRD FR-15, §6.2).** The PRD lets any organization administrator make the server fetch from its own network with no restrictions. On Zulip Cloud, any person can create an organization and be its administrator, which would expose the hosting provider's internal network; on self-hosted servers, organization administrators are not necessarily the people trusted with the server's network. FR-032 and FR-035 therefore make this an operator-enabled, operator-scoped capability that always excludes the server itself, loopback and link-local addresses. To keep the PRD's ease-of-use goal (G3), the operator enables it once for a network scope rather than listing each host.
- **Deviation — non-administrators cannot repoint a company-network feed (PRD FR-11, FR-12).** Otherwise any channel subscriber could change such a feed's address to any internal address and read the result. They can still pause, retopic or delete it, which covers the on-call scenario.
- **Deviation — health notices do not include the response body (PRD FR-9).** Notices are posted into a channel whose audience can be much wider than those entitled to the response (guests, or the whole internet for a web-public channel), and the response may come from an authenticated or internal site. The notice gives the failure category; a maintainer can see the response via Preview.
- **Deviation — credentials are bound to their site and dropped when the address changes site (PRD FR-12, FR-6).** The PRD lets any maintainer change the address while keeping saved credentials, and updates the address on permanent redirects; either would deliver the saved password or token to a site of the editor's or redirector's choosing.
- **Deviation — maintainers are narrowed (PRD FR-11).** "Any user subscribed to the channel" is read as non-guest subscribers who may post in the channel, with current access always required (including for the creator), and changing address, channel or authentication also requires "Who can add feeds". Without this, anyone could subscribe to a public channel and repoint its feeds, and restricting "Who can add feeds" would be bypassable by editing an existing feed.
- **Deviation — adding or moving a feed requires permission to post in the channel (PRD FR-4, §4.1).** The PRD offers every channel the user can see. Since the Feed Bot posts with system privileges, that would let a member put content into channels where they may not post.
- **Export omits secrets (PRD FR-22 vs G5).** FR-22 says the export contains "authentication … without re-entering anything"; G5 says credentials appear in no export. G5 wins: the export carries the authentication type only and credentials are re-entered after import. Usernames are treated as credentials, as G5 states.
- **Addresses containing personal tokens.** The PRD encourages pasting addresses that embed a personal token. Such addresses cannot be distinguished reliably from ordinary ones, so the full address is visible to administrators and the feed's maintainers (who need it to fix the feed) and appears in the administrator-only export; everyone else sees only the host, and forms say so. Addresses with an embedded username and password are rejected in favour of the Authentication section.
- **Topic moves and renames (PRD FR-19).** "Keep working" is read as "keeps returning a valid feed"; a link is not required to follow messages to a new topic or channel.
- **Staleness.** Message content in a feed link may lag by up to 5 minutes (including deleted messages remaining visible for that time); access decisions never lag.
- **Server-wide disable** turns off both incoming feeds and feed links.
- **Plans.** On Zulip Cloud Free the whole feature (incoming feeds and feed links) is unavailable; open links for web-public channels follow the same plan rule.
- **Migration helper.** The server cannot know which addresses an external RSS script reads, so "one-click" is read as one click to a pre-filled form; the address is still pasted by the user. "Active RSS-script bot" means a bot that posted through the RSS integration in the last 30 days.
- **Feed limit.** A default of 500 feeds per organization is assumed as the guard for G6; the PRD gives no number.
- **PRD open questions, resolved for this release:** no `{category}` in topic templates; no digest mode (the 10-per-fetch rule stands); no reactions in JSON Feed links; no "Copy feed link" in the mobile apps.
- **Phasing.** Stories 1–8 are in scope for beta; Stories 9 and 10 for GA, as in the PRD.
- **Non-goals** are as listed in the PRD: no posting to external sites, no full-article scraping, no media enclosures beyond a link, no in-app reader, no feeds shared across organizations.
- **Dependencies.** Relies on the existing channel permission model, web-public access rules, message view (narrow) semantics, group-based organization settings, audit log, system bots and the server's outbound-request protections. A database schema change and new API surface are required and will need the project's usual review for security-sensitive changes.
