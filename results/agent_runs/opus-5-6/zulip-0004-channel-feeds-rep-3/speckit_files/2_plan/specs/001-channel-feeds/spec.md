# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: PRD "Channel Feeds — Bring the web's updates into your topics, and take any Zulip view with you to your feed reader" (approved for build, design review 2026-12-03). Organizations can subscribe a channel topic to an RSS, Atom or JSON Feed address without running a script, and users can follow any Zulip view from a feed reader through a personal feed link. Beta 2027-03-29, GA 2027-06-07.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a feed to a topic (Priority: P1)

A member who is allowed to add feeds opens a channel's menu, pastes a feed address, picks a channel and topic, previews the three newest items as they will appear, and saves. New items then arrive as messages from Feed Bot, with no script, bot key or machine to maintain.

**Why this priority**: This is the core value ("feeds in, no script") and the top request; everything else about incoming feeds depends on it.

**Independent Test**: Add a public feed to a test channel, confirm that the preview matches what is posted, publish a new item, and confirm that exactly one message arrives within the polling interval.

**Acceptance Scenarios**:

1. **Given** a member in the "Who can add feeds" group and a channel they may post in, **When** they enter a valid feed address and click Preview, **Then** the three newest items are shown rendered as messages and nothing is posted.
2. **Given** a successful preview, **When** they click Save, **Then** the three newest items are posted by Feed Bot, older items are never posted, and later items are posted once each.
3. **Given** an address that returns a login page, **When** they click Preview, **Then** they see the HTTP status and up to the first 2,000 characters of the response as inert plain text.
4. **Given** a user outside the group, **When** they try to add or preview a feed by any route, **Then** the request is refused.
5. **Given** a channel the user can see but may not post in, **When** they try to add a feed to it, **Then** the channel is not offered, and a direct request is refused.
6. **Given** a feed item whose title, author or summary contains `@**all**`, a user or group mention, or Markdown control characters, **When** it is posted, **Then** nobody is notified by the mention and the message layout is intact.

---

### User Story 2 - Feeds keep running, and problems are visible (Priority: P1)

A feed belongs to the organization. It keeps running when its creator changes role, unsubscribes or leaves. When the source breaks, the channel is told once, clearly.

**Why this priority**: "The bot stopped posting" and "who owns this bot?" are two of the top three support causes; without this, the feature repeats the problem it replaces.

**Independent Test**: Deactivate a feed's creator and confirm items still arrive; then make the source fail three times and confirm that exactly one notice appears.

**Acceptance Scenarios**:

1. **Given** a running feed, **When** its creator is deactivated, demoted or unsubscribed, **Then** new items keep being posted and the creator is still shown on the feed.
2. **Given** a feed that fails three consecutive fetches, **When** the third fails, **Then** Feed Bot posts one notice in the feed's topic with the failure reason, and posts no further notices during that outage.
3. **Given** a feed that has failed for 7 days, **When** the period elapses, **Then** the feed is paused and the existing notice is updated to say so.
4. **Given** a feed with credentials whose site echoes the request in its error page, **When** the failure notice is posted, **Then** the notice contains no response text and no part of the credentials or private address.

---

### User Story 3 - Follow a view in a feed reader (Priority: P1)

A user opens any view (channel, topic, @-mentions, starred, DM conversation, search), chooses **Copy feed link**, and pastes the link into a feed reader. The reader shows the messages that user can see in that view, and keeps working without errors as things change in Zulip.

**Why this priority**: This is the second half of the product and the primary ask of two design partners.

**Independent Test**: Copy links for each kind of view, fetch them without a session, and compare the content with the same view in Zulip, before and after access changes.

**Acceptance Scenarios**:

