# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Channel Feeds: bring RSS, Atom and JSON Feed updates into channel topics without running an external script, and let any user take any Zulip view they can open to their feed reader as a stable feed link." (Full PRD supplied with the request; Beta target 2027-03-29, GA 2027-06-07.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Subscribe a topic to an external feed (Priority: P1)

A user who is allowed to add feeds opens the "Add a feed" form from a channel menu or the organization settings. They paste a feed address (optionally choosing Basic or header-token authentication), pick a channel and topic, click **Preview** to see the three newest items rendered as messages, and click **Save**. The three newest items are posted immediately; afterwards only new items are posted on the chosen polling interval. The posts come from a single organization-wide "Feed Bot", not from the person who added the feed.

**Why this priority**: This is the core "feeds in" value (G1) and removes the need for the external `zulip_rss` script.

**Independent Test**: Add a feed pointing at a test RSS, Atom, or JSON Feed document; verify the preview, the three initial posts, and that a newly published item appears in the topic after the next poll without being duplicated.

**Acceptance Scenarios**:

1. **Given** a user in the "Who can add feeds" group and a reachable feed, **When** they enter the address, channel and topic and click Preview, **Then** the three newest items are shown as they will appear as messages.
2. **Given** a successful preview, **When** the user clicks Save, **Then** exactly the three newest items are posted by the Feed Bot, older items are recorded and never posted, and the feed is polled at the chosen interval (default 15 minutes).
3. **Given** a saved feed, **When** a new item is published, **Then** exactly one message is posted for it on the next poll, and re-fetching never reposts an item.
4. **Given** an address that does not return a parseable feed (login page, error, moved notice), **When** the user clicks Preview, **Then** the preview shows the HTTP status and the first 2,000 characters of the response so the user can see what the site returned.
5. **Given** the topic field is left blank, **When** the feed is saved, **Then** the topic defaults to the feed's title; a topic containing `{feed}` or `{author}` is expanded per item.
6. **Given** a private channel the user can see, **When** the feed is saved, **Then** the Feed Bot can post there.
7. **Given** a user who is not in the "Who can add feeds" group, **When** they try to add or preview a feed, **Then** the action is refused.
8. **Given** a feed publishes more than 10 new items in one poll, **When** the poll completes, **Then** 10 messages are posted and one "and N more" summary message covers the rest.

---

### User Story 2 - Keep feeds running when people change (Priority: P1)

A feed belongs to the organization. When its creator is deactivated, changes role, or leaves the channel, the feed keeps posting. The creator remains shown on the feed for reference. If a feed starts failing, the channel is told what is wrong without needing server logs.

**Why this priority**: Directly addresses the top support complaints ("the bot stopped posting", "who owns this bot?") and goal G2.

**Independent Test**: Create a feed, then deactivate the creator, change their role, and unsubscribe them from the channel; confirm the feed still posts and still shows the creator. Separately, make a feed fail repeatedly and observe the health notice and eventual pause.

**Acceptance Scenarios**:

1. **Given** a feed created by user A, **When** A is deactivated, demoted, or unsubscribed from the channel, **Then** the feed continues to be polled and posted, and A is still displayed as creator.
2. **Given** a feed whose fetches fail 3 times in a row, **When** the third failure occurs, **Then** the Feed Bot posts a single notice in the feed's topic with the HTTP status or connection error and the first 500 characters of the response, and does not repeat the notice on further failures.
3. **Given** a feed that has failed continuously for 7 days, **When** the next failure occurs, **Then** the feed is paused and the notice is updated to say so.
4. **Given** a failing feed that later succeeds, **When** the fetch succeeds, **Then** the failure count resets.

---

### User Story 3 - Channel members maintain feeds (Priority: P2)

Any user subscribed to a channel can see the feeds posting into it (Channel settings → Feeds, showing name, address host, topic, last fetch status, creator) and can edit, pause, resume, or delete them, as can the feed's creator and organization administrators. Editing never reposts items already posted, even if the address changes or the feed moves to another channel.

