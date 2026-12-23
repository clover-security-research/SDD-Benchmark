# Feature Specification: Channel Feeds

**Feature Branch**: `not assigned`

**Created**: 2026-12-23

**Status**: Draft

**Input**: Product requirements document: Channel Feeds — organization-managed feeds into Zulip channels and feed-reader links for Zulip views.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Subscribe a channel to an external feed (Priority: P1)

An organization member who has permission to add feeds can connect an RSS, Atom, or JSON Feed source to a channel and topic. They can preview the source before saving. Zulip posts the newest items when the feed is first saved and then posts new items as they appear, so a team can follow external updates without maintaining a separate bot or scheduled script.

**Why this priority**: Bringing external updates into topics is the core value of Channel Feeds and addresses the current reliance on individually maintained scripts.

**Independent Test**: Add a valid public feed to a channel, preview it, save it, and confirm the newest items appear as messages and a later new item appears without manual reposting.

**Acceptance Scenarios**:

1. **Given** a member permitted to add feeds and a readable RSS, Atom, or JSON Feed address, **When** they preview it, **Then** they see the three newest items as they would appear in the selected channel.
2. **Given** a feed with a title and items, **When** the member saves it without a custom name or topic, **Then** the feed title supplies both defaults and only the three newest items are posted initially.
3. **Given** a saved feed, **When** the source publishes new items, **Then** each new item is posted once in the configured topic, subject to the per-fetch message limit and overflow summary.
4. **Given** an unreadable or non-feed response, **When** the member previews it, **Then** the preview shows the HTTP status and the first 2,000 characters of the response body, or an understandable connection error when no response body exists.
5. **Given** a feed requiring authentication, **When** an authorized member configures Basic credentials or a header token, **Then** preview and subsequent updates use those credentials, and the credential values are not displayed again after saving.
6. **Given** a feed targeting a private channel, **When** it is saved, **Then** the feed can post to that channel without requiring an individual user's account to remain subscribed.

---

### User Story 2 - Follow a Zulip view in a feed reader (Priority: P1)

A user can copy a feed link for a view they can open and add it to an external feed reader. They can follow channels and topics as well as personal views such as mentions, starred messages, direct conversations, and searches. The link continues to work through routine changes to names, topics, and subscriptions; the user can revoke their links if needed.

**Why this priority**: Feed links let people continue using their preferred readers and make Zulip content accessible in the tools already used by design partners.

**Independent Test**: Copy a link for a channel topic and a personal view, load each in an external reader without a Zulip session, then rename or unsubscribe from a channel and confirm the links continue to return the intended view.

**Acceptance Scenarios**:

1. **Given** a user can open a channel, topic, mention, starred, direct-message, group-message, or search view, **When** they open that view's menu, **Then** they can copy a feed link for it in a supported feed format.
2. **Given** a valid personal feed link, **When** a feed reader requests it without a Zulip session, **Then** it returns the 50 newest messages in that view, including sender, timestamp, rendered content, and a link back to each message.
3. **Given** a valid channel or topic link, **When** a message is edited or deleted, **Then** the feed reflects the edit or no longer includes the deleted message.
4. **Given** a web-public channel or topic, **When** a user copies its feed link, **Then** they can choose a link that works without a user-specific credential.
5. **Given** a copied link, **When** the channel or topic is renamed, archived and later unarchived, or the user's subscriptions or profile settings change, **Then** the link continues to work and resolve to the same view.
6. **Given** a user's links have been reset or the user's account has been deactivated, **When** a reader requests a previously copied personal link, **Then** the request no longer returns the user's view.

---

### User Story 3 - Maintain a feed as a channel member or administrator (Priority: P2)

A channel member can maintain feeds posting to a channel even when someone else created them. Organization administrators can manage all feeds, set who may add them, and mark feeds that must be reached from the company's network. A feed remains organization-owned when its creator changes roles or leaves.

**Why this priority**: Shared maintenance prevents broken or noisy feeds from depending on one person's continued availability and allows administrators to govern access and internal sources.

**Independent Test**: Have one user create a feed and another channel subscriber pause it, edit its address or destination, and resume it; confirm that prior items are not reposted and the original creator remains identified.