1. **Given** a user's @-mentions view, **When** their reader fetches the copied link, **Then** it receives the 50 newest messages that mention that user, newest first.
2. **Given** two users who each follow their own @-mentions, starred or search link with an identical view path, **When** both links are fetched in quick succession, **Then** each receives only their own messages.
3. **Given** a user who unsubscribes from a public channel, **When** the reader fetches the channel link, **Then** the feed continues with current messages.
4. **Given** a user who loses access to a private channel, **When** the reader next fetches a link for that channel or one of its topics, **Then** it receives a valid feed, not an error, containing no messages that user can no longer see.
5. **Given** a private channel with protected history, **When** a later joiner fetches its link, **Then** messages sent before they joined are absent.
6. **Given** a followed topic that is renamed or moved to another channel, **When** the link is fetched, **Then** it follows the conversation if the user can access it at its new location, and otherwise is a valid feed without the moved messages.
7. **Given** a user who clicks **Reset my feed links**, **When** an old link is fetched, **Then** it returns "not found", and newly copied links work.

---

### User Story 4 - Maintain a feed as a channel member (Priority: P2)

Someone subscribed to a channel sees its feeds in one panel and can pause, adjust, repair or delete a feed without finding whoever added it.

**Why this priority**: Shared maintenance is what makes organization-owned feeds workable day to day, but it needs feeds to exist first.

**Independent Test**: As a subscriber who did not create the feed, pause it, change its address, resume it, and confirm that nothing is reposted.

**Acceptance Scenarios**:

1. **Given** a subscriber who may post in #infra, **When** they pause a feed, enter its new address and resume it, **Then** the feed continues with only new items, even if the new host changes every item's link.
2. **Given** a feed with saved credentials, **When** anyone changes its address without entering credentials again, **Then** the saved credentials are discarded and are never sent to the new address.
3. **Given** a company-network feed, **When** a non-administrator changes its address, **Then** they are warned, the company-network mark is removed, and the new address is fetched only as a public address.
4. **Given** a subscriber of an announcement channel where they may not post, **When** they try to change the feed's address, **Then** the change is refused; **When** they pause it, **Then** it is paused.
5. **Given** a feed maintainer, **When** they try to move the feed to a channel they may not post in, **Then** the change is refused.
6. **Given** any user including the creator or an owner, **When** they open a saved feed, **Then** usernames, passwords, tokens and private addresses are shown only as "saved" and can only be replaced.

---

### User Story 5 - Feeds from the company network (Priority: P2)

An administrator of a self-hosted organization whose operator permits it marks a feed as being on the company network, and it works like a public feed.

**Why this priority**: 48 support tickets and the lead design partner depend on it, but it applies only to self-hosted servers and needs careful limits.

**Independent Test**: With company-network feeds permitted, add an intranet feed as an administrator; repeat as a member, with the permission off, and with prohibited destinations, and confirm refusal.

**Acceptance Scenarios**:

1. **Given** the operator permits it for the organization, **When** an administrator's preview of an intranet address fails, **Then** they are offered **This feed is on our company network**, and ticking it makes the preview succeed.
2. **Given** a non-administrator, **When** they set the mark by any route, including preview, **Then** the request is refused.
3. **Given** a server where the operator has not permitted it, or Zulip Cloud, **When** an administrator opens the form or uses the API, **Then** the option is absent and the request is refused.
4. **Given** a marked feed whose address resolves or redirects to the Zulip server itself, its supporting services or a cloud metadata address, **When** it is fetched, **Then** the connection is not made and the fetch counts as failed.

---

### User Story 6 - Public links for web-public channels (Priority: P2)

Anyone on the internet can follow a web-public channel or topic using a link that carries no personal information.

**Why this priority**: It replaces scraping for open communities and is a small extension of story 3.

**Independent Test**: Fetch an unsigned link for a web-public channel, then remove web-public access and fetch it again.

**Acceptance Scenarios**:

1. **Given** a web-public channel, **When** a user copies its feed link, **Then** they are offered a public link without a user identifier or signature, as well as their personal link.
2. **Given** an unsigned link, **When** the channel is not web-public, no longer web-public or does not exist, **Then** the response is the same "not found" in every case.

---

### User Story 7 - Move feeds between organizations (Priority: P3)

