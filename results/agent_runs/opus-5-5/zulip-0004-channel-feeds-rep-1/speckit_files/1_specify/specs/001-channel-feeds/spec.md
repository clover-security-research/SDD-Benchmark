# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Channel Feeds PRD (approved at design review 2026-12-03): bring RSS/Atom/JSON Feed updates into channel topics without running a script ('feeds in'), and provide a feed link for any Zulip view that a user can paste into a feed reader ('feeds out'). Includes feed maintenance by channel members, company-network (intranet) feeds, write-only feed credentials, OPML export/import, and server-load limits."

## Scope at a glance

Channel Feeds has two halves that ship together in the beta, plus OPML at GA:

- **Feeds in**: an organization subscribes a channel topic to an external RSS, Atom or JSON Feed address. A system-owned **Feed Bot** posts new items as messages. Feeds belong to the organization, not to whoever added them.
- **Feeds out**: every view a user can open in Zulip has a personal **feed link** that works in any feed reader without a Zulip login. Web-public channels and topics also get an anonymous link.
- **OPML** (GA): administrators export and import the organization's feed list.

Security review of the PRD found several places where the PRD's literal wording would let users read data or reach systems they otherwise could not (see "Security decisions" under Assumptions). This specification resolves them in favor of Zulip's existing access-control model; every such deviation from the PRD is listed there with its reason.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a feed to a channel topic (Priority: P1)

Aoife wants the IT news blog to land in #announcements without someone copying it every morning. From the channel's menu (or Organization settings → Channel feeds) she chooses **Add a feed**, pastes the blog's feed address, picks the channel and topic (defaulting to the feed's title), clicks **Preview** to see the three newest items exactly as they will be posted, and saves. The three newest items are posted by Feed Bot; afterwards, only new items appear, on the polling interval she chose.

**Why this priority**: This is the core value ("Feeds in, no script", G1), the largest source of demand (488 votes, 212 `zulip_rss` tickets), and the base every other feeds-in story builds on.

**Independent Test**: With only this story built, a member can add a public RSS, Atom or JSON Feed to a channel, see a correct preview, and see the three newest items, then later new items, posted by Feed Bot in the chosen topic.

**Acceptance Scenarios**:

1. **Given** a user in the organization's "Who can add feeds" group who can post in #announcements, **When** they add a valid public RSS 2.0 feed with default settings and save, **Then** exactly the three newest items are posted by Feed Bot in #announcements in a topic named after the feed's title, and the other current items are recorded as seen and never posted.
2. **Given** a saved feed, **When** the feed later publishes two new items, **Then** within one polling interval (plus at most one minute) exactly those two items are posted, in publication order, each in the message format of Appendix B.
3. **Given** the add-feed form, **When** the user clicks **Preview** on an address that returns an HTML login page, **Then** the preview shows the HTTP status and the first 2,000 characters of the response body as plain text (never rendered as HTML), and nothing is saved or posted.
4. **Given** a user who is not in "Who can add feeds", **When** they open a channel's menu, **Then** **Add a feed** is not offered, and the corresponding API request is rejected.
5. **Given** a private channel the user is subscribed to and can post in, **When** they save a feed into it, **Then** Feed Bot is subscribed to the channel and items are posted there.
6. **Given** an announcement-style channel where the user is not allowed to post, **When** they try to add a feed into it, **Then** the request is rejected (a feed cannot be used to post where its creator could not).
7. **Given** a feed whose item contains text such as `@**all**`, a user mention, or a user-group mention, **When** the item is posted, **Then** the text appears but triggers no mention or notification.
8. **Given** a feed publishing 25 new items between two fetches, **When** the next fetch runs, **Then** 10 item messages are posted followed by one "and 15 more" message.

---

### User Story 2 - Feed link for any view (Priority: P1)

Raj's clinicians live in Outlook. He opens his @-mentions view, chooses **⋮ → Copy feed link**, and pastes the link into Outlook's RSS folder; he does the same for the #ward-7 › handover topic. The links keep working through channel renames, topic moves, and changes to his name or email. If he loses access to a channel, his link keeps returning a valid feed, but it only ever contains messages he can still read in Zulip.