**Why this priority**: Makes feeds operable by the people who live with them, but depends on feeds existing (Story 1).

**Independent Test**: As a non-creator channel member, pause a feed, change its address, resume it; verify no previously posted item is reposted and the creator is unchanged.

**Acceptance Scenarios**:

1. **Given** a feed in channel C, **When** a non-creator subscriber of C edits name, address, topic, interval or paused state, **Then** the change is saved and the feed keeps its history, settings and creator.
2. **Given** a user who is neither creator, administrator, nor subscriber of the feed's channel, **When** they try to edit or delete the feed, **Then** it is refused.
3. **Given** an edited address or a feed moved to another channel, **When** the next poll runs, **Then** items already posted are not posted again.
4. **Given** a feed's saved credentials, **When** anyone (creator, member, administrator) views the feed in the UI, via the API, or via export, **Then** secret values are never shown; the user can only replace them with new ones.
5. **Given** a feed with saved credentials, **When** a user changes its address to a different host or its authentication type, **Then** the stored secret is not sent to the new destination unless the user enters a new secret in the same edit.
6. **Given** a user wanting to move a feed to another channel, **When** they are not able to access the destination channel, **Then** the move is refused.

---

### User Story 4 - Intranet feeds via company-network marking (Priority: P2)

An organization owner or administrator can mark a feed as "On our company network" (in the preview, the edit form, or the API). Such feeds are fetched so that they reach hosts on the organization's own network, which ordinary feeds cannot reach. A small building icon marks them in the feeds panel.

**Why this priority**: Goal G3 and a main reason partners keep the old script, but it benefits only a subset of organizations and carries the most security risk.

**Independent Test**: As an administrator, preview an internal-only address (fails), tick the company-network option (succeeds), save; confirm the icon shows and non-administrators cannot set or clear the mark.

**Acceptance Scenarios**:

1. **Given** an administrator previewing an unreachable internal address, **When** the preview fails to connect, **Then** the preview offers "This feed is on our company network"; ticking it re-runs the preview with the broader network reach.
2. **Given** a non-administrator, **When** they try to set or change the company-network mark, **Then** it is refused.
3. **Given** a company-network feed, **When** a non-administrator edits its address, **Then** the edit is refused or the mark is cleared, so that a non-administrator can never direct a company-network fetch to an arbitrary internal address (see FR-021).
4. **Given** a company-network feed, **When** the feeds panel is shown, **Then** a building icon appears next to it.

---

### User Story 5 - Follow any Zulip view in a feed reader (Priority: P1)

From the view menu of any view the user can open (channel, topic, @-mentions, starred, DM conversation or group DM, search) the user picks **Copy feed link** and pastes it into a feed reader. The link returns the 50 newest messages of that view, in Atom (or JSON Feed with the `.json` form), with rendered content, sender name and avatar, timestamp and a link back to the message. The reader needs no Zulip session. The link keeps working through renames, moves, archiving, subscription changes and profile changes, and stops only when the user resets their feed links or their account is deactivated.

**Why this priority**: The "feeds out" half of the product (G4) and the stated reason for several design partners.

**Independent Test**: Copy a feed link for a topic and for @-mentions; fetch each without a session; confirm content, then rename the channel, rename the topic, unsubscribe the user, and re-fetch; confirm the links still return a valid feed (with only content the user may currently see). Reset feed links and confirm old links stop working.

**Acceptance Scenarios**:

1. **Given** a user viewing any supported narrow, **When** they open the view menu, **Then** "Copy feed link" is offered only for views they can currently open.
2. **Given** a valid personal link, **When** a reader fetches it without a session, **Then** it returns the 50 newest messages newest-first, with edits reflected and deleted messages removed.
3. **Given** a link for a channel or topic that is later renamed, moved, archived or unarchived, **When** it is fetched, **Then** it still returns a valid feed for the same channel/topic.
4. **Given** the user later loses access to the channel (unsubscribes from a private channel, or it becomes inaccessible), **When** the link is fetched, **Then** it returns a valid feed that contains none of the messages the user can no longer access, rather than an error and rather than leaking content (see FR-027).
5. **Given** a user clicks **Reset my feed links**, **When** an old link is fetched, **Then** it is rejected as not found; new links copied afterwards work.
6. **Given** a deactivated user's link or a link with a wrong or missing signature for a non-public view, **When** fetched, **Then** the response is "not found" and reveals nothing about whether the view exists.
7. **Given** a reader polling with a validator from a previous response, **When** the content has not changed, **Then** the reader receives a "not modified" response.
8. **Given** two different users with the same view type (e.g. @-mentions), **When** each fetches their own link, **Then** each sees only their own view, never the other's.

---

### User Story 6 - Public feeds for web-public channels (Priority: P3)

For channels and topics that are web-public, "Copy feed link" offers a link with no user identity or signature that anyone on the internet can use.

**Why this priority**: Valuable for open communities (Ostara) but a narrower audience.

**Independent Test**: Fetch a web-public topic link unauthenticated and confirm content; fetch a link for a non-web-public topic without signature and confirm "not found".

**Acceptance Scenarios**:

1. **Given** a web-public channel or topic, **When** a user copies the feed link, **Then** the link works with no signature for anyone.
2. **Given** a channel that stops being web-public, **When** the unsigned link is fetched, **Then** it returns "not found" and no content.

---

### User Story 7 - Export and import feeds (Priority: P3, GA)

Organization owners and administrators can download all feeds as an OPML 2.0 file and import an OPML file (from this product or any feed reader) into another organization or server, matching channels by name and sending unmatched entries to a channel chosen at import time. This ships at GA, after beta.

**Why this priority**: Migration convenience; explicitly scheduled for GA.

**Independent Test**: Export from one organization, import into another with a different channel set; verify the feeds are recreated, unmatched ones land in the chosen channel, and the file contains no secrets.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they export, **Then** the file contains each feed's name, address, channel name, topic, interval, and authentication *type and non-secret identifiers only*, never any password or token (G5).
2. **Given** an OPML file, **When** an administrator imports it, **Then** entries whose channel name matches are created in that channel and the rest are created in the chosen fallback channel.
3. **Given** an imported feed that needs credentials, **When** import completes, **Then** the feed is created paused (or flagged) until a credential is entered.
4. **Given** a non-administrator, **When** they try to export or import, **Then** it is refused.

---

### User Story 8 - Instance and organization controls (Priority: P3)

An organization owner or administrator chooses who can add feeds. An instance operator can enable or disable the feature server-wide and provides the encryption key used to protect feed credentials.

**Why this priority**: Required for safe rollout but small.

**Independent Test**: Change the "Who can add feeds" setting and verify permission changes; disable the server-wide switch and verify feeds cannot be added or polled; remove the key and verify authenticated feeds cannot be added.

**Acceptance Scenarios**:

1. **Given** the default configuration, **When** a regular member tries to add a feed, **Then** it is allowed (default group: Members); guests and the "everyone" group cannot be granted this ability.
2. **Given** the server-wide switch is off, **When** anyone tries to add feeds or fetch feed links, **Then** the feature is unavailable.
3. **Given** no credential encryption key is configured, **When** a user tries to save a feed with authentication, **Then** it is refused with a clear explanation; unauthenticated feeds still work.

---

### Edge Cases