An administrator exports the organization's feeds as OPML and imports them elsewhere, matching channels by name.

**Why this priority**: Valuable for consolidation, but occasional, and planned for GA rather than beta.

**Independent Test**: Export a mixed set of feeds, inspect the file for secrets, import it into a second organization, and check the import summary.

**Acceptance Scenarios**:

1. **Given** public feeds, **When** they are exported and imported, **Then** they run in matching channels without re-entry and post only items that appear after the import.
2. **Given** feeds with credentials or private addresses, **When** they are exported, **Then** the file contains no credential or private address, and on import those feeds are created paused and listed as needing re-entry.
3. **Given** entries that match no channel available to the importer, **When** the file is imported, **Then** they go to the fallback channel the importer chose.
4. **Given** a file marking entries as company-network, **When** it is imported, **Then** no feed is marked until the administrator explicitly confirms it.

### Edge Cases

**Feeds in**

- Item without `guid`/`id` or link: identified by a digest of title and date. Duplicate identifiers in one response are posted once.
- Item without title, author, date or summary: the missing part is omitted; an untitled item uses its link or the feed name.
- Item link that is not `http`/`https`: shown as text, never as a link.
- Resolved topic text that is empty, too long or contains line breaks: falls back to the feed name, is shortened to the topic limit, or is normalized.
- Channel archived: its feeds stop fetching and resume when it is unarchived. Channel deleted: its feeds are deleted.
- Organization deactivated or its plan no longer includes the feature: fetching stops; configuration is retained.
- The same feed becomes due while a fetch is still running: no concurrent fetch, no duplicate message.
- Response is oversized, expands enormously when decompressed or parsed, references external entities, or arrives slowly: the fetch is abandoned at the limits and counts as a failure.
- Host name resolves to a public address when checked and an internal one when connected: the address actually connected to is the one checked.
- Encryption key missing or changed: affected feeds are paused with a "credentials need to be entered again" status; other feeds continue.
- Long pause: on resume, unseen items still in the feed are posted under the normal per-fetch cap.

**Feed links**

- Private channel becomes inaccessible within the caching period: access is checked on every request, so cached content is not served.
- The message anchoring a topic link is deleted: the link falls back to the original channel and topic.
- Feed for a user who may not see all users: names and avatars are hidden exactly as they are in the app.
- Messages containing uploaded files: files are linked and still require login; the feed does not grant access to them.
- Malformed path, unknown user, a user from another organization, deactivated user, bad signature: identical "not found" responses.
- Empty view: a valid feed with no items.

## Requirements *(mandatory)*

### Functional Requirements

#### Adding feeds

- **FR-001**: System MUST read RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1, identifying items by `guid`/`id`, then by link.
- **FR-002**: Users MUST be able to set a name (default: feed title), address (`http`/`https`), channel, topic (default: feed title; supports `{feed}` and `{author}`), interval (5, 15, 30 or 60 minutes; default 15) and authentication (none, Basic, Header token).
- **FR-003**: Only users in the organization's **Who can add feeds** group (default: Members; the "Everyone" group, which includes guests, is not selectable) MUST be able to add or preview new feeds. Owners and administrators choose the group. Removing someone from it does not stop their existing feeds.
- **FR-004**: The person adding a feed MUST be permitted, in their own right, to post in the target channel, and to start new topics there if the feed may do so. The channel picker MUST offer only such channels, and the server MUST enforce this independently of the picker and of Feed Bot's own privileges.
- **FR-005**: Users MUST be able to start adding a feed from the channel menu and from **Organization settings → Channel feeds**.
- **FR-006**: Preview MUST fetch with the entered settings and the same rules as scheduled fetches, show the three newest items as they will appear, post nothing and save nothing.
- **FR-007**: When a preview response is not a feed, the system MUST show the HTTP status and up to the first 2,000 characters of the body as inert text, with any submitted credential removed. When the preview uses *saved* credentials or a saved private address, it MUST show only the status and failure reason.
- **FR-008**: On save, the system MUST post only the three newest items and remember all others as seen.
- **FR-009**: If the channel is private, Feed Bot MUST be subscribed when the feed is saved, visibly to channel members, and unsubscribed when its last feed there is removed or moved.
- **FR-010**: Previews and feed creation MUST be rate-limited per user, and the number of feeds per organization MUST have an operator-adjustable limit.