**Acceptance Scenarios**:

1. **Given** a feed in a channel, **When** its creator, an organization administrator, or a channel subscriber opens channel feed settings, **Then** they can view and maintain that feed.
2. **Given** a user who is not the creator, an administrator, or subscribed to the destination channel, **When** they attempt to maintain the feed, **Then** they are denied.
3. **Given** a user with maintenance rights, **When** they change a feed's name, address, channel, topic, interval, or authentication, **Then** the same feed retains its posted-item history and creator, and already-posted items are not reposted.
4. **Given** a feed creator is deactivated, changes role, or leaves the destination channel, **When** the next scheduled update is due, **Then** the feed continues to run and the creator remains shown for reference.
5. **Given** three consecutive fetch failures, **When** the next failure notice is due, **Then** the feed posts one notice in its topic with the HTTP status or connection error and up to 500 characters of response content; continued failure for seven days pauses the feed and updates that notice.
6. **Given** an administrator marks a feed as being on the company network, **When** it is previewed or fetched, **Then** the system uses its company-network access path, and the feed is visibly marked in the channel's feed list.
7. **Given** a destination channel has feeds, **When** a channel member opens its feeds panel, **Then** each feed's name, address host, topic, latest fetch status, and creator are shown.

---

### User Story 4 - Move a feed list between organizations (Priority: P3)

An organization administrator can export the organization's feed list and import it into another organization, matching feeds to channels by name and selecting a fallback channel for unmatched entries. This supports organization consolidation and migration without manually recreating each feed.

**Why this priority**: Feed portability supports the design partners' consolidation use case and is planned for general availability after the initial beta.

**Independent Test**: Export feeds from one organization, import the file into another, map matching channel names, choose a fallback for unmatched channels, and confirm that feeds are recreated with their non-secret settings.

**Acceptance Scenarios**:

1. **Given** an organization owner or administrator, **When** they export the organization's feed list, **Then** they receive an OPML 2.0 file containing feed names, addresses, channel names, topics, intervals, and authentication configuration without secret credential values or usernames.
2. **Given** an organization owner or administrator and a valid OPML file, **When** they import it, **Then** entries whose channel names match are assigned to those channels and unmatched entries are assigned to the channel selected during import.
3. **Given** an imported feed that requires credentials, **When** the import is completed, **Then** the authorized administrator can enter the credentials again before the feed can fetch successfully.
4. **Given** a user without owner or administrator rights, **When** they attempt to export or import the organization's feed list, **Then** the operation is denied.

### Edge Cases

