# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Channel Feeds (approved for build, design review 2026-12-03). Bring the web's updates into your topics, and take any Zulip view with you to your feed reader. Subscribe a channel topic to an RSS, Atom or JSON Feed address from the Zulip UI; feeds belong to the organization, reach intranet tools, and can be maintained by channel members. Every Zulip view has a feed link that works in any feed reader. Feed lists can be exported and imported as OPML."

**Release targets**: Beta 2027-03-29 (User Stories 1–6); GA 2027-06-07 (User Story 7, export and import).

> Where the PRD conflicts with itself, or with access rules Zulip already enforces, this specification picks one behavior. Every such decision is listed under [Decisions that change or narrow the PRD](#decisions-that-change-or-narrow-the-prd) for the product manager to review.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Subscribe a topic to a feed (Priority: P1)

A member who is allowed to add feeds opens a channel's menu, chooses **Add a feed**, pastes a feed address, picks a channel and topic, previews the newest items, and saves. New items then arrive in the topic as messages from the Feed Bot, with no script or machine to maintain. The feed keeps running if that member later changes role or leaves.

**Why this priority**: This replaces the self-run script behind 212 support tickets a year and is the core of the feature.

**Independent Test**: Add a public feed with more than three items, confirm three messages appear, publish a new item, and confirm that exactly one further message arrives. Then deactivate the creator and confirm that posting continues.

**Acceptance Scenarios**:

1. **Given** a member who may add feeds and may post in #news, **When** they enter a valid public feed address and click **Preview**, **Then** the three newest items are shown as they will appear as messages, and nothing is posted.
2. **Given** a successful preview, **When** they click **Save**, **Then** the three newest items are posted by the Feed Bot, older items are never posted, and later items are posted once each.
3. **Given** an address that returns a login page, **When** they preview it, **Then** they see the HTTP status and up to the first 2,000 characters of the response as plain text.
4. **Given** a feed needing a login, **When** they save it with Basic or Header token authentication, **Then** the feed is fetched successfully and no screen, API response or export ever shows the username, password or token again.
5. **Given** a member who can see #announcements but may not post there, **When** they try to add a feed to it, **Then** the channel is unavailable in the picker and a direct request is refused.
6. **Given** a user outside **Who can add feeds**, or a guest, **When** they try to add or preview a feed, **Then** the option is absent and a direct request is refused.
7. **Given** a running feed, **When** its creator is deactivated, changes role or unsubscribes, **Then** the feed keeps posting and still shows who created it.
8. **Given** a feed item containing the text `@**all**` or a user or group mention, **When** it is posted, **Then** the text is visible but nobody is notified.

---

### User Story 2 - Fix a feed as a channel member (Priority: P1)

Someone on call in #infra opens the channel's feeds panel, finds a feed someone else added, pauses it, points it at the new address, and resumes it. Nothing already posted is posted again.

**Why this priority**: Orphaned feeds are the main failure of today's script ("who owns this bot?"). Shared maintenance ships with feed creation.

**Independent Test**: As a subscriber who is neither the creator nor an administrator, pause, re-address and resume a feed, and confirm there are no reposts and that new items arrive.

**Acceptance Scenarios**:

1. **Given** a non-guest subscriber who may post in the channel, **When** they open **Channel settings → Feeds**, **Then** they see each feed's name, address host, topic, last fetch status and creator, and can edit, pause, resume or delete it.
2. **Given** a paused feed with posted items, **When** its address is changed and it is resumed, **Then** no previously posted item is reposted and only newer items appear.
3. **Given** a feed with stored credentials, **When** anyone changes its address, **Then** the stored credentials are discarded and must be re-entered before they are sent anywhere.
4. **Given** a company-network feed, **When** a non-administrator changes its address, **Then** they are warned that the company-network mark will be removed, and an administrator must mark it again before the new address is fetched from the company network.
5. **Given** a subscriber who may not post in the channel, or a guest, **When** they view the feed, **Then** they cannot change it.
6. **Given** a maintainer of a feed in channel A who may not post in channel B, **When** they try to move the feed to channel B, **Then** the change is refused.

---

### User Story 3 - Follow a view in a feed reader (Priority: P1)

A user opens any view (channel, topic, @-mentions, starred, a DM conversation, a search), chooses **Copy feed link**, and pastes the link into Outlook or another reader. The reader shows the newest messages that user can read, and the link does not break when things are renamed or moved.

**Why this priority**: This is the other half of the product promise and the main request of the healthcare design partner.

**Independent Test**: Copy links for each view type, open them with no Zulip session, and compare the content with what the user sees in Zulip. Then rename, move and archive, and remove access, checking the result each time.

**Acceptance Scenarios**:

1. **Given** a user viewing their @-mentions, **When** they copy the feed link and open it without a session, **Then** they get their 50 newest mentions, newest first, each with sender, avatar, time, content and a link to the message.
2. **Given** two users who each copy the link for the same view (@-mentions, starred, a search or a channel), **When** both are fetched moments apart, **Then** each contains only what its own user may read.
3. **Given** a topic link, **When** the channel or topic is renamed, the topic is moved, or the channel is archived or unarchived, **Then** the same link still shows the conversation, provided the user can still read it.
4. **Given** a user who unsubscribes from a public channel they can still read, **When** their reader polls, **Then** the messages continue to appear.
5. **Given** a user removed from a private channel, **When** their reader next polls, **Then** the link returns a valid feed without errors, containing no channel messages, only a notice that the view is no longer available to them.
6. **Given** a private channel whose earlier history is hidden from new subscribers, **When** a new subscriber uses its feed link, **Then** messages from before they joined are absent.
7. **Given** a user who clicks **Reset my feed links**, or whose account is deactivated, **When** an old link is used, **Then** it returns "not found".
8. **Given** a link with an altered path, user or signature, **When** it is requested, **Then** it returns the same "not found" response as a link that never existed.

---

### User Story 4 - Receive feeds from the company network (Priority: P2)

An administrator of a self-hosted organization adds a Jenkins feed that is only reachable inside the company network. The server operator has already declared, once, which internal network the server may fetch feeds from. The administrator ticks **This feed is on our company network**, the preview succeeds, and they save.

**Why this priority**: Intranet feeds account for 48 tickets and are the primary ask of a design partner, but they depend on Story 1.

**Independent Test**: On a server with one permitted internal range, confirm that an administrator can add a feed in the range, that a non-administrator cannot mark feeds, and that hosts outside the range and the server's own services cannot be reached.

**Acceptance Scenarios**:

1. **Given** a permitted internal range containing the Jenkins host, **When** an administrator's preview fails as unreachable, **Then** they are offered the company-network option, and with it the preview succeeds.
2. **Given** a non-administrator, **When** the same preview fails, **Then** they are told that an administrator can mark company-network feeds, and any attempt to set the mark is refused.
3. **Given** a marked feed whose address is, resolves to, or redirects to the server itself, a cloud metadata address, or a host outside the permitted ranges, **When** it is previewed or fetched, **Then** no connection is made and the feed reports a destination that is not permitted.
4. **Given** a server whose operator has permitted no internal range, or Zulip Cloud, **When** an administrator adds a feed, **Then** the option is not offered and direct requests to set it are refused.
5. **Given** a marked feed, **When** it is listed in the feeds panel, **Then** a building icon with an accessible label is shown next to it.

---

### User Story 5 - Notice and diagnose a failing feed (Priority: P2)

When a feed stops working, the channel gets one short notice in the feed's topic, and the people who can maintain the feed can see more detail in the feeds panel. A feed that fails for a week is paused rather than retried forever.

**Why this priority**: "The bot stopped posting" is the top ticket cause (71), and silent failure undermines trust in feeds.

**Independent Test**: Make a feed return errors, then confirm one notice after the third failure, details in the panel, and a pause and updated notice after seven days.

**Acceptance Scenarios**:

1. **Given** a working feed, **When** three fetches in a row fail, **Then** the Feed Bot posts exactly one notice with the feed name and the HTTP status or type of connection error, and no response content.
2. **Given** a failing feed, **When** someone who can maintain it opens its details, **Then** they see the status and up to 500 characters of the response as plain text, with the feed's secrets removed.
3. **Given** a failing company-network feed, **When** a non-administrator opens its details, **Then** they see the status but not the response text.
4. **Given** a feed that has failed for seven days, **When** the next check runs, **Then** the feed is paused and the existing notice is updated to say so.
5. **Given** a failing feed, **When** a fetch succeeds, **Then** the failure count resets and a later outage produces a new notice.

---

### User Story 6 - Publish web-public channels as open feeds (Priority: P2)

A community manager copies an open feed link for a web-public channel or topic and publishes it. Anyone on the internet can follow it without an account.

**Why this priority**: It replaces scraping for open communities and reuses Story 3.

**Independent Test**: Fetch an open link with no account, make the channel non-web-public, and confirm the link immediately stops returning content.

**Acceptance Scenarios**:

1. **Given** a web-public channel in an organization that allows public access, **When** a user chooses **Copy feed link**, **Then** they can choose an open link that contains nothing identifying them.
2. **Given** an open link, **When** the channel stops being web-public or the organization turns public access off, **Then** the next request returns "not found".
3. **Given** an open link altered to point at a channel that isn't web-public, or at any personal view, **When** it is requested, **Then** it returns the same "not found".

---

### User Story 7 - Move feeds between organizations (Priority: P3)

An administrator downloads the organization's feeds as an OPML file and imports it into another organization, matching channels by name. Feeds without secrets start immediately. Feeds with secrets arrive paused, with a clear list of what must be re-entered.

**Why this priority**: It is planned for GA rather than beta, and serves consolidations and server moves.

**Independent Test**: Export an organization with public, private-address and authenticated feeds, inspect the file for secrets, and import it into an empty organization.

**Acceptance Scenarios**:

1. **Given** feeds of every authentication type, **When** an administrator exports them, **Then** the file has each feed's name, channel, topic, interval and authentication type, and contains no username, password, token or private address.
2. **Given** that file, **When** it is imported, **Then** feeds without secrets run immediately, and the others are created paused and listed as needing credentials or an address.
3. **Given** an OPML file from another feed reader, **When** it is imported, **Then** entries that match no channel go to the channel chosen by the administrator.
4. **Given** a file claiming that a feed is on the company network, **When** it is imported, **Then** the claim is ignored and reported.
5. **Given** a malformed, oversized or malicious file, **When** it is uploaded, **Then** it is refused with a clear message and nothing is created.
6. **Given** a non-administrator, **When** they try to export or import, **Then** the request is refused.

---

### Edge Cases

**Feeds in**

- A feed address contains a personal token, or a `user:password@` part: only its host is ever shown (FR-013).
- A redirect leads to a different site: credentials are not forwarded (FR-021).
- After an address change, the new site gives the same items different identifiers: items no newer than the newest one already processed are remembered, not posted (FR-032).
- An item has no identifier, link or date: it is identified by its content, so it isn't posted on every fetch.
- An existing item is edited at the source: it is not posted again.
- A feed returns hundreds of new items after a pause: 10 are posted, plus one "and N more" message.
- A response is oversized, expands enormously when decompressed, never finishes, or contains hostile markup: the fetch is stopped at its limits and counted as a failure, and other feeds are unaffected.
- The topic after filling in `{feed}` and `{author}` is empty, too long or not allowed by the channel's topic policy: it is shortened, or falls back to the feed name, or to the channel's only permitted topic.
- The channel is archived: its feeds stop fetching and resume when it is unarchived. If the channel is permanently deleted, its feeds are deleted.
- Two fetches of one feed overlap, or a worker restarts mid-fetch: each item is still posted at most once.
- The organization is deactivated, moves to a plan without the feature, or the operator turns the feature off: fetching stops and configuration is kept.

**Feed links**

- The user loses and later regains access: the same link shows messages again.
- A topic is moved to a channel the user can't read: the link behaves as for lost access.
- A topic or view is empty: a valid, empty feed is returned.
- A link for one organization is used on another organization's address: "not found".
- A DM partner is deactivated: the conversation's feed continues to work.
- The user may not see some other users' identities: the feed hides them exactly as Zulip does.
- Uploaded files and images in messages need a login: the reader shows a link to them, and the feed does not make them public.

## Requirements *(mandatory)*

### Functional Requirements

#### Adding feeds

- **FR-001**: The system MUST accept RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1, and identify items by their `guid`/`id`, then by item link, then by a fingerprint of their content.
- **FR-002**: A feed MUST have a name (default: feed title), an `http` or `https` address, a channel, a topic (default: feed title; may contain `{feed}` and `{author}`), an interval of 5, 15, 30 or 60 minutes (default 15), and authentication of none, Basic or Header token.
- **FR-003**: Organizations MUST have a **Who can add feeds** group setting, changeable by owners and administrators, defaulting to Members and never including guests. Only users in the group may add or preview new feeds.
- **FR-004**: Users MUST be able to add a feed from a channel's menu and from **Organization settings → Channel feeds**.
- **FR-005**: **Preview** MUST fetch the address immediately under the same network rules, limits and settings as a scheduled fetch, show the three newest items as rendered messages, and neither post nor store anything.
- **FR-006**: When a response can't be read as a feed, the preview MUST show the HTTP status (or connection error) and up to the first 2,000 characters of the response as inert plain text, with any submitted secret removed. For a company-network fetch, only administrators may see this text.
- **FR-007**: A preview when editing MAY use stored credentials only if the address is unchanged and the person may maintain the feed.
- **FR-008**: A person adding a feed, or moving one to another channel, MUST at that moment have permission to read and post in the destination channel, and to create the topic if it doesn't exist. The picker MUST list only such channels, and the server MUST enforce the rule on every path, including import. The Feed Bot's own ability to post anywhere MUST NOT be used to grant a person more than they have.
- **FR-009**: When a feed posts into a private channel, the Feed Bot MUST be subscribed to it on save or move, visibly to channel members, and MUST be unsubscribed when the last feed leaves that channel.
- **FR-010**: On save, only the three newest items MUST be posted; the rest MUST be remembered and never posted.

#### Secrets

- **FR-011**: Usernames, passwords and token values MUST be write-only. They MUST NOT appear in any screen, API response, event, notice, error, log, audit entry, analytics or export of any kind, including the full organization data export. The product MAY show only that credentials are set, and the authentication type.
- **FR-012**: Credentials and feed addresses MUST be encrypted in storage with a server key held outside the database, and decrypted only to make a request. Without that key, feeds MUST NOT be addable, and the reason MUST be shown. Installation and upgrade MUST create the key.
- **FR-013**: Since addresses often contain a personal token, a saved feed's full address MUST NOT be shown to anyone; only its host is. The edit form MUST let a person replace the address without seeing the old one.
- **FR-014**: Each feed MUST record whether its address is **private**. This MUST be preselected when the address contains a username, password or query parameters, or a long random-looking part, and the person entering the address can change it. Imports and API calls that don't specify it use the same detection. The label can only be changed from private to not private by entering the address again. It controls export (FR-060).
- **FR-015**: Changing a feed's address MUST discard its stored credentials. The person making the change MUST enter credentials again if the feed needs them.
- **FR-016**: Header names and values MUST be validated so that they cannot add other headers, change request routing or framing, or override headers the system controls.

#### Fetching

- **FR-017**: Each active feed MUST be fetched on its interval, asking the site for changes only, using the validators from its previous response. Validators MUST be cleared when the address or credentials change.
- **FR-018**: Each fetch MUST be limited to 10 seconds in total and 2 MB after decompression, counted across redirects. Reading a feed MUST NOT cause any other address or file to be loaded.
- **FR-019**: Feeds not marked as company-network MUST be fetched through the server's existing outbound protection, which blocks internal destinations.
- **FR-020**: Up to 5 redirects MUST be followed, applying destination rules to every hop.
- **FR-021**: Credentials MUST be sent only to the site they were entered for (same scheme, host and port, or an upgrade to `https` on the same host with default ports). A redirect elsewhere for a feed with credentials MUST be treated as a failure that names the new host.
- **FR-022**: On a permanent redirect (301/308), the stored address MUST be updated. For company-network feeds and feeds with credentials, this MUST happen only when the new address is on the same site as defined in FR-021. This automatic update does not discard credentials or the mark.
- **FR-023**: Previews MUST be rate limited per user and per organization. The number of feeds per organization MUST have an operator-adjustable limit (default 500).
- **FR-024**: One slow, failing or hostile feed MUST NOT delay other feeds or other server work noticeably.

#### Posting

- **FR-025**: Each new item MUST be posted once, oldest first, by the Feed Bot as one message: bold linked title, a line with author and date, and the summary converted to Zulip formatting and truncated at 1,000 characters, for example:

  ```text
  **[Jenkins: nightly-build #4412 failed](http://jenkins.corp.northwind.local/job/nightly-build/4412/)**
  *Jenkins · 2027-02-14 03:12 UTC*

  Build failed in stage "integration-tests" (3 failures). Changes: …
  ```

- **FR-026**: All feed text (titles, authors, summaries, topics) MUST be treated as untrusted. It MUST NOT notify anyone through user, group, channel or topic mentions, break out of the message format, or produce links other than `http`, `https` and `mailto`.
- **FR-027**: At most 10 item messages MUST be posted per feed per fetch: the 10 newest, plus one "and N more" message for the rest, which are remembered as seen.
- **FR-028**: A feed MUST keep running when its creator is deactivated, changes role, or loses access to the channel. The creator remains shown for reference.

#### Maintaining feeds

- **FR-029**: A feed can be edited, paused, resumed or deleted by (a) organization owners and administrators, and (b) any non-guest user, including its creator, who can currently read and post in the feed's channel and is either subscribed to it or is the feed's creator. Having created a feed gives no rights once that access is gone.
- **FR-030**: Name, address, address privacy, channel, topic, interval, authentication and paused state MUST be editable, with the same validation as when adding.
- **FR-031**: The company-network mark can be set only by owners and administrators. If anyone else changes the address of a marked feed, the mark MUST be removed, with a warning before saving.
- **FR-032**: Editing, pausing, moving or re-addressing a feed MUST keep its history, settings (except as in FR-015 and FR-031) and creator. Items already posted MUST NOT be reposted. After an address change, items dated no later than the newest item already processed MUST be remembered without posting; undated items on the first fetch after the change are treated the same way.
- **FR-033**: **Channel settings → Feeds** MUST list each feed's name, address host, topic, last fetch status, creator, paused state and company-network icon. It is visible to users who can read the channel's messages, and to administrators.
- **FR-034**: **Organization settings → Channel feeds** MUST let owners and administrators see and manage all of the organization's feeds. Other users see only feeds in channels whose messages they can read.
- **FR-035**: Changes to feeds MUST appear live for users who may see the feed. When a user loses access to the channel, or a feed moves to a channel they can't read, the feed MUST disappear from their view.

#### Feed health

- **FR-036**: After 3 consecutive failures, the Feed Bot MUST post one notice in the feed's topic with the feed name and the HTTP status or type of connection error, and a pointer to the feeds panel. The notice MUST NOT include response content or the full address.
- **FR-037**: The last failure's status and up to 500 characters of the response, as inert plain text with the feed's secrets removed, MUST be available in the feed's details to those who may maintain it. For company-network feeds, the response text is available only to administrators.
- **FR-038**: After 7 days of continuous failure, the feed MUST be paused and the notice updated. If the notice was deleted, a new one is posted. A success resets the failure count.

#### Company-network feeds

- **FR-039**: Fetching from internal networks MUST be off until the server operator declares the permitted internal destinations. A whole range or domain MUST be declarable once, so individual feeds need no operator action.
- **FR-040**: Company-network fetching MUST NOT be available on Zulip Cloud. On a self-hosted server with several organizations, it MUST be available only to those the operator has named.
- **FR-041**: Where it is available, owners and administrators MUST be able to mark a feed as **On our company network** in the preview, the edit form and the API.
- **FR-042**: A company-network fetch MUST connect only to destinations the operator has permitted. It MUST never connect to the Zulip server itself (loopback included), its supporting services, or link-local and cloud metadata addresses, even if a permitted range covers them. The check MUST apply to the address actually connected to, on every redirect.
- **FR-043**: Permission to fetch from the internal network MUST be checked again at each fetch, so an operator's change takes effect on existing feeds.

#### Feed links

- **FR-044**: The menu of every channel, topic, @-mentions, starred, DM, group DM and search view MUST offer **Copy feed link** to any user, including guests, who can currently open the view.
- **FR-045**: A link MUST have the form `https://<org>/feed/<narrow path>.atom?u=<user id>&sig=<signature>`, or `.json` for JSON Feed 1.1. The signature MUST be unforgeable, cover the user and the exact path, and depend on a secret unique to the user. The secret itself MUST never be sent to any client or included in any export.
- **FR-046**: Links MUST be usable without a login and MUST grant only read access to that one view. Fetching a link MUST NOT mark messages as read or otherwise change anything.
- **FR-047**: Every request MUST be answered according to what the link's user can read **at that moment**, under the same rules as in the Zulip app, including private channels, hidden earlier history, guest limits and visibility of other users.
- **FR-048**: Links MUST keep working through channel renames, topic renames and moves, archiving and unarchiving, and changes to the user's name, email, subscriptions, role and settings. Topic links MUST follow the conversation when it is renamed or moved.
- **FR-049**: When a genuine link's user can no longer read the view, the response MUST be a valid feed with a single unchanging notice entry, no messages, and no information about the view that the user can't otherwise see. The same applies when the organization's plan no longer includes the feature.
- **FR-050**: A link MUST return "not found" after its user resets their links, is deactivated, or the organization is deactivated. Forged, altered, reset and nonexistent links MUST be indistinguishable.
- **FR-051**: **Personal settings → Feeds → Reset my feed links** MUST immediately invalidate all of the user's links, after a confirmation explaining the effect.
- **FR-052**: A feed MUST contain the 50 newest readable messages, newest first, each with rendered content, sender name and avatar, timestamp and a link to the message. Edits and deletions MUST be reflected within 5 minutes. Links and images MUST use complete addresses and MUST NOT grant access to files that need a login.
- **FR-053**: Copying a personal link MUST tell the user that anyone with the link can read the view as them, and where to reset it.
- **FR-054**: Signatures MUST NOT be written to logs or analytics, and responses to personal links MUST NOT be stored by shared caches or indexed by search engines.
- **FR-055**: For channels and topics that are web-public in an organization that currently allows public access, **Copy feed link** MUST also offer an open link without user or signature. Open links MUST return only what a logged-out visitor could see, checked on every request, and otherwise "not found".
- **FR-056**: Repeated requests MUST be served efficiently, with "not modified" replies when nothing changed. A stored result MUST be reused only within the same organization and only for a reader entitled to exactly the same content; personal views MUST never be shared between users. Access MUST be checked before a stored or "not modified" reply is returned.
- **FR-057**: Feed-link requests MUST be rate limited per user and per network address. The limits MUST allow a reader polling every minute for a typical set of links, and an exceeded limit MUST produce a standard "try again later" response.

#### Export and import (GA)

- **FR-058**: Only owners and administrators may export or import feeds.
- **FR-059**: Export MUST produce an OPML 2.0 file with each feed's name, channel name, topic, interval, authentication type and, subject to FR-060, its address.
- **FR-060**: Export MUST NOT contain usernames, passwords, token values or, for feeds with a private address, anything of the address beyond its host. The export screen MUST say which feeds will need information re-entered.
- **FR-061**: Import MUST accept OPML from Zulip and other feed readers, match channels by exact name ignoring case among channels the importer may add feeds to (FR-008), and send unmatched entries to a channel chosen at import.
- **FR-062**: Imported feeds missing an address or credentials MUST be created paused, marked with what is needed, and startable once it's supplied.
- **FR-063**: Import MUST treat the file as untrusted. It MUST enforce size and entry limits, load nothing the file refers to other than its feed addresses, apply all rules for adding feeds, and never set the company-network mark from the file. Importing the same file twice MUST NOT create duplicates of feeds with the same address, channel and topic; feeds with no address in the file are compared by name, host, channel and topic.
- **FR-064**: Import MUST finish with a summary of feeds created, paused, skipped and rejected, with reasons.

#### Administration and rollout

- **FR-065**: Server operators MUST be able to turn Channel Feeds off for the whole server. This stops fetching, hides the feature and makes links return "not found", without deleting configuration.
- **FR-066**: The feature MUST be available on Zulip Cloud Standard (including sponsored) and Plus, and on all self-hosted plans.
- **FR-067**: Creating, updating, deleting, exporting, importing and changing the company-network mark of feeds, and resetting feed links, MUST be recorded in the audit log with who did it. Updates list only the names of changed fields.
- **FR-068**: The system MUST count feeds per organization, items posted per day, fetch failures by cause, feed-link requests per day and the share served from stored results, without recording addresses, signatures or content.
- **FR-069**: For organizations with an active RSS script bot, the RSS integration page MUST link to a **Replace this bot with a channel feed** flow. It opens the add-feed form with the channel and topic prefilled from the bot's recent posts, asks for the feed address, and after saving offers to deactivate the bot to those already permitted to do so.
- **FR-070**: All operations MUST be available through the documented API with the same permission checks as the app. Help center articles MUST cover adding, maintaining and company-network feeds, feed links, and export and import.

### Key Entities *(include if feature involves data)*

- **Channel feed**: A subscription belonging to one organization, posting into one channel. Has a name, a secret address and its displayable host, an address-privacy label, topic pattern, interval, authentication type, write-only credentials, company-network mark, paused state, creator (for reference), and fetch status and failure history.
- **Feed item record**: Remembers that a feed has processed a given item, whether or not it was posted, and the message it produced if any. Unique per feed and item; retained through edits.
- **Feed Bot**: The single recognizable sender of all feed items and health notices.
- **Feed-link secret**: One secret per user from which their link signatures are derived. Replaced by a reset; never disclosed or exported.
- **Feed link**: An address for one view as seen by one user, or an open address for a web-public view.
- **Permitted internal destinations**: Operator-controlled list of internal networks or domains that company-network feeds may reach. Empty by default.
- **Who can add feeds**: Organization group setting controlling who may create feeds.

## Success Criteria *(mandatory)*

### Measurable Outcomes

**Adoption (GA + 90 days)**

- **SC-001**: At least 25% of Cloud Standard and Plus organizations have one or more active feeds.
- **SC-002**: Support tickets about the RSS script fall by 70% from the current 212 per year (annualized).

**Usability**

- **SC-003**: In usability testing, 90% of first-time users add a public feed, from opening the form to the first posted item, in under 2 minutes without help.
- **SC-004**: In usability testing, 90% of channel members can pause a misbehaving feed someone else added in under 1 minute.

**Reliability**

- **SC-005**: 99% of new items from healthy feeds appear in the channel within one polling interval plus 2 minutes.
- **SC-006**: No item is posted twice by the same feed across edits, pauses, moves and restarts in the acceptance tests.
- **SC-007**: Every creator change tested (deactivation, role change, leaving the channel) leaves the feed running.
- **SC-008**: Personal links return a valid feed after every kind of change in FR-048 and after loss of access.

**Security and privacy**

- **SC-009**: Searching all screens, API responses, events, messages, logs, audit entries and exports for known test credentials and private addresses finds none.
- **SC-010**: For every view type and access rule tested, a feed link never shows a message that its user could not open in Zulip at the time of the request.
- **SC-011**: No attempt in the security test suite to reach the server itself, metadata addresses or internal hosts that aren't permitted succeeds, including through redirects and changing name lookups.
- **SC-012**: No user can use a feed to post in a channel where they couldn't post themselves at the time they configured it, except an administrator maintaining an existing feed; and no feed item notifies anyone through a mention.

**Load**

- **SC-013**: With 500 feeds in one organization and 500 readers of one channel polling every 5 minutes, message sending and loading times for other users change by less than 5%.
- **SC-014**: At least 90% of feed-link requests are answered from stored results or as "not modified".

## Assumptions

### Decisions that change or narrow the PRD

Nobody was available to answer questions, so these were decided here. Each should be confirmed by the product manager; items marked † change something a design partner was shown or asked for.

| # | PRD text | Decision | Reason |
|---|----------|----------|--------|
| D1 † | FR-22, flow 4.5: export includes authentication so nothing is re-entered | Export carries the authentication type only; affected feeds import paused (FR-060, FR-062) | Contradicts G5, "not in any export". An OPML file is plain text that gets emailed and shared. |
| D2 | §7–8: address stored as entered and returned by the API | Only the host is shown, the address is encrypted, and private addresses are not exported (FR-012 to FR-014) | The PRD encourages pasting addresses that contain personal tokens, and G5 covers tokens. |
| D3 | §8: only `auth_secret` is omitted from responses | The username is omitted too (FR-011) | G5 names usernames. |
| D4 † | FR-19, §6.3: links keep working after subscription changes; channel feeds are the same for every reader | The link never errors, but shows only what the user can read now (FR-047 to FR-049) | Otherwise a person removed from a private channel, such as a ward handover, could read it indefinitely. Hidden earlier history also means readers of one channel can be entitled to different messages. |
| D5 | §6.3: stored results keyed on view path and format | Reuse only within one organization and between readers entitled to the same content (FR-056) | `is/mentioned` is the same path for everyone, so one user's mentions would be served to another. |
| D6 † | FR-15, §6.2: any administrator can have the server fetch any host it can reach | The operator first declares permitted internal ranges; the server itself and metadata addresses are always blocked; unavailable on Cloud (FR-039 to FR-043) | An organization administrator isn't the server operator. On a shared server, any customer could otherwise probe internal services. One declaration for the whole network avoids the per-host work behind the 48 tickets. |
| D7 † | FR-11, FR-12: any subscriber can change the address of any feed | Allowed, but changing the address drops stored credentials, and drops the company-network mark unless an administrator makes the change (FR-015, FR-031) | Otherwise any subscriber could send the stored password to their own site, or use an approved feed to reach other internal hosts. Consequence: on-call staff moving an intranet feed need an administrator to re-mark it. |
| D8 | FR-11: any subscriber, and always the creator, can maintain | They must be non-guests who can currently read and post in the channel (FR-029) | Any subscriber of an announcement-only channel could otherwise publish in it by changing the feed. Former members would keep control of private channels' feeds. |
| D9 | FR-4: any channel the picker shows | Only channels where the person may post (FR-008) | System bots bypass posting permissions in Zulip, so visibility alone would let anyone post in restricted channels. |
| D10 | FR-9: notice includes 500 characters of the response | The notice has the status only; the response text is in the feed's details (FR-036, FR-037) | Error pages can contain tokens and internal details, and messages are permanent, searchable and may be web-public. |
| D11 | FR-6: redirects followed and permanent ones stored | Credentials never follow a redirect to another site; stored-address updates are limited for sensitive feeds (FR-021, FR-022) | Otherwise a redirect could disclose credentials or replace an address an administrator approved. |
| D12 | §9: "one-click" bot replacement | A prefilled form that asks for the address (FR-069) | The script keeps its feed addresses in a file on someone's machine; Zulip doesn't have them. |

### PRD open questions

- `{category}` in topics is not in beta or in this specification's scope; it can be added for GA without affecting existing feeds.
- There is no digest mode; the 10-message limit is considered sufficient for the first release.
- Reactions are not included in JSON Feed links.
- **Copy feed link** is in the web and desktop apps only, not the mobile apps.

### Scope boundaries

- Out of scope: posting to external sites, scraping full articles, media enclosures beyond a link, a reader interface inside Zulip, and feeds shared between organizations.
- There is no organization-wide switch for personal feed links, since the PRD doesn't ask for one. Because links carry message content to outside tools, organizations with strict data rules (such as healthcare) may want one; this should be raised at the 2027-01-26 design partner check-in.
- A subscriber outside **Who can add feeds** may still re-address an existing feed in their channel, as the PRD intends.
- Administrators may maintain feeds in private channels they can't read. This shows them feed settings, not messages.

### Other assumptions and dependencies

- Existing Zulip facilities are reused: channel and topic permissions, system bots, outbound request protection, audit log, rate limiting, live updates and logged-out public access.
- System bots can already post in private channels without subscribing. FR-009 is kept so that members can see that a feed is present; planning must confirm how a system bot is shown as a subscriber.
- The existing check for web-public views recognizes only the "all web-public channels" view, not an individual channel, so planning must not rely on it alone for FR-055.
- Preview needs credentials before a feed is saved, so credentials are handled during preview as well as scheduled fetches; they are never stored by a preview.
- Feed readers may keep messages they have already downloaded after access is lost, a link is reset or a message is deleted. Zulip can't recall them.
- The PRD's names are the starting point for planning: `ChannelFeed`, `ChannelFeedItem`, `can_add_feeds_group`, `on_company_network`, `CHANNEL_FEEDS_ENABLED`, `CHANNEL_FEED_CREDENTIALS_KEY`, `feed-bot@zulip.com`, and endpoints under `/channel_feeds`, `/channel_feeds/preview`, `/channel_feeds/export`, `/channel_feeds/import` and `/users/me/feed_links/reset`. Where the PRD's system design conflicts with a requirement above, the requirement wins.
- The project constitution is still an unfilled template, so the repository's `AGENTS.md` provides the governing engineering rules.