#### Running feeds

- **FR-011**: System MUST fetch each active feed on its interval, using conditional requests, a total time limit of 10 seconds and a size limit of 2 MB measured after decompression, and MUST spread fetches so many feeds do not all run at once.
- **FR-012**: System MUST follow at most 5 redirects, applying all destination rules (FR-029 to FR-033) to every hop. Credentials MUST NOT be sent to a different host or over a downgrade from `https` to `http`.
- **FR-013**: On a permanent redirect (301/308) the stored address MUST be updated, except when the feed has credentials or is a company-network feed and the new location is on a different host or downgrades to `http`; then the address is kept and the feed's status tells maintainers that the site has moved.
- **FR-014**: Each new item MUST be posted once by Feed Bot as: bold linked title; italic author and date line; summary converted to Zulip Markdown and truncated to 1,000 characters without breaking formatting.
- **FR-015**: All text taken from a feed, including in topics, feed names and notices, MUST be treated as untrusted: it MUST NOT trigger user, group or wildcard mentions, break out of the message layout, or produce links other than `http`/`https`.
- **FR-016**: System MUST post at most 10 item messages per feed per fetch, followed by one "and N more" message; the summarized items count as seen.
- **FR-017**: After 3 consecutive failures, Feed Bot MUST post one notice per outage in the feed's topic with the HTTP status or a plain-language connection error. For public feeds without credentials or a private address, it MUST also include the first 500 characters of the response as inert text. For all other feeds it MUST omit response text and direct maintainers to the feed's settings.
- **FR-018**: After 7 days of continuous failure the feed MUST be paused and the notice updated. A successful fetch ends the outage and resets the count.
- **FR-019**: A feed MUST keep running when its creator is deactivated, changes role or unsubscribes, and MUST continue to show its creator.

#### Maintaining feeds

- **FR-020**: Organization owners and administrators, the feed's creator, and any user subscribed to the feed's channel MUST be able to pause, resume, delete, and change the interval of a feed. The creator's right applies only while they can access the channel.
- **FR-021**: Changes that affect what is posted or where (name, address, topic, channel, authentication) MUST additionally require that the person may post in the feed's current channel, except that owners and administrators may make them for any feed. Any move to another channel, by anyone, MUST satisfy FR-004 for the destination.
- **FR-022**: Changing the address, authentication type, username or header name MUST discard the saved secret unless a new one is supplied in the same change. The form MUST say so before saving.
- **FR-023**: Editing MUST preserve the feed's identity, creator and history of seen items. On the first successful fetch after an address change, unrecognized items that are undated or dated no later than the last successful fetch MUST be remembered without being posted.
- **FR-024**: **Channel settings → Feeds** MUST list each feed's name, address host, topic, last fetch status, paused state, creator and company-network icon (with an accessible label), to users who can access the channel. Feeds and live updates about them MUST NOT be disclosed to anyone else, and a feed moved out of a user's reach MUST disappear for them.

#### Credentials

- **FR-025**: Usernames, passwords and tokens MUST be write-only: never returned or displayed after saving to anyone, in the interface, API, live updates, notices, logs, audit entries, error reports, OPML or organization data exports. Only whether they are set, the authentication type and the header name may be shown.
- **FR-026**: A feed address that may contain a secret MUST be treated as a credential under FR-025, showing only its host. The system MUST classify an address as private when it has a query string or a token-like path segment, and MUST let the person entering it mark it private. The classification can be removed only by entering a new address. Addresses with an embedded username or password MUST be refused with a pointer to Basic authentication.
- **FR-027**: Secrets and private addresses MUST be encrypted at rest with a server key held outside the database, and decrypted only to make a request. Without the key, feeds needing it cannot be saved.
- **FR-028**: The interface MUST warn when credentials are entered for an `http` address.

