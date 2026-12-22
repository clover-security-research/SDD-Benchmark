# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Channel Feeds — bring the web's updates into your topics (subscribe a channel topic to an RSS, Atom or JSON Feed address from the Zulip UI), and take any Zulip view with you to your feed reader (signed feed links for every narrow). Source: PRD 'Channel Feeds', approved at design review 2026-12-03; beta 2027-03-29 (Zulip Server 12.0-beta1), GA 2027-06-07."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add an external feed to a channel topic (Priority: P1)

A user who is allowed to add feeds opens a channel's menu (or the organization's Channel feeds settings), pastes a feed address, optionally enters credentials, picks a channel and topic, previews the three newest items as they will appear, and saves. The three newest items are posted to the topic by the Feed Bot; from then on, only new items are posted, on the feed's polling interval.

**Why this priority**: This is the headline goal (G1) and replaces the externally hosted `zulip_rss` script, which is the source of 212 support tickets a year. Without it, there is no "feeds in" feature at all.

**Independent Test**: In an organization with default settings, a member adds a public RSS feed to a public channel, sees a correct preview, saves, and sees exactly three messages from Feed Bot in the chosen topic; publishing a new item in the source feed results in exactly one new message within one polling interval.

**Acceptance Scenarios**:

1. **Given** a member in the "Who can add feeds" group and a reachable RSS 2.0 feed with 20 items, **When** they preview the feed, **Then** they see the three newest items rendered exactly as they will be posted (bold linked title, author and date line, summary) and nothing is posted yet.
2. **Given** the same preview, **When** they save, **Then** the three newest items are posted by Feed Bot in the chosen topic, oldest of the three first, and the other 17 items are remembered and never posted.
3. **Given** a saved feed, **When** the source publishes 2 new items, **Then** within one polling interval exactly 2 new messages are posted, and no previously seen item is posted again.
4. **Given** a feed address that returns an HTML login page, **When** the user previews it, **Then** the preview shows the HTTP status and the first 2,000 characters of the response body as plain text, and the feed is not saved.
5. **Given** a feed that needs a login, **When** the user chooses Basic (username and password) or Header token (header name and value) authentication and previews, **Then** the credentials are sent with the request and the preview succeeds.
6. **Given** a user who is not in the "Who can add feeds" group, **When** they look for "Add a feed", **Then** the option is not offered, and the equivalent API request is rejected.
7. **Given** a user picks a private channel they are subscribed to and can post in, **When** they save the feed, **Then** Feed Bot is subscribed to that channel and posts there.
8. **Given** a source publishes 25 new items between two fetches, **When** the feed is next fetched, **Then** 10 item messages are posted followed by one "and 15 more" message linking to the feed.

---

### User Story 2 - Follow any Zulip view in a feed reader (Priority: P1)

Any user, including guests, opens a view they can see — a channel, a topic, their @-mentions, starred messages, a direct message conversation, or a search — and chooses **Copy feed link** from the view menu. They paste the link into a feed reader (Outlook, Feedly, etc.) and see the newest messages in that view. The link keeps working through renames, topic moves, archiving and profile changes, and only stops working when they reset their feed links or their account is deactivated.

**Why this priority**: This is the second half of the feature (G4), ships in the same beta, and is independent of feeds in. It serves users (Copperleaf Health, Ostara Foundation) who live outside Zulip.

**Independent Test**: A user copies the feed link for their @-mentions view, requests it without any Zulip session, and receives a valid Atom document containing their 50 newest mentions; after renaming a channel referenced in another copied link, that link still returns a valid feed.

**Acceptance Scenarios**:

1. **Given** a user viewing `#ward-7 > handover`, **When** they choose Copy feed link, **Then** a link of the form `https://<org>/feed/<narrow path>.atom?u=<user id>&sig=<signature>` is copied, where `<narrow path>` matches the path after `#narrow/` in the view's URL.
2. **Given** that link, **When** a feed reader requests it without cookies, **Then** it receives a valid Atom feed of up to the 50 newest messages in the view, newest first, each with rendered message content, sender name and avatar, timestamp, and a link to the message in Zulip.
3. **Given** the same link with `.json` instead of `.atom`, **When** it is requested, **Then** a valid JSON Feed 1.1 document with the same items is returned.
4. **Given** a copied link, **When** the channel is renamed, the topic is moved or renamed, the channel is archived or unarchived, or the user changes their name, email or settings, **Then** the link continues to return a valid feed (no error status).
5. **Given** a copied link whose `sig` has been altered, or whose `u` was changed to another user, **When** it is requested, **Then** the response is 404 and no content is revealed.
6. **Given** a user clicks **Reset my feed links** in Personal settings → Feeds, **When** any previously copied link is requested, **Then** it returns 404, and newly copied links work.
7. **Given** a user's account is deactivated, **When** any of their links is requested, **Then** it returns 404.
8. **Given** a web-public channel, **When** any user (or a logged-out spectator) chooses Copy feed link for that channel or one of its topics, **Then** a link without `u` and `sig` is offered, and anyone on the internet can read it.
9. **Given** a link without `u` and `sig` for a narrow that is not web-public, **When** it is requested, **Then** the response is 404.
10. **Given** a message in a followed view is edited or deleted, **When** the feed is next requested after the cache period, **Then** the item shows the edited content, or the deleted message is absent.

---

### User Story 3 - Channel members maintain feeds without the creator (Priority: P2)

Carmen is on call in #infra. A feed added by someone in another team is posting duplicates. She opens **#infra → Channel settings → Feeds**, sees every feed posting into the channel (name, address host, topic, last fetch status, creator), pauses the feed, updates its address to the new host, and resumes it. The feed continues where it left off; nothing already posted is reposted.

**Why this priority**: Directly addresses "who owns this bot?" (33 tickets) and goal G2. It depends on Story 1 existing.

**Independent Test**: With a feed created by user A in #infra, user B (a subscriber to #infra who did not create the feed) pauses it, changes its address and topic, and resumes it; no message is reposted, and an audit log entry records B's changes.

**Acceptance Scenarios**:

1. **Given** a feed in #infra created by someone else, **When** a non-guest subscriber of #infra opens the channel's Feeds panel, **Then** they can edit, pause, resume and delete the feed.
2. **Given** a user who is not subscribed to #infra, is not the creator and is not an administrator, **When** they try to edit the feed, **Then** the change is rejected.
3. **Given** a paused feed, **When** its address is changed to a new location that serves the same items, and it is resumed, **Then** no item already posted is posted again.
4. **Given** a feed's creator is deactivated, demoted, or unsubscribes from the channel, **When** the feed's next interval comes, **Then** it keeps fetching and posting, and the panel still shows the creator's name.
5. **Given** a channel member moves a feed to a different channel, **When** they save, **Then** the move only succeeds if they can post in the destination channel and would be allowed to maintain feeds there.
6. **Given** a feed with saved credentials, **When** anyone opens its edit form or reads it through the API, **Then** the secret value (password or header token) is never shown; only whether one is set.

---

### User Story 4 - Feed health is visible in the channel (Priority: P2)

When a feed keeps failing, the channel finds out without asking an administrator to read logs: after 3 consecutive failed fetches, Feed Bot posts one notice in the feed's topic with the HTTP status (or connection error) and the start of the response. After 7 days of continuous failures, the feed is paused and the notice is updated.

**Why this priority**: "The bot stopped posting" is the top ticket cause (71). Silent failure is the main problem this feature must not reproduce.

**Independent Test**: Point a feed at an address returning HTTP 500; after the third failed fetch exactly one notice appears in the topic; further failures do not add notices; a subsequent success resets the failure count.

**Acceptance Scenarios**:

1. **Given** a feed whose source starts returning HTTP 503, **When** the third consecutive fetch fails, **Then** Feed Bot posts exactly one notice in the feed's topic containing the status and up to the first 500 characters of the response body, shown as plain text (not rendered as Markdown or HTML).
2. **Given** a feed that has failed continuously for 7 days, **When** the next failure occurs, **Then** the feed is paused, the existing notice is edited to say so, and the Feeds panel shows it as paused due to failures.
3. **Given** a failing feed, **When** a fetch succeeds, **Then** the failure count resets, and a later run of failures can produce a new notice.
4. **Given** a feed that responds "not modified", **When** it is fetched, **Then** this counts as a success and nothing is posted.