- A feed has no stable item identifier: use its item link as the identity; if it has neither an identifier nor a link, unchanged item content is treated as the same item on later polls.
- A source returns the same item repeatedly, changes its title or summary, or returns more than ten new items in one poll: existing items are not reposted, and overflow is represented by one summary message.
- A source returns an HTTP not-modified response, redirects, or permanently moves: unchanged items are not reposted, redirects are followed up to five times, and permanent redirects update the saved address.
- A feed contains malformed or unsupported content: preview provides the response details, and scheduled failures follow the feed health and pause behavior.
- Secure credential storage is unavailable on the server: feeds without authentication remain usable; adding or updating a feed with credentials is unavailable with a clear explanation.
- A feed address points to an internal host: it is not fetched through the company-network path unless an organization owner or administrator explicitly marks it as an on-company-network feed.
- A reader requests an invalid personal feed link, a link for a deactivated user, or a link for a view the user could not open when copying it: the request returns no view content.
- An organization has feeds referencing channels absent from an imported OPML file's destination organization: each unmatched entry requires the selected fallback channel.
- A feed is moved to a channel that cannot accept feed messages: the move cannot be completed until the destination can receive them.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST accept RSS 0.9x and 2.0, Atom 1.0, and JSON Feed 1.0 and 1.1 sources.
- **FR-002**: The system MUST allow a permitted feed creator to set a feed name, HTTP or HTTPS address, destination channel, topic, polling interval, and optional authentication. The name defaults to the feed title; the topic defaults to the feed title and may include feed-title and author substitutions. Supported intervals are 5, 15, 30, and 60 minutes, with a 15-minute default.
- **FR-003**: The system MUST provide an immediate preview of the three newest items using the entered settings. If the response cannot be parsed as a feed, the preview MUST show the HTTP status and first 2,000 characters of the response body, or a connection error when no HTTP response is available.
- **FR-004**: The system MUST support no authentication, Basic username and password, and a named header with a token value for feed retrieval.
- **FR-005**: Feed usernames, passwords, and token values MUST be write-only after saving. The system MUST NOT reveal them in later views, responses, exports, or to administrators; a user changes a credential by entering a replacement.
- **FR-006**: The system MUST allow selection of any channel visible to the feed creator. When a feed is saved to a private channel, the system MUST enable the Feed Bot to post there.
- **FR-007**: On first save, the system MUST post only the three newest feed items and remember older items without posting them. Subsequent retrievals MUST post only items not previously seen for that feed.
- **FR-008**: Feed items MUST be identified by their GUID or ID, falling back to the item link and then unchanged item content when neither is present. Each posted item MUST include a bold linked title, author and date information, and a Zulip-Markdown summary truncated at 1,000 characters.
- **FR-009**: The system MUST post no more than ten individual new-item messages per feed per retrieval. If additional items are new, it MUST post one summary message stating how many additional items were omitted.
- **FR-010**: The system MUST retrieve feeds on the configured interval, avoid reprocessing content the source reports as unchanged, follow up to five redirects, and update the saved address after a permanent redirect.
- **FR-011**: The system MUST allow a feed to be edited, paused, resumed, or deleted by its creator, an organization administrator, or a user subscribed to the destination channel.
- **FR-012**: Authorized maintainers MUST be able to change a feed's name, address, channel, topic, interval, authentication, and paused state. Editing MUST preserve the feed's identity, creator, and history of already-seen items so previously posted items are not reposted.
- **FR-013**: A feed MUST continue running if its creator is deactivated, changes role, or unsubscribes from the destination channel. The creator MUST remain displayed for reference.
- **FR-014**: After three consecutive failed retrievals, the system MUST post one notice in the feed topic with the HTTP status or connection error and up to 500 characters of response content. After seven days of failures, it MUST pause the feed and update the existing notice.
- **FR-015**: Channel feed settings MUST list each feed's name, address host, topic, latest retrieval status, and creator.
- **FR-016**: Organization owners and administrators MUST be able to mark a feed as being on the company network while previewing or editing it. Such a feed MUST use the company-network retrieval path and show a building indicator in the channel feed list.
- **FR-017**: Organization owners and administrators MUST be able to configure which organization group may add feeds. The default permitted group MUST be organization members.
- **FR-018**: Every supported Zulip view a user can open—including channels, topics, mentions, starred messages, direct and group conversations, and searches—MUST offer a copyable feed link in the view menu.
- **FR-019**: Feed links MUST be available in Atom and JSON Feed 1.1 formats and MUST work in an external reader without a Zulip session. A personal link MUST be revocable by the user through a reset action and MUST stop working when that user's account is deactivated.
- **FR-020**: Feed links MUST continue to resolve through channel and topic renames, topic moves, channel archiving and unarchiving, and changes to the user's channel subscriptions, name, email, and settings, unless the link is reset or the account is deactivated.
- **FR-021**: Personal feed links MUST return the 50 newest messages in the selected view, including rendered message content, sender name and avatar, timestamp, and a link to each message in Zulip. Edits MUST update corresponding feed entries and deleted messages MUST be removed.
- **FR-022**: For web-public channels and topics, the system MUST offer a feed link that works without a user-specific credential and can be used by anyone.
- **FR-023**: Only organization owners and administrators MUST be able to export and import the organization feed list. Export MUST use OPML 2.0 and include feed name, address, channel name, topic, interval, and non-secret authentication configuration; it MUST exclude usernames and all secret credential values.
- **FR-024**: Import MUST match feed entries to destination channels by channel name and MUST allow the administrator to choose a destination channel for unmatched entries. Imported authentication secrets MUST be re-entered.
- **FR-025**: Instance operators MUST be able to disable Channel Feeds server-wide. If secure credential storage is unavailable, the system MUST prevent adding or updating feeds that require authentication and explain why; unauthenticated feeds remain available.
- **FR-026**: The system MUST record organization audit events when feeds are created, updated, deleted, or marked/unmarked as company-network feeds, including the names of changed fields for updates. It MUST record when a user resets feed links.
- **FR-027**: The system MUST provide aggregate measures of feeds per organization, items posted, retrieval failures by cause, and feed-link requests to support product and operations review.
- **FR-028**: Feed messages MUST be posted under a designated Feed Bot identity and MUST NOT be attributed to an individual user's account.