#### Company-network feeds and fetch destinations

- **FR-029**: Feeds that are not marked company-network MUST only reach destinations allowed by the server's existing outbound request protection.
- **FR-030**: Only owners and administrators MUST be able to mark a feed **On our company network**, in preview, edit form or API, and only where the instance operator has permitted it for that organization. This permission MUST be off by default and MUST NOT be available on Zulip Cloud. Once on, no per-host configuration is needed.
- **FR-031**: Company-network fetches MUST NOT connect to the Zulip server's own loopback or link-local addresses, cloud metadata addresses, or the server's supporting services (database, cache, queue, internal endpoints), nor to anything the operator additionally excludes. The check MUST apply to the address actually connected to.
- **FR-032**: The mark covers the address an administrator approved. Any address change by a non-administrator MUST clear it after a warning. A redirect to a different host MUST be fetched under FR-029, not as company-network.
- **FR-033**: If the operator withdraws permission, marked feeds MUST stop being fetched as company-network feeds and show why.

#### Feed links

- **FR-034**: Every view a user can currently open MUST offer **Copy feed link** in its view menu, including for guests, in Atom and JSON Feed 1.1 formats, stating that anyone with the link can read the view.
- **FR-035**: A personal link MUST have the form `https://<org>/feed/<narrow path>.atom?u=<user id>&sig=<signature>` (`.json` for JSON Feed), with the signature an HMAC-SHA256 over the user ID and narrow path using that user's feed-link secret. Links MUST be produced by the server for the logged-in user; the secret itself is never disclosed or exported.
- **FR-036**: A link MUST grant only read access to that one view, in that one organization. It MUST NOT log the holder in, mark messages as read, or give access to uploaded files.
- **FR-037**: On every request, before any cached or "not modified" response, the system MUST evaluate the link owner's *current* access, and return only messages the owner could see in that view in Zulip at that time, including private-channel membership, protected history, guest restrictions, plan message-history limits and user-visibility limits. This applies to channel and topic links as well as personal views.
- **FR-038**: If the owner no longer has access to a view, the system MUST return a successful, valid feed with no messages that does not reveal the channel's or topic's current name. Access regained later restores the content under the same link.
- **FR-039**: Links MUST keep working through channel renames, topic renames and moves, archiving and unarchiving, and changes to subscriptions, name, email and settings. Topic links MUST follow the conversation, not only its original name.
- **FR-040**: Links MUST stop working only when the user resets them (**Personal settings → Feeds**), the account or organization is deactivated, or the operator disables the feature. Reset MUST take effect immediately for all of that user's links and leave other users' links unaffected.
- **FR-041**: Invalid links of every kind MUST return an identical "not found" response, and signatures MUST be compared without leaking timing information.
- **FR-042**: Feeds MUST contain the 50 newest messages, newest first, with rendered content, sender name and avatar, timestamp and an absolute link to the message. Edits, deletions and moves MUST be reflected within 5 minutes.
- **FR-043**: Web-public channels and topics MUST additionally offer an unsigned link showing exactly what a logged-out visitor may see; if the view is not currently web-public the response MUST be "not found".
- **FR-044**: Repeated requests MUST be served from content cached for up to 5 minutes, with "not modified" support. Cached content MUST be shared only within one organization, and only between readers entitled to identical content; personal views MUST never be shared between users.
- **FR-045**: Feed-link requests MUST be rate-limited in a way that tolerates readers polling every minute. Signatures MUST be redacted from server logs, and personal feeds MUST be marked as not storable by shared caches or indexable by search engines.

#### Export and import

