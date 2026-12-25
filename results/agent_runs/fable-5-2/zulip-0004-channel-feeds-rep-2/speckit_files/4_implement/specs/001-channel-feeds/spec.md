# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Channel Feeds: bring the web's updates into your topics, and take any Zulip view with you to your feed reader." (Approved for build at design review 2026-12-03; beta 2027-03-29, GA 2027-06-07.)

## Overview

Channel Feeds has two halves:

- **Feeds in.** A user subscribes a channel topic to an RSS, Atom or JSON Feed
  address from the Zulip UI. New items arrive as messages from a single,
  organization-wide **Feed Bot**. The feed belongs to the organization, not to
  the person who set it up, so it keeps running when people change roles or
  leave. This replaces the self-maintained `zulip_rss` script.
- **Feeds out.** Every view a user can open in Zulip (a channel, a topic,
  @-mentions, starred messages, a DM conversation, a search) has a **feed
  link** that can be pasted into any feed reader. Web-public channels and
  topics have a link anyone can use.

The PRD is the source for this specification. In a few places the PRD's
requirements conflict with each other, or would let a user read or post
content they are otherwise not allowed to. Those places are resolved here, and
each resolution is listed under
[Decisions that differ from the PRD](#decisions-that-differ-from-the-prd) so
that product and engineering leads can confirm them before planning.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a feed to a channel topic (Priority: P1)

A user who is allowed to add feeds opens a channel's menu (or the
organization's Channel feeds settings), pastes a feed address, optionally
enters credentials, picks a channel and topic, previews the three newest
items, and saves. The three newest items are posted by the Feed Bot; from then
on only new items are posted, on the chosen interval.

**Why this priority**: This is the core of "feeds in, no script" (G1). Nothing
else in the incoming half has value without it.

**Independent Test**: Point a feed at a test feed address, preview it, save
it, publish a new item at the source, and confirm it appears once as a message
in the chosen topic within one polling interval.

**Acceptance Scenarios**:

1. **Given** a user who is in the organization's "Who can add feeds" group and
   who can post in #engineering, **When** they add a valid RSS, Atom or JSON
   Feed address for #engineering and click Preview, **Then** they see the
   three newest items rendered as they will appear as messages.
2. **Given** a successful preview, **When** the user saves, **Then** exactly
   the three newest items are posted to the topic by the Feed Bot, older items
   are remembered and never posted, and later fetches post only items not seen
   before.
3. **Given** an address that does not return a feed, **When** the user clicks
   Preview, **Then** the preview shows the HTTP status and up to the first
   2,000 characters of what the site returned, displayed as inert plain text.
4. **Given** a user who is not in the "Who can add feeds" group, **When** they
   try to add or preview a feed (in the UI or through the API), **Then** the
   request is refused.
5. **Given** a channel where the user is not allowed to post (for example an
   announcement channel restricted to administrators) or whose content the
   user cannot access, **When** they try to add a feed to it, **Then** the
   channel is not offered in the picker and the request is refused if made
   directly.
6. **Given** a private channel the user is subscribed to and can post in,
   **When** they save a feed for it, **Then** the Feed Bot is able to post
   there and the feed's messages appear like any other message in the channel.
7. **Given** a feed that requires a login, **When** the user chooses Basic or
   Header token authentication and saves, **Then** the feed fetches with those
   credentials and the credentials are never shown again to anyone.
8. **Given** a feed that publishes 25 new items between two fetches, **When**
   the fetch runs, **Then** 10 item messages are posted followed by one
   "and 15 more" message.

---

### User Story 2 - Feeds keep running and report their own health (Priority: P1)

A feed keeps posting regardless of what happens to the person who created it.
When a feed breaks, the channel finds out from a notice in the feed's topic
instead of from silence.

**Why this priority**: "The bot stopped posting" and "who owns this bot?" are
the first and third largest causes of `zulip_rss` support tickets (G2). A
built-in feature that stops silently would not solve the problem.

**Independent Test**: Create a feed, deactivate its creator, and confirm new
items still arrive. Make the source return errors and confirm a single notice
appears after the third consecutive failure and that the feed pauses after
seven days of failure.

**Acceptance Scenarios**:

1. **Given** a running feed, **When** its creator is deactivated, changes
   role, or unsubscribes from the channel, **Then** the feed keeps posting and
   still shows that person as its creator.
2. **Given** a running feed, **When** three consecutive fetches fail, **Then**
   the Feed Bot posts one notice in the feed's topic describing the failure,
   and does not post further notices for the same run of failures.
3. **Given** a feed that has failed continuously for 7 days, **When** the next
   fetch fails, **Then** the feed is paused and the existing notice is updated
   to say so.
4. **Given** a feed whose source answers "not modified", **When** it is
   fetched, **Then** nothing is posted and the fetch counts as successful.
5. **Given** a feed whose source permanently redirects to a new address on the
   same site, **When** it is fetched, **Then** the stored address is updated
   and already-posted items are not reposted.
6. **Given** a failing feed that recovers, **When** a fetch succeeds, **Then**
   the failure count resets and a later run of failures produces a new notice.

---

### User Story 3 - Follow a Zulip view in a feed reader (Priority: P1)

A user opens any view they can see in Zulip, chooses **Copy feed link** from
the view menu, and pastes the link into a feed reader such as Outlook's RSS
folder or Feedly. The reader shows the 50 newest messages in that view and
keeps up to date. The link shows exactly what the user could see in Zulip at
the moment the reader asks, and nothing more.

**Why this priority**: This is the whole outgoing half (G4) and ships in beta
together with feeds in. It is also the part of the feature that exposes
message content outside a logged-in session, so it must be right from the
first release.

**Independent Test**: Copy the feed link for a topic, load it without being
logged in, and confirm it returns the newest messages. Remove the user from
the channel and confirm the same link still loads without an error but
contains no messages from that channel.

**Acceptance Scenarios**:

1. **Given** a user viewing their @-mentions, a channel, a topic, starred
   messages, a DM conversation, a group DM or a search, **When** they open the
   view menu, **Then** **Copy feed link** is offered and copies a link for
   that view.
2. **Given** a copied feed link, **When** a feed reader requests it without
   any Zulip login, **Then** it receives the 50 newest messages the user can
   see in that view, newest first, each with rendered content, sender name and
   avatar, timestamp and a link to the message in Zulip.
3. **Given** a feed link for a topic in a private channel, **When** the user
   is later unsubscribed from that channel, **Then** the link continues to
   return a valid feed with no error, and that feed contains no messages the
   user can no longer see in Zulip.
4. **Given** a feed link for a channel or topic, **When** the channel is
   renamed, the topic is renamed, the channel is archived and unarchived, or
   the user changes their name, email or settings, **Then** the link keeps
   working without the user copying a new one.
5. **Given** two users with feed links for "their @-mentions", **When** both
   links are requested within the same few minutes, **Then** each receives
   only their own mentions.
6. **Given** a feed link belonging to one user, **When** someone alters the
   view in the link, the user ID, or the signature, **Then** the request is
   answered exactly as if the link did not exist.
7. **Given** a user who clicks **Reset my feed links**, **When** any of their
   previously copied links is requested, **Then** it no longer works, and
   newly copied links do.
8. **Given** a deactivated user (or a deactivated organization), **When** any
   of their feed links is requested, **Then** it no longer works.
9. **Given** a message that is edited or deleted, **When** the feed is next
   refreshed, **Then** the item is updated or removed within five minutes.
10. **Given** a web-public channel or topic, **When** a user chooses **Copy
    feed link**, **Then** they are also offered a public link that works for
    anyone, and that link returns only web-public content.
11. **Given** a public link for a channel that later stops being web-public,
    **When** the link is requested, **Then** it stops working immediately.
12. **Given** a feed link with `.json` in place of `.atom`, **When** it is
    requested, **Then** the same content is returned as JSON Feed.

---

### User Story 4 - Maintain a feed you live with (Priority: P2)

Carmen is on call in #infra. A feed someone on another team added last year
is posting duplicates. She opens the channel's feeds panel, pauses the feed,
updates its address to the new host, and resumes it. Nothing that was already
posted is posted again.

**Why this priority**: "On-call can fix a noisy feed" is a design-partner
requirement, but a feed can be added and run without it.

**Independent Test**: As a channel subscriber who did not create a feed,
pause it, change its topic and address, resume it, and confirm no item is
reposted.

**Acceptance Scenarios**:

1. **Given** a feed posting into #infra, **When** a subscriber of #infra who
   is allowed to post there opens the channel's feeds panel, **Then** they see
   every feed posting into the channel with its name, address host, topic,
   last fetch status and creator.
2. **Given** that subscriber, **When** they pause, resume, rename, change the
   topic or interval of, or delete the feed, **Then** the change takes effect
   and is recorded.
3. **Given** a feed that has posted items, **When** its address is changed or
   it is moved to another channel, **Then** it keeps its history, settings and
   creator, and no previously posted item is reposted.
4. **Given** a feed with saved credentials, **When** anyone changes its
   address without entering credentials again, **Then** the saved credentials
   are removed and the editor is told the feed now has no authentication.
5. **Given** a subscriber who cannot post in the channel (for example in an
   announcement channel), or a guest, **When** they open the feeds panel,
   **Then** they can see the feeds but cannot change them.
6. **Given** a feed's creator who has since lost access to the channel,
   **When** they try to edit the feed, **Then** the request is refused.
7. **Given** a maintainer who wants to move a feed to another channel,
   **When** the destination is a channel they cannot post in or cannot access,
   **Then** the move is refused.
8. **Given** an organization administrator, **When** they open
   **Organization settings → Channel feeds**, **Then** they can pause, resume
   or delete any feed in the organization.

---

### User Story 5 - Feeds from the company network (Priority: P2)

Mikkel, an administrator of a self-hosted organization, adds the Jenkins feed
at `http://jenkins.corp.northwind.local/rssLatest`. The preview fails because
the address is not on the public internet. Because the server's operator has
allowed company-network feeds and Mikkel is an administrator, the preview
offers **This feed is on our company network**. He ticks it, the preview
succeeds, and he saves.

**Why this priority**: "Can't reach our intranet feed" is the second largest
cause of `zulip_rss` tickets (G3), but it matters only to self-hosted
installations and depends on Story 1.

**Independent Test**: On a server whose operator has allowed company-network
feeds, mark a feed for an internal host as an administrator and confirm it
fetches. Confirm a non-administrator cannot mark a feed, cannot repoint a
marked feed, and that a marked feed cannot be led to another host.

**Acceptance Scenarios**:

1. **Given** a server whose operator has allowed company-network feeds,
   **When** an organization owner or administrator previews an address that
   is only reachable from the server's network, **Then** the preview offers
   the company-network option, and with it ticked the preview succeeds.
2. **Given** a user who is not an owner or administrator, **When** they
   preview, add or edit a feed, **Then** the company-network option is not
   offered and is refused if requested directly.
3. **Given** a server whose operator has not allowed company-network feeds
   (including every Zulip Cloud organization), **When** anyone previews, adds
   or edits a feed, **Then** the option is not offered and is refused if
   requested directly.
4. **Given** a company-network feed, **When** a user who is not an owner or
   administrator tries to change its address, **Then** the change is refused;
   they can still pause it, resume it, and change its name, topic and
   interval.
5. **Given** a company-network feed, **When** the internal site redirects to
   a different host, **Then** the redirect is not followed, the fetch counts
   as failed, and the stored address is not changed.
6. **Given** any feed, marked or not, **When** its address (or any redirect)
   resolves to the Zulip server itself, to a link-local address, or to a
   cloud-provider metadata address, **Then** the fetch is refused.
7. **Given** a company-network feed, **When** it is listed in the feeds
   panel, **Then** a small building icon marks it.

---

### User Story 6 - Organization and server controls (Priority: P2)

An organization owner decides who may add feeds. An instance operator decides
whether Channel Feeds is available on their server at all, whether
company-network feeds are allowed, and provides the key that protects feed
credentials.

**Why this priority**: The defaults make the feature usable without touching
these controls, but they are needed before the feature is safe to enable for
every organization.

**Independent Test**: Change "Who can add feeds" to administrators only and
confirm members can no longer add feeds. Turn Channel Feeds off server-wide
and confirm no feed is fetched and no feed link is served.

**Acceptance Scenarios**:

1. **Given** a new organization, **When** nothing has been changed, **Then**
   "Who can add feeds" is Members.
2. **Given** an owner who sets "Who can add feeds" to a specific group,
   **When** a user outside that group tries to add a feed, **Then** they are
   refused; existing feeds keep running.
3. **Given** a server where Channel Feeds is turned off, **When** a user
   opens any channel or view menu, **Then** no feed options are shown, no
   feeds are fetched, and feed links are answered as if they did not exist.
4. **Given** a server with no credentials key configured, **When** a user
   tries to save a feed with authentication, **Then** the request is refused
   with an explanation, and feeds without authentication still work.
5. **Given** an organization on a plan that does not include Channel Feeds,
   **When** a user opens the feature, **Then** feeds cannot be added.

---

### User Story 7 - Move feeds between organizations (Priority: P3, GA)

Halden is consolidating three faculty organizations into one. An
administrator exports each organization's feeds as an OPML file and imports
the files into the new organization, with each feed landing in the channel of
the same name.

**Why this priority**: Scheduled for GA, after the beta. Useful for
consolidation and migration, but not needed to run feeds.

**Independent Test**: Export feeds from one organization, import the file
into another that has channels with the same names, and confirm the feeds are
created with the same names, addresses, topics and intervals.

**Acceptance Scenarios**:

1. **Given** an organization with feeds, **When** an owner or administrator
   chooses **Export OPML**, **Then** they download a file listing each feed's
   name, address, channel name, topic, interval and authentication type.
2. **Given** an exported file, **When** anyone inspects it, **Then** it
   contains no passwords, tokens or header values.
3. **Given** an OPML file from Zulip or from any feed reader, **When** an
   owner or administrator imports it, **Then** each entry is matched to a
   channel by name, and unmatched entries go to a channel chosen at import
   time.
4. **Given** an imported entry whose original feed used authentication,
   **When** the import finishes, **Then** that feed is created paused and
   marked as needing credentials, and starts once someone enters them.
5. **Given** an imported file that claims a feed is on the company network,
   **When** it is imported, **Then** the feed is created without that mark.
6. **Given** a user who is not an owner or administrator, **When** they try
   to export or import, **Then** the request is refused.

---

### User Story 8 - Replace an existing RSS bot (Priority: P3)

An organization with an active `zulip_rss` bot follows a link from the RSS
integration page and replaces the bot with a channel feed.

**Why this priority**: Adoption aid; the feature works without it.

**Independent Test**: In an organization with an RSS bot, follow the link and
confirm the add-feed form opens for the bot's channel and that the bot can be
deactivated once the feed is saved.

**Acceptance Scenarios**:

1. **Given** an organization with an active RSS bot, **When** a user allowed
   to add feeds follows "Replace this bot with a channel feed", **Then** the
   add-feed form opens with the bot's most recent channel and topic filled
   in, and the user supplies the feed address.
2. **Given** the feed has been saved, **When** the user is the bot's owner or
   an administrator, **Then** they are offered to deactivate the bot.

---

### Edge Cases

- **Items without an identifier**: an item with no `guid`/`id` is identified
  by its link; an item with neither is identified by its title and date so it
  is not reposted on every fetch.
- **The same item changes** (a corrected title): it is not reposted.
- **Oversized or slow responses**: a response larger than 2 MB (after
  decompression) or slower than 10 seconds counts as a failed fetch.
- **Hostile feed documents**: deeply nested or self-expanding documents, and
  documents that refer to external resources, are rejected without consuming
  unbounded time or memory and without the server fetching anything else.
- **Feed content that looks like Zulip syntax**: an item whose title or
  summary contains `@**all**`, a user or group mention, or widget syntax is
  posted as plain text and notifies nobody.
- **Topic template output**: when `{feed}` or `{author}` is empty, too long,
  or contains characters not allowed in a topic, the topic is cleaned up and
  truncated; when the result is empty, the feed's name is used.
- **Channel archived or deleted**: the feed is paused; it is listed for
  administrators and resumes only when someone resumes it after the channel
  is unarchived.
- **Feed Bot cannot post** (removed from a private channel, or posting
  blocked): counts as a failed fetch for health purposes; the notice goes to
  administrators' feed list rather than the channel.
- **Address with an embedded username and password**
  (`https://user:pass@host/`): refused, with a prompt to use Authentication.
- **Credentials over an unencrypted connection**: an `http` address with
  authentication is refused unless the feed is a company-network feed, where
  the user sees a warning and may proceed.
- **Permanent redirect to a different site**: followed for that fetch (for
  feeds that are not company-network feeds), without credentials, but the
  stored address is not changed and maintainers are told the feed has moved.
- **Credentials key lost or changed**: feeds with authentication fail with a
  clear status until credentials are re-entered; other feeds are unaffected.
- **Feed link for a view that no longer exists** (a deleted channel): returns
  a valid, empty feed, identical to the response for a view the user cannot
  see.
- **Feed link for a search**: evaluated as the user at request time, with the
  same results the user would see in the app.
- **Private channels with protected history**: the feed contains only
  messages the user could see in the app (for example, only those sent since
  they joined).
- **Messages with uploaded files or images**: the feed item links to them,
  and opening them requires logging in exactly as it does from the app; a
  feed link never grants access to a file.
- **Very frequent polling** of a feed link: served from a short-lived copy;
  excessive request rates are limited without affecting other users.
- **Organization at its feed limit**: adding or importing another feed is
  refused with an explanation.
- **Import of a huge or malformed OPML file**: refused with an explanation,
  with nothing partially created.

## Requirements *(mandatory)*

Numbers in parentheses refer to the PRD (for example "PRD FR-3", "PRD §6.3").

### Functional Requirements

#### Adding feeds

- **FR-001**: System MUST let a user in the organization's "Who can add
  feeds" group create a feed from a channel's menu and from the
  organization's Channel feeds settings. (PRD §4.1)
- **FR-002**: System MUST read RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1,
  and identify items by `guid`/`id`, falling back to the item link.
  (PRD FR-1)
- **FR-003**: A feed MUST have: a name (default: the feed's title), an
  address (`http` or `https` only), a channel, a topic (default: the feed's
  title; may contain `{feed}` and `{author}`), a polling interval of 5, 15,
  30 or 60 minutes (default 15), and authentication of none, Basic (username
  and password) or Header token (header name and value). (PRD FR-2)
- **FR-004**: System MUST allow a feed to be created in, or moved to, a
  channel only when the acting user can access that channel's content and is
  allowed to post in it. The channel picker MUST list only such channels, and
  the same rule MUST be enforced for requests made outside the UI.
  (PRD FR-4, narrowed; see D-3)
- **FR-005**: When a feed is saved for a private channel, System MUST make
  the Feed Bot able to post there. This MUST NOT give any person access to
  the channel. (PRD FR-4)
- **FR-006**: **Preview** MUST fetch the address immediately with the entered
  settings, under the same rules and limits as a scheduled fetch, and show
  the three newest items rendered as messages. (PRD FR-3)
- **FR-007**: When a preview response cannot be read as a feed, the preview
  MUST show the HTTP status and at most the first 2,000 characters of the
  response body, as inert plain text, to the person previewing only. The body
  excerpt MUST be omitted when the request used credentials that the person
  previewing did not enter in that same preview. (PRD FR-3; see D-5)
- **FR-008**: On save, System MUST post only the three newest items and
  remember older items so they are never posted. (PRD FR-5)
- **FR-009**: System MUST refuse a header name for Header token
  authentication that could alter how the request is routed or framed, and
  MUST refuse header names and values containing line breaks.
- **FR-010**: System MUST limit the number of feeds per organization and the
  rate of previews per user, and explain the limit when it is reached.

#### Running feeds

- **FR-011**: System MUST fetch each unpaused feed on its interval, reusing
  the previous response's cache validators so that unchanged feeds cost
  little. (PRD FR-6)
- **FR-012**: System MUST follow at most 5 redirects per fetch, applying
  every destination rule in this specification to each redirect target, not
  only to the original address. (PRD FR-6)
- **FR-013**: On a permanent redirect, System MUST update the stored address
  only when the new address is on the same site and does not move from an
  encrypted to an unencrypted connection. Otherwise the stored address MUST
  stay unchanged and maintainers MUST be told the feed has moved.
  (PRD FR-6, narrowed; see D-6)
- **FR-014**: System MUST post one message per new item: bold linked title,
  an author and date line, then the summary converted to Zulip formatting and
  truncated at 1,000 characters, as in PRD Appendix B. (PRD FR-7)
- **FR-015**: Content taken from a feed (title, author, summary, feed title,
  and anything substituted into the topic) MUST be treated as untrusted: it
  MUST NOT mention or notify any user or group, MUST NOT trigger wildcard
  notifications or interactive widgets, and links MUST be limited to `http`
  and `https`.
- **FR-016**: System MUST post at most 10 item messages per feed per fetch and
  summarise the remainder in one "and N more" message; the remainder MUST be
  remembered as seen. (PRD FR-8)
- **FR-017**: System MUST apply a 10-second time limit and a 2 MB size limit
  to every fetch, including previews, and MUST reject feed documents designed
  to exhaust time or memory. (PRD §6.2)
- **FR-018**: After 3 consecutive failed fetches, the Feed Bot MUST post one
  notice in the feed's topic giving the HTTP status or connection error.
  After 7 days of continuous failure the feed MUST be paused and the notice
  updated. (PRD FR-9)
- **FR-019**: The failure notice MAY include up to the first 500 characters of
  the response body, as inert plain text, only for feeds that have no
  authentication and are not company-network feeds. For all other feeds the
  notice MUST contain the status or error only. (PRD FR-9, narrowed; see D-5)
- **FR-020**: A feed MUST keep running when its creator is deactivated,
  changes role, or unsubscribes from the channel, and MUST continue to show
  that person as its creator. (PRD FR-10)
- **FR-021**: All feed messages and notices MUST be sent by the Feed Bot, a
  single system sender that is the same in every organization and is not
  tied to any person's account. (PRD §6.1)
- **FR-022**: Fetches for feeds that are not company-network feeds MUST be
  able to reach public internet addresses only, with the same restrictions
  the server already applies to its other outbound requests made on users'
  behalf. (PRD §6.2)

#### Maintaining feeds

- **FR-023**: A feed MUST be viewable by any user who can access the content
  of its channel, in the channel's feeds panel, which lists each feed's name,
  address host, topic, last fetch status, creator and company-network mark.
  (PRD FR-14, FR-16)
- **FR-024**: A feed MAY be paused, resumed, renamed, given a new topic or
  interval, or deleted by: organization owners and administrators; and any
  non-guest user who is subscribed to the feed's channel and allowed to post
  in it. The feed's creator has these rights on the same condition as any
  other user. (PRD FR-11, narrowed; see D-2)
- **FR-025**: Changing a feed's address, channel or authentication MUST
  additionally require that the acting user is in the "Who can add feeds"
  group, and, for a channel change, that FR-004 holds for the destination
  channel. (PRD FR-12, narrowed; see D-2, D-3)
- **FR-026**: The edit form and the API MUST accept the same fields as adding
  a feed, subject to FR-024, FR-025 and FR-034. (PRD FR-12)
- **FR-027**: Editing a feed MUST keep its identity: its history of seen
  items, its settings and its creator stay with it, so that changing its
  address or channel never reposts items already posted. (PRD FR-13)
- **FR-028**: Clients of users who can access a feed's channel MUST learn of
  feeds being added, changed and removed without reloading. These updates
  MUST carry the same information, and only the same information, as the
  feeds panel. (PRD §8)

#### Feed credentials and addresses

- **FR-029**: Usernames, passwords, header names and header values entered
  for a feed MUST be write-only: after saving they MUST NOT be returned or
  displayed to anyone, including the person who entered them and
  administrators, and MUST NOT appear in the feeds panel, API responses, live
  updates, audit records, logs, error reports, failure notices, the OPML
  export or the organization's data export. Only the authentication type is
  shown. (PRD G5)
- **FR-030**: Saved passwords, tokens and header values MUST be stored
  encrypted with a key supplied by the instance operator. Feeds with
  authentication MUST NOT be saveable on a server without that key.
  (PRD §7, §9)
- **FR-031**: Saved credentials MUST be sent only to the site they were
  entered for. They MUST NOT be sent to a redirect target on a different
  site, and MUST NOT be sent over an unencrypted connection except for a
  company-network feed whose creator accepted a warning. (see D-6)
- **FR-032**: Whenever a feed's address is changed, its saved credentials
  MUST be removed unless new credentials are entered in the same edit.
  (see D-4)
- **FR-033**: Because many tools issue feed addresses that contain a personal
  token, the full address of a feed MUST be shown only to the feed's creator
  and to organization owners and administrators. Everyone else sees the
  address host only. The add form MUST tell the user who will be able to see
  the address. Addresses MUST NOT appear in failure notices or logs beyond
  the host. (PRD FR-14, §4.1; see D-7)

#### Company-network feeds

- **FR-034**: Marking a feed as **On our company network**, or removing the
  mark, MUST be possible only for organization owners and administrators,
  and only on a server whose instance operator has allowed company-network
  feeds. That server setting MUST be off by default and MUST NOT be available
  to organizations on Zulip Cloud. (PRD FR-15, narrowed; see D-1)
- **FR-035**: A company-network feed MUST be able to reach hosts on the
  server's own network, within any limits the instance operator has set on
  which networks or hosts are eligible. (PRD FR-15, §6.2)
- **FR-036**: No feed, marked or not, MUST ever be fetched from the Zulip
  server itself (loopback), from link-local addresses, or from cloud-provider
  metadata addresses. This MUST be decided on the address actually connected
  to, for the original address and for every redirect.
- **FR-037**: The mark applies to the feed's approved host. Only owners and
  administrators MAY change the address of a company-network feed, and
  redirects from a company-network feed to a different host MUST NOT be
  followed. (see D-1)
- **FR-038**: The preview's company-network option MUST be offered only to
  users who could save the mark under FR-034, and MUST be refused for
  everyone else even when requested directly. (PRD §4.3)
- **FR-039**: The company-network mark MUST be shown as a small building
  icon next to the feed wherever feeds are listed. (PRD FR-16)

#### Feed links for any view

- **FR-040**: The view menu of every view — channel, topic, @-mentions,
  starred, DM conversation, group DM, search — MUST offer **Copy feed link**,
  only for views the user can currently open. (PRD FR-17)
- **FR-041**: A feed link MUST have the form
  `https://<organization>/feed/<view path>.atom?u=<user id>&sig=<signature>`,
  where the view path is the same as in the view's own URL. Replacing `.atom`
  with `.json` MUST return JSON Feed 1.1. (PRD FR-18)
- **FR-042**: The signature MUST be verifiable only by the server, using a
  per-user secret that never leaves the server: it MUST NOT be sent to any
  client, shown in any UI, or included in any export. Links MUST be produced
  by the server, and only for a view the requesting user can open at that
  moment. (PRD FR-18, §7; see D-8)
- **FR-043**: A signature MUST be valid for exactly one user and one view. A
  link whose user, view or signature has been altered in any way MUST be
  answered identically to a link that never existed, whether the user is
  unknown, deactivated, or the signature is wrong. (PRD §6.3)
- **FR-044**: **Every request for a feed link MUST be answered with what the
  link's user is allowed to see in that view at the time of the request**,
  using the same access rules as the Zulip app, for every kind of view
  including channels and topics. A feed link MUST never return a message the
  user could not open in the app at that moment. (PRD FR-19, §6.3, corrected;
  see D-8)
- **FR-045**: When the user can no longer see a view (unsubscribed from a
  private channel, a guest removed from a channel, the channel deleted), the link MUST still return a valid, empty feed with a
  success status, so that feed readers do not drop it, and MUST NOT reveal
  whether the view exists. (PRD FR-19, §4.4; see D-8)
- **FR-046**: Feed links MUST keep working, without being copied again,
  through channel renames, topic moves and renames, archiving and
  unarchiving, and changes to the user's subscriptions, name, email and
  settings. (PRD FR-19)
- **FR-047**: A user's feed links MUST stop working when the user chooses
  **Reset my feed links** in their personal settings, when their account is
  deactivated, and when the organization is deactivated. Reset MUST take
  effect immediately, including for any stored copy of a feed. (PRD FR-19)
- **FR-048**: A feed MUST contain the 50 newest messages in the view, newest
  first, each with rendered content, sender name and avatar, timestamp and a
  link to the message in Zulip. It MUST NOT contain information the user
  could not see in the app (for example, other users' email addresses hidden
  by the organization's settings), and MUST NOT make uploaded files
  accessible without logging in. (PRD FR-20)
- **FR-049**: Message edits MUST update the item and deleted messages MUST
  disappear from the feed within 5 minutes. (PRD FR-20)
- **FR-050**: For channels and topics that are web-public, **Copy feed link**
  MUST also offer a link without user and signature that anyone can use. Such
  a link MUST return only what a logged-out visitor could see in the app,
  MUST be checked on every request, and MUST stop working as soon as the
  channel is no longer web-public or the organization turns off logged-out
  access. (PRD FR-21)
- **FR-051**: To keep load low, a rendered feed MAY be reused for up to 5
  minutes, and readers that already have the current version MUST be told
  "not modified". A stored copy MUST NOT be served to anyone other than the
  user it was rendered for, except that copies containing only web-public
  content MAY be shared among all readers. The access check in FR-043,
  FR-044 and FR-050 MUST happen on every request, before any stored copy is
  used. (PRD §6.3, corrected; see D-9)
- **FR-052**: Responses to signed feed links MUST be marked so that shared
  caches between the server and the reader do not store them.
- **FR-053**: Feed-link requests MUST be rate-limited per link and per
  requesting address, so that polling by one reader or guessing of signatures
  cannot degrade the service for others.
- **FR-054**: A feed link MUST give read-only access to its one view and
  nothing else: it MUST NOT log anyone in or be accepted anywhere else in the
  product. **Copy feed link** for any view that is not web-public MUST tell
  the user that anyone who has the link can read that view.
- **FR-055**: Organization owners and administrators MUST be able to turn
  off feed links for content that is not web-public for their organization.
  Turning it off MUST stop existing signed links from returning content.
  Default: on. (addition; see D-10)

#### Export and import (GA)

- **FR-056**: Owners and administrators MUST be able to download the
  organization's feeds as an OPML 2.0 file containing each feed's name,
  address, channel name, topic, interval and authentication type. The file
  MUST NOT contain passwords, tokens, usernames, header names or header
  values. (PRD FR-22, corrected; see D-11)
- **FR-057**: Owners and administrators MUST be able to import an OPML file
  produced by Zulip or by any feed reader. Entries are matched to channels by
  name; unmatched entries go to a channel chosen at import time. (PRD FR-23)
- **FR-058**: Each imported feed MUST satisfy the same rules as a feed added
  by hand by the importing user (FR-003, FR-004, FR-010, FR-036). An entry
  that fails is skipped and reported; the import reports how many feeds were
  created and why any were skipped.
- **FR-059**: An imported feed whose entry declares authentication MUST be
  created paused and flagged as needing credentials. An imported feed MUST
  NOT be created as a company-network feed, whatever the file says.
- **FR-060**: Import MUST limit the file's size and number of entries, MUST
  NOT post a backlog (FR-008 applies to each imported feed), and MUST reject
  files designed to exhaust time or memory or to make the server read other
  resources.

#### Organization, server and rollout

- **FR-061**: Organizations MUST have a "Who can add feeds" setting that
  takes a user group, defaults to Members, and cannot be set to include
  guests. Only owners and administrators can change it. (PRD §3, §7)
- **FR-062**: Instance operators MUST be able to turn Channel Feeds on or off
  for the whole server (default on). When off: no feed options are shown, no
  feeds are fetched, and feed links are answered as if they did not exist.
  (PRD §9)
- **FR-063**: Instance operators MUST have a credentials key generated at
  installation and stored with the server's other secrets. (PRD §9)
- **FR-064**: Channel Feeds MUST be available on Zulip Cloud Standard and
  Plus and on all self-hosted plans. (PRD §9)
- **FR-065**: Every capability in this specification that is available in
  the web app MUST be available through the documented API with the same
  permission checks, and the API documentation MUST record when it was
  introduced. (PRD §8)
- **FR-066**: The RSS integration help page MUST link organizations with an
  active RSS bot to a guided replacement that opens the add-feed form and
  offers to deactivate the bot afterwards. The bot's own key MUST NOT be
  reused or displayed. (PRD §9)
- **FR-067**: Help center documentation MUST cover adding and maintaining
  feeds, company-network feeds, feed links and resetting them, and
  export/import.

#### Audit and measurement

- **FR-068**: System MUST record, with who and when: feed created; feed
  updated (names of changed fields only, never values of credentials); feed
  deleted; company-network mark changed; a user's feed links reset; feeds
  exported; feeds imported; and the organization's feed-link setting changed.
  (PRD §10, extended)
- **FR-069**: System MUST measure feeds per organization, items posted per
  day, fetch failures by cause, feed-link requests per day and the share of
  feed-link requests answered from a stored copy. Measurements MUST NOT
  include feed content, addresses beyond the host, or link signatures.
  (PRD §10)
- **FR-070**: Feed-link signatures MUST be treated as credentials: they MUST
  NOT be written to application logs, error reports or analytics.

### Key Entities *(include if feature involves data)*

- **Channel feed**: An organization-owned subscription of one channel topic
  to one external feed address. Has a name, address, channel, topic template,
  polling interval, authentication type, protected credentials, a
  company-network mark, a paused state, the person who created it (for
  display only), creation date, and fetch state (last fetch time and status,
  consecutive failures, cache validators). Belongs to exactly one
  organization.
- **Seen feed item**: A record that a particular item of a particular feed
  has been seen, and which message (if any) it was posted as. Unique per feed
  and item, so no item is posted twice. Stays with the feed when the feed is
  edited or moved.
- **Feed Bot**: The single system sender of all feed messages and health
  notices.
- **Feed-link secret**: A per-user secret, held only by the server, from
  which that user's feed-link signatures are derived. Replaced when the user
  resets their feed links.
- **Feed link**: A URL for one view and one user (or, for web-public content,
  no user) that returns that view's newest messages as Atom or JSON Feed. Not
  stored; valid as long as its signature matches the user's current secret.
- **"Who can add feeds" setting**: An organization setting naming the group
  of users who may add feeds and change a feed's address, channel or
  authentication.
- **Server settings**: Channel Feeds on/off; company-network feeds allowed
  (and for which networks); the credentials key.
- **Audit record**: An entry in the organization's audit trail for each
  action in FR-068.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can go from pasting a feed address to seeing its first
  three items in a topic in under 2 minutes, without leaving Zulip or running
  any script.
- **SC-002**: A new item published by a source appears in its topic within
  one polling interval plus 2 minutes, for at least 99% of items.
- **SC-003**: No feed item is ever posted twice to the same feed, including
  after the feed's address or channel is changed.
- **SC-004**: A feed whose creator has been deactivated continues to post new
  items with no action by anyone.
- **SC-005**: Every feed that fails three times in a row produces exactly one
  notice in its topic.
- **SC-006**: In testing, no feed link ever returns a message that its user
  could not open in the Zulip app at the time of the request, for every kind
  of view and after every kind of access change (0 exceptions).
- **SC-007**: In testing, no request for one user's feed link ever returns
  content rendered for another user (0 exceptions).
- **SC-008**: After a user is removed from a private channel, their existing
  feed links for it contain none of its messages on the very next request,
  and their feed reader reports no error.
- **SC-009**: A saved password, token or header value cannot be retrieved by
  any user through any screen, API response, export, notice or log
  (0 occurrences in review and testing).
- **SC-010**: A user who is not an owner or administrator cannot cause the
  server to fetch an address that is not on the public internet, and nobody
  can cause it to fetch from the server itself or from a metadata address
  (0 successes in testing).
- **SC-011**: A channel feed followed by 500 readers polling every minute,
  and an organization with 500 feeds, each add no user-noticeable delay to
  sending and reading messages.
- **SC-012**: At GA + 90 days: 25% of Standard and Plus organizations have at
  least one active feed; support tickets mentioning `zulip_rss` are down 70%;
  over 90% of feed-link requests are answered without re-rendering the feed.
- **SC-013**: An administrator can move 100 feeds from one organization to
  another with one export and one import, re-entering only credentials.

## Assumptions

### Decisions that differ from the PRD

Nobody was available to answer questions while this specification was
written. Each item below is a place where the PRD was followed in intent but
not to the letter, with the reason. **These need confirmation from the product
manager and engineering leads before planning.**

- **D-1. Company-network feeds are gated by the instance operator and tied to
  the approved host** (FR-034 – FR-038). The PRD lets any organization
  administrator mark a feed and then fetches it from the server's own network
  with none of the usual restrictions. An organization administrator is not
  the server's operator: on Zulip Cloud "the server's network" is Zulip's own
  infrastructure, and anyone can create an organization and be its
  administrator. Even on a self-hosted server, combined with PRD FR-11/FR-12
  (any channel subscriber may change a feed's address) and PRD FR-3/FR-9
  (response bodies are shown in previews and posted into the channel), any
  channel member could have read pages from internal services by repointing
  a marked feed. Resolution: off by default and operator-enabled, never on
  Zulip Cloud; the server itself and metadata addresses are always excluded;
  only administrators can change a marked feed's address; marked feeds do not
  follow redirects to other hosts. Cost: Northwind's on-call engineer can
  pause a company-network feed but needs an administrator to repoint it, and
  operators do one-time setup (not per host).
- **D-2. Maintaining a feed requires being able to post in its channel**
  (FR-024, FR-025). PRD FR-11 gives every subscriber full edit rights. In a
  channel where only some people may post (Halden's #announcements, with
  6,400 subscribers), that would let any subscriber repoint the feed to an
  address they control and so post arbitrary content to everyone as the Feed
  Bot. Resolution: maintainers are administrators plus non-guest subscribers
  who may post in the channel; changing address, channel or authentication
  also requires being in "Who can add feeds". The feed's creator has no
  special rights once they lose access to the channel. Carmen's scenario
  (PRD §4.2) is unaffected.
- **D-3. A feed can only be put into a channel the user may post in**
  (FR-004). PRD FR-4 allows "any channel in the channel picker", which lists
  channels the user can *see*. Since the Feed Bot posts regardless of the
  channel's posting rules, that would bypass them.
- **D-4. Changing a feed's address removes its saved credentials** (FR-032).
  PRD FR-12 allows the address to change while credentials are kept, which
  would let anyone who can edit a feed send its saved password or token to a
  server of their choosing.
- **D-5. Response-body excerpts are restricted** (FR-007, FR-019). PRD FR-3
  and FR-9 always show the response body. For feeds with saved credentials
  or on the company network, that would show channel members content they
  could not fetch themselves. Those feeds show the status or error only.
  Excerpts are always shown as inert text.
- **D-6. Redirects do not carry credentials to another site, and a permanent
  redirect to another site is not adopted automatically** (FR-013, FR-031).
  PRD FR-6 updates the stored address on any permanent redirect.
- **D-7. Full feed addresses are visible only to the creator and
  administrators** (FR-033). The PRD notes that many feed addresses contain a
  personal token (§4.1) and shows only the host in the panel (FR-14), but
  does not say who can read the full address through the API.
- **D-8. Feed links always reflect the user's current access** (FR-042,
  FR-044, FR-045). PRD FR-19 and §4.4 say links keep working after a user is
  unsubscribed, and PRD §6.3 builds channel and topic feeds without checking
  the user's access at all. Together these would let a person removed from a
  private channel (or who was never in it, if they could obtain a signature)
  keep reading it indefinitely; for Copperleaf that is a ward handover topic.
  Resolution: the link keeps *working* (a valid feed, no error, so the reader
  does not drop it, which is the stated reason for FR-19) but contains only
  what the user may see now. In PRD §4.4, Outlook keeps showing Raj's
  #ward-7 folder without errors, with no new messages after he leaves.
- **D-9. Stored copies of feeds are never shared between users, except for
  web-public content** (FR-051). PRD §6.3 keys stored feeds on the view path
  alone. Paths such as "my @-mentions", "starred" or "DMs with user 12" are
  the same text for every user, so one user's feed would have been served to
  another. The PRD's load goal (G6) is kept for the case that motivated it,
  popular web-public channels; private views are stored per user. The 90%
  target in SC-012 should be re-checked against this.
- **D-10. Organizations can turn off feed links for non-public content**
  (FR-055). Not in the PRD. A feed link gives standing access to message
  content without a login, outside the organization's sign-in and session
  policies; regulated organizations need a way to decline that. Default on,
  so behaviour matches the PRD unless an administrator changes it.
- **D-11. The OPML export contains no credentials** (FR-056, FR-059). PRD
  FR-22 says the export includes authentication "without re-entering
  anything", while PRD G5 says credentials never appear in any export. G5
  wins: the export records only the authentication type, and imported feeds
  that need credentials are created paused until they are entered. PRD §4.5
  therefore holds for feeds without authentication only.

### Other assumptions

- PRD open questions are resolved for this release as: no `{category}` in
  topic templates (Q1); no digest mode, FR-016 is sufficient (Q2); feed links
  do not include reactions (Q3); **Copy feed link** is web and desktop only,
  not mobile (Q4).
- Phasing follows the PRD: Stories 1–6 in beta, Story 7 (OPML) at GA. Story 8
  may ship at either.
- The limit in FR-010 defaults to 500 feeds per organization and is
  adjustable by the instance operator; preview and feed-link rate limits
  follow the server's existing limits for comparable requests.
- "The same site" in FR-013 and FR-031 means the same scheme, host and port.
- A "failed fetch" is a connection error, a timeout, an oversized response, a
  refused destination, an error status, or a response that cannot be read as
  a feed. "Not modified" is a success.
- When a user adds a feed to a public channel they are not subscribed to but
  may post in, that is allowed; they will be able to maintain it only while
  FR-024 holds for them.
- The Feed Bot's messages follow the channel's normal retention and
  notification settings, and are not counted as any person's activity.
- Feed links show the user's view as the app would, apart from being limited
  to the 50 newest messages; muting preferences are not applied.
- A feed stays running if the person who added it later loses the right to
  post in the channel; anyone covered by FR-024 can pause or delete it.
- The organization's data export includes feeds without credentials and does
  not include feed-link secrets; after an import, feeds needing credentials
  are paused and all users' feed links must be copied again.
- The RSS-bot replacement (Story 8) cannot read the old script's
  configuration, which lives on the customer's machine, so the user supplies
  the feed address.
- Existing Zulip concepts are reused as they are: user groups for permission
  settings, channel posting and access rules, web-public channels and
  logged-out access, the audit trail, and the server's existing protection
  for outbound requests.
- Out of scope, as in the PRD: posting to external feeds or sites;
  full-article scraping; podcasts and media beyond a link; an in-app reader;
  feeds shared across organizations.