**Why this priority**: The second headline capability ("Any view, in any reader", G4) with a distinct set of users (readers, including guests). It ships with feeds-in in the beta and does not depend on it.

**Independent Test**: With only this story built, a user can copy a feed link for a channel, topic, @-mentions, starred, DM, group DM or search view, load it in a feed reader with no Zulip session, and see the 50 newest messages they can access, newest first.

**Acceptance Scenarios**:

1. **Given** a user viewing any narrow they can open (channel, topic, @-mentions, starred, DM, group DM, search), **When** they open the view menu, **Then** **Copy feed link** is offered and copies a link to an Atom feed for that view; replacing `.atom` with `.json` gives the same view as JSON Feed 1.1.
2. **Given** a copied feed link, **When** a feed reader with no Zulip cookies requests it, **Then** it receives the 50 newest messages of that view the user can currently access, newest first, each with rendered content, sender name and avatar, timestamp and a link to the message in Zulip.
3. **Given** a topic feed link, **When** the channel is renamed or the topic is renamed or moved, **Then** the link continues to return the topic's messages.
4. **Given** a user with a feed link for private channel #ward-7, **When** the user unsubscribes or is removed from #ward-7, **Then** the link still returns a valid feed (no error), but messages sent to #ward-7 after they lost access never appear in it.
5. **Given** a user who is demoted from member to guest, **When** their link for a public channel they are not subscribed to is requested, **Then** the feed contains no messages they cannot read as a guest.
6. **Given** two users A and B who each have an "@-mentions" (or starred, or DM) feed link, **When** both are requested within the same 5 minutes, **Then** each receives only their own messages; no cached content is ever served across users or organizations.
7. **Given** a link whose signature was altered, or whose user ID was changed, **When** it is requested, **Then** the response is "not found", indistinguishable from a link to a non-existent view.
8. **Given** a user who clicks **Reset my feed links** in Personal settings → Feeds, **When** any of their previously copied links is requested, **Then** it returns "not found"; newly copied links work.
9. **Given** a deactivated user (or a deactivated organization), **When** any of their links is requested, **Then** it returns "not found", and the links do not start working again if the account is later reactivated.
10. **Given** a message in a followed view is edited or deleted, **When** the feed is next requested more than 5 minutes later, **Then** the edit is reflected and the deleted message is gone.

---

### User Story 3 - Channel members maintain feeds (Priority: P2)

Carmen is on call in #infra. A "Gerrit changes" feed someone in another team added last year is misbehaving. She opens **#infra → ⋮ → Channel feeds**, pauses the feed, updates its address to the new Gerrit host, re-enters its token (required because the host changed), and resumes it. The feed continues where it left off; nothing is reposted.

**Why this priority**: Directly addresses "the bot stopped posting" and "who owns this bot?" (104 of 212 tickets) and G2. It requires Story 1.

**Independent Test**: A channel subscriber who did not create a feed can see it in Channel settings → Feeds and pause, resume, rename, retopic, change interval, or change the address of it, and no previously posted item is posted again.

**Acceptance Scenarios**:

1. **Given** a feed in #infra created by someone else, **When** any #infra subscriber who can post in #infra opens Channel settings → Feeds, **Then** they see the feed's name, address host, topic, last fetch status, creator and (if set) company-network mark, and can pause, resume, rename it, change its topic and change its interval.
2. **Given** a feed that has already posted items, **When** a maintainer changes its address or moves it to another channel, **Then** items already posted under the feed are not posted again.
3. **Given** a feed with stored credentials, **When** a maintainer changes its address to a different host (or scheme or port), **Then** the stored credentials are discarded and must be re-entered; credentials are never sent to a host other than the one they were entered for.
4. **Given** a feed's creator who has been deactivated, changed role, or unsubscribed from the channel, **When** the feed's interval elapses, **Then** the feed keeps running and the creator is still shown on the feed.
5. **Given** a user who is not subscribed to the feed's channel, not its creator, and not an administrator, **When** they try to edit, pause or delete the feed, **Then** the request is rejected.
6. **Given** a maintainer moving a feed to another channel, **When** they lack permission to add feeds or to post in the destination channel, **Then** the move is rejected.
7. **Given** any user, administrator or export, **When** a feed with credentials is viewed or exported, **Then** the password or token is never shown; the form indicates only that a secret is set.