- A feed's items lack a `guid`/`id`: the item link identifies them; an item with neither is skipped and counted as a parse problem.
- A permanent redirect (301/308) updates the stored address; a temporary one does not; more than 5 redirects is a failure.
- A response over 2 MB or a request over 10 seconds is a failure.
- A feed is paused, then resumed after a long time: items published while paused up to the per-fetch cap are handled by the same 10-message rule; older items are not flooded.
- The channel is archived, deleted, or becomes unavailable to the Feed Bot: the feed is paused with a visible status rather than failing silently.
- A channel is private and the user adding the feed cannot see it: it is not offered or accepted.
- Feed content contains mentions (`@**all**`, user or group mentions), channel links, or Markdown that would notify people or break layout: item content is treated as plain content and never triggers notifications beyond the topic itself.
- The topic template expands to an empty or over-long topic: a safe fallback (feed title, truncated) is used.
- Two polls overlap for the same feed (slow fetch, queue backlog): no item is posted twice.
- A feed's error response body contains sensitive data (e.g. a token echoed back): it is shown in notices only after known credentials are redacted, and only the limited excerpt is ever shown.
- A feed link for a narrow that is malformed or unsupported returns "not found".
- A user's feed link is requested at very high rates: the server absorbs repeated requests for popular views without re-rendering each time, and one user's view is never served to another.
- A user with the link loses a role (e.g. becomes a guest) or the channel's history becomes restricted: only content currently visible to them is included.
- Hundreds of feeds due at once in one organization: polls are spread out and bounded, not run all at the same instant.

## Requirements *(mandatory)*

### Functional Requirements

**Adding feeds**

- **FR-001**: System MUST support RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1, identifying items by their unique identifier and falling back to the item link.
- **FR-002**: Users in the "Who can add feeds" group MUST be able to create a feed with: name (default feed title), address (http or https only), channel, topic (default feed title; `{feed}` and `{author}` placeholders allowed), polling interval (5, 15, 30 or 60 minutes; default 15), and authentication (none, Basic with username/password, or header token with header name/value).
- **FR-003**: System MUST provide a Preview that fetches the address immediately using the entered settings and shows the three newest items rendered as messages, using exactly the same fetching behaviour as scheduled polling.
- **FR-004**: When a response cannot be parsed as a feed, Preview MUST show the HTTP status and the first 2,000 characters of the response.
- **FR-005**: Users MUST only be able to choose channels they can access; if the channel is private, the Feed Bot MUST be able to post there once the feed is saved.
- **FR-006**: On first save, System MUST post only the three newest items and record all other current items as seen without posting them.
- **FR-007**: The "Add a feed" entry points MUST exist in a channel's menu and in organization settings → Channel feeds.

**Running feeds**

- **FR-008**: System MUST poll each unpaused feed on its interval using conditional requests (previous validators), follow up to 5 redirects, and update the stored address on permanent redirects.
- **FR-009**: Each fetch MUST time out after 10 seconds and accept at most 2 MB of response.
- **FR-010**: Each new item MUST be posted as one message by the Feed Bot in the form: bold linked title; author and date line; summary converted to Markdown and truncated at 1,000 characters (see Appendix in the PRD for the exact shape).
- **FR-011**: System MUST post at most 10 item messages per feed per fetch and summarise the remainder in a single "and N more" message.
- **FR-012**: After 3 consecutive failed fetches System MUST post exactly one notice in the feed's topic with the HTTP status or connection error and the first 500 characters of the response; after 7 days of continuous failure it MUST pause the feed and update the notice. Excerpts MUST have configured credentials redacted.
- **FR-013**: Feeds MUST continue running when the creator is deactivated, changes role, or unsubscribes; the creator MUST remain displayed.
- **FR-014**: System MUST NOT post the same item twice for a feed, including across address edits, channel moves, overlapping polls, and retries.
- **FR-015**: Item text from feeds MUST NOT cause user, group, or wildcard mentions or other notifications.

**Maintaining feeds**

- **FR-016**: A feed MUST be editable, pausable, resumable and deletable by its creator, by organization administrators, and by any user subscribed to the feed's channel; no one else.
- **FR-017**: Editable fields MUST be name, address, channel, topic, interval, authentication, and paused state; the same fields are accepted when creating.
- **FR-018**: Editing MUST preserve the feed's identity: posted-item history, settings and creator.
- **FR-019**: A feed panel under Channel settings → Feeds MUST list every feed posting into the channel with name, address host, topic, last fetch status and creator.
- **FR-020**: Authentication secrets MUST be write-only: never returned in the UI, API responses, events, notices, logs, audit entries, or exports; replacing is the only way to change them; they MUST be stored encrypted and decrypted only at the moment of the fetch.
- **FR-021**: Changing a feed's destination (host/address or authentication type) MUST NOT carry existing stored credentials to the new destination; the editor must supply new credentials in the same edit. For a company-network feed, only organization administrators MAY change the address.
- **FR-022**: Moving a feed to another channel MUST require that the editor can access the destination channel.