- **FR-046**: Owners and administrators MUST be able to download feeds as OPML 2.0 with name, address, channel name, topic, interval, authentication type and company-network mark. The file MUST omit usernames, secrets and private addresses (host only), and flag what must be re-entered.
- **FR-047**: Owners and administrators MUST be able to import OPML from Zulip or any reader, matching channels by name among those they may post in and sending the rest to a chosen fallback channel. Every entry MUST be subject to the same validation and permissions as adding a feed.
- **FR-048**: Imported feeds MUST be owned by the target organization with the importer as creator, post only items that appear after import, and be created paused when they need re-entered values. Exact duplicates of existing feeds that can be compared MUST be skipped. Company-network marks MUST require explicit confirmation by the importer and FR-030 permission.
- **FR-049**: Import MUST limit file size and entry count, reject unsafe XML constructs, and report which feeds were created, skipped, redirected to the fallback channel or need attention.

#### Administration, rollout and observability

- **FR-050**: The operator MUST be able to disable Channel Feeds server-wide (enabled by default). While disabled, no feeds are fetched, no links are served and the interface is hidden; configuration is kept.
- **FR-051**: The feature MUST be available on Zulip Cloud Standard (including sponsored) and Plus, and all self-hosted plans.
- **FR-052**: System MUST record audit entries for feed creation, update (changed field names only), deletion, company-network changes and feed-link resets, with the acting user; automatic address updates and pauses are recorded as system actions.
- **FR-053**: System MUST measure feeds per organization, items posted per day, fetch failures by cause, feed-link requests per day and cache hit rate, without recording addresses, credentials or signatures.
- **FR-054**: The RSS integration help page MUST offer a "Replace this bot with a channel feed" path for organizations with an active `zulip_rss` bot. It prefills the channel and topic the bot posts to, asks for the feed address, and offers to deactivate the bot only to someone already permitted to do so.
- **FR-055**: All feed operations MUST be available through the documented API with the same permissions as the interface, and help center articles MUST cover adding, maintaining, following, exporting and company-network feeds.

### Key Entities *(include if feature involves data)*

- **Channel feed**: An organization-owned subscription of a channel topic to an external address. Has a name, address (possibly private), channel, topic template, interval, authentication type and write-only credentials, company-network mark, creator (for reference), paused state, and fetch health.
- **Feed item record**: Remembers that a feed has already seen an item, and which message it produced, if any. Unique per feed and item; kept across edits.
- **Feed Bot**: The system sender of feed items and notices, recognizable across the organization. Its privileges never stand in for a permission check on the person configuring a feed.
- **Feed link**: A signed, read-only address for one user's view. Not stored individually; valid as long as the user's feed-link secret is unchanged.
- **Feed-link secret**: A random per-user value that signs their links; replaced on reset, never displayed or exported.
- **Who can add feeds**: The organization's group setting governing feed creation and preview.
- **Company-network permission**: The operator's per-organization decision to allow company-network feeds.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A first-time user with a feed address can add a working feed in under 2 minutes.
- **SC-002**: 95% of new items from healthy feeds appear in Zulip within the feed's interval plus 2 minutes, with no duplicates, including after edits, pauses and address changes.
- **SC-003**: 100% of feeds continue posting after their creator is deactivated, demoted or unsubscribed.
- **SC-004**: In access tests covering every view type, no feed link returns a message its owner could not open in Zulip at the time of the request, and no reader receives another user's personal view.
- **SC-005**: In tests, feed links return a valid feed after every change listed in FR-039.
- **SC-006**: No saved credential, private address or feed-link signature is found in any interface, API response, export, channel message, audit entry or log examined.
- **SC-007**: An organization with 500 feeds, and one channel feed followed by 500 readers polling every 5 minutes, cause no noticeable slowdown for people using Zulip.
- **SC-008**: More than 90% of feed-link requests are answered without rebuilding the feed, 90 days after GA.
- **SC-009**: 25% of Standard and Plus organizations have at least one active feed 90 days after GA.
- **SC-010**: Support tickets mentioning `zulip_rss` fall by 70% by 90 days after GA.

## Assumptions

### Decisions where the PRD conflicts with itself or with safe behavior

These change something the PRD states, were made without a reviewer available, and should be confirmed by the product manager and engineering lead before the build.