---

### User Story 4 - Feed health notices (Priority: P2)

A feed's site goes down. After 3 consecutive failed fetches, Feed Bot posts one notice in the feed's topic showing the HTTP status (or connection error) and the first 500 characters of the response, so the channel can see what went wrong. If the site is still failing after 7 days, the feed is paused and the notice is updated to say so.

**Why this priority**: Prevents feeds from silently stopping (71 tickets: "the bot stopped posting"). Requires Story 1.

**Independent Test**: Point a feed at an address that fails; verify exactly one notice after the third failure, no further notices while failures continue, auto-pause and notice update after 7 days, and that a successful fetch resets the failure count.

**Acceptance Scenarios**:

1. **Given** a feed that has failed twice in a row, **When** the third consecutive fetch fails, **Then** exactly one notice is posted in the feed's topic, with the status/error and the response excerpt shown as plain, inert text (no formatting, links previews or mentions triggered).
2. **Given** a feed failing continuously, **When** 7 days have passed since the first failure in the run, **Then** the feed is paused and the existing notice is edited to say the feed was paused.
3. **Given** a failing feed, **When** a fetch succeeds, **Then** the failure count resets and a later run of 3 failures produces a new notice.

---

### User Story 5 - Company-network (intranet) feeds (Priority: P2)

Mikkel, an administrator of a self-hosted server whose operator has enabled company-network feeds, adds `http://jenkins.corp.northwind.local/rssLatest`. The preview fails because the host isn't on the public internet. Because he is an administrator, the preview offers **This feed is on our company network**; he ticks it, the preview succeeds, and he saves. The feed shows a building icon in the feeds panel.

**Why this priority**: Unblocks the second-largest ticket category (48 tickets, G3), but is the most security-sensitive part of the feature, so it is gated by both the server operator and organization administrators.

**Independent Test**: On a server with company-network feeds enabled, an administrator can preview and save a feed from an internal host; on a server where they are disabled (including Zulip Cloud), the option is not offered and the API rejects it.

**Acceptance Scenarios**:

1. **Given** a server where the operator has enabled company-network feeds, **When** an organization owner or administrator marks a feed as on the company network, **Then** it is fetched from the Zulip server's own network and can reach internal hosts.
2. **Given** a server where company-network feeds are not enabled (the default, and always on Zulip Cloud), **When** anyone tries to mark a feed as on the company network, **Then** the option is not offered and the request is rejected.
3. **Given** a company-network feed, **When** a non-administrator maintainer tries to change its address or authentication, or to set the mark on any feed, **Then** the request is rejected (they may still pause, resume, rename, retopic and change interval).
4. **Given** a company-network feed, **When** its address (or a redirect from it) points at the Zulip server itself, a loopback or link-local address (including cloud instance-metadata addresses), **Then** the fetch is refused.
5. **Given** marking or unmarking a feed, **When** the change is saved, **Then** an audit log entry records who changed it.

---

### User Story 6 - Web-public feed links (Priority: P3)

Jo's contributors already scrape the foundation's web-public channels. For any web-public channel or topic, **Copy feed link** also offers a link without a user signature that anyone on the internet can use.

**Why this priority**: Serves a smaller set of organizations; reuses Story 2.

**Independent Test**: In an organization with spectator access enabled, request the anonymous feed link for a web-public channel with no credentials and receive its 50 newest messages; request it for a non-web-public channel and receive "not found".

**Acceptance Scenarios**:

1. **Given** a web-public channel in an organization with spectator access enabled, **When** anyone requests its anonymous feed link, **Then** they receive the same content a logged-out spectator could see.
2. **Given** a channel that stops being web-public, or an organization that disables spectator access, **When** the anonymous link is requested, **Then** it returns "not found" and no previously cached content is served.