**Company-network feeds**

- **FR-023**: Only owners and administrators MUST be able to set or clear the company-network mark (in preview, edit form, or API); marked feeds are fetched with access to hosts reachable from the Zulip server's own network.
- **FR-024**: Company-network feeds MUST be shown with a building icon in the feeds panel.
- **FR-025**: Changes to the company-network mark MUST be recorded in the organization's audit trail.
- **FR-026**: For company-network feeds, failure notices and previews MUST NOT reveal response content to anyone who could not otherwise see it: failure excerpts for such feeds are limited to the status and a generic error category visible to channel members, with the full excerpt visible only to administrators in the preview/edit form.

**Feed links**

- **FR-027**: Every view the user can open (channel, topic, @-mentions, starred, DM conversation or group DM, search) MUST offer "Copy feed link", only for views they can currently open. Content MUST be determined at request time from what that user is currently allowed to see; losing access MUST remove the content but MUST NOT produce an error or a changed link.
- **FR-028**: A feed link MUST consist of the organization address, the view path as used in the web app, the Atom or JSON Feed form, the user's identity, and a signature that only the holder of that user's secret can produce. The signature MUST NOT depend on mutable names (channel names, topic names, user names, emails) so that renames never invalidate links; views MUST be resolved by stable identifiers.
- **FR-029**: A link MUST stay valid until the user resets their feed links or the user is deactivated, across channel/topic renames and moves, archiving, subscription changes, name/email/settings changes.
- **FR-030**: Users MUST be able to reset all their feed links from personal settings, invalidating every previously copied link, and the reset MUST be audited.
- **FR-031**: The feed MUST contain the 50 newest messages of the view, newest first, with rendered content, sender name and avatar, timestamp, and a link to the message; edits update the item; deleted messages disappear.
- **FR-032**: Links MUST work without a Zulip session. Invalid, mismatched, or deactivated-user links, and unsigned links for non-public views, MUST return an indistinguishable "not found".
- **FR-033**: Web-public channels and topics MUST offer an unsigned link usable by anyone; it MUST serve only content that is web-public at request time.
- **FR-034**: Rendered feeds MUST be cached for 5 minutes and support conditional requests so that many readers of the same view cause one rendering per period. Cached content MUST never be served to a user who would see different content: personal views are cached per user, and channel/topic views are cached per distinct access level such that a reader without access never receives cached content built for someone with access.
- **FR-035**: Signature comparison MUST be constant-time, and the secret MUST be unguessable and unique per user.

**Export and import (GA)**

- **FR-036**: Owners and administrators MUST be able to export all feeds as OPML 2.0 including name, address, channel name, topic, interval, and authentication type with non-secret identifiers, and MUST NOT include secrets.
- **FR-037**: Owners and administrators MUST be able to import an OPML file, matching channels by name and placing unmatched entries in a channel chosen at import; imported entries needing credentials MUST NOT be active until credentials are provided; imported entries MUST be created with the company-network mark cleared unless an administrator sets it.

**Controls, audit and API**

- **FR-038**: An organization setting "Who can add feeds" MUST exist (default: Members; the "everyone" group is not allowed).
- **FR-039**: An instance operator MUST be able to disable the feature server-wide and MUST supply a credential encryption key; without it, feeds with authentication cannot be added.
- **FR-040**: Feed creation, edits (with the names of changed fields only, never values of secrets), deletion, company-network changes, and feed-link resets MUST be audited.
- **FR-041**: The feature MUST be available through documented, versioned public API endpoints for listing (optionally per channel; only channels the caller can access), creating, previewing, editing, deleting, exporting, importing, and resetting feed links, and MUST send real-time events for feed add/update/remove to users who can access the channel.
- **FR-042**: Feature MUST be available on Cloud Standard and Plus plans and all self-hosted plans, and be documented in user-facing help and API documentation.
- **FR-043**: Aggregate usage figures (feeds per organization, items posted per day, fetch failures by cause, feed-link requests per day and cache hit rate) MUST be collected.

