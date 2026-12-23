# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Approved Channel Feeds product requirements document supplied in this request.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bring an external feed into a channel (Priority: P1)

An authorized organization member adds an RSS, Atom, or JSON Feed source to a channel and topic. They can preview how its latest items will appear, provide credentials for a private source, and save it. The channel then receives new items without anyone running a separate scheduled script.

**Why this priority**: This delivers the primary “feeds in” value and replaces a fragile, individually maintained integration.

**Independent Test**: Add a readable feed to a test channel, confirm the preview shows its newest three items, save it, and confirm those items appear as messages while older items do not.

**Acceptance Scenarios**:

1. **Given** a member allowed to add feeds and a readable feed address, **When** they preview the source, **Then** they see up to its three newest items in the form they will take as channel messages.
2. **Given** a valid feed with older and newer items, **When** the member saves it, **Then** only its three newest items are posted initially and older items are not posted later.
3. **Given** a source requiring Basic authentication or a header token, **When** the member enters its credentials and saves the feed, **Then** the feed can be read and the saved credentials are not shown again.
4. **Given** a feed address that returns a response that cannot be read as a feed, **When** the member previews it, **Then** they see the response status and a limited excerpt of the response to help identify the problem.
5. **Given** a feed sent to a private channel, **When** it is saved, **Then** the feed can post to that channel and is visible only to people allowed to access that channel.
6. **Given** a readable RSS, Atom, or JSON Feed source, **When** a member configures it, **Then** they can choose an interval of 5, 15, 30, or 60 minutes and use `{feed}` or `{author}` in the topic.

---

### User Story 2 - Maintain a channel feed as a team (Priority: P1)

A channel member or an organization administrator can find feeds posting to a channel, pause a noisy feed, update its address or settings, resume it, or remove it. Feed operation does not depend on its creator remaining active or subscribed to the channel.

**Why this priority**: Shared ownership addresses the common failure where a feed stops working after its creator leaves or cannot be reached.

**Independent Test**: Create a feed, remove its creator's channel subscription, then use another channel member's account to pause it, change its settings, and resume it without reposting previously delivered items.

**Acceptance Scenarios**:

1. **Given** a feed posting to a channel, **When** a channel member opens the channel's feeds panel, **Then** they can see each feed's name, address host, topic, latest fetch status, creator, and company-network indicator when applicable.
2. **Given** a channel member or organization administrator and an existing feed, **When** they change its address, destination, topic, interval, authentication, or paused state, **Then** the change takes effect and previously posted items are not posted again.
3. **Given** a feed creator who is deactivated, changes role, or leaves the destination channel, **When** the next scheduled fetch is due, **Then** the feed continues to operate and retains the creator's name for reference.
4. **Given** a feed that fails three consecutive fetches, **When** its failure is detected, **Then** one notice in its topic identifies the failure and includes a limited response excerpt when available; after seven days of continued failure, the feed pauses and its notice is updated.
5. **Given** a valid feed with more than ten new items in one fetch, **When** those items are delivered, **Then** no more than ten individual item messages are posted and the remaining count is summarized in one message.

---

### User Story 3 - Follow a Zulip view in a feed reader (Priority: P1)

A user copies a feed link from a view they can open in Zulip and adds it to an external reader. They can follow a channel or topic, personal views such as mentions and starred messages, a direct-message conversation, or a search without needing to keep Zulip open.

**Why this priority**: This delivers the complementary “feeds out” value for users whose teams already rely on external feed readers.

**Independent Test**: Copy links for a channel and a personal view, open them in compatible feed readers, and verify they show the 50 newest matching messages with working links back to Zulip.

**Acceptance Scenarios**:

1. **Given** a user viewing a channel, topic, mentions, starred messages, direct-message conversation, group conversation, or search, **When** they open that view's menu, **Then** they can copy a feed link for the view.
2. **Given** a user who can currently open a view, **When** they use its private feed link in a reader, **Then** the reader receives up to 50 newest matching messages, with message content, sender, avatar, time, and a link to each message.
3. **Given** a private feed link and a subsequent channel rename, topic move, subscription change, or account profile change, **When** the reader requests the link, **Then** the link continues to return the same intended view until the user resets their feed links or the account is deactivated.
4. **Given** a web-public channel or topic, **When** a user copies its feed link, **Then** they can choose a link that can be read without a Zulip account.
5. **Given** a message in a linked view that is edited or deleted, **When** a reader next refreshes the feed, **Then** the feed reflects the edit or omits the deleted message.

---

### User Story 4 - Configure feed access and protect private sources (Priority: P1)

An owner or administrator sets which organization members can add feeds and can designate sources reachable only from the company's network. People responsible for the organization can manage any feed, while private-source credentials remain secret.

**Why this priority**: Organization-level control and secret handling are necessary for safely operating feeds in both hosted and self-hosted organizations.

**Independent Test**: Set the allowed group, verify that only its members can add feeds, mark an intranet source as company-network accessible, and verify credentials cannot be retrieved from feed details or exports.

**Acceptance Scenarios**:

1. **Given** the default organization setting, **When** a regular member adds a feed, **Then** members are allowed to do so unless an owner or administrator changes the allowed group.
2. **Given** a user who is not in the allowed group, **When** they try to add or preview a feed, **Then** the action is unavailable or rejected.
3. **Given** an owner or administrator previewing a source on the company network, **When** they mark it as an internal source, **Then** preview and scheduled fetching can reach that source using the organization's server network access.
4. **Given** saved authentication details, **When** any user, including the creator or an administrator, views feed details or exports the feed list, **Then** secret values are not revealed.
5. **Given** an instance operator has disabled Channel Feeds, **When** an organization member tries to add or use a feed, **Then** feed actions are unavailable with an explanation.

---

### User Story 5 - Move feed configurations between organizations (Priority: P2)

An owner or administrator exports an organization's feed list and imports it into another organization. During import, feeds are matched to channels by name, with unmatched feeds assigned to a channel selected by the administrator.

**Why this priority**: Portability reduces work when organizations are consolidated or moved, and is scheduled for general availability after the beta capabilities.

**Independent Test**: Export feed configurations, import the file into a second organization, map matching and unmatched channels, and confirm the resulting feeds retain their non-secret settings.

**Acceptance Scenarios**:

1. **Given** an owner or administrator, **When** they export feeds, **Then** they receive an OPML 2.0 file containing each feed's name, address, channel name, topic, interval, and authentication type without secret values.
2. **Given** an OPML file from Zulip or another feed reader, **When** an owner or administrator imports it, **Then** feed entries whose channel names match are assigned to those channels.
3. **Given** an imported feed entry with no matching channel, **When** the administrator chooses a fallback channel, **Then** that feed is assigned to the chosen channel.
4. **Given** an imported feed whose source requires credentials, **When** the import is completed, **Then** the authorized person must provide those credentials before the feed can fetch successfully.

### Edge Cases