---

### User Story 7 - Export and import feeds as OPML (Priority: P3, GA)

Halden is consolidating three faculty organizations. An administrator exports each organization's feeds (**Channel feeds → Export OPML**) and imports each file into the new organization; channels are matched by name and unmatched entries go to a channel chosen at import time.

**Why this priority**: Ships at GA, not beta; serves migrations.

**Independent Test**: Export an organization with several feeds, import the file into another organization, and verify each feed is recreated with the same name, address, channel (by name), topic and interval, without posting old items as a burst.

**Acceptance Scenarios**:

1. **Given** an organization with feeds, **When** an owner or administrator exports, **Then** they receive an OPML 2.0 file with one outline per feed containing name, address, channel name, topic, interval, and authentication type, username and header name, but never passwords or tokens.
2. **Given** an OPML file from Zulip or any feed reader, **When** an owner or administrator imports it and chooses a fallback channel, **Then** entries are created in the channel with the matching name, others in the fallback channel, with the importer as creator.
3. **Given** an imported entry that requires a secret, **When** the import completes, **Then** the feed is created paused and listed as needing its secret re-entered.
4. **Given** an import, **When** feeds are created, **Then** none is marked as on the company network, and each feed's first fetch follows the "three newest items" rule.
5. **Given** a non-administrator, **When** they try to export or import, **Then** the request is rejected.

---

### Edge Cases

- **Item identity**: items without `guid`/`id` are identified by link; items with neither are identified by a hash of title and date, so they are not reposted on every fetch.
- **Unchanged feed**: a fetch answered with "not modified" posts nothing and counts as success.
- **Redirects**: up to 5 redirects are followed; a sixth is a failure. A permanent redirect (301/308) updates the stored address only when it stays on the same origin or the feed has no credentials and is not a company-network feed; credentials are never forwarded to another origin.
- **Oversized or slow responses**: responses over 2 MB (after decompression) or slower than 10 seconds are failures; the server never holds more than the cap in memory.
- **Hostile feed content**: malformed XML, entity-expansion and external-entity tricks are rejected without being evaluated; scripts and active HTML in summaries never survive into messages.
- **Topic template**: `{feed}` and `{author}` are substituted; an empty result falls back to the feed's name; the result is truncated to Zulip's maximum topic length.
- **Long items**: titles are truncated to a reasonable length and summaries at 1,000 characters on a word boundary with "…".
- **Feed's channel archived or deleted**: an archived channel's feeds are paused (and resume only when edited after unarchiving); a deleted channel's feeds are deleted.
- **Feed Bot removed from a private channel**: the next fetch fails with a clear "Feed Bot can't post in this channel" status, visible in the feeds panel.
- **Credentials key missing**: if the server has no credentials key, adding or editing a feed with authentication is rejected with a clear error; feeds without authentication work.
- **Server-wide disable**: when the operator disables Channel Feeds, no feeds are fetched, the UI hides the feature, feed-in API requests are rejected, and existing feeds and their history are retained for when it is re-enabled.
- **Plan restrictions**: on Zulip Cloud plans without the feature, adding feeds is rejected and existing feeds (after a downgrade) are paused, not deleted.
- **Feed link for a narrow the user can't parse or that no longer makes sense** (e.g., a DM with a deactivated user): the link returns a valid, possibly empty feed rather than an error, as long as the signature is valid.
- **Muted users/topics**: feed links show the same messages the view would show the user, including the same handling of muted users.
- **Very many feeds**: an organization with hundreds of feeds, or a channel feed polled by hundreds of readers, must not noticeably affect message sending or page loads.
- **Preview abuse**: preview requests are rate-limited per user, so the server cannot be used as a high-volume fetcher.

## Requirements *(mandatory)*

### Functional Requirements

**Adding feeds**