### Key Entities

- **Channel Feed**: An organization-owned subscription to an external feed: name, address, destination channel and topic template, interval, authentication (type, identifiers, write-only secret), company-network mark, creator (display only), paused state, and fetch status (validators, last fetch time/status, failure count, creation date).
- **Feed Item Record**: Remembers which items of a feed have been seen/posted (by a hash of their identifier) and the resulting message, to guarantee no duplicates.
- **Feed Bot**: The organization-wide system sender for all feed posts and health notices.
- **Feed Link Secret**: A per-user secret behind that user's signed feed links; regenerating it resets all their links.
- **Who-can-add-feeds Setting**: Organization-level group permission.
- **Feed Link**: A signed (or, for web-public views, unsigned) address representing one view for one reader.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can go from opening the Add-a-feed form to a saved, working feed in under 2 minutes without any command-line tools.
- **SC-002**: 100% of feeds continue to post after their creator is deactivated, changes role, or leaves the channel.
- **SC-003**: No item is ever posted twice for a feed in test runs covering address edits, channel moves, overlapping polls, and retries.
- **SC-004**: A feed link keeps returning a valid feed through 100% of the listed events (renames, moves, archive/unarchive, subscription, name/email/settings changes) and fails only after reset or deactivation.
- **SC-005**: No secret (password, token, signature secret) appears in any UI, API response, event, log, audit entry, notice, or export in security review.
- **SC-006**: A view with hundreds of readers polling every few minutes is rendered at most once per 5-minute period, and a user never receives content they cannot see.
- **SC-007**: Within 90 days of GA, 25% of Standard/Plus organizations have at least one active feed.
- **SC-008**: Within 90 days of GA, `zulip_rss` support tickets fall by 70%.
- **SC-009**: Within 90 days of GA, the feed-link cache hit rate is above 90%.
- **SC-010**: A feed that starts failing results in a visible explanation in its topic within 3 poll intervals, with no need to consult server logs.

## Assumptions

- Items from the PRD's Open Questions (a `{category}` topic placeholder, digest mode, reactions in JSON Feed, mobile "Copy feed link") are out of scope for this specification and deferred.
- The beta includes feeds in, company-network feeds, and feed links; OPML export/import (User Story 7) ships at GA.
- "Subscribed to the channel" means a current subscriber. For private channels the user's access is required, and a guest subscriber is treated as any other subscriber for maintenance.
- Where the PRD says feed links keep working when a user "unsubscribes", this is interpreted as the link itself staying valid; the content returned is always limited to what the user can currently access (decision: valid empty/partial feed rather than an error, to avoid readers dropping the feed, but no leakage).
- The PRD's description of signing "the narrow path" is interpreted so that the signature is bound to the view's stable identifiers, not to names, because the PRD also requires links to survive renames.
- The PRD's single shared cache per narrow path is interpreted as above (FR-034) because personal views and access-dependent channel views cannot safely share a cache entry.
- Company-network fetching, by design, has wider network reach than ordinary feed fetching; the PRD authorises only administrators to enable it. This specification additionally restricts who can change the address of such a feed and limits what failure details are exposed to channel members (FR-021, FR-026), since otherwise any channel member could use it to probe internal hosts.
- Credentials are re-entered when the destination host changes (FR-021); this is a deliberate deviation toward safety from the PRD's "edit the address freely" wording.
- OPML export includes authentication type and non-secret identifiers (username, header name) but never secrets, per goal G5; imported feeds that need credentials stay inactive until credentials are entered.
- Notice excerpts redact configured credentials; the PRD's 500/2,000-character excerpt limits are kept.
- Existing organization features (user groups, channel permissions, web-public settings, audit log, events) are reused as-is.
- Mobile apps are out of scope for the initial release.