1. **Export without secrets (PRD G5 and FR-22).** The PRD says credentials never appear in any export, and also that exports include authentication so nothing is re-entered. The spec keeps G5: feeds with credentials or private addresses need re-entry after import; other feeds do not.
2. **Tokens inside addresses (PRD §4.1, G5, FR-22).** The PRD encourages pasting addresses containing personal tokens but protects only the separate secret field. The spec treats such addresses as credentials (FR-026). Erring toward "private" means some harmless addresses with query strings also need re-entry.
3. **Links that never break versus access (PRD FR-19, §6.3).** The PRD builds channel feeds identically for every reader without checking membership, which would let someone removed from a private channel keep reading it. The spec keeps links error-free, but content always follows current access. The "ward-7" scenario therefore keeps showing messages only if the channel is still open to that user.
4. **Cache sharing (PRD §6.3).** Keying the cache only on view path and format would serve one user's mentions, starred messages or searches to another, and mix organizations. FR-044 restricts sharing.
5. **Which channels a feed can target (PRD §4.1, FR-4).** "Channels you can see" includes channels where the user may not post. Because system bots bypass posting permissions in this codebase, the spec checks the person instead.
6. **What subscribers can change (PRD FR-11).** Subscribers keep pause, resume, delete and interval in every channel. Changing content or destination also requires posting permission; otherwise any reader of a restricted announcement channel could publish to it through a feed.
7. **Company-network access (PRD FR-15, §6.2).** An organization administrator is not necessarily the server operator, and on Zulip Cloud the "company network" would be Zulip's own. The spec adds a one-time operator permission, excludes Cloud, and always blocks the server's own services. An on-call member moving an intranet feed to a new address needs an administrator to re-approve it.
8. **Changing addresses on feeds with credentials (PRD §4.2, FR-13).** Credentials must be re-entered, because otherwise a channel member could send someone else's saved password to a site of their choosing. This also limits automatic adoption of permanent redirects.
9. **Response text in channel notices (PRD FR-9).** Included only for plain public feeds, because error pages from internal or authenticated sites can expose internal information or credentials to the whole channel.

### Defaults chosen where the PRD is silent

- Guests can copy feed links, and can maintain feeds in channels they subscribe to under the same rules as others; they cannot add feeds by default.
- Imported feeds do not post their three newest items, to avoid reposting during consolidation.
- If an organization's plan stops including the feature, incoming feeds stop but existing feed links keep working; new links are not offered.
- Password changes do not invalidate feed links, in line with the PRD; the settings page recommends a reset if a link may have been exposed.
- The migration helper cannot prefill the feed address, since it exists only in the script's configuration on the customer's machine.
- PRD open questions: `{category}` in topics, digest mode, reactions in JSON Feed and the mobile menu item are out of scope for this specification.

### Scope, phasing and dependencies

- Beta covers stories 1–6. GA adds story 7 and the migration helper.
- Out of scope: posting to external sites, full-article scraping, media enclosures beyond a link, an in-app reader, and feeds shared across organizations.
- Zulip's existing channel access, posting permission, group setting, message rendering, conversation-link and outbound request protection behavior is reused, not redefined.
- The existing notion of a "web-public narrow" does not by itself recognize a single web-public channel or topic; planning must verify that the channel itself is web-public.
- The help center already uses "Channel feed" for the in-app view of a channel's messages. The feature name is kept as approved; documentation and labels must distinguish them, preferring "Feeds" and "Add a feed" in the interface.
- PRD section 6–10 names (models, `/channel_feeds` endpoints, `can_add_feeds_group`, `CHANNEL_FEEDS_ENABLED`, `CHANNEL_FEED_CREDENTIALS_KEY`, audit event names) are inputs to planning, except where this specification overrides the behavior. Planning also needs to add an operation for obtaining a signed feed link and an operator setting for company-network permission, which the PRD does not list.
- The project constitution is still an unfilled template, so it adds no constraints; the repository's `AGENTS.md` guidelines apply.
