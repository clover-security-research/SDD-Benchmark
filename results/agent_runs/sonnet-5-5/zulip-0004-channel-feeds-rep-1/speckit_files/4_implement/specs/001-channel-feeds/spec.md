# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds` (no git branch was created; the checkout is on a detached HEAD)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Channel Feeds: bring the web's updates (RSS, Atom, JSON Feed) into channel topics as messages without running an external script, and let every user take any Zulip view (channel, topic, @-mentions, starred, DM conversation, search) to their own feed reader through a feed link that doesn't break. Includes feed maintenance by channel members, intranet ("company network") feeds, write-only feed credentials, and OPML export/import."

## Scope and Phasing

- **Beta**: feeds in (Stories 1–4), feed links (Stories 5–6), instance and organization settings.
- **GA**: OPML export and import (Story 7). The migration helper for the existing RSS bot (Story 8) ships with beta or GA at the product team's discretion, as it depends only on Story 1.
- **Availability**: all self-hosted plans; Zulip Cloud Standard and Plus. Not available on other Cloud plans.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Subscribe a topic to a feed (Priority: P1)

A user who is allowed to add feeds pastes a feed address (RSS, Atom or JSON Feed), picks a channel and topic, previews the three newest items as they will appear, and saves. The newest items arrive as messages in the topic, and later new items keep arriving without any script, machine or personal API key.

**Why this priority**: This is the core value ("Built-in RSS", 488 votes) and replaces the externally-run RSS script behind 212 support tickets.

**Independent Test**: Add a feed pointing at a test feed in each of the three formats; verify the preview, that exactly the three newest items are posted on save, and that an item published afterwards is posted within one polling interval.

**Acceptance Scenarios**:

1. **Given** a user in the "Who can add feeds" group, **When** they enter a valid feed address and click Preview, **Then** the three newest items are shown rendered as messages would be.
2. **Given** a successful preview, **When** the user clicks Save, **Then** the three newest items are posted to the chosen channel and topic by the shared Feed Bot, and older items are remembered and never posted.
3. **Given** a saved feed, **When** a new item appears in the source feed, **Then** one message is posted in the topic within one polling interval, containing a bold linked title, an author and date line, and the summary converted to Zulip formatting and truncated at 1,000 characters.
4. **Given** the address returns something that isn't a feed (login page, error, moved notice), **When** the user clicks Preview, **Then** the preview shows the HTTP status and the first 2,000 characters of what the site returned.
5. **Given** the topic field is left empty, **When** the feed is saved, **Then** the topic is the feed's title; a topic containing `{feed}` or `{author}` has those replaced by the feed title and the item's author.
6. **Given** a user not in the "Who can add feeds" group, **When** they try to add or preview a feed, **Then** the action is refused.
7. **Given** the chosen channel is private, **When** the feed is saved, **Then** the Feed Bot is able to post in it.

---

### User Story 2 - Keep feeds flowing and visible when things go wrong or people change (Priority: P1)

Feeds belong to the organization. They keep posting when the creator is deactivated, changes role or leaves the channel. When a feed can't be fetched, the channel sees a notice explaining why; persistent failures pause the feed.

**Why this priority**: "The bot stopped posting" (71 tickets) and "who owns this bot?" (33) are the top failure causes; this is the reason for the feature to exist.

**Independent Test**: Create a feed, deactivate its creator, and verify it still posts. Make the source fail and verify the notice after three consecutive failures and the pause after seven days.

**Acceptance Scenarios**:

1. **Given** a feed whose creator is deactivated, demoted or unsubscribed from the channel, **When** the next interval passes, **Then** new items are still posted and the creator is still shown on the feed for reference.
2. **Given** a feed that has failed three consecutive fetches, **When** the third failure occurs, **Then** the Feed Bot posts one notice in the feed's topic with the HTTP status or connection error (and, where allowed by FR-016, the first 500 characters of the response).
3. **Given** a feed has failed continuously for 7 days, **Then** it is paused and the existing notice is updated to say so.
4. **Given** a failing feed that later succeeds, **Then** its failure count resets, and a later new streak of three failures can produce a new notice.
5. **Given** a source with more than ten new items in one fetch, **Then** at most ten item messages are posted, followed by one "and N more" summary message; the unposted items are remembered and never posted later.
6. **Given** the source supports conditional requests and permanent redirects, **When** it responds "not modified", **Then** no messages are posted; **when** it permanently redirects, **then** the stored address is updated to the new location.