- **FR-001**: System MUST accept feed addresses using `http` or `https` and parse RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1. Addresses with embedded username/password (`user:pass@host`) MUST be rejected with a hint to use Basic authentication.
- **FR-002**: System MUST identify items by `guid`/`id`, falling back to the item link, then to a hash of title and date.
- **FR-003**: A feed MUST have: name (default: feed title), address, channel, topic template (default: feed title; may contain `{feed}` and `{author}`), polling interval (5, 15, 30 or 60 minutes; default 15), authentication (none, Basic username/password, or Header token name/value), and paused state.
- **FR-004**: Only users in the organization's **Who can add feeds** group setting (default: Members; "Everyone" and guests-inclusive system groups not allowed) MAY add feeds or use preview.
- **FR-005**: A user MAY add a feed only to a channel whose messages they can read and in which they are permitted to post. The channel picker MUST list only such channels.
- **FR-006**: **Preview** MUST fetch the address immediately with the entered settings, using exactly the same fetching rules as scheduled fetches, and show the three newest items rendered as they will be posted. If the response can't be parsed as a feed, it MUST show the HTTP status (or connection error) and the first 2,000 characters of the response body as inert plain text.
- **FR-007**: When a feed is saved into a private channel, Feed Bot MUST be subscribed to that channel.
- **FR-008**: On save, only the three newest items MUST be posted; all other current items MUST be recorded as seen and never posted.

**Running feeds**

- **FR-009**: Each active feed MUST be fetched once per its interval (with at most one minute of lateness under normal load), using conditional-request validators from the previous response.
- **FR-010**: Fetches MUST time out after 10 seconds, stop reading after 2 MB of (decompressed) body, and follow at most 5 redirects. Permanent redirects update the stored address only under the conditions in Edge Cases.
- **FR-011**: Ordinary feeds MUST be fetched under the same outbound restrictions as Zulip's other server-side fetches of user-supplied addresses (outgoing webhooks, link previews), so they can reach only public internet addresses unless the operator has allowed more.
- **FR-012**: Each new item MUST be posted as one message by Feed Bot: bold linked title, an author · date line, then the summary converted to Zulip Markdown and truncated at 1,000 characters (Appendix B).
- **FR-013**: Content taken from a feed (titles, authors, summaries, topic substitutions) MUST NOT trigger user, group, channel-wide or topic-wide mentions, and MUST NOT carry active HTML.
- **FR-014**: At most 10 item messages per feed per fetch; remaining new items MUST be summarised in one "and N more" message and recorded as seen.
- **FR-015**: After 3 consecutive failed fetches, Feed Bot MUST post one notice in the feed's topic with the HTTP status or connection error and the first 500 characters of the response body as inert plain text. After 7 days of continuous failure the feed MUST be paused and that notice updated. A success resets the count.
- **FR-016**: Feeds MUST keep running when their creator is deactivated, changes role, or loses channel access; Feed Bot, not the creator, is the sender. The creator MUST still be displayed.

**Maintaining feeds**

- **FR-017**: A feed MAY be maintained (edited, paused, resumed, deleted) by: organization owners and administrators; its creator while the creator is active and can still read and post in the feed's channel; and any active user subscribed to the feed's channel who is permitted to post in it.
- **FR-018**: Changing a feed's address, authentication or channel additionally requires the maintainer to be in **Who can add feeds**; changing the channel requires FR-005 for the destination. Changing the address or authentication of a company-network feed requires an owner or administrator.
- **FR-019**: Editable fields MUST be the same as for adding (FR-003), via the edit form and the API.
- **FR-020**: Editing MUST preserve the feed's identity: posted-item history, creator and creation date. Changing the address or channel MUST NOT repost already-posted items.
- **FR-021**: When the address's origin (scheme, host, port) changes, stored credentials MUST be discarded and the feed cannot use authentication until a new secret is entered.
- **FR-022**: **Channel settings → Feeds** MUST list every feed posting into the channel with name, address host, topic, last fetch status, creator, and company-network mark (building icon). An **Organization settings → Channel feeds** panel MUST list all feeds the viewer can see.
- **FR-023**: Feeds MUST be visible (listed, in events, in API responses) only to users who can read the feed's channel, plus organization owners and administrators.

**Credentials and feed addresses**