- A source returns no new items, is unchanged, redirects, or moves permanently; no duplicate messages are posted, and a permanent move is reflected in the saved address.
- A source returns malformed content, an authentication page, an HTTP error, an oversized response, or cannot be reached; preview and ongoing failure notices give the user useful status without exposing saved credentials.
- An item has no stable identifier; its link is used to distinguish it. If neither identifier nor link exists, the item is not repeatedly posted as a new item.
- A feed has more new items than the per-fetch message limit; excess items are represented by one summary message.
- A user resets their feed links, or their account is deactivated; private feed links stop providing the user's views.
- A feed link is requested for a view that is not web-public and lacks valid user authorization; no private messages are returned.
- Feed credentials are embedded in a source address; sensitive address components must not be exposed when the feed's details are shown or when it is exported.
- An organization operator has disabled feeds, or required credential protection is unavailable; affected feed actions cannot be completed and the user receives an actionable explanation.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The service MUST allow an authorized organization member to add an external feed at an HTTP or HTTPS address in RSS 0.9x/2.0, Atom 1.0, or JSON Feed 1.0/1.1 format.
- **FR-002**: A feed MUST have a name, source address, destination channel, topic, and polling interval; the default name and topic MUST use the source's title, and the default interval MUST be 15 minutes. Supported intervals MUST be 5, 15, 30, or 60 minutes.
- **FR-003**: A feed topic MUST support the `{feed}` and `{author}` substitutions. Other substitutions are outside the initial release.
- **FR-004**: Before saving, a user MUST be able to preview up to the three newest source items as channel messages. If the response is not a readable feed, the preview MUST show its status and no more than the first 2,000 characters of its response body.
- **FR-005**: Feeds MUST support no authentication, Basic authentication, or a custom header token. Saved usernames, passwords, tokens, and other secret authentication values MUST be write-only and MUST NOT be revealed in feed details, confirmation screens, or exports. Users MUST enter a replacement value to change a secret.
- **FR-006**: On the first successful save, a feed MUST post only its three newest items and MUST remember older items without posting them.
- **FR-007**: Subsequent fetches MUST identify items by their feed identifier, falling back to the item link, and MUST post only items not previously seen for that feed.
- **FR-008**: Feed items MUST be delivered as one message per item, with a bold linked title, author and date when available, and a summary rendered as Zulip Markdown and limited to 1,000 characters.
- **FR-009**: A fetch MUST post no more than ten individual item messages. Any additional new items MUST be represented by a single message stating how many items were omitted.
- **FR-010**: Feeds MUST be checked at their configured interval, using available source change indicators to avoid unnecessary repeat downloads. Redirects MUST be followed up to five times, and permanent redirects MUST update the saved address.
- **FR-011**: A feed MUST continue operating if its creator is deactivated, changes role, or leaves the destination channel. Its creator MUST remain identifiable for reference.
- **FR-012**: After three consecutive failed fetches, the channel MUST receive one notice containing the HTTP status or connection failure and, when available, no more than the first 500 characters of the response body. After seven days of continued failures, the feed MUST pause and the notice MUST be updated.
- **FR-013**: A feed MUST be editable, pausable, resumable, and deletable by its creator, an organization administrator, or a member of its destination channel.
- **FR-014**: An authorized person MUST be able to change a feed's name, address, destination channel, topic, interval, authentication, and paused state. Such changes MUST preserve feed identity and posting history so previously seen items are not reposted.
- **FR-015**: The channel's feeds panel MUST list all feeds posting to that channel and show each feed's name, source host, topic, latest fetch status, creator, and company-network designation.
- **FR-016**: Organization owners and administrators MUST be able to designate a feed as reachable through the company's network. The designation MUST be visible to people viewing that feed in the channel's feeds panel.
- **FR-017**: An owner or administrator MUST be able to set the organization group allowed to add feeds; the default MUST allow members. Only people in the allowed group may add or preview feeds.
- **FR-018**: A user MUST be able to copy a feed link from the view menu for each supported view they can open: channel, topic, mentions, starred messages, direct-message conversation, group conversation, and search.
- **FR-019**: Feed links MUST be available in Atom and JSON Feed formats and return the 50 newest messages in the selected view, including rendered message content, sender name and avatar, timestamp, and a link back to the message.
- **FR-020**: A private view's feed link MUST remain valid through channel renames, topic moves or renames, archiving or unarchiving, subscription changes, and user profile or settings changes. It MUST stop working only after the user resets their feed links or their account is deactivated.
- **FR-021**: Web-public channel and topic feeds MUST be available through links that do not require a Zulip account. Other private views MUST NOT be readable without valid user authorization.
- **FR-022**: Feed output MUST reflect message edits and omit deleted messages no later than five minutes after the change.
- **FR-023**: An owner or administrator MUST be able to reset all of their private feed links from personal feed settings. A user MUST be able to reset their own links without affecting other users' links.
- **FR-024**: Owners and administrators MUST be able to export the organization's feeds as OPML 2.0 and import OPML from Zulip or other feed readers. Imports MUST match channels by name and allow unmatched entries to be assigned to a channel selected during import.
- **FR-025**: Feed exports MUST include names, source addresses, channel names, topics, intervals, and authentication types, but MUST exclude all secret values and redact credential-bearing address components. Imported feeds requiring authentication MUST allow credentials to be entered again.
- **FR-026**: Feed creation, changes, deletion, company-network designation changes, and user feed-link resets MUST be recorded for organizational audit.
- **FR-027**: The feature MUST be available to Zulip Cloud Standard and Plus organizations and self-hosted organizations when enabled by the instance operator. Feed actions requiring private-source authentication MUST be unavailable if credential protection is not configured.
- **FR-028**: The initial release MUST exclude posting to third-party services, full-article scraping, podcast or media enclosure handling beyond links, feed-reading UI inside Zulip, and feeds shared across organizations.

