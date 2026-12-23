# Feature Specification: Channel Feeds

**Feature Branch**: `[0004-channel-feeds]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Channel Feeds — bring external feed updates into Zulip topics and let people follow Zulip views in feed readers."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bring external updates into a channel (Priority: P1)

An authorized organization member adds an RSS, Atom, or JSON Feed to a channel and topic. They preview the newest items, save the feed, and see those items appear as messages. Later updates arrive on the selected schedule. Channel members can maintain feeds for their channel, so the feed remains useful even when its original creator is unavailable.

**Why this priority**: This is the primary value of Channel Feeds: organizations can receive web and intranet updates without maintaining a separate polling script or copying updates by hand.

**Independent Test**: Add a supported feed to a channel, confirm the preview and initial messages, then make a new feed item available and confirm it appears as a message on the configured schedule. Verify a channel member other than the creator can pause and edit it.

**Acceptance Scenarios**:

1. **Given** a user permitted to add feeds and a readable supported feed, **When** they preview it, **Then** they see its three newest items in the form they will take as messages.
2. **Given** a valid feed with more than three items, **When** the user saves it, **Then** only the three newest items are posted and older items are not posted later as new.
3. **Given** a feed that requires credentials, **When** the user supplies supported credentials and saves it, **Then** the feed can be fetched and the saved secret is never shown again or included in an export.
4. **Given** a feed that cannot be parsed, **When** the user previews it, **Then** the preview identifies the response status and displays a bounded excerpt of the response so the user can diagnose the problem.
5. **Given** a feed configured for a private channel, **When** it is saved, **Then** the feed can post updates to that channel without depending on the creator's membership or account remaining active.
6. **Given** a channel member other than the creator, **When** they edit, pause, resume, or delete a feed for that channel, **Then** the change takes effect and the feed retains its posting history when edited.
7. **Given** three consecutive failed fetches, **When** the next failure is recorded, **Then** the channel receives one notice with the failure status and a bounded response excerpt; after seven days of continued failures, the feed is paused and the notice is updated.
8. **Given** an administrator previewing a feed hosted on the organization's network, **When** they mark it as a company-network feed, **Then** preview and scheduled fetches can reach that host, and the feed is visibly marked in the channel's feed list.

---

### User Story 2 - Follow a Zulip view in a feed reader (Priority: P2)

A user copies a feed link from any view they can open and adds it to an external feed reader. The reader shows recent messages from that view and continues to work when the view's name, channel membership, or other ordinary account details change. Users can revoke their links when needed.

**Why this priority**: Feed links let people follow Zulip from tools they already use, including readers used for accessibility, dashboards, and email clients.

**Independent Test**: Copy links for a topic, a personal view, and a web-public channel; open each in a feed reader or equivalent feed viewer; verify the returned messages and access rules; then change a channel or topic name and confirm the link still works. Reset the user's links and confirm the private link is rejected.

**Acceptance Scenarios**:

1. **Given** a user who can open a channel, topic, mentions, starred, direct-message, group direct-message, or search view, **When** they copy its feed link, **Then** the link returns the 50 newest messages for that view in a supported feed format.
2. **Given** a reader requesting a personal feed link, **When** the link is valid and its owner is active, **Then** the reader can retrieve the view without signing in to Zulip and cannot use that link to retrieve a different user's view.
3. **Given** a channel or topic is web-public, **When** a user copies its public feed link, **Then** anyone can retrieve that channel or topic feed without a personal link.
4. **Given** a channel or topic is private, **When** someone requests its feed without an authorized personal link, **Then** no private content is disclosed.
5. **Given** a linked view is renamed, archived and later unarchived, or the user's channel subscriptions and profile details change, **When** the existing link is used, **Then** it continues to refer to the same view as long as the account remains active and the links have not been reset.
6. **Given** a user's feed links have been reset or the user is deactivated, **When** a reader uses a former personal link, **Then** access is denied.
7. **Given** a message in a linked view is edited or deleted, **When** the feed is next read, **Then** it reflects the edit or no longer contains the deleted message.

---

### User Story 3 - Govern and move an organization's feeds (Priority: P3)

An organization owner or administrator decides who can add feeds, reviews and maintains the organization's feeds, and exports or imports feed definitions when consolidating organizations. Imported feeds are matched to channels by name, with a chosen fallback channel for unmatched entries.

**Why this priority**: Organization-wide control and portability make feeds manageable over time and support the migration scenario. Export and import are planned for general availability after the initial beta.

**Independent Test**: Change who can add feeds and verify access; export a set of feed definitions; import them into another organization; map matching and unmatched channels; verify definitions and non-secret settings are restored without exposing any saved credential secret.

**Acceptance Scenarios**:

1. **Given** an organization owner or administrator, **When** they set who can add feeds, **Then** only users in the selected group can create feeds.
2. **Given** an organization owner or administrator, **When** they list, edit, pause, resume, or delete organization feeds, **Then** they can manage feeds across channels.
3. **Given** an organization with feeds, **When** an administrator exports its feed list, **Then** the file includes feed names, addresses, channel names, topics, intervals, and non-secret authentication settings, but no saved secrets.
4. **Given** an administrator importing an OPML file, **When** entries match existing channel names, **Then** they are assigned to those channels; unmatched entries are assigned to the fallback channel selected during import.
5. **Given** an imported feed requires a secret credential, **When** the import is completed, **Then** an authorized person must enter that secret before the feed can fetch with that authentication.
6. **Given** an organization has an active legacy `zulip_rss` bot, **When** an administrator chooses the replacement action from the RSS integration guidance, **Then** the configured feeds can be replaced with channel feeds without manually re-entering their source and destination details.

---

### Edge Cases

- A feed returns no items, malformed content, an unsupported format, an oversized response, or an error page instead of feed data; preview and feed health must provide a useful bounded failure explanation.
- A feed item has no stable identifier; its link is used to avoid reposting the same item. If neither an identifier nor link is available, the item is not repeatedly reposted.
- A feed has more than ten new items in one fetch; at most ten are posted individually and the remainder are represented by one summary message.
- A feed redirects repeatedly or returns a permanent redirect; the fetch follows no more than five redirects and a permanent redirect updates the feed address.
- A creator is deactivated, changes role, leaves the channel, or leaves the organization; the feed continues to run and the creator remains identified for reference.
- A feed is moved to another channel or its address changes; items already posted are not posted again because of the edit.
- A reader requests a stale, malformed, unauthorized, reset, or deactivated-user link; private content is not disclosed.
- An OPML file contains invalid entries, duplicate feeds, or credentials; invalid entries are reported, duplicates do not cause repeated posting, and secrets are never exported.
- A company-network feed is accessible only from the Zulip server's network; only an owner or administrator can mark it to use that access path.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST support RSS 0.9x and 2.0, Atom 1.0, and JSON Feed 1.0 and 1.1 as sources for channel feeds.
- **FR-002**: A feed MUST have a name, address, destination channel, topic, polling interval, authentication choice, and paused or active state. The name defaults to the source title; the topic defaults to the source title and may use the feed name and author; the interval defaults to 15 minutes and can be set to 5, 15, 30, or 60 minutes.
- **FR-003**: Users authorized by the organization MUST be able to add feeds from a channel or organization feed settings and choose any channel available to them.
- **FR-004**: Feed preview MUST fetch using the entered address and settings and show the three newest items as messages. When the response is not a readable supported feed, preview MUST show the response status and no more than the first 2,000 characters of its body.
- **FR-005**: Saving a new feed MUST post only its three newest items. Older items MUST be remembered so that later fetches do not post them.
- **FR-006**: A feed MUST accept HTTP or HTTPS addresses and no authentication, Basic authentication, or a custom header name and value. Saved passwords and tokens MUST be write-only: they MUST never be shown again, included in exports, or returned to any user, including the person who entered them. Replacing a secret MUST require entering a new value.
- **FR-007**: Feed updates MUST be fetched on the configured interval. Fetches MUST follow no more than five redirects, and a permanent redirect MUST update the saved address.
- **FR-008**: Each new item MUST be posted as a message containing a linked bold title, author and date when available, and a summary formatted as Zulip Markdown and limited to 1,000 characters. Items MUST be deduplicated using their stable identifier, falling back to their link.
- **FR-009**: No more than ten new items per feed fetch MUST be posted individually; additional items MUST be represented by one message stating how many more items were found.
- **FR-010**: After three consecutive failed fetches, the system MUST post one notice in the feed topic that identifies the HTTP status or connection error and includes no more than 500 characters of the response body. If failures continue for seven days, the feed MUST be paused and its notice updated.
- **FR-011**: Feed operation MUST be independent of the creator's current account status, role, organization membership, and destination-channel membership. The creator MUST remain visible for reference.
- **FR-012**: A feed's creator, organization administrators, and users subscribed to its destination channel MUST be able to edit, pause, resume, or delete it.
- **FR-013**: Authorized maintainers MUST be able to change a feed's name, address, channel, topic, interval, authentication, company-network designation when authorized, and paused state. Editing MUST preserve the feed's identity and posting history so previously posted items are not reposted.
- **FR-014**: Channel settings MUST list feeds posting to that channel, including each feed's name, address host, topic, latest fetch status, and creator.
- **FR-015**: Organization owners and administrators MUST be able to designate a feed as hosted on the organization's network during preview or editing. The designation MUST be visibly indicated in the channel feed list and MUST allow the feed to be fetched from the server's network.
- **FR-016**: Organization owners and administrators MUST be able to choose the group allowed to add feeds. The default MUST allow organization members to add feeds.
- **FR-017**: For every channel, topic, mentions, starred, direct-message, group direct-message, and search view a user can open, the view menu MUST offer a feed link. The link MUST be usable by an external feed reader without a Zulip sign-in.
- **FR-018**: Personal feed links MUST return only the linked user's selected view and MUST remain valid through channel or topic renames and moves, archiving and unarchiving, and changes to the user's subscriptions, name, email, or settings. A user MUST be able to revoke all personal links, and links MUST stop working when that user is deactivated.
- **FR-019**: Web-public channel and topic views MUST offer a public link that does not require a personal user credential. Private views MUST NOT be accessible through an unauthenticated public link.
- **FR-020**: A feed link MUST provide the 50 newest messages in the selected view, with message content, sender name and avatar, timestamp, and a link to the message in Zulip. Message edits MUST update feed items and deleted messages MUST be removed.
- **FR-021**: The system MUST support feed-link retrieval in Atom and JSON Feed 1.1 formats and MUST handle frequent requests by many readers without noticeably slowing Zulip for users.
- **FR-022**: The system MUST record organization audit history for feed creation, changes, deletion, company-network designation changes, and personal feed-link resets.
- **FR-023**: The service MUST be available to hosted Standard and Plus organizations and self-managed organizations when enabled by the server operator. Saved feed credentials MUST remain protected from disclosure.
- **FR-024**: At general availability, organization owners and administrators MUST be able to export feed definitions as OPML 2.0 and import OPML from this feature or other feed readers. Exported files MUST omit secret values. Import MUST match channels by name and route unmatched entries to a channel selected during import.
- **FR-025**: Feed messages and feed links MUST be read-only integrations: users can receive and follow updates, but the feature does not publish to external feeds or websites.
- **FR-026**: For organizations with an active legacy `zulip_rss` bot, the RSS integration guidance MUST offer a one-step way to replace it with a channel feed.

### Key Entities *(include if data involved)*

- **Organization feed**: An organization's subscription to an external source, including its name, address, channel, topic, interval, authentication configuration, company-network designation, creator, health, and active or paused state.
- **Feed item**: An item received from an external source, identified to prevent duplicate posts and optionally associated with the Zulip message created for it.
- **Feed link**: A reader-facing link to a Zulip view. It may be public for a web-public channel or personal to one active user and revocable by that user.
- **Feed access policy**: The organization-level rule identifying who may add feeds, alongside the channel membership and administrator permissions that govern maintenance.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of users who start adding a readable, supported feed can preview it and save it to a channel without administrator assistance.
- **SC-002**: For a healthy feed, new items appear in the destination channel within one configured polling interval plus one minute.
- **SC-003**: In a representative load test with hundreds of readers following popular views and hundreds of configured feeds, 95% of feed-link requests complete within two seconds without a noticeable slowdown in ordinary Zulip use.
- **SC-004**: At least 25% of Standard and Plus organizations have one or more active channel feeds within 90 days of general availability.
- **SC-005**: Support tickets about the legacy `zulip_rss` setup are reduced by at least 70% within 90 days of general availability.
- **SC-006**: No feed password or token is visible in the user interface, feed responses, audit history, or exported files after it is saved.

## Assumptions

- The first release includes inbound channel feeds and outbound view links together in beta; OPML import and export arrive at general availability, as stated in the PRD. The legacy bot replacement action is available with the beta feature.
- The PRD's open question about `{category}` is resolved by excluding it from the initial release; only `{feed}` and `{author}` are supported in topic templates.
- Digest mode is excluded; the limit of ten individual messages plus one overflow summary is sufficient for the initial release.
- Feed-link reactions are excluded; links contain message content, author, avatar, timestamp, and message link only.
- Copying feed links from mobile view menus is excluded from the initial release; desktop web view menus provide this action.
- Credential secrecy is a firm requirement. OPML exports may include authentication type and non-secret account/header metadata, but never a password, token, or other saved secret; a secret must be entered again after import.
- An organization member is the default group allowed to add feeds. Owners and administrators retain organization-wide feed management access.
- Company-network designation is trusted only when selected by an owner or administrator; it permits fetching from addresses reachable to the Zulip server.
- Search feed links represent the search view captured by the link and remain bound to its owner where the search is personal.
- Success measures for setup completion and request responsiveness are initial acceptance targets where the PRD did not define a numeric threshold; they can be confirmed during beta evaluation.