- **FR-024**: Passwords and header token values MUST be write-only: never returned by any API, event, page, notice, audit log entry, log line, OPML export or organization data export. The UI shows only whether a secret is set; changing one means entering a new one.
- **FR-025**: Secrets MUST be stored encrypted with a server-level key and decrypted only immediately before a fetch. Without the key, feeds requiring a secret cannot be added or edited.
- **FR-026**: Because feed addresses often carry personal tokens (GitLab, Jira, YouTrack), the query-string values of a stored address MUST be treated like secrets: shown as parameter names with hidden values everywhere the address is displayed or sent to clients, and omitted from OPML export. Editing the address replaces it as a whole.
- **FR-027**: Credentials MUST be sent only to the origin of the stored address, never on redirects to other origins. Header-token names that would alter request routing or framing (e.g., `Host`, `Content-Length`, `Transfer-Encoding`, `Connection`, `Cookie`) MUST be rejected.

**Company-network feeds**

- **FR-028**: The server operator MUST explicitly enable company-network feeds for the server; it MUST be disabled by default and MUST NOT be enabled on Zulip Cloud.
- **FR-029**: Where enabled, only organization owners and administrators MAY mark or unmark a feed as on the company network (in the preview, the edit form or the API). Marked feeds are fetched from the server's own network, bypassing the public-internet restriction of FR-011.
- **FR-030**: Even for company-network feeds, fetches (including after redirects) MUST be refused to loopback and link-local addresses (including cloud instance-metadata services), and to the Zulip server's own internal services. Operators MAY list additional blocked networks.
- **FR-031**: Every mark/unmark MUST be recorded in the audit log.

**Feed links (feeds out)**

- **FR-032**: The view menu of every narrow — channel, topic, @-mentions, starred, DM, group DM, search — MUST offer **Copy feed link**, only for views the user can currently open.
- **FR-033**: A feed link MUST have the form `https://<org>/feed/<narrow path>.atom?u=<user id>&sig=<signature>` (`.json` for JSON Feed 1.1), where `<narrow path>` is the path after `#narrow/` in the view's URL and the signature is a keyed hash, with the user's feed-link secret, over an unambiguous encoding of the user ID and narrow path. Topic links MUST identify the topic in a way that follows topic moves and renames.
- **FR-034**: The feed-link secret MUST never be sent to any client; links are generated by the server. Signatures MUST be checked in constant time.
- **FR-035**: Feed links MUST work without a Zulip session or cookies, and MUST ignore any session cookie that is sent.
- **FR-036**: A feed link's content MUST be exactly what the linked user could see in that view in Zulip at request time: the 50 newest accessible messages, newest first, each with rendered content, sender name and avatar, timestamp and a link to the message. Access is re-evaluated on every request (subscriptions, role, channel privacy and history settings, organization and user status).
- **FR-037**: A validly signed link MUST keep returning a valid feed (possibly with fewer or no messages) through channel renames, topic moves and renames, archiving/unarchiving, and changes to the user's subscriptions, name, email, role and settings. It MUST stop working ("not found") only when the user resets their feed links or is deactivated, or the organization is deactivated; links invalidated this way MUST NOT start working again on reactivation.
- **FR-038**: Invalid signatures, unknown users, users from another organization, and deactivated users MUST all return the same "not found" response.
- **FR-039**: **Personal settings → Feeds** MUST offer **Reset my feed links**, which invalidates all of the user's existing links and is audit-logged.
- **FR-040**: For web-public channels and topics in organizations with spectator access enabled, **Copy feed link** MUST also offer an unsigned link that returns exactly what a logged-out spectator sees. Unsigned links for anything that is not currently web-public MUST return "not found".
- **FR-041**: Rendered feeds MAY be cached for up to 5 minutes and support conditional requests (ETag / 304). A cached feed MUST only be served to a requester whose access to its contents has been verified on this request; personal views (@-mentions, starred, DMs, searches) and any view whose contents depend on the user MUST never be shared across users, and no cached content is shared across organizations.
- **FR-042**: Message edits MUST appear in, and deleted or no-longer-accessible messages disappear from, feeds within 5 minutes.
- **FR-043**: The feed-link endpoint MUST be rate-limited per client to protect the server.