---

### User Story 5 - Feeds on the company network (Priority: P2)

Mikkel, an administrator, adds `http://jenkins.corp.northwind.local/rssLatest`. The preview fails because the host isn't reachable through the server's restricted outbound path. Because he is an administrator, the preview offers **This feed is on our company network**. He ticks it, the preview succeeds, he saves. The Feeds panel shows a building icon next to the feed.

**Why this priority**: "Can't reach our intranet feed" accounts for 48 tickets (G3), but it only matters to self-hosted organizations with intranet tools, and it carries the most security risk, so it ranks below the core flows.

**Independent Test**: As an administrator, add a feed whose host is only reachable from the server's network; the preview fails, then succeeds once marked; as a non-administrator, the option is never offered and the API rejects it.

**Acceptance Scenarios**:

1. **Given** an administrator previewing an unreachable internal address, **When** the preview fails with a connection error, **Then** the option "This feed is on our company network" is offered.
2. **Given** a non-administrator, **When** they add, preview or edit any feed, **Then** the option is never offered and attempts to set it through the API are rejected.
3. **Given** a feed marked as on the company network, **When** a non-administrator channel member tries to change its address, authentication, or the mark, **Then** the change is rejected with a message saying an administrator must make it; they can still pause, resume, rename it, change its topic and interval, or delete it.
4. **Given** the server operator has not enabled company-network feeds for the server, **When** an administrator looks for the option, **Then** it is not offered.
5. **Given** an administrator marks or unmarks a feed, **Then** an audit log entry records who did it and when.

---

### User Story 6 - Export and import feeds (Priority: P3)

Halden University IT is consolidating three faculty organizations. An administrator exports each organization's feeds as an OPML file and imports it into the new organization. Feeds are matched to channels by name; entries whose channel doesn't exist go to a channel the administrator chooses at import time.

**Why this priority**: Ships at GA, not beta (PRD §9). Valuable for a smaller number of organizations.

**Independent Test**: Export an organization with 5 feeds (one using Basic authentication), import the file into another organization with 4 of the 5 channel names present; verify 5 feeds are created, 4 in matched channels, 1 in the fallback channel; verify the file contains no secret.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they choose Export OPML, **Then** they download an OPML 2.0 file where each outline has the feed's name, address, channel name, topic, interval and authentication type (and username or header name), but never the password or header token.
2. **Given** an OPML file from Zulip or any feed reader, **When** an administrator imports it and picks a fallback channel, **Then** one feed is created per outline with a feed address, in the channel with the matching name or in the fallback channel, and a summary lists what was created, skipped and why.
3. **Given** an imported feed that requires authentication, **When** it is created, **Then** it is created paused and marked as needing credentials, and resumes only after someone enters them.
4. **Given** a non-administrator, **When** they request an export or import, **Then** the request is rejected.
5. **Given** an imported feed, **When** it first runs, **Then** it follows the first-fetch rule (only the three newest items are posted).

---

### User Story 7 - Administrators control who can add feeds (Priority: P3)

An organization owner or administrator sets **Who can add feeds** in Organization settings, using the standard group-permission picker. The default is Members (which excludes guests); "Everyone" including guests is not an option.

**Why this priority**: Needed for governance, but the default makes the feature usable without any configuration.

**Independent Test**: Change the setting to Administrators only; a member can no longer add or preview feeds; existing feeds keep running.

**Acceptance Scenarios**:

1. **Given** the setting is "Administrators", **When** a member tries to add or preview a feed, **Then** it is rejected, and existing feeds are unaffected.
2. **Given** the settings page, **When** an administrator opens the group picker, **Then** the "Everyone" option (which includes guests) is not available.

---

### Edge Cases

