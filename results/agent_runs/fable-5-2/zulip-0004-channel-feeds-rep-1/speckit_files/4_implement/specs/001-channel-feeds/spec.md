# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Channel Feeds (approved for build, design review 2026-12-03): bring the web's updates into your topics (subscribe a channel topic to an RSS, Atom or JSON Feed address from the Zulip UI), and take any Zulip view with you to your feed reader (a feed link for every view). Covers adding, running and maintaining feeds, company-network feeds, feed links for any view, and OPML export/import."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a feed to a channel topic (Priority: P1)

A member who is allowed to add feeds opens a channel's menu (**⋮ → Add a feed**) or **Organization settings → Channel feeds → Add feed**, pastes a feed address, picks a channel and topic, optionally enters credentials, previews the three newest items as they will appear, and saves. The three newest items are posted by the Feed Bot; from then on only new items arrive, as one message each, without anyone running a script or owning a bot.

**Why this priority**: This is the core "feeds in" value (G1, G2) and the most requested capability (488 votes, 212 support tickets about the script it replaces). Everything else about incoming feeds builds on it.

**Independent Test**: With a test feed address, add a feed to a channel, confirm the preview, save, confirm three messages appear, publish a new item in the test feed and confirm exactly one new message arrives within the polling interval.

**Acceptance Scenarios**:

1. **Given** a user in the **Who can add feeds** group who can post in #announcements, **When** they paste a valid RSS, Atom or JSON Feed address and click **Preview**, **Then** the three newest items are shown rendered as they will be posted, and the name and topic default to the feed's title.
2. **Given** a successful preview, **When** the user clicks **Save**, **Then** the three newest items are posted by the Feed Bot in the chosen topic, older items are remembered and never posted, and the feed appears in the channel's feeds panel.
3. **Given** a saved feed, **When** the source publishes new items, **Then** each new item is posted once, within one polling interval, in the message format of FR-014.
4. **Given** an address that does not return a feed, **When** the user clicks **Preview**, **Then** the preview shows the HTTP status and the first 2,000 characters of what the site returned, as inert plain text.
5. **Given** a feed that needs a login, **When** the user chooses *Basic* or *Header token* authentication and saves, **Then** the feed is fetched with those credentials and the secret values are never displayed again to anyone.
6. **Given** a user who is not in the **Who can add feeds** group, or who is not allowed to post in the chosen channel, **When** they try to add a feed there, **Then** the request is refused and no feed is created.
7. **Given** a feed whose creator is later deactivated, changes role or unsubscribes from the channel, **When** the source publishes new items, **Then** the feed keeps posting and still shows its creator for reference.

---

### User Story 2 - Follow any Zulip view in a feed reader (Priority: P1)

Any user, including a guest, opens a view they can see — a channel, a topic, their @-mentions, starred messages, a DM conversation, a search — chooses **⋮ → Copy feed link**, and pastes the link into a feed reader. The reader shows the 50 newest messages of that view and keeps updating. The link keeps answering without errors as channels are renamed, topics move, and the user's subscriptions change; it always shows exactly what that user is allowed to read at the moment of the request, and nothing more.

**Why this priority**: This is the whole "feeds out" half of the feature (G4) and ships in the same beta. It is independent of incoming feeds and is the part with the highest confidentiality stakes.

**Independent Test**: Copy a feed link for a topic and for @-mentions, load both in a feed reader, send messages and confirm they appear; then remove the user's access to the channel and confirm the reader still gets a valid, error-free feed that contains none of the channel's messages.

**Acceptance Scenarios**:

1. **Given** a user viewing their @-mentions, **When** they choose **Copy feed link** and open the link in a feed reader without being logged in to Zulip, **Then** the reader shows their 50 newest @-mentions, newest first, each with rendered content, sender name and avatar, timestamp and a link to the message.
2. **Given** a working feed link for a channel, **When** the channel is renamed, archived or unarchived, or the user changes their name, email or settings, **Then** the same link keeps returning a valid feed.
3. **Given** a working feed link for a private channel topic, **When** the user is unsubscribed from that channel, **Then** the link keeps returning a valid feed without an error, but the feed contains no messages the user can no longer read in Zulip, and no channel name, topic name or other detail they can no longer see.
4. **Given** a feed link, **When** a message in the view is edited or deleted, **Then** the item is updated or removed in the feed within 5 minutes.
5. **Given** a user who clicks **Reset my feed links**, **When** any previously copied link of theirs is requested, **Then** it is refused, and newly copied links work.
6. **Given** a deactivated account or a deactivated organization, **When** any of that account's or organization's feed links is requested, **Then** it is refused.
7. **Given** a link whose user or signature has been altered, or that names a view of a different user, **When** it is requested, **Then** it is refused with the same response as a link that never existed.
8. **Given** two users with feed links for views with the same path (for example each one's @-mentions or starred messages), **When** both poll at the same moment, **Then** each receives only their own messages.
9. **Given** a web-public channel or topic, **When** a user chooses **Copy feed link**, **Then** they are also offered a link without personal parameters that anyone on the internet can use; **and when** the channel later stops being web-public, **Then** that link is refused from the next request on.
10. **Given** a view the user cannot currently open, **When** they look at the view menu, **Then** **Copy feed link** is not offered.

---

### User Story 3 - Maintain a feed you live with (Priority: P2)

Carmen is on call in #infra. A feed someone in another team added last year is posting duplicates. She opens **#infra → ⋮ → Channel feeds**, pauses the feed, updates its address to the new host and resumes it. The feed continues where it left off and nothing is reposted. When a feed breaks on its own, the channel sees a notice explaining what went wrong.

**Why this priority**: "Who owns this bot?" and "the bot stopped posting" are the top support causes. Feeds must be fixable by the people in the channel, but the feature is usable before this lands.

**Independent Test**: As a channel subscriber who did not create a feed, pause it, change its topic and interval, change its address, resume it, and confirm no previously posted item is posted again.

**Acceptance Scenarios**:

1. **Given** a feed posting into #infra, **When** a non-guest subscriber of #infra who did not create it pauses it, changes its name, topic or interval, or resumes it, **Then** the change is applied and recorded in the organization's audit log.
2. **Given** a feed whose address or channel is changed, **When** it next fetches, **Then** items already posted or remembered are not posted again.
3. **Given** a feed with saved credentials, **When** someone changes its address without entering new credentials, **Then** the saved credentials are removed from the feed and are never sent to the new address.
4. **Given** a maintainer who is not in the **Who can add feeds** group, **When** they try to change a feed's address, channel or authentication, **Then** the change is refused; pausing, resuming, renaming, changing topic or interval, and deleting are still allowed.
5. **Given** a maintainer moving a feed to another channel, **When** they are not allowed to post in the destination channel, **Then** the move is refused.
6. **Given** a feed that fails 3 fetches in a row, **When** the third failure happens, **Then** the Feed Bot posts one notice in the feed's topic with the HTTP status or connection error and the first 500 characters of the response; **and when** failures continue for 7 days, **Then** the feed is paused and the notice is updated to say so.
7. **Given** the channel's feeds panel, **When** anyone who can access the channel opens it, **Then** it lists each feed's name, address host, topic, last fetch status and creator.

---

### User Story 4 - Feeds from the company network (Priority: P3)

Mikkel, an organization administrator on a self-hosted server, adds the Jenkins feed from the company intranet. The preview fails because the site can't be reached from the internet. Because he is an administrator and the server's operator has allowed company-network feeds, the preview offers **This feed is on our company network**. He ticks it, the preview succeeds, and he saves.

**Why this priority**: Unblocks a key design partner and 48 tickets (G3), but only applies to self-hosted servers and depends on Story 1.

**Independent Test**: On a server where the operator has allowed company-network feeds, add an intranet feed as an administrator and see items arrive; confirm a non-administrator cannot set the mark, and that the same address is unreachable without the mark.

**Acceptance Scenarios**:

1. **Given** a server whose operator has allowed company-network feeds and an administrator whose preview failed to reach the address, **When** they tick **This feed is on our company network** and preview again, **Then** the preview succeeds and the saved feed shows a building icon in the feeds panel.
2. **Given** a user who is not an owner or administrator, **When** they try to set the company-network mark in the form or through the API, **Then** it is refused, and the option is not shown to them.
3. **Given** a company-network feed, **When** a non-administrator changes its address, **Then** the mark is removed and the feed is fetched like any public feed until an administrator marks it again.
4. **Given** a server where the operator has not allowed company-network feeds (including Zulip Cloud), **When** an administrator adds a feed, **Then** the company-network option is not offered and cannot be set.
5. **Given** a company-network feed, **When** its address or a redirect points at the Zulip server itself or at a host-local or cloud-infrastructure metadata address, **Then** the fetch is refused.

---

### User Story 5 - Move feeds between organizations (Priority: P4)

An administrator exports an organization's feeds (**Channel feeds → Export OPML**) and imports the file into another organization, mapping each channel by name. Feeds without credentials start running immediately; feeds that need credentials are created paused and wait for someone to enter them.

**Why this priority**: Needed for consolidation at one design partner; scheduled for GA, after beta.

**Independent Test**: Export feeds from one organization, import the file into another with matching channel names, and confirm each feed exists with the same name, address, channel, topic and interval, and that no secret appears in the file.

**Acceptance Scenarios**:

1. **Given** an owner or administrator, **When** they export, **Then** they receive an OPML 2.0 file with each feed's name, address, channel name, topic, interval and authentication type — and no username, password or token.
2. **Given** an OPML file from Zulip or from any feed reader, **When** an owner or administrator imports it, **Then** each entry becomes a feed in the channel with the matching name, and entries with no match go to the channel chosen at import time.
3. **Given** an imported entry whose authentication type is not *none*, **When** the import finishes, **Then** that feed is created paused and marked as needing credentials.
4. **Given** a malformed, oversized or hostile file, **When** it is imported, **Then** it is rejected with a clear message and no feeds are created.
5. **Given** a non-administrator, **When** they try to export or import, **Then** the request is refused.

---

### Edge Cases

- **Feed items without an identifier or link**: an item with neither is identified by its title and date; an item with none of these is skipped.
- **Source republishes old items or reorders them**: items already remembered are never posted again, regardless of order or changed content.
- **More than 10 new items in one fetch**: 10 are posted, one further message says "and N more", and the rest are remembered as seen.
- **Slow, huge or compressed responses**: fetches stop at 10 seconds and at 2 MB of decoded content; this counts as a failed fetch.
- **Redirects**: at most 5 are followed. A permanent redirect updates the stored address, except when the feed has credentials and the new location is on a different host: then credentials are not sent, the address is not changed, and the fetch counts as failed so that a maintainer decides.
- **Hostile feed content**: item text containing mentions, wildcard mentions, scripts or unusual link schemes never notifies anyone and never executes; topic names built from `{feed}` and `{author}` are cleaned and shortened to the maximum topic length.
- **Channel is archived or deleted**: feeds posting into an archived channel are paused; they can be resumed after unarchiving. Feeds of a deleted channel are deleted.
- **Posting rules change after a feed is added**: the feed keeps posting (it is the organization's feed, not the creator's); administrators and maintainers can pause or delete it.
- **Credentials key missing or changed on the server**: feeds with authentication cannot be added; existing ones fail with a notice that does not reveal anything about the credentials.
- **Feed link to something that does not exist or the user cannot see** (unknown channel ID, someone else's DM conversation): a correctly signed link returns the same valid, empty feed as for a view the user lost access to, so it cannot be used to learn whether something exists.
- **Feed link content with uploaded files or images**: links to uploaded files still require logging in to Zulip; feed links never make uploads publicly reachable.
- **Many readers or guessing attempts**: feed-link and preview requests are rate limited; excess requests receive a "try again later" response.
- **Feature disabled server-wide**: no feeds are fetched, feed management is unavailable, and feed links are refused; nothing is deleted, and everything resumes when re-enabled.

## Requirements *(mandatory)*

### Functional Requirements

#### Adding feeds

- **FR-001**: The system MUST read feeds in RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1, identifying each item by its `guid`/`id`, falling back to the item link.
- **FR-002**: Users in the organization's **Who can add feeds** group setting (default: Members; cannot be set to include guests) MUST be able to add a feed with: name (defaults to the feed title), address (`http` or `https` only, without embedded username/password), channel, topic (defaults to the feed title; may contain `{feed}` and `{author}`), polling interval (5, 15, 30 or 60 minutes; default 15) and authentication (none, Basic with username and password, or Header token with header name and value).
- **FR-003**: A user MUST only be able to add a feed to, or move a feed into, a channel in which they themselves are currently allowed to post messages. The channel picker lists the channels the user can see; choosing one where they cannot post is refused with an explanation.
- **FR-004**: When a feed is saved into a private channel, the Feed Bot MUST be subscribed to that channel.
- **FR-005**: **Preview** MUST fetch the address immediately with the entered settings, exactly as a scheduled fetch would, and show the three newest items rendered as messages. When the response cannot be read as a feed, the preview MUST show the HTTP status and the first 2,000 characters of the response body as inert plain text (never interpreted as markup).
- **FR-006**: On save, only the three newest items MUST be posted; all older items MUST be remembered and never posted.
- **FR-007**: Feeds with authentication MUST only be accepted when the server has a credentials key configured, and only for `https` addresses, except company-network feeds, which may use `http`.
- **FR-008**: Preview requests and feed creation MUST be rate limited per user.

#### Running feeds

- **FR-009**: Each unpaused feed MUST be fetched on its interval, using conditional requests based on the previous response so unchanged feeds cost little.
- **FR-010**: Fetches MUST time out after 10 seconds, stop at 2 MB of decoded content, and follow at most 5 redirects.
- **FR-011**: Fetches of feeds not marked company-network MUST only be able to reach public internet addresses, at every redirect step, using the same outbound protection the server applies to outgoing webhooks and link previews.
- **FR-012**: On a permanent redirect the stored address MUST be updated to the new location, subject to FR-027.
- **FR-013**: Feed items MUST be posted by a single organization-independent system sender, the **Feed Bot**, not by any person's account, so feeds keep running when their creator is deactivated, changes role or unsubscribes. The creator remains shown on the feed for reference.
- **FR-014**: Each new item MUST produce one message: bold linked title; a line with author and date; then the summary converted to Zulip formatting and truncated at 1,000 characters, for example:

  ```
  **[Jenkins: nightly-build #4412 failed](http://jenkins.corp.northwind.local/job/nightly-build/4412/)**
  *Jenkins · 2027-02-14 03:12 UTC*

  Build failed in stage "integration-tests" (3 failures). Changes: …
  ```

- **FR-015**: Content taken from a feed (titles, authors, summaries, links, and topic names built from the template) MUST be treated as untrusted: it MUST NOT mention or notify any user or group, MUST NOT produce links other than `http`/`https`, and MUST NOT be able to execute or alter the appearance of anything outside its own message.
- **FR-016**: At most 10 messages MUST be posted per feed per fetch; remaining new items are summarised in one "and N more" message and remembered as seen.
- **FR-017**: After 3 consecutive failed fetches the Feed Bot MUST post one notice in the feed's topic containing the HTTP status or connection error and the first 500 characters of the response body, shown as inert plain text. After 7 days of continuous failure the feed MUST be paused and the notice updated. A successful fetch resets the failure count.
- **FR-018**: Failure notices, previews, audit entries and logs MUST NOT contain the feed's saved credentials, and failure notices MUST show only the address host, not the full address.

#### Maintaining feeds

- **FR-019**: A feed MUST be editable, pausable, resumable and deletable by its creator (while their account is active), by organization owners and administrators, and by any non-guest user currently subscribed to the channel the feed posts into.
- **FR-020**: Maintainers MUST be able to change name, address, channel, topic, interval, authentication and paused state, through the edit form and the API alike, with the same validation as adding a feed. Changes to **address, channel or authentication** additionally require the person to be in the **Who can add feeds** group (owners and administrators always qualify), and moving to another channel requires FR-003 for the destination.
- **FR-021**: Editing a feed MUST keep its identity: its history of seen and posted items, its other settings and its creator stay with it, so changing the address or channel never reposts an item.
- **FR-022**: **Channel settings → Feeds** MUST list every feed posting into the channel with name, address host, topic, last fetch status and creator, to everyone who can access the channel. The list of feeds available to a user (in the UI, the API and live updates) MUST only include feeds in channels that user can currently access.
- **FR-023**: The full feed address MUST be shown only to the feed's creator and to organization owners and administrators; everyone else sees the address host only. (Many tools put a personal token in the address itself.) Other maintainers can replace the address without being shown the old one.

#### Credentials

- **FR-024**: Usernames, passwords and header-token values MUST be write-only: after saving they are never displayed or returned — not in the UI, the API, live updates, notices, logs, audit entries, the OPML export or the organization data export — to anyone, including the creator and administrators. The UI shows only which authentication type is set and, for header tokens, the header name. To change a credential, a new one is entered.
- **FR-025**: Saved credentials MUST be stored encrypted with a server-held key and used only at the moment of fetching.
- **FR-026**: Saved credentials MUST only ever be sent to the host they were entered for. If a feed's address is changed to a different host or scheme, or its authentication type or header name is changed, without new credentials being entered in the same edit, the saved credentials MUST be removed and the feed set to no authentication.
- **FR-027**: Credentials MUST NOT be sent to a different host when following a redirect. For a feed with credentials, a permanent redirect to a different host MUST NOT update the stored address; the fetch counts as failed and the notice says the feed has moved.

#### Company-network feeds

- **FR-028**: Fetching feeds from the server's own network MUST be available only when the instance operator has allowed it for the server. It is off by default and is not available on Zulip Cloud. Where it is not allowed, the option is not shown and the mark cannot be set.
- **FR-029**: Where allowed, only organization owners and administrators MUST be able to mark a feed **On our company network** — in the preview, the edit form or the API — and only they can run a preview with the mark. Marked feeds can reach hosts that the Zulip server itself can reach.
- **FR-030**: Company-network fetches, at every redirect step, MUST NOT reach the Zulip server's own host-local addresses or link-local / cloud-infrastructure metadata addresses, and MUST stay within any network ranges the operator has configured.
- **FR-031**: The mark approves one specific address. When anyone who is not an owner or administrator changes the address of a marked feed, the mark MUST be removed. A permanent redirect MUST NOT change the stored address of a marked feed to a different host.
- **FR-032**: Marked feeds MUST show a small building icon next to them in the feeds panel, and marking or unmarking MUST be recorded in the audit log.

#### Feed links for any view

- **FR-033**: The view menu of every view — channel, topic, @-mentions, starred, DM conversation or group DM, search — MUST offer **Copy feed link**, only for views the user can currently open, to all users including guests.
- **FR-034**: A feed link MUST have the form `https://<org>/feed/<view path>.atom?u=<user id>&sig=<signature>`, where `<view path>` is the same path as in the view's URL (for example `channel/42-ward-7/topic/handover`, `is/mentioned`, `dm/12-raj`) and the signature binds the user and the view path to that user's personal feed-link secret, so that it cannot be forged or reused for another user or view. Replacing `.atom` with `.json` returns JSON Feed 1.1.
- **FR-035**: Feed links MUST work without a Zulip login session. A link is accepted only if its user belongs to the organization being addressed, the user and organization are active, and the signature is valid for that user and view path. Every other case MUST be refused with one indistinguishable "not found" response.
- **FR-036**: **On every request**, the content of a personal feed link MUST be limited to the messages that link's user is allowed to read in Zulip at that moment in that view — honouring current channel access, private-channel membership, history visibility for that user, guest restrictions and DM participation. Holding a validly signed link MUST NOT by itself grant access to anything.
- **FR-037**: Feed links MUST keep answering successfully through channel renames, topic moves and renames, archiving and unarchiving, and changes to the user's subscriptions, name, email and settings. When the user can no longer read some or all of the view, the link MUST still return a valid feed (so readers do not drop it) that simply omits what they cannot read, and MUST NOT reveal the current name, description or existence of anything they cannot see. The same valid empty feed is returned for a view that never existed.
- **FR-038**: A user's links MUST stop working only when they click **Reset my feed links** (**Personal settings → Feeds**), which invalidates all their existing links at once, or when their account or organization is deactivated. The reset is recorded in the audit log.
- **FR-039**: A feed MUST contain the 50 newest messages of the view, newest first, each with rendered message content, sender name and avatar, timestamp and a link to the message in Zulip. Edits update the item and deleted messages are removed, within 5 minutes.
- **FR-040**: For channels and topics that are web-public in an organization that allows anonymous access, **Copy feed link** MUST also offer a link without `u` and `sig`. Such a link returns only what a logged-out visitor could read, and is refused as soon as the view stops being web-public.
- **FR-041**: Feed responses MAY be reused for up to 5 minutes to keep load low, and MUST support "not modified" answers for readers that poll. A reused response MUST never be delivered to a reader who is not entitled to exactly the same content: responses for personal views are never shared between users, and the checks in FR-035, FR-036 and FR-040 are made on every request before anything reused is returned. Loss of access, a link reset and deactivation take effect on the next request, not after the reuse period.
- **FR-042**: A user's feed-link secret MUST be generated randomly per user, MUST never be shown or sent to any client, and MUST be excluded from data exports. Links are produced for the user by the server.
- **FR-043**: Feed-link requests MUST be rate limited, and the personal parameters of feed links MUST NOT be recorded in full in server logs or analytics.

#### Export and import

- **FR-044**: Owners and administrators MUST be able to download the organization's feeds as an OPML 2.0 file containing, per feed, the name, address, channel name, topic, interval and authentication type (and header name), and never a username, password or token value.
- **FR-045**: Owners and administrators MUST be able to import an OPML file produced by Zulip or by any feed reader. Entries are matched to channels by name; unmatched entries go to a channel chosen at import time. Every imported entry is validated like a newly added feed, with the importing administrator as creator.
- **FR-046**: Imported feeds whose authentication type is not *none* MUST be created paused and flagged as needing credentials. The company-network mark is never set by an import.
- **FR-047**: Import MUST reject malformed files, files larger than 1 MB or with more than 500 feeds, and files that try to reference external or self-expanding content, without creating any feeds.

#### Administration, configuration and records

- **FR-048**: Owners and administrators MUST be able to choose who can add feeds in **Organization settings → Channel feeds**, and to edit, pause or delete any feed in the organization from there.
- **FR-049**: The instance operator MUST be able to enable or disable Channel Feeds server-wide (default enabled), to set the credentials key (generated at install), and to allow company-network feeds (default not allowed).
- **FR-050**: Everything users can do in the UI for feeds MUST also be available through the documented API with the same permission rules, and changes to feeds MUST reach the open apps of users who can access the feed's channel without a reload, subject to FR-022 to FR-024.
- **FR-051**: The audit log MUST record feed creation, update (names of changed fields only, never values of credentials or addresses), deletion, company-network mark changes, and feed-link resets, each with the acting user.
- **FR-052**: The system MUST record usage measures: feeds per organization, items posted per day, fetch failures by cause, feed-link requests per day and the share of requests answered without rebuilding the feed.
- **FR-053**: Incoming feeds MUST be available on Zulip Cloud Standard and Plus and on all self-hosted plans.
- **FR-054**: The help center MUST document adding and maintaining feeds, credentials, company-network feeds, feed links (including that a feed link is a personal secret that lets anyone holding it read that view as you, and how to reset it), and the RSS integration page MUST point to the built-in feature as the replacement for the script.

### Key Entities

- **Channel feed**: A subscription of one channel topic to one external feed address, owned by the organization. Has a name, address, destination channel, topic template, polling interval, authentication type, write-only credentials, company-network mark, paused state, creator (for reference only), and last fetch status and failure history.
- **Feed item record**: The memory that a particular item of a particular feed has been seen, and which message (if any) it produced. It is what prevents reposting, and it stays with the feed across edits.
- **Feed Bot**: The single system sender of all feed items and feed health notices in every organization.
- **Feed-link secret**: A per-user random secret from which that user's feed-link signatures derive. Never displayed; replacing it invalidates all the user's links.
- **Feed link**: An address for one view for one user (or for anyone, for web-public views) that returns that view's newest messages in Atom or JSON Feed form.
- **Who can add feeds**: An organization-level group setting that decides who may create feeds and change a feed's address, channel or authentication.
- **Audit entries**: Records of feed creation, changes, deletion, company-network marking and feed-link resets.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can go from a feed address to the first items posted in a topic in under 2 minutes, without leaving Zulip or involving an administrator.
- **SC-002**: New items of a healthy feed appear in the topic within one polling interval plus 2 minutes, at least 99% of the time.
- **SC-003**: No feed item is ever posted twice, including after address changes, channel moves, pause/resume and redirects.
- **SC-004**: Feeds keep posting with no interruption when their creator is deactivated, changes role or leaves the channel, in 100% of tested cases.
- **SC-005**: In every tested case, a feed link returns only messages its user (or, for web-public links, a logged-out visitor) may read at the time of the request; no test finds content of one reader delivered to another, or content from a channel or conversation a reader has lost access to.
- **SC-006**: Feed links return a valid feed after channel renames, topic moves, archiving and subscription changes in 100% of tested cases; no feed reader drops a link for those reasons.
- **SC-007**: After saving, feed credentials cannot be retrieved through any screen, API response, live update, notice, log, audit entry or export, and are never transmitted to a host other than the one they were entered for, in 100% of tested cases.
- **SC-008**: A channel feed with 500 simultaneous readers, and an organization with 500 incoming feeds, cause no noticeable slowdown for people using Zulip; at least 90% of feed-link requests are answered without rebuilding the feed.
- **SC-009**: No feed, preview or redirect can reach a non-public address unless an administrator has marked that feed company-network on a server whose operator allowed it, verified by tests against internal, host-local and metadata addresses.
- **SC-010**: At 90 days after general availability, 25% of Zulip Cloud Standard and Plus organizations have at least one active feed, and support tickets about the RSS script are down 70%.

## Assumptions

### Decisions that tighten or reinterpret the PRD

These resolve places where the PRD's requirements conflict with each other or with the organization's existing access rules. Each is a decision made without a stakeholder available and should be confirmed at design review.

- **A-01 — "Links don't break" means "links don't error", not "links keep access" (PRD FR-19, §4.4, §6.3).** The PRD says links keep working after subscription changes and describes channel feeds as "the same for every reader". Read literally, a person removed from a private channel (for example a clinician who left #ward-7) would keep receiving its new messages forever, and anyone could build a link for a channel they were never in. This spec keeps the stated goal — readers must not see an error and drop the feed — by returning a valid feed that contains only what the user can currently read (FR-036, FR-037). For public channels a member who unsubscribes still has access, so the feed continues unchanged.
- **A-02 — Reused responses are per-entitlement (PRD §6.3 "keyed on the narrow path and format").** Views such as `is/mentioned`, `is/starred` and DM conversations have the same path for every user, and channel history visibility differs between users, so a response is never shared between readers who are not entitled to identical content, and access is checked before reuse (FR-041). The load goal (G6) is kept for the common case of many readers of a public channel.
- **A-03 — Company-network feeds need a one-time operator opt-in and are unavailable on Zulip Cloud (PRD FR-15, §6.2, §9).** On Zulip Cloud "the server's own network" is Zulip's infrastructure, and on a shared self-hosted server an organization administrator is not the server's operator; a per-feed tick by an organization administrator alone would let them read internal services, including through the response excerpts shown in previews and failure notices. A single server-wide switch still removes the per-host configuration that partners complained about. Host-local and metadata addresses stay unreachable (FR-028 to FR-030).
- **A-04 — The company-network mark does not survive an address change by a non-administrator (PRD FR-11, FR-12, §4.2).** Otherwise any channel subscriber could point an approved feed at any internal address. Consequence: in the PRD's on-call story, a non-administrator can re-point a public feed, but re-pointing an intranet feed needs an administrator to re-tick the mark.
- **A-05 — Saved credentials are bound to their host (PRD FR-12, FR-6, G5).** Without this, anyone who can edit a feed could change its address to a server they control and receive the saved password or token, and a redirect could do the same. Changing host therefore requires re-entering credentials, and cross-host redirects never carry them (FR-026, FR-027).
- **A-06 — Exports never contain secrets; G5 wins over "without re-entering anything" (PRD FR-22, §4.5 vs G5).** The OPML export carries the authentication type only. Imported feeds that need credentials arrive paused until someone enters them (FR-044, FR-046). Feeds without credentials move with no re-entry.
- **A-07 — Usernames are treated as secret too.** G5 lists usernames among the values never displayed again, although §8 only excludes the secret from responses. This spec follows G5.
- **A-08 — Full addresses are visible to the creator and administrators only (PRD FR-14, §4.1).** The PRD notes that many addresses contain a personal token; FR-14 already shows only the host in the panel. This spec applies the same rule everywhere a feed is listed (FR-023).
- **A-09 — Adding or moving a feed requires permission to post in the destination channel (PRD FR-4 "any channel in the channel picker").** The Feed Bot posts regardless of channel posting rules, so without this, anyone who can see an announcement-only channel could publish into it through a feed.
- **A-10 — Re-pointing a feed is as privileged as adding one (PRD FR-11).** Any non-guest channel subscriber can pause, resume, rename, re-topic, re-time and delete a feed, as the PRD intends. Changing address, channel or authentication also requires membership in **Who can add feeds**; otherwise an organization that restricts who can add feeds could be bypassed by editing an existing one. With the default setting (Members) the PRD's on-call story works unchanged.
- **A-11 — Guests can see a channel's feeds and copy feed links, but cannot maintain feeds.** PRD §8 lists feeds for "any member" and the add-feeds setting excludes guests; FR-11's "any user subscribed" is read as any non-guest subscriber.
- **A-12 — Authenticated feeds require `https`**, except company-network feeds, so passwords are not sent in clear over the internet.
- **A-13 — Feed and response content is displayed as untrusted text.** Response excerpts in previews and notices are inert plain text, and item content cannot mention or notify people (FR-005, FR-015, FR-017).

### Defaults chosen where the PRD is silent

- Topic moves and renames: a topic feed link keeps answering and shows the messages currently in the named topic; it does not follow messages moved elsewhere.
- Up to 5 minutes may pass before an edit or deletion is reflected in a feed link; loss of access is immediate.
- Import limits (1 MB, 500 feeds) and rate limits are initial values that operators can tune.
- A feed whose channel is archived is paused rather than deleted.
- When Channel Feeds is disabled server-wide, both incoming feeds and feed links are off.
- Feed links are available on every plan where the organization can use Zulip; the plan restriction in the PRD is applied to incoming feeds.
- The "Replace this bot with a channel feed" helper is a help-center link into the add-feed form. The script's feed list lives on the customer's machine, so automatic conversion of an existing bot is not possible and is out of scope.
- PRD open questions: `{category}` in topic templates, a digest mode, reactions in JSON Feed links, and **Copy feed link** in the mobile apps are all out of scope for this specification.

### Scope boundaries (from the PRD's non-goals)

- No posting to external feeds or sites; no full-article scraping; no podcast or media enclosures beyond a link; no feed-reader UI inside Zulip; a feed belongs to exactly one organization.

### Dependencies

- The server's existing protection for outbound requests (used for outgoing webhooks and link previews) is deployed and limits fetches to public addresses.
- The organization's existing rules for message access, channel posting, web-public channels, group settings, audit logging and rate limiting are reused as the single source of truth rather than re-implemented for feeds.
- Phasing: Stories 1 to 4 ship in beta (2027-03-29); Story 5 ships at GA (2027-06-07).