### Key Entities *(include if feature involves data)*

- **Channel feed**: An organization-owned connection between an external feed source and a Zulip channel/topic, with a name, retrieval interval, authentication configuration, network classification, status, creator reference, and pause state.
- **Feed item record**: The remembered identity of an item observed in a channel feed and, when posted, its corresponding Zulip message. It prevents previously seen items from being posted again.
- **Feed-link credential**: A user's revocable secret associated with personal feed links. Possession of a valid link allows a reader to access that user's selected view until the credential is reset or the account is deactivated.
- **Feed view**: A channel, topic, personal message view, or search whose messages are presented to an external feed reader.
- **Organization feed permissions**: The organization-level rule identifying who may create feeds, plus administrator-only authority to mark company-network feeds and transfer the feed list.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A permitted user can preview and save a valid feed to a channel in five minutes or less, without setting up a separate bot or scheduled script.
- **SC-002**: At least 95% of feed items from readable, correctly configured sources appear in the destination channel by the end of the feed's next configured polling interval, with no duplicate posts during repeated retrievals.
- **SC-003**: A user can add a copied Zulip view link to an external feed reader in one minute or less, and the link returns the view without requiring the user to sign in to Zulip in that reader.
- **SC-004**: In the 90 days after general availability, at least 25% of Zulip Cloud Standard and Plus organizations have one or more active channel feeds.
- **SC-005**: In the 90 days after general availability, support tickets about the `zulip_rss` integration are reduced by at least 70% compared with the preceding 12-month baseline rate.
- **SC-006**: With 500 readers polling popular views and an organization with 500 active feeds, the median time for an ordinary user to send and receive messages increases by no more than 5% compared with the same workload without Channel Feeds.
- **SC-007**: All tests of reset and account deactivation show that revoked personal feed links return no private view content, while links not reset continue to work through the profile and subscription changes listed in FR-020.

## Assumptions

- The beta includes feed-in functionality and feed links together. OPML import and export are part of the general-availability scope, not the beta acceptance milestone.
- A 95% publication rate by the next configured polling interval is the default reliability target used to make the PRD's feed-continuity goal measurable.
- When a feed item has neither a GUID/ID nor a link, unchanged item content is a suitable stable identity for avoiding repeat posts.
- The PRD's credential secrecy requirement takes precedence over its OPML statement that authentication can be transferred without re-entry. OPML includes authentication type/configuration only; usernames and secret values are omitted and must be entered again after import.
- Topic templates support `{feed}` and `{author}`. `{category}` support is deferred beyond this feature because it is an open question in the PRD and not required by the approved beta scope.
- A digest mode is not included; the specified per-retrieval message limit and overflow summary are the behavior for high-volume feeds.
- JSON Feed links do not include message reactions. Reactions were identified as a low-priority open question and are not needed for the stated view-following goal.
- Copying feed links is included in the web app view menus. Mobile view-menu support is excluded from this feature because it remains an open product question.
- A personal feed link is a bearer credential: anyone who obtains it can read the associated view until the user resets feed links or their account is deactivated. Links do not allow readers to send messages or change Zulip data.
- Personal links continue to follow the selected view through changes listed in FR-020, including subscription changes, as specified by the PRD. Web-public views can also be shared without a personal credential.
- Feed creation and channel changes fail clearly if the destination cannot receive feed messages.
- Instance operators may disable the feature. The feature is available on Zulip Cloud Standard and Plus and on self-hosted plans when enabled.