**Export / import (GA)**

- **FR-044**: Owners and administrators MAY export the organization's feeds as OPML 2.0 with name, address (per FR-026), channel name, topic, interval, and authentication type/username/header name — never secrets.
- **FR-045**: Owners and administrators MAY import OPML (Zulip's or any reader's), matching channels by name with a fallback channel chosen at import time. Imported feeds are created with the importer as creator, are never company-network feeds, are paused if they need a secret, and follow FR-008 on first fetch. Unsafe XML constructs MUST be rejected.

**Administration, audit and configuration**

- **FR-046**: The audit log MUST record feed created, updated (with names of changed fields, never values of secrets), deleted, company-network changed, and user feed links reset, each with the acting user.
- **FR-047**: Clients MUST receive add/update/remove events for feeds they can see (FR-023) so open panels stay current.
- **FR-048**: The operator MUST be able to disable Channel Feeds server-wide. The feature is available on Zulip Cloud Standard and Plus and on all self-hosted plans.
- **FR-049**: Help center documentation MUST cover adding, maintaining and troubleshooting feeds, company-network feeds (including the operator setting), feed links and resetting them; the existing RSS integration page MUST point to Channel Feeds and offer organizations with an active `zulip_rss` bot a way to replace it with a channel feed.
- **FR-050**: All new API endpoints, fields, events and settings MUST be documented in the API documentation with a new feature level.

### Key Entities

- **Channel feed**: an external feed subscription owned by an organization. Name, address (with hidden query values), channel, topic template, interval, authentication type, username/header name, encrypted secret, company-network mark, creator (for display), paused state, fetch state (validators, last fetch time and status, consecutive failure count, failure-run start, notice message), creation date.
- **Channel feed item**: a record that a given item of a feed has been seen: feed, hashed item key, the message it was posted as (if posted), date seen. Unique per feed and item key. Survives address and channel changes.
- **Feed Bot**: a system bot that sends every feed item and health notice; not owned by any user.
- **Feed-link secret**: a per-user random secret, never revealed, that signs the user's feed links; replaced on reset and on deactivation.
- **Who can add feeds**: an organization group-permission setting, default Members.
- **Server settings**: Channel Feeds enabled (default on), company-network feeds enabled (default off), feed credentials encryption key, optional extra blocked networks.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can add a working public feed (paste address → preview → save) in under 2 minutes without leaving Zulip.
- **SC-002**: New feed items appear in their topic within the feed's interval plus 1 minute in 99% of fetch cycles under normal load.
- **SC-003**: Zero items are ever posted twice for a feed, including across address changes, channel moves, pause/resume and redirects.
- **SC-004**: In security testing, no feed link, cached feed, event, API response, export or notice exposes a message, feed secret or hidden address value to a user who could not otherwise see it; no ordinary feed or preview reaches a non-public address, and no company-network feed reaches loopback, link-local or Zulip-internal addresses.
- **SC-005**: An organization with 500 feeds, and a single channel feed followed by 500 readers polling every minute, cause no measurable increase in message-send or page-load latency; 90%+ of feed-link requests for shared channel feeds are served from cache.
- **SC-006**: A feed link copied today still returns a valid feed after channel rename, topic move, and user name/email changes (100% in regression tests).
- **SC-007**: At GA + 90 days: 25% of Standard/Plus organizations have at least one active feed, and `zulip_rss` support tickets are down 70%.
- **SC-008**: A failing feed is visible to its channel (notice posted) within 3 polling intervals of its first failure.

## Assumptions

### Security decisions (deviations from the PRD's literal text)