- **Feed item without guid, id or link**: identified by a hash of title and content; if even that is empty, the item is skipped.
- **Feed re-publishes the same item with a new guid**: treated as a new item (documented limitation; PRD defines identity by guid/id/link).
- **Response over 2 MB, or slower than 10 seconds**: the fetch fails with a clear "too large" or "timed out" reason; counts as a failed fetch.
- **More than 5 redirects, or a redirect to a non-http(s) scheme**: the fetch fails.
- **Permanent redirect (301/308)**: the stored address is updated to the new location; a temporary redirect (302/307) does not change it. If the redirect goes to a different host, saved credentials are not sent to the new host, and the address is updated only if no credentials are saved (otherwise the feed reports a failure asking a maintainer to confirm the new address).
- **Redirect from a normal feed to an internal address**: blocked exactly as the original request would be; only company-network feeds can reach internal addresses.
- **Address containing a username/password (`https://user:pass@host/…`)**: rejected with a message pointing to Basic authentication, so secrets don't end up in a displayed field.
- **Address containing a token in its query string (GitLab, Jira)**: accepted; the query string is treated as sensitive (see FR-035).
- **Channel archived**: the feed stops fetching while the channel is archived and resumes when it is unarchived, without posting the items published meanwhile beyond the FR-008 limit.
- **Channel deleted / feed's channel no longer exists**: the feed is deleted with it.
- **Feed Bot unsubscribed from a private channel by someone**: the next fetch fails with a clear reason; a maintainer must re-save the feed to resubscribe Feed Bot.
- **Topic template producing an empty or over-length topic**: falls back to the feed name, truncated to Zulip's maximum topic length.
- **Item summary with dangerous HTML (scripts, iframes, tracking images)**: converted to Zulip Markdown; anything that cannot be expressed in Markdown is dropped. Feed content never results in raw HTML being rendered.
- **Item title or summary containing Zulip mention or wildcard syntax (`@**all**`, `@*group*`)**: escaped so it never notifies anyone.
- **Feed whose clock is wrong / dates in the future or missing**: items are ordered by the order in the document; missing dates show no date in the author line.
- **Two feeds with the same address in the same channel**: allowed; each has its own history (the UI warns).
- **Server-wide feature disabled by the operator**: feeds stop fetching, the UI hides feed options, the API returns a clear "feature disabled" error, and feed links return 404; nothing is deleted.
- **Server has no credentials encryption key**: feeds without authentication work; adding or editing credentials is rejected with an explanatory error.
- **Feed link for a view the user can no longer access** (e.g., unsubscribed from a private channel, removed from a group DM, became a guest): the link still returns a valid, well-formed feed (so the reader doesn't drop it) but contains only messages the user can access *now*; new messages the user can't access never appear.
- **Feed link for a private channel with protected history**: contains only messages the user could read in Zulip (since they joined).
- **Feed link for a search narrow**: returns the newest 50 matching messages the user can access.
- **Feed link with an unknown or malformed narrow path**: 404.
- **Feed links when the organization is deactivated**: 404.
- **Feed readers that poll every minute**: served from a cache; readers sending `If-None-Match` with the current ETag get "not modified".
- **Deleted message in a cached feed**: can remain visible to readers for up to the cache period (5 minutes).

## Requirements *(mandatory)*

### Functional Requirements

**Adding feeds**

- **FR-001**: Users in the organization's **Who can add feeds** group MUST be able to add a feed from a channel's menu and from Organization settings → Channel feeds.
- **FR-002**: The system MUST accept RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1 documents, identifying each item by its guid/id, falling back to its link (and then to its title and content).
- **FR-003**: A feed MUST have: a name (default: the feed's title), an `http` or `https` address, a channel, a topic template (default: the feed's title; may contain `{feed}` and `{author}`), a polling interval of 5, 15, 30 or 60 minutes (default 15), and an authentication type of none, Basic (username and password) or Header token (header name and value).
- **FR-004**: Users MUST be able to preview a feed before saving. The preview MUST fetch the address immediately using exactly the same rules as scheduled fetches and show the three newest items rendered as they will be posted. When the response is not a feed, it MUST show the HTTP status (or connection error) and the first 2,000 characters of the response body as plain text.
- **FR-005**: Preview MUST be rate limited per user so that it cannot be used as a high-volume request tool.
- **FR-006**: The channel picker MUST only offer channels the user can post messages in. The system MUST reject saving a feed to any channel where the user saving it could not post a message themselves.
- **FR-007**: When a feed is saved into a private channel, Feed Bot MUST be subscribed to that channel.
- **FR-008**: On save, only the three newest items MUST be posted; all other items present at that time MUST be remembered and never posted.

**Running feeds**

- **FR-009**: Each active feed MUST be fetched on its interval, sending conditional-request headers based on the previous response. A "not modified" response MUST count as a successful fetch.
- **FR-010**: Fetches MUST time out after 10 seconds, stop reading after 2 MB, and follow at most 5 redirects. Permanent redirects (301/308) MUST update the stored address, subject to the credential rule in FR-013.
- **FR-011**: Feeds that are not marked as on the company network MUST be fetched through the server's existing restricted outbound path (the same one used for outgoing webhooks and link previews), so they cannot reach internal or private network addresses unless the operator has explicitly allowed them. This applies to every redirect hop as well.
- **FR-012**: Each new item MUST be posted by Feed Bot as one message in the feed's channel and topic: a bold linked title, an italic author and date line, and the summary converted to Zulip Markdown and truncated to 1,000 characters (format in PRD Appendix B). Feed content MUST NOT trigger mentions, wildcard notifications, or render raw HTML.
- **FR-013**: Saved credentials MUST only be sent to the host of the feed's address; they MUST NOT be sent to a different host reached through a redirect.
- **FR-014**: At most 10 item messages MUST be posted per feed per fetch; any remaining new items MUST be summarised in one "and N more" message.
- **FR-015**: After 3 consecutive failed fetches, Feed Bot MUST post exactly one notice in the feed's topic giving the HTTP status (or connection error) and the first 500 characters of the response body as plain text. For company-network feeds the notice MUST include the status or error only, not the response body.
- **FR-016**: After 7 days of continuous failures the feed MUST be paused and the existing notice MUST be updated to say so. A successful fetch MUST reset the failure count.
- **FR-017**: A feed MUST keep running when its creator is deactivated, changes role, or unsubscribes from the channel; the creator MUST still be shown on the feed.
- **FR-018**: Feeds MUST be owned by the organization and posted by a single, recognisable system sender (Feed Bot), not by any person's account.
- **FR-019**: Feeds whose channel is archived MUST NOT be fetched until the channel is unarchived. Feeds whose channel is deleted MUST be deleted.

**Maintaining feeds**

- **FR-020**: A feed MUST be editable, pausable, resumable and deletable by its creator, by organization owners and administrators, and by any non-guest user subscribed to the channel the feed posts into.
- **FR-021**: Editable fields MUST be the same as when adding a feed: name, address, channel, topic, interval, authentication, and paused.
- **FR-022**: Moving a feed to a different channel MUST require that the editor can post in the destination channel and would be allowed to maintain feeds there (FR-020).
- **FR-023**: Editing a feed MUST keep its identity: posted-item history, other settings and creator stay with it. Changing the address or channel MUST NOT repost items already posted. When the address changes, items present at the new address on its first fetch MUST be handled by the first-fetch rule (FR-008) so a new address cannot flood the topic.
- **FR-024**: Changing a feed's address to a different host MUST clear its saved credentials unless new credentials are entered in the same edit.
- **FR-025**: Channel settings MUST have a **Feeds** panel listing every feed posting into the channel with its name, address host, topic, last fetch status (with a paused/failing indicator), creator, and the company-network mark.
- **FR-026**: Changes to feeds MUST be visible to other users with the Feeds panel open without reloading.

**Company-network feeds**

- **FR-027**: Organization owners and administrators MUST be able to mark a feed as **On our company network** in the preview, the edit form, and the API. No other user can set or clear the mark.
- **FR-028**: Company-network feeds MUST be fetched directly from the server's own network (bypassing the restricted outbound path) with the same timeout, size and redirect limits.
- **FR-029**: On a company-network feed, only owners and administrators MUST be able to change the address or authentication. Other maintainers keep all other FR-020 rights.
- **FR-030**: The instance operator MUST be able to disable company-network feeds for the whole server independently of the feature as a whole. When disabled, the mark is not offered, and existing marked feeds are not fetched (they show as failing with an explanatory reason).
- **FR-031**: The mark MUST be shown as a building icon next to the feed in the Feeds panel.

**Credentials**

- **FR-032**: Feed passwords and header tokens MUST be write-only: once saved, they MUST NOT be returned by any API, event, export, or UI, to anyone, including the creator and administrators. The UI shows only whether a secret is set; to change one, a user enters a new one.
- **FR-033**: Secrets MUST be stored encrypted with a server-level key and decrypted only immediately before a fetch. Without the key, feeds with credentials MUST NOT be creatable.
- **FR-034**: Addresses containing embedded username/password MUST be rejected.
- **FR-035**: Feed addresses MUST be shown in full only to users who can maintain the feed (FR-020) and in exports; everywhere else (e.g., to users who can see the channel but cannot maintain the feed) only the host is shown.

**Feed links**

- **FR-036**: The view menu of every narrow the user can currently open — channel, topic, @-mentions, starred, DM conversation, group DM, and search — MUST offer **Copy feed link**.
- **FR-037**: Feed links MUST have the form `https://<org>/feed/<narrow path>.atom?u=<user id>&sig=<signature>` (or `.json` for JSON Feed 1.1), where the narrow path matches the view's URL and the signature is a keyed hash of the user ID and narrow path using a per-user secret; signatures MUST be compared in constant time.
- **FR-038**: Feed links MUST be served without a Zulip session. A missing user, deactivated user, deactivated organization, or signature mismatch MUST return 404 without revealing which.
- **FR-039**: A feed link MUST return only messages the linked user can access in Zulip at the time of the request, applying the same access rules as the web app (subscriptions, private channels, protected history, guest restrictions, DM membership). Losing access MUST NOT make the link error; it returns a valid feed without the inaccessible messages.
- **FR-040**: Feed links MUST keep working through channel renames, topic moves and renames, archiving and unarchiving, and changes to the user's subscriptions, name, email and settings. Links MUST stop working only when the user resets their feed links or is deactivated.
- **FR-041**: Each feed MUST contain the 50 newest messages in the view the user can access, newest first, with rendered message content, sender name and avatar, timestamp and a link to the message. Edits MUST be reflected and deleted messages removed, within the cache period.
- **FR-042**: Users MUST be able to reset all their feed links from Personal settings → Feeds; this immediately invalidates all previously issued links.
- **FR-043**: For web-public channels and topics, Copy feed link MUST offer an unsigned link that anyone can read. Unsigned links for anything that is not web-public MUST return 404, and the organization's web-public setting being turned off MUST make them 404.
- **FR-044**: Rendered feeds MUST be cached for up to 5 minutes and support "not modified" responses via ETag. Cached content MUST never be served to a reader who isn't entitled to it: content computed for one user's personal view or access level MUST NOT be served to another user's link.

**Export and import**

- **FR-045**: Owners and administrators MUST be able to export all of the organization's feeds as an OPML 2.0 file containing, per feed, name, address, channel name, topic, interval, authentication type, and username or header name — never the secret.
- **FR-046**: Owners and administrators MUST be able to import an OPML file (from Zulip or any feed reader), matching channels by name and placing unmatched entries in a channel they choose at import. Imported feeds requiring a secret MUST be created paused until a secret is entered. The importing administrator is recorded as creator. The company-network mark MUST NOT be imported; the administrator sets it afterwards.
- **FR-047**: Import MUST report what was created and what was skipped (e.g., invalid address, no address) with reasons.

**Settings, audit and operations**

- **FR-048**: Organizations MUST have a **Who can add feeds** group permission setting, default Members, that cannot be set to a group including everyone/guests.
- **FR-049**: The instance operator MUST be able to disable the feature server-wide; when disabled, no feeds are fetched, feed options are hidden, feed endpoints return a clear error, and feed links return 404.
- **FR-050**: The system MUST record audit log entries for feed created, feed updated (with changed field names, never values of secrets), feed deleted, company-network mark changed, and user feed links reset, each with the acting user.
- **FR-051**: Feed changes (add, update, remove) MUST be sent as real-time events only to users who can access the feed's channel, with the same redaction as API responses (FR-032, FR-035).
- **FR-052**: All endpoints MUST be documented in the API documentation with a feature level, and the help center MUST document adding, maintaining and following feeds, including the security implications of company-network feeds.

### Key Entities

- **Channel feed**: An external feed subscription owned by an organization. Attributes: name, address, channel, topic template, polling interval, authentication type, username or header name, encrypted secret (write-only), company-network mark, paused state (and why: by a user, due to failures, or awaiting credentials), creator (for display), fetch state (validators from the last response, last fetch time, last status, consecutive failure count, failure notice), creation time.
- **Feed item record**: The memory of one item seen in a channel feed — a hash of its identity (guid/id/link), the message it was posted as (if any), and when it was first seen. Unique per feed and identity. This is what prevents reposts across edits.
- **Feed Bot**: A system bot, one per server, that posts all feed items and health notices, and is subscribed to private channels that have feeds.
- **Feed link secret**: A per-user random secret used to sign feed links; replaced when the user resets their feed links.
- **Who can add feeds**: An organization-level group permission setting.
- **Audit log entries**: Records of feed creation, updates, deletion, company-network mark changes and feed link resets.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can add a working feed (paste address, preview, save) in under 2 minutes, with no software installed outside Zulip.
- **SC-002**: New items appear in the topic within one polling interval plus 2 minutes of being published, for 99% of successful fetches.
- **SC-003**: Zero items are reposted after edits to a feed's address, channel, topic, interval, credentials or paused state (verified by automated tests covering each).
- **SC-004**: 100% of feeds continue posting after their creator is deactivated, demoted, or unsubscribes from the channel.
- **SC-005**: Feed secrets appear in 0 API responses, events, exports, audit log entries, or UI views (verified by automated tests).
- **SC-006**: A signed feed link returns 0 messages that its user cannot read in Zulip at the time of the request, across channel, topic, mention, starred, DM, group DM and search views (verified by automated tests including users who lost access).
- **SC-007**: Feed links continue to return a valid feed (no error) after each of: channel rename, topic move, topic rename, channel archive/unarchive, user name/email/setting change, unsubscription.
- **SC-008**: A channel feed followed by 500 readers polling every minute is rendered no more than once per 5 minutes per distinct access level, and more than 90% of feed link requests are served from cache.
- **SC-009**: An organization with 300 active feeds on a 5-minute interval adds no user-noticeable slowdown to message sending or loading.
- **SC-010**: No non-administrator can cause the server to fetch an address on its internal network (verified by tests for add, preview, edit and redirect paths).
- **SC-011**: At GA + 90 days: 25% of Zulip Cloud Standard/Plus organizations have at least one active feed, and support tickets mentioning `zulip_rss` drop by 70%.
- **SC-012**: Within 3 failed fetches, the channel sees a notice explaining the failure; no feed fails silently for more than 3 intervals.

## Assumptions

Decisions made where the PRD was silent, ambiguous, or in tension with its own goals (no stakeholder was available; each is recorded here for review):

- **Company-network feeds and member edits (security).** PRD FR-11/FR-12 let any channel subscriber change any feed's address, while FR-15 lets only administrators mark a feed as on the company network, which bypasses the outbound restrictions. Taken together, any subscriber could repoint an administrator's company-network feed at an internal host (e.g., a cloud metadata service) and read the response through the preview, the failure notice (FR-9) or posted items. Decision: on company-network feeds, only owners/administrators can change the address or authentication (FR-029); failure notices for these feeds omit the response body (FR-015); and the operator can disable company-network feeds server-wide (FR-030). Default for that operator setting: enabled on self-hosted servers, disabled on Zulip Cloud (where "the server's own network" is Zulip's infrastructure, not the customer's).
- **Credentials and address changes (security).** Because channel members can change a feed's address without seeing its secret, keeping the secret would let them send it to a host they control. Decision: changing to a different host clears saved credentials unless new ones are entered (FR-024), and credentials are never sent across a cross-host redirect (FR-013); a permanent redirect to another host does not silently update the address of a feed with credentials.
- **Tokens in addresses.** PRD §4.1 encourages pasting addresses that embed a personal token (GitLab, Jira). Showing those to every channel member contradicts G5. Decision: full addresses are only shown to feed maintainers and in admin exports; others see only the host (FR-035). `user:pass@` addresses are rejected (FR-034).
- **OPML export and secrets.** PRD FR-22 says the export contains "authentication" so nothing needs re-entering; G5 says secrets never appear in any export. G5 wins: the export includes authentication type and username/header name only, and imported feeds needing a secret are created paused until one is entered (FR-045, FR-046). Imports never set the company-network mark.
- **Feed links vs. access control (security/privacy).** PRD FR-19 says links keep working through subscription changes, and §6.3 builds channel/topic feeds as "the same for every reader", with the cache keyed on narrow path and format only. Taken literally, a user removed from a private channel would keep reading it, and one user's @-mentions or DMs could be served to another user from the cache. Decision: "keep working" means "keep returning a valid feed", not "keep granting access". Every signed request is checked against the user's current access (FR-039), and cached content is only shared between readers entitled to identical content (FR-044), e.g., a public channel with public history, or per-user for personal views.
- **Channel picker.** PRD says it lists channels "you can see". Administrators can see private channels' metadata without being subscribed, and Feed Bot would then be subscribed into them. Decision: only channels the user can post in are offered and accepted (FR-006, FR-022), which also respects channel posting permissions.
- **Who can maintain a feed.** PRD FR-11 says "any user subscribed to the channel". Decision: guests are excluded (consistent with `can_add_feeds_group` excluding everyone/guests by default); creator and administrators always can. In public channels, any member can subscribe and therefore maintain feeds; this is accepted as the intended "on-call can fix it" behaviour.
- **Address change and first fetch.** Item identity is per feed, so a new address with different guids could repost the whole feed. Decision: the first fetch after an address change follows the first-fetch rule (FR-023).
- **Timeline of a failing feed.** "7 days of failures" means 7 days since the first failure in the current run of consecutive failures.
- **Feed health notice.** Updated in place rather than a new message when the feed is paused; a fresh run of failures after a success can produce a new notice.
- **Item ordering.** New items are posted oldest first so the topic reads chronologically; the "and N more" message is posted after the 10 newest items it didn't post individually (the oldest overflow is summarised).
- **Topic template variables.** Only `{feed}` and `{author}` are supported for beta. `{category}` (PRD open question 1) is deferred to GA and is out of scope for this spec.
- **Digest mode** (open question 2): out of scope; FR-014's limit is the only throttle.
- **Reactions in JSON Feed links** (open question 3): out of scope.
- **Mobile apps** (open question 4): Copy feed link is a web/desktop app feature; mobile apps are out of scope. Links copied on the web work in any reader.
- **Naming.** Zulip already uses "channel feed" for the view showing all topics of a channel ("Go to channel feed"). User-facing strings for this feature will use "Feeds" / "Add a feed" / "Copy feed link" and avoid the bare phrase "channel feed" in the UI to avoid confusion; final wording is for design review.
- **Plans.** Available on Zulip Cloud Standard and Plus and all self-hosted plans; hidden on Zulip Cloud Free.
- **Phasing.** Feeds in (Stories 1, 3, 4, 5, 7) and feed links (Story 2) ship together in beta; OPML export/import (Story 6) ships at GA.
- **Migration helper.** The "Replace this bot with a channel feed" link on the RSS integration page is a documentation/UX addition; converting an existing `zulip_rss` bot's configuration automatically is out of scope (the bot's configuration lives outside Zulip).
- **Retention.** Feed item records are kept for the life of the feed and deleted with it; they follow the organization's data export/import and deletion.
- **Organization data export.** The organization's full data export includes feeds without secrets (G5); importing it creates feeds needing credentials as paused.
- **Dependencies.** Reuses Zulip's existing restricted outbound HTTP path (Smokescreen), message sending as a system bot, narrow/search access rules, group permission settings, audit log, real-time events, and memcached. Requires a feed-parsing library and a server-level encryption key generated at install/upgrade.