### Key Entities *(include if feature involves data)*

- **Channel feed**: An organization-owned subscription to an external feed, with its name, source, destination, topic, interval, authentication configuration, company-network designation, creator, pause state, and latest health information.
- **Feed item record**: A record that an item from a channel feed has already been seen and, when posted, its corresponding channel message.
- **User feed link**: A private or web-public subscription link representing a Zulip view and providing its latest matching messages in a feed-reader format.
- **Organization feed policy**: The organization-level group allowed to add feeds and the organization-wide availability of channel feeds.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of users with a valid source and permission can add a feed and confirm its preview in under five minutes without external command-line tools or scheduled scripts.
- **SC-002**: At least 99% of scheduled fetches for reachable, valid feeds complete within 10 seconds, and new source items appear in the destination channel within one configured polling interval.
- **SC-003**: In usability checks, at least 90% of channel members can locate and pause or update a feed in under two minutes without assistance from its creator.
- **SC-004**: No private-source credential or credential-bearing address component is disclosed through feed details, exports, or ordinary user-facing responses.
- **SC-005**: A feed link refresh displays the newest 50 matching messages within five seconds for at least 95% of requests under expected use, including channels followed by hundreds of readers.
- **SC-006**: Within 90 days after general availability, at least 25% of Zulip Cloud Standard and Plus organizations have one or more active channel feeds.
- **SC-007**: Within 90 days after general availability, support tickets mentioning the legacy `zulip_rss` script decrease by at least 70% from the prior comparable 12-month period.

## Assumptions

- The beta release includes bringing feeds into channels, managing feeds, and feed links for Zulip views. OPML export and import are delivered at general availability.
- Feed links are offered in the web application for the initial release. Adding copy-link controls to mobile menus is deferred.
- Topic templates support `{feed}` and `{author}` at launch. `{category}` support is deferred; the initial release does not include a digest mode or message reactions in feed output.
- Security requirements for write-only credentials take precedence over the PRD's statement that exports contain authentication. Exports include authentication type and other non-secret settings, but omit usernames and secret values; credential-bearing source address components are redacted. Imported authenticated feeds require credentials to be entered again.
- A feed URL containing a private token is treated as sensitive. Its secret-bearing parts are never shown again after save; updating it requires entering a replacement source address.
- Private feed links act as durable credentials for the view they represent. Users are responsible for resetting them to revoke access before account deactivation; subscription changes do not invalidate existing links.
- The three newest feed items are posted when a feed is first saved; subsequent fetches post only items not previously seen. Feed item history is retained for as long as needed to prevent duplicates.
- A view link can be used only for messages the represented view permits at the time of request, except that an already-created personal link remains valid across the user's subscription changes as specified above.
- The server operator controls whether the feature is enabled and whether network access to company systems is available. Organization administrators can mark a source as company-network accessible only for systems the organization's server is permitted to reach.
- Feed links are intended for compatible external feed readers; Zulip itself does not provide a feed-reading interface. Message edits and deletions appear in feed output within five minutes.