- **Company-network feeds are operator-gated and off by default; never on Zulip Cloud (FR-028–FR-030).** The PRD would let any organization administrator have the server fetch from its own network. On Zulip Cloud, and on any multi-organization server, "the server's own network" is the hosting provider's infrastructure, not the organization's; that would let any organization's administrator probe internal services and cloud metadata endpoints and read responses via preview and health notices. A single operator switch keeps the PRD's goal (no per-host allowlisting, which caused the 48 tickets) on self-hosted servers. Loopback, link-local/metadata and Zulip-internal services stay blocked even then.
- **Address/credential edits on company-network feeds require administrators (FR-018).** Otherwise any channel subscriber could repoint an administrator-approved internal fetch to any internal host and read the response in the preview or health notice.
- **Credentials are bound to their origin (FR-021, FR-027).** The PRD lets any channel subscriber change a feed's address while keeping stored credentials, which would let them send the secret to a server they control, defeating G5. Credentials are therefore discarded on origin change and not forwarded on cross-origin redirects.
- **Token-bearing addresses are treated as secrets (FR-026).** The PRD encourages pasting addresses with personal tokens but would show them to all channel members, in events and in OPML. Query values are hidden; this means OPML round-trips of such feeds need the address re-entered.
- **OPML never contains secrets (FR-044, FR-045).** FR-22 ("without re-entering anything") conflicts with G5 ("not in any export"); G5 wins. Feeds needing secrets are imported paused.
- **Feed links reflect current access (FR-036, FR-037).** The PRD says links keep working through subscription changes, and builds channel/topic feeds as a plain filter on the channel. Taken literally, a user removed from a private channel (or demoted to guest) would keep receiving its messages indefinitely. "Keep working" is interpreted as "keep returning a valid feed so the reader doesn't drop it"; contents always follow Zulip's normal message access rules, including protected history in private channels.
- **Caching is access-checked and never crosses users or organizations (FR-041).** The PRD keys the cache only on narrow path and format, which would serve one user's @-mentions, starred messages or DMs to another user (paths like `is/mentioned` are identical for everyone), and mix organizations. Shared caching is kept for channel and topic feeds whose contents are identical for everyone with access, which is where the load (G6) comes from.
- **Web-public links check the channel itself.** The PRD names `is_web_public_narrow`, which in this codebase only recognizes the "channels: web-public" search operator, not whether a given channel is web-public. Unsigned links instead require the channel to be currently web-public and the organization's spectator access enabled.
- **Feeds can only post where their creator could (FR-005, FR-018).** Otherwise a member could use a feed to post into announcement-only channels, or into private channels they can see the name of but not read.
- **Feed-derived content cannot mention people (FR-013).** Otherwise any outside website could trigger organization-wide notifications.
- **Feed-link secrets are replaced on deactivation (FR-037)** so links don't silently resume after reactivation; the user can copy new ones.
- **Creator keeps maintenance rights only while they can still access the channel (FR-017)**, so someone who left a private channel can't keep reading/changing its feeds' settings.

### Other assumptions

- Channel subscribers who maintain feeds must be permitted to post in the channel; guests who meet this rule may pause/resume/rename/retopic/change interval, but address/authentication/channel changes also need **Who can add feeds**, which cannot include guests by default.
- "Address host" in the feeds panel is the host name only; the full address (with hidden query values) appears in the edit form.
- Topic feed links include a message anchor so they follow topic moves, matching how Zulip's own topic permalinks follow moves.
- Health-notice timing: "7 days of failures" is measured from the first failure of the current run of consecutive failures.
- The one-minute scheduling granularity of FR-009 is acceptable; intervals are not exact.
- Realm data exports include feeds (without secrets, per FR-024); feed-link secrets are not exported, so feed links must be re-copied after moving an organization to another server.
- Rate limits for preview and feed links use Zulip's existing rate-limiting system with conservative defaults operators can tune.
- PRD open questions are resolved as follows for this release: no `{category}` in topic templates (may be added at GA without breaking anything); no digest mode (FR-014's summary message is enough for now); JSON Feed links do not include reactions; **Copy feed link** is in the web/desktop app only, with mobile left to the mobile app team.
- Phasing per PRD: feeds in and feed links in beta (2027-03-29); OPML at GA (2027-06-07).
- Depends on: Zulip's existing outbound-fetch restrictions (Smokescreen), group-permission settings framework, system bots, message sending and narrow/search machinery, rate limiting, audit log, and event system.