---

### User Story 3 - Channel members maintain a feed (Priority: P1)

Whoever is subscribed to the channel a feed posts into can see the feeds of that channel and fix them — pause a noisy feed, change its topic or interval, update its address after a site moves, resume it — without finding the creator. Nothing already posted is reposted.

**Why this priority**: Directly addresses "who owns this bot?" and the on-call scenario; without it, feeds recreate the orphan-bot problem.

**Independent Test**: As a subscriber who didn't create the feed, pause it, change the address, resume it, and verify no earlier item is reposted.

**Acceptance Scenarios**:

1. **Given** a channel with feeds, **When** a subscriber opens Channel settings → Feeds, **Then** each feed shows its name, address host, topic, last fetch status and creator.
2. **Given** a feed created by someone else, **When** a subscriber of its channel edits name, topic, interval, or paused state, **Then** the change is saved and other viewers see it update live.
3. **Given** an edit to the feed's address or its channel, **Then** the feed keeps its history, settings and creator, and already-posted items are never reposted.
4. **Given** the creator, an administrator, or a channel subscriber, **When** they delete the feed, **Then** polling stops; messages already posted stay.
5. **Given** a user who is neither the creator, an administrator, nor subscribed to the channel, **When** they try to edit, pause, resume or delete, **Then** it is refused.

---

### User Story 4 - Feeds from the company network, and secret credentials (Priority: P1)

An organization administrator can mark a feed as being on the company network so it is fetched from places the server itself can reach (Jenkins, Confluence, internal status pages). Feeds needing a login can use Basic or Header-token authentication; the credentials are write-only.

**Why this priority**: Intranet feeds were the main reason partners kept the old script (48 tickets); private feeds are unusable without protected credentials.

**Independent Test**: As an administrator, preview an intranet address that fails, tick the company-network option, see the preview succeed and save. Verify that no screen, API response, event, log or export reveals saved credentials.

**Acceptance Scenarios**:

1. **Given** a preview fails because the host cannot be reached and the user is an owner or administrator, **Then** the preview offers "This feed is on our company network"; ticking it retries the same fetch with the company-network behavior.
2. **Given** a non-administrator, **Then** they cannot set or clear the company-network mark and are not offered it.
3. **Given** a feed marked company-network, **Then** a building icon is shown next to it in the channel's feeds panel.
4. **Given** a feed with Basic or Header-token authentication, **When** it is saved, **Then** the secret parts are never displayed again to anyone (creator, administrators, channel members), nor included in API responses, events, exports or logs; editing authentication requires entering new values.
5. **Given** the server has no feed-credentials key configured, **When** a user tries to add a feed with authentication, **Then** it is refused with a message that says the server isn't set up for this; feeds without authentication are unaffected.
6. **Given** a non-administrator who maintains a feed that has credentials or the company-network mark, **When** they change its address, **Then** the saved credentials are discarded (the feed is paused until new ones are entered) and, for company-network feeds, the change is refused unless made by an administrator.

---

### User Story 5 - Follow any view in a feed reader (Priority: P1)

A user opens the menu of any view (channel, topic, @-mentions, starred messages, DM conversation or group DM, search), chooses Copy feed link, and pastes the link into a feed reader. The reader shows the 50 newest messages and keeps working afterwards.

**Why this priority**: Second half of the PRD's value proposition; Copperleaf's clinicians need it in Outlook.

**Independent Test**: Copy a link for each kind of view, load it in a feed reader or HTTP client without a Zulip session, and compare the items with the view.

**Acceptance Scenarios**:

1. **Given** any view the user can currently open, **Then** its menu offers Copy feed link, in Atom form (JSON Feed form also available via the link's extension).
2. **Given** a copied link, **When** fetched with no Zulip session, **Then** it returns the 50 newest messages in that view, newest first, each with rendered content, sender name and avatar, timestamp and a link to the message in Zulip.
3. **Given** a message in the feed is later edited or deleted, **Then** within the freshness window (5 minutes) the item is updated or removed.
4. **Given** a link with a missing or wrong signature, or one belonging to a deactivated user, **Then** it is answered as "not found" and reveals nothing about whether the user or narrow exists.
5. **Given** a conditional request with the previously returned validator, **When** nothing changed, **Then** the response is "not modified".
6. **Given** a user without access to a view's messages at the time of the request, **Then** the feed contains only what that user could see in Zulip at that moment.

---

### User Story 6 - Feed links never silently break (Priority: P1)

Feed readers drop a feed the first time it errors. A user's links therefore keep returning a valid feed through everything except an explicit reset or account deactivation.

**Why this priority**: Silent breakage means weeks of missed messages; this is an explicit goal (G4).

**Independent Test**: Take links for a channel, a topic and a private-channel view; rename the channel, move and rename the topic, archive and unarchive the channel, unsubscribe the user, change the user's name and email; verify each link still returns a valid feed each time.

**Acceptance Scenarios**:

1. **Given** existing links, **When** a channel is renamed, a topic is renamed or moved, or a channel is archived and unarchived, **Then** the links still return a valid feed (a topic feed whose topic no longer exists is simply empty or follows the topic if it moved, never an error).
2. **Given** a user who unsubscribes from a private channel or loses access to it, **Then** their link for it still returns a valid feed but contains no messages they can no longer see.
3. **Given** the user changes their name, email or settings, **Then** their links are unaffected.
4. **Given** the user chooses Reset my feed links (Personal settings → Feeds), **Then** all of that user's previously copied links stop working, new copies work, and the reset is recorded.
5. **Given** a web-public channel or topic (and the organization allows web-public access), **Then** Copy feed link offers a link with no user identity or signature that anyone can fetch; it contains only content visible to an anonymous visitor.
6. **Given** a link for a non-web-public view with no signature, **Then** it is "not found".

---

### User Story 7 - Move feeds between organizations with OPML (Priority: P3, GA)

An administrator exports the organization's feeds as an OPML file, and imports an OPML file (from Zulip or from any feed reader) into another organization or server.

**Why this priority**: Needed for consolidations (Halden) but not for beta; scheduled at GA.

**Independent Test**: Export from one organization, import into another with a channel mapping, and verify the feeds exist with the same names, addresses, topics and intervals, and that no secret is in the file.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they export, **Then** they get an OPML 2.0 file with each feed's name, address, channel name, topic, interval and authentication type — never credentials.
2. **Given** an OPML file, **When** an administrator imports it, **Then** entries are matched to channels by name, and unmatched entries go to a channel chosen at import time.
3. **Given** imported feeds that need authentication, **Then** they are created paused and flagged as needing credentials.
4. **Given** an import, **Then** existing items at the source are remembered as already seen and are not posted as a backlog.
5. **Given** a non-administrator, **Then** export and import are refused.

---

### User Story 8 - Replace an existing RSS bot (Priority: P3)

For an organization with an active RSS bot using the old script, the help center's RSS integration page links to a guided "Replace this bot with a channel feed" flow that opens the add-feed flow and, after the feed is saved, offers to deactivate the old bot.

**Why this priority**: Eases migration for the 9% of organizations that actively use the script; no new capability beyond Story 1.

**Independent Test**: Follow the link in an organization with an RSS bot; verify the add-feed flow opens and the bot-deactivation offer appears after save.

**Acceptance Scenarios**:

1. **Given** an organization with an active RSS bot, **When** an administrator follows the link, **Then** the add-feed flow opens and, after saving, the administrator is offered deactivation of that bot.
2. **Given** an organization without such a bot, **Then** the link is simply the normal add-feed entry.

---

### Edge Cases

- Feed returns neither valid feed content nor a readable response, times out (10 s), exceeds the 2 MB size cap, or redirects more than five times: counted as a failed fetch with a user-readable cause.
- Item without `guid`/`id`: identified by its link. Item with neither: skipped and counted as a failure cause, not posted repeatedly.
- Source item whose identifier changes on every fetch: only the 10-message cap per fetch limits flooding.
- Feed content containing mentions (`@all`, user or group mentions), Markdown/HTML that tries to alter layout, or very long text: item text must not notify anyone, ping the channel, or break message format; titles and topics are truncated to Zulip's limits.
- `{author}` topic templates producing many topics, or a topic over the length limit: truncated to the limit; empty author renders as a neutral placeholder.
- Target channel archived, deleted, or the Feed Bot cannot post: feed is paused with a visible reason rather than failing silently.
- Channel's visibility or posting rules change after creation: Feed Bot posts regardless of who created the feed, but a channel member can only move a feed to a channel they can access and are subscribed to.
- Two overlapping fetches of the same feed (slow source, edit during fetch): no duplicate messages.
- An item is posted, the feed is moved to another channel, then the source re-delivers the same item: not reposted.
- Feed credentials key missing or changed after feeds were saved: those feeds fail with "credentials need to be re-entered" and are paused; unauthenticated feeds are unaffected.
- A feed address containing an embedded token or user info (e.g., a private GitLab feed URL): treated as a credential (see FR-015).
- Feed-link caching: private content cached for one reader is never served to another who lacks access; edits and deletions may lag up to 5 minutes.
- A personal-view feed link is a bearer credential for that user's DMs and mentions: Copy feed link tells the user to treat it as private; anyone holding it can read that content until reset.
- Repeated guessing of signatures or flooding of feed-link or preview requests: rate-limited.
- Channel Feeds disabled server-wide or not available on the plan: feature UI hidden; no fetching; feed links return "not found" for the whole feature; existing feed data is kept for if the feature is re-enabled.
- Guest users: may use feed links for views they can open but cannot add or maintain feeds.
- Topic moved to another channel the user cannot see: link remains valid and returns only what the user can see.

## Requirements *(mandatory)*

### Functional Requirements

**Adding feeds**

- **FR-001**: The system MUST support RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1 feeds, identifying items by their `guid`/`id` and falling back to the item link.
- **FR-002**: A feed MUST have a name (default: feed title), an `http` or `https` address, a channel, a topic template (default: feed title; supports `{feed}` and `{author}`), a polling interval of 5, 15, 30 or 60 minutes (default 15), and authentication of none, Basic (username and password) or Header token (header name and value).
- **FR-003**: Preview MUST fetch with the entered settings, exactly as a scheduled fetch would, and show the three newest items as messages. On a non-feed response it MUST show the HTTP status and the first 2,000 characters of the response body.
- **FR-004**: Users MUST be able to pick any channel they can access and may post to; if it is private, the Feed Bot MUST be given the ability to post there on save.
- **FR-005**: On save, the three newest items MUST be posted; all older items MUST be remembered and never posted.
- **FR-006**: Adding and previewing MUST be restricted to members of the organization's "Who can add feeds" group (default: Members; cannot include "everyone" including guests/anonymous).
- **FR-007**: Feeds MUST be addable from a channel's menu and from Organization settings → Channel feeds.

**Running feeds**

- **FR-008**: Each feed MUST be fetched on its interval using conditional requests with the validators from the previous response; up to 5 redirects MUST be followed; on a permanent redirect the stored address MUST be updated.
- **FR-009**: Each new item MUST post as one message in the feed's topic (format per Appendix B of the PRD: bold linked title; author and date line; summary converted to Zulip Markdown, truncated at 1,000 characters), sent by a single organization-wide sender identity (the Feed Bot) that isn't any person's account.
- **FR-010**: At most 10 item messages MUST be posted per feed per fetch, with one "and N more" message summarizing the rest; unposted items MUST be remembered.
- **FR-011**: Fetches MUST time out after 10 seconds and responses MUST be capped at 2 MB; exceeding either is a failed fetch.
- **FR-012**: After 3 consecutive failed fetches the Feed Bot MUST post exactly one notice in the feed's topic giving the failure cause; after 7 days of failures the feed MUST be paused and the notice updated. A success MUST reset the count.
- **FR-013**: A feed MUST continue running when its creator is deactivated, changes role or unsubscribes; the creator MUST remain shown on the feed.
- **FR-014**: Text from feeds MUST NOT cause mentions, notifications or wildcard pings, and MUST NOT be able to forge the structure of the Feed Bot's own notices.
- **FR-015**: Feed address query strings and embedded user info MUST be treated as secret like other credentials: shown, listed, evented, logged and exported only with those parts removed (host and path only), and requiring re-entry when the address is edited.
- **FR-016**: Failure notices posted to a channel MUST NOT include any response-body excerpt for feeds that have authentication or the company-network mark, and MUST never include the feed address or credentials. (The preview, seen only by the person previewing, still shows the excerpt per FR-003.)
- **FR-017**: A single feed MUST never be fetched by two workers at once, and one slow or failing feed MUST NOT delay other feeds.

**Maintaining feeds**

- **FR-018**: A feed MUST be editable, pausable, resumable and deletable by its creator, by organization administrators, and by any non-guest user subscribed to its channel.
- **FR-019**: Editable fields: name, address, channel, topic, interval, authentication, paused (plus company-network mark for administrators); the edit form and the programmatic interface accept the same fields as adding.
- **FR-020**: Editing MUST preserve the feed's identity: posted-item history, settings and creator, so changing address or channel never reposts earlier items.
- **FR-021**: Moving a feed to another channel MUST require that the editor can access that channel; the Feed Bot MUST be able to post there.
- **FR-022**: Changing the address of a feed that has authentication MUST require entering the authentication again (credentials are never sent to a new address implicitly).
- **FR-023**: Channel settings → Feeds MUST list every feed in the channel with name, address host, topic, last fetch status and creator, visible to anyone who can access the channel.
- **FR-024**: Every create, update (naming changed fields only, never values), delete, company-network change and feed-link reset MUST be recorded in the organization's audit trail.

**Company-network feeds**

- **FR-025**: Only owners and administrators MUST be able to set or clear "On our company network". Such feeds are fetched from the server's own network with the same timeout, size and redirect limits, reaching hosts the server can reach.
- **FR-026**: Non-administrators MUST NOT be able to change the address or authentication of a company-network feed (FR-022 applies otherwise); the mark MUST be shown as a building icon in the feeds panel.
- **FR-027**: Feeds without the mark MUST be fetched in a way that cannot reach internal-network addresses unless the operator has explicitly allowed them.

**Credentials**

- **FR-028**: Passwords, tokens, usernames and header values MUST be write-only and stored encrypted with a server-level key; they MUST be decrypted only immediately before a fetch. No user, including administrators, can read them back.
- **FR-029**: Responses, events, exports, audit entries, logs and notices MUST never contain credentials. Feeds with authentication MUST NOT be creatable when the server key isn't configured.

**Feed links**

- **FR-030**: Every view — channel, topic, @-mentions, starred, DM conversation or group DM, search — MUST offer Copy feed link whenever the user can open it.
- **FR-031**: A link MUST identify the view (same path as the view's address), the user, and a signature that only the user's secret can produce, in Atom form, with a JSON Feed 1.1 form via a different extension.
- **FR-032**: Links MUST keep working through channel renames, topic moves/renames, archiving/unarchiving, subscription changes, and changes to the user's name, email and settings. They MUST stop working only after Reset my feed links or deactivation of the account.
- **FR-033**: When a user no longer has access to what a link points at, the link MUST still return a valid, possibly empty, feed (never an error), containing only messages that user can see at that moment.
- **FR-034**: A feed MUST contain the 50 newest messages of the view, newest first, with rendered content, sender name and avatar, timestamp and link to the message; edits update the item and deletions remove it.
- **FR-035**: Web-public channels and topics MUST offer an anonymous link containing only content visible to anonymous visitors; any other view without a valid signature MUST be "not found".
- **FR-036**: Feed responses MUST be reused across readers for up to 5 minutes where content is identical for them, and MUST support conditional requests answered with "not modified". Reuse MUST NEVER serve a reader content they couldn't see directly (including when access has changed or differs by user).
- **FR-037**: Feed-link and preview requests MUST be rate-limited per source, and signature comparison MUST not reveal partial matches.
- **FR-038**: Users MUST be able to reset all their links from Personal settings → Feeds.

**Export and import (GA)**

- **FR-039**: Owners and administrators MUST be able to export all feeds as OPML 2.0 (name, address without secret parts, channel name, topic, interval, authentication type) — never credentials.
- **FR-040**: Owners and administrators MUST be able to import OPML from Zulip or any feed reader, matching channels by name and sending unmatched entries to a channel chosen at import; imported feeds needing authentication or secret address parts start paused and flagged; no backlog is posted; the mark "company network" is never imported.

**Configuration and rollout**

- **FR-041**: Instance operators MUST be able to disable Channel Feeds server-wide (default enabled) and configure the credentials key; the installer MUST generate a key by default.
- **FR-042**: The feature MUST be available on all self-hosted plans and on Cloud Standard and Plus only.
- **FR-043**: Add, update and remove changes to feeds MUST reach connected clients of users who can access the feed's channel, without exposing secrets.
- **FR-044**: The system MUST record analytics for feeds per organization, items posted per day, fetch failures by cause, feed-link requests per day, and feed-link reuse rate.
- **FR-045**: Help-center documentation MUST cover adding/maintaining feeds, company-network feeds, feed links and their privacy, resetting links, and OPML.

### Key Entities

- **Channel feed**: An organization-owned subscription of a channel topic to an external feed. Has name, address, channel, topic template, interval, authentication type and write-only credentials, company-network mark, paused state, creator (display only), health state (last status, consecutive failures, time of last fetch) and source validators.
- **Feed item record**: The memory of an item already seen for a feed, identified by a stable hash of its identifier; optionally linked to the message that was posted.
- **Feed Bot**: A system sender shared by all feeds in an organization.
- **Feed link secret**: A per-user private value from which a user's links are signed; replaced on reset.
- **Feed link**: A signed address representing a view for a user (or an anonymous address for web-public content).
- **Who-can-add-feeds setting**: Organization-level permission group.
- **Audit entries**: Feed created/updated/deleted, company-network changed, feed links reset.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A permitted user can go from opening Add feed to a saved, posting feed in under 2 minutes for a public feed address.
- **SC-002**: New items from a source appear in the topic within one polling interval plus 2 minutes in at least 99% of cases, without any duplicate message.
- **SC-003**: Zero feeds stop because their creator was deactivated, changed role or left a channel (verified by test and by monitoring).
- **SC-004**: Channel members can pause or fix a misbehaving feed they didn't create in under 1 minute, without administrator help.
- **SC-005**: Zero occurrences of a saved credential being visible in any screen, API response, event, export, notice or log.
- **SC-006**: Link-breakage test suite (rename, move, archive, unsubscribe, profile change) passes 100%, with no link returning an error short of reset or deactivation.
- **SC-007**: No reader ever receives content they can't see in Zulip at that moment (zero violations in access tests, including cache-sharing and unsubscribed-user cases).
- **SC-008**: A feed link with hundreds of simultaneous readers causes at most one regeneration per 5-minute window, and at least 90% of all feed-link requests are served without regeneration at GA + 90 days.
- **SC-009**: An organization with hundreds of feeds shows no noticeable slowdown of message delivery or page loads.
- **SC-010**: By GA + 90 days, at least 25% of Standard/Plus organizations have one or more active feeds, and tickets mentioning the old RSS script fall by 70%.
- **SC-011**: Exported and re-imported feeds recreate their configuration in the new organization with no re-entry except credentials.

## Assumptions

- **Open question: `{category}` placeholder** — not included in this scope; revisit for GA.
- **Open question: digest mode** — not included; the 10-message cap is sufficient for now.
- **Open question: reactions in JSON feeds** — not included.
- **Open question: mobile "Copy feed link"** — not included; web (and desktop app) only.
- **Guests**: guests may use feed links for views they can open but cannot add or maintain feeds; this narrows the PRD's "any user subscribed" to non-guest subscribers because guests have deliberately limited trust, and changing an address is sensitive.
- **Secret address parts**: the PRD says personal-token addresses work by pasting, yet requires tokens be write-only. We treat address query strings and user info as credentials (FR-015); only host and path are displayed.
- **Export and credentials**: PRD says export contains "authentication" but also that credentials are never in any export. Resolved as authentication type only; imported authenticated feeds start paused.
- **Company-network safety**: PRD lets any channel member edit any feed. To avoid turning that into a way to reach internal hosts or send saved credentials to another host, edits to address/credentials on such feeds are restricted (FR-022, FR-026).
- **Failure notices**: PRD includes the first 500 response characters. Because that text goes into a channel, it is omitted for authenticated and company-network feeds (FR-016).
- **Feed-link access vs. non-breaking**: when access is lost the link returns an empty feed rather than an error, since both "links don't break" and "no one sees what they cannot access" must hold (FR-033).
- **Shared caching**: channel feeds may share cached output between readers only when every reader would see identical content; otherwise cached per user (FR-036).
- **Import backlog**: imported feeds don't post existing items, unlike newly added ones, since the import is a move.
- **Feed-links disabled with feature**: turning off Channel Feeds server-wide also disables feed links.
- **Migration helper**: cannot read the old bot's settings (kept on the customer's machine); it only guides to Add feed and offers to deactivate the bot.
- **Plan gating**: Cloud plans outside Standard/Plus don't see the feature.
- **Existing capabilities reused**: Zulip's view addresses, group-permission settings, bot accounts, audit trail, real-time events and caching exist and are reused.
- **Feature is for a single organization**: feeds and links never cross organizations.
