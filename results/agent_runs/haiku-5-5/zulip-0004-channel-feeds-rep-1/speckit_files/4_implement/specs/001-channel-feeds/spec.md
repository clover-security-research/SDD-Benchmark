# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds` (not created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Channel Feeds — subscribe a channel topic to an RSS, Atom or JSON Feed address from the Zulip UI so new items arrive as messages (feeds in); and give every Zulip view (channel, topic, @-mentions, starred, DM conversation, search) a feed link that feed readers can poll (feeds out). Source: Channel Feeds PRD, approved for build 2026-12-03; beta 2027-03-29, GA 2027-06-07."

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by importance. Each story is independently testable and delivers value on its own.
-->

### User Story 1 - Add a feed that posts into a channel topic (Priority: P1)

A member who is allowed to add feeds pastes the address of an RSS, Atom or JSON Feed, chooses a channel and topic, previews what will be posted, and saves. The feed then keeps posting new items as messages without anyone running a script or keeping a bot API key on a machine.

**Why this priority**: This is the core "feeds in" capability and replaces the `zulip_rss` script that today stops quietly when its maintainer leaves. Without it, nothing else in this feature has value.

**Independent Test**: As a member in `can_add_feeds_group`, add a public feed address to a channel, preview it, save it, and confirm that the three newest items appear in the chosen topic and that a new item published later appears after its polling interval.

**Acceptance Scenarios**:

1. **Given** a member allowed to add feeds and a valid public feed address, **When** they enter the address, pick a channel and topic, and click Preview, **Then** the three newest items are shown exactly as they will appear as messages, and nothing has been posted yet.
2. **Given** a previewed feed, **When** the member saves it, **Then** the three newest items are posted to the chosen topic, and every older item is recorded as seen but never posted.
3. **Given** a saved feed with a 15-minute interval, **When** a new item is published on the source site, **Then** it appears in the topic as one message within the next polling cycle after the interval has elapsed.
4. **Given** a member who is not in `can_add_feeds_group`, **When** they open the add-feed flow, **Then** they cannot save a feed, and the add-feed entry points are not offered to them.
5. **Given** a private channel, **When** a feed is saved into it, **Then** the Feed Bot is subscribed to that channel so it can post there.

---

### User Story 2 - Read any Zulip view in a feed reader (Priority: P1)

A user opens a view in Zulip (a channel, a topic, their @-mentions, starred messages, a DM conversation or a search), chooses **Copy feed link**, and pastes the link into an external feed reader. The reader shows the 50 newest messages in that view and keeps working over time, even when the user's channels, names or subscriptions change.

**Why this priority**: This is the "feeds out" half of the feature and is needed for beta alongside feeds in (PRD §9). It is independently valuable to users who never add feeds.

**Independent Test**: Copy a feed link for a topic and for the user's @-mentions view, paste each into a feed reader, and confirm the readers show the correct messages. Then rename the channel and unsubscribe from it, and confirm that both links still load.

**Acceptance Scenarios**:

1. **Given** a user viewing a channel topic, **When** they choose **Copy feed link** and open the link in a feed reader without signing in, **Then** the reader shows the 50 newest messages in that topic, newest first, with sender name, avatar, timestamp and a link back to each message.
2. **Given** a user with an @-mentions view, **When** they copy the link and open it in a reader, **Then** the reader shows only messages that mention that user.
3. **Given** a saved feed link, **When** the channel is renamed, the topic is moved or renamed, the channel is archived and later unarchived, or the user changes their name, email or settings, **Then** the link keeps returning the same view's messages.
4. **Given** a saved feed link, **When** the user unsubscribes from the channel, **Then** the link keeps working and does not show messages from channels the user can no longer access.
5. **Given** a user who clicks **Reset my feed links**, **When** a reader requests a previously copied link, **Then** the request is refused and the user is given a newly copied link.
6. **Given** a user whose account is deactivated, **When** a reader requests one of their links, **Then** the request is refused.
7. **Given** a feed link for a web-public channel or topic, **When** anyone on the internet opens it without any signature, **Then** the view is returned; for any other view, a link without a valid signature is refused.
8. **Given** a message that is edited or deleted after it appeared in a feed, **When** the reader next fetches the feed, **Then** the item shows the edited text, or is absent if the message was deleted.

---

### User Story 3 - Keep a feed running when people change (Priority: P1)

The feed belongs to the organization. When the person who added it leaves, changes role or unsubscribes from the channel, the feed keeps posting. Any channel member can fix a noisy or broken feed (pause it, change its topic, interval or address) without going through its creator.

**Why this priority**: Two of the three top causes of `zulip_rss` support tickets ("the bot stopped posting", "who owns this bot?") are addressed here, and it is the main reason the feature exists (G2). It is P1 because a feed that dies with its creator recreates the current problem.

**Independent Test**: Create a feed as user A, deactivate user A, then confirm the feed still posts. Then, as a member of the channel who did not create the feed, pause the feed, change its topic, resume it, and confirm no already-posted items are reposted.

**Acceptance Scenarios**:

1. **Given** a feed created by a user, **When** that user is deactivated, changes role, or unsubscribes from the channel, **Then** the feed continues to fetch and post on schedule, and still shows the creator's name for reference.
2. **Given** a member subscribed to the channel a feed posts into who did not create it, **When** they pause the feed, **Then** no further items are fetched or posted until it is resumed.
3. **Given** a channel member, **When** they change a feed's topic, interval or address, **Then** the change takes effect and the feed's posted history is kept.
4. **Given** a feed whose address is changed or that is moved to another channel, **When** its next fetch returns items that were already posted, **Then** those items are not posted again.
5. **Given** a user who is neither the creator, an organization administrator, nor subscribed to the feed's channel, **When** they try to edit, pause or delete the feed, **Then** the action is refused.
6. **Given** a feed, **When** an organization administrator or the creator deletes it, **Then** it stops fetching and its messages already posted remain in the channel.

---

### User Story 4 - Subscribe to intranet feeds (Priority: P2)

An organization administrator adds a feed hosted on the company network (for example a Jenkins or Confluence server). The preview cannot reach it from the public internet path, so the administrator marks the feed as on the company network. The feed then fetches and posts like any public feed.

**Why this priority**: Intranet feeds were the top unmet need of design partners (48 tickets), but many organizations have only public feeds, and the feature is useful without this story.

**Independent Test**: As an administrator, add a feed on a host reachable only from the Zulip server's own network. Confirm that the preview fails without the mark, succeeds after the mark is set, and that the feed then posts on schedule.

**Acceptance Scenarios**:

1. **Given** an address reachable only from the Zulip server's network, **When** an administrator previews it without the company-network mark, **Then** the preview reports the connection failure and offers the company-network option.
2. **Given** the same address, **When** the administrator marks it as on the company network and previews, **Then** the three newest items are shown.
3. **Given** a non-administrator member who adds a feed, **When** they look at the feed's options, **Then** they cannot mark the feed as on the company network, and the mark is shown as a building icon in the feeds panel for any feed that has it.
4. **Given** a feed marked as on the company network, **When** it is scheduled to fetch, **Then** it is fetched using the server's own network route rather than the restricted public route used for other feeds.

---

### User Story 5 - Keep feed credentials secret (Priority: P2)

A member adds a feed that requires a login (username and password, or a header token). Once saved, the credential is never shown again, to anyone. To change it, the user enters a new value.

**Why this priority**: Required for private feeds and for G5, but most feeds do not need credentials, so this is a second-tier story. It is non-negotiable before any authenticated feed is shipped.

**Independent Test**: Add a feed with Basic authentication, save it, then open its edit form and inspect the feed list, the API responses and an export. Confirm the secret appears nowhere, and that a feed with the new secret fetches successfully after it is entered.

**Acceptance Scenarios**:

1. **Given** a feed saved with Basic or header-token authentication, **When** anyone views the feed in the UI, the feeds panel, the API or an export, **Then** the secret value is not shown; the edit form shows only that a secret is set.
2. **Given** a feed with a saved secret, **When** the user enters a new secret in the edit form, **Then** the feed uses the new secret on its next fetch.
3. **Given** a feed that requires authentication on an instance with no credential key configured, **When** a user tries to save it, **Then** the save is refused with a clear explanation, and feeds without authentication are unaffected.

---

### User Story 6 - Understand and repair a failing feed (Priority: P2)

When a feed keeps failing, the channel sees why without asking an administrator to check logs. The feed posts a single notice in its topic that says what the site returned. If failures continue for 7 days, the feed is paused and the notice is updated.

**Why this priority**: "The bot stopped posting" was the largest support cause. Visible failure reasons reduce that work, but the feed still functions without this story.

**Independent Test**: Point a feed at an address that returns HTTP 500. Confirm that after three consecutive failed fetches one notice appears in the topic with the status and the start of the body, that the notice is not repeated for each later failure, and that after a simulated 7 days of failures the feed is paused and the notice is updated.

**Acceptance Scenarios**:

1. **Given** a feed whose fetches fail, **When** the third consecutive fetch fails, **Then** exactly one notice is posted in the feed's topic showing the HTTP status or connection error and the first 500 characters of the response body.
2. **Given** a feed with an open failure notice, **When** fetches keep failing, **Then** no further notices are posted for the same failure streak.
3. **Given** a feed that has failed continuously for 7 days, **When** the seventh day passes, **Then** the feed is paused and the notice is updated to say so.
4. **Given** a feed that starts succeeding again, **When** its fetch succeeds, **Then** its failure count resets and its feeds panel status shows success.

---

### User Story 7 - Preview and fix a feed address that the site does not serve as a feed (Priority: P2)

When a preview shows that the address did not return a feed, the person sees the HTTP status and the start of what the site returned (for example a login page, an error or a moved notice), so they can correct the address without guessing.

**Why this priority**: This is the diagnostic half of the preview and shortens setup, but it can be delivered after the happy path.

**Independent Test**: Preview an address that returns an HTML login page. Confirm the preview shows the status and the first 2,000 characters of the body, and that no feed is saved unless the person saves it.

**Acceptance Scenarios**:

1. **Given** an address that returns a non-feed response, **When** the person clicks Preview, **Then** the preview shows the HTTP status and the first 2,000 characters of the response body.
2. **Given** an address that redirects permanently to a new location, **When** the feed is next fetched, **Then** the stored address is updated to the new location and later fetches use it.
3. **Given** an address that redirects more than 5 times, **When** it is fetched, **Then** the fetch fails and is reported as a failed fetch.

---

### User Story 8 - Find and manage feeds in a channel (Priority: P2)

A channel member opens the channel's feeds panel and sees every feed that posts into it, with its name, address host, topic, last fetch status and creator. The same list is available to organization administrators for all feeds.

**Why this priority**: It makes story 3 usable (channel members can find and fix feeds) but is not needed for a single feed to work.

**Independent Test**: Create two feeds in one channel and one in another. Open the first channel's feeds panel and confirm exactly the two feeds appear with the listed fields.

**Acceptance Scenarios**:

1. **Given** a channel with two feeds, **When** a member opens the channel's feeds panel, **Then** exactly those two feeds are listed with name, address host, topic, last fetch status and creator.
2. **Given** a user who cannot access a channel, **When** they list feeds, **Then** feeds posting into that channel are not shown to them.

---

### User Story 9 - Move feeds between organizations (Priority: P3)

An administrator exports an organization's feeds as an OPML file and imports it into another organization, matching channels by name. Feeds whose channel does not exist there go to a channel the administrator chooses.

**Why this priority**: Needed for Halden's consolidation and for GA, but not for beta (PRD §9).

**Independent Test**: Export an organization with three feeds. Import the file into a second organization where two channel names match and one does not. Confirm that the matched feeds land in their channels, the unmatched one lands in the chosen channel, and all three have the same addresses, intervals and topics.

**Acceptance Scenarios**:

1. **Given** an organization with feeds, **When** an owner or administrator exports, **Then** the file contains each feed's name, address, channel name, topic, interval and authentication type, and contains no secret values.
2. **Given** an exported file, **When** an owner or administrator imports it into another organization, **Then** each feed is matched to the channel with the same name, and unmatched feeds go to the channel chosen at import time.
3. **Given** an imported feed that has an authentication type but no secret, **When** the import completes, **Then** the feed is created paused and marked as needing its secret, and the import summary lists it.
4. **Given** an OPML file from another feed reader, **When** an owner or administrator imports it, **Then** the entries that have a usable feed address are imported and the rest are listed as skipped.

---

### User Story 10 - Migrate from the zulip_rss bot (Priority: P3)

An organization with an active `zulip_rss` bot sees, on the RSS integration help page, a one-click option to replace the bot with a channel feed for each of its feeds.

**Why this priority**: It reduces the existing support load, but organizations can always set up feeds manually.

**Independent Test**: In an organization with an active RSS bot, open the RSS integration page and confirm that the migration option is shown, and that using it creates a feed with the same address and channel, and that items already posted are not reposted.

**Acceptance Scenarios**:

1. **Given** an organization with an active RSS bot, **When** an administrator views the RSS integration page, **Then** a "Replace this bot with a channel feed" action is offered.
2. **Given** the action is used, **When** the feed is created, **Then** it uses the bot's feed address and channel, and the new feed does not repost items the bot already posted.

### Edge Cases

- A feed address that points to a page that is not a feed, a login page, or a 404 with a body: the preview shows status and body; saving is still allowed only after the person confirms they want to save.
- A feed item with no `guid`/`id`: the item is identified by its link; an item with neither is not posted and counts as a failed item in the feed's status.
- A feed that publishes more than 10 new items in one fetch: 10 messages are posted and one "and N more" message summarises the rest.
- A feed whose response exceeds the size cap or does not finish within the timeout: treated as a failed fetch and reported like other failures.
- A feed that is paused and then resumed: items published during the pause are posted on resume, subject to the per-fetch limit, and nothing is posted twice.
- Two feeds that publish the same item: each feed posts it once, into its own topic.
- A user who is deactivated while a reader is polling: the next request is refused, and the reader's feed stops showing new messages.
- A channel that is archived: its feeds stop posting; they resume when the channel is unarchived.
- A view with no messages (for example a new topic): the feed is served as valid but empty.
- A message in a feed view that was sent to a channel the reader can no longer access: it is not shown.
- Feed readers polling a busy channel many times per minute: the response is the same for all readers within a short period, and the server does not re-render the view for each request.
- A feed's posted messages are deleted by a moderator: the feed does not repost them.
- An instance with channel feeds switched off: feed menus, panels and feed links are not offered, and existing feed links return not found.

## Requirements *(mandatory)*

### Functional Requirements

**Adding feeds (User Stories 1, 4, 7)**

- **FR-1**: The system MUST accept RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1 addresses that use `http` or `https`.
- **FR-2**: The system MUST identify each item by its feed identifier (`guid` or `id`), falling back to the item's link when no identifier is given.
- **FR-3**: Each feed MUST have a name (defaulting to the feed's title), an address, a channel, a topic, a polling interval of 5, 15, 30 or 60 minutes (default 15), and an authentication setting of none, Basic, or header token.
- **FR-4**: The topic MUST default to the feed's title and MAY contain the placeholders `{feed}` and `{author}`, which are replaced with the feed's name and the item's author.
- **FR-5**: A member MUST be able to preview a feed before saving it. Preview MUST fetch the address immediately using the entered settings and show the three newest items as they would appear as messages, without posting anything.
- **FR-6**: When preview cannot read the address as a feed, it MUST show the HTTP status (or the connection error) and the first 2,000 characters of the response body.
- **FR-7**: Any channel that the user can see in the channel picker MUST be selectable. When a feed is saved into a private channel, the Feed Bot MUST be subscribed to that channel.
- **FR-8**: On save, the system MUST post the three newest items and record every other current item as seen, so that it is never posted.
- **FR-9**: Adding a feed MUST be limited to users in the organization's **Who can add feeds** setting (`can_add_feeds_group`), which defaults to all members and does not include guests unless an administrator adds them. Preview MUST be limited in the same way.

**Running feeds (User Stories 1, 3, 6)**

- **FR-10**: Each feed MUST be fetched on its polling interval. The fetch MUST send the validators from the previous response so that unchanged feeds cost little, and MUST treat a not-modified response as having no new items.
- **FR-11**: Redirects MUST be followed up to 5 times. On a permanent redirect, the stored address MUST be updated to the new location.
- **FR-12**: Each new item MUST be posted as one message from the Feed Bot, containing a bold linked title, an author and date line, and the item's summary converted to Zulip formatting and truncated at 1,000 characters, in the format shown in Appendix B of the PRD.
- **FR-13**: A single fetch MUST post at most 10 messages for a feed; any remaining new items MUST be summarised in one "and N more" message.
- **FR-14**: After 3 consecutive failed fetches, the Feed Bot MUST post exactly one notice in the feed's topic giving the HTTP status (or connection error) and the first 500 characters of the response body. No further notice is posted for the same failure streak.
- **FR-15**: After 7 consecutive days of failed fetches, the feed MUST be paused, and the failure notice MUST be updated to say so.
- **FR-16**: Posts MUST be made by the Feed Bot and not by any person's account, so that feeds keep running when people change role, leave channels or leave the organization.
- **FR-17**: A feed MUST keep running when its creator is deactivated, changes role, or unsubscribes from its channel. The creator MUST remain visible on the feed for reference.
- **FR-18**: Items that have already been posted MUST never be posted again by the same feed, including after edits, address changes, channel moves, pauses and resumes.

**Maintaining feeds (User Stories 3, 8)**

- **FR-19**: A feed MUST be editable, pausable, resumable and deletable by its creator, by organization administrators and by any user subscribed to the feed's channel.
- **FR-20**: The user MUST be able to change a feed's name, address, channel, topic, interval, authentication and paused state. Changing any of these MUST keep the feed's identity, posted history, settings and creator.
- **FR-21**: Each channel MUST show a **Feeds** panel listing every feed posting into it, with name, address host, topic, last fetch status and creator.
- **FR-22**: Changes to a feed (creation, edits, pauses, deletion) MUST be recorded in the organization's audit log, listing the names of changed fields but not their secret values.

**Company-network feeds (User Story 4)**

- **FR-23**: Only organization owners and administrators MUST be able to mark a feed as on the company network, in the preview, the edit form or the API. Other users MUST NOT be able to set or clear this mark.
- **FR-24**: Feeds marked as on the company network MUST be fetched using the server's own network route, with the same timeout and size limits as other feeds. Other feeds MUST be fetched using the restricted public route.
- **FR-25**: Feeds marked as on the company network MUST show a building icon in the feeds panel.
- **FR-26**: Changes to the company-network mark MUST be recorded in the audit log.

**Credentials (User Story 5)**

- **FR-27**: Usernames, passwords and header-token values MUST be stored encrypted at rest, using a key provided by the instance operator.
- **FR-28**: Stored secrets MUST never be displayed again after they are saved, to any user, administrator, API client or export. The edit form MUST show only that a secret is set. Changing a secret requires entering a new value.
- **FR-29**: Secrets MUST be used only by the fetch process, and only for the duration of a request.
- **FR-30**: A feed that needs authentication MUST NOT be saveable on an instance where the credential key is not configured, and the user MUST be told why.

**Feed links (User Story 2)**

- **FR-31**: Every view a user can currently open MUST offer **Copy feed link**: channel, topic, @-mentions, starred messages, DM conversation or group DM, and search. The option MUST NOT be offered for views the user cannot open.
- **FR-32**: A feed link MUST have the form `https://<organization>/feed/<narrow path>.atom` (or `.json` for JSON Feed 1.1), where the narrow path is the same as the view's address after the narrow prefix, and MUST include the user's identifier and a signature that only that user's secret can produce.
- **FR-33**: A feed link MUST be refused when its signature does not match, when the user is deactivated, or when the user has reset their links. Comparison MUST NOT leak information through response timing.
- **FR-34**: Feed links MUST keep working through channel renames, topic moves and renames, channel archiving and unarchiving, changes to the user's channel subscriptions, and changes to the user's name, email and settings.
- **FR-35**: A user MUST be able to reset their feed links from personal settings. Reset invalidates all links the user has copied, and offers a new link.
- **FR-36**: A feed link MUST return the 50 newest messages in the view, newest first, with rendered message content, sender name and avatar, timestamp and a link to the message in Zulip. Edits MUST update the item and deleted messages MUST be removed.
- **FR-37**: For channels and topics that are web-public, **Copy feed link** MUST offer a link that anyone can use without a signature. For any other view, a link without a valid signature MUST be refused.
- **FR-38**: Feed links for views whose messages the reader is not allowed to see MUST NOT show those messages.

**Export and import (User Story 9)**

- **FR-39**: Owners and administrators MUST be able to export the organization's feeds as an OPML 2.0 file. The file MUST contain each feed's name, address, channel name, topic, interval and authentication type, and MUST NOT contain any secret value.
- **FR-40**: Owners and administrators MUST be able to import an OPML file from this product or from another feed reader. Feeds MUST be matched to channels by name; unmatched feeds MUST go to a channel chosen at import time.
- **FR-41**: An imported feed that requires authentication MUST be created paused and marked as needing its secret, and the import summary MUST list it.

**Management and access (Personas, §9 rollout)**

- **FR-42**: An instance operator MUST be able to turn channel feeds on or off for the whole server. When off, feed menus, panels, the feed-link routes and the feeds API MUST be unavailable.
- **FR-43**: Feed management in organization settings MUST be available to owners and administrators, including the **Who can add feeds** setting.
- **FR-44**: Feeds MUST be available on all Zulip Cloud plans offered as Standard and Plus, and on all self-hosted plans.
- **FR-45**: The RSS integration help page MUST link to the migration action described in User Story 10.

**Performance (G6)**

- **FR-46**: The rendered output of a feed link MUST be reused for at least 5 minutes for all requests for the same view and format, so that the view is rendered at most once per 5 minutes regardless of the number of readers.
- **FR-47**: Feed readers that send the validators from a previous response MUST receive a not-modified response when the view has not changed.
- **FR-48**: A fetch MUST time out after 10 seconds and MUST NOT read more than 2 MB of response body; exceeding either is a failed fetch.

### Key Entities *(include if feature involves data)*

- **Channel feed**: A subscription of one channel topic to one external feed address. Has a name, address (updated on permanent redirect), channel, topic template, polling interval, paused state, authentication type (with its secret stored encrypted and never shown again), company-network mark, creator (kept for display), and fetch status (last fetch time, last result, consecutive failure count, validators from the last response). Belongs to exactly one organization.
- **Feed item record**: One remembered item for one channel feed, identified by a hash of its identifier, linked to the message it produced when one was posted, with the time it was first seen. Unique per channel feed and item identifier; used to guarantee no repost.
- **Feed link secret**: A per-user secret that signs that user's feed links. Replaced when the user resets their feed links.
- **Feed bot**: The organization's system sender for all posts made by channel feeds, not tied to any person's account.
- **Feed export/import file**: An OPML 2.0 document describing a set of channel feeds without secrets.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member with permission can add a working public feed, from the address to the first posted items, in under 3 minutes without leaving the product.
- **SC-002**: At least 95% of new items published by a feed appear in the target topic within one polling interval plus 2 minutes.
- **SC-003**: No feed stops posting because of the departure, role change or deactivation of its creator: 100% of feeds in a test organization keep posting after their creator is deactivated.
- **SC-004**: A channel member can pause, change the address of, and resume a feed created by someone else in under 2 minutes, and no already-posted item is reposted in the process.
- **SC-005**: A feed reader that copies a view's link can display the view's messages without signing in, and the link still works after the channel is renamed, the topic is moved, and the user unsubscribes from the channel.
- **SC-006**: Zero instances in testing where a stored feed secret is shown again in the UI, the API, an export, or an administrator's view.
- **SC-007**: A popular channel view with hundreds of readers is rendered at most once every 5 minutes, with at least 90% of reader requests answered from reuse.
- **SC-008**: Within 24 hours of a feed starting to fail, its channel sees one notice explaining the failure, without any administrator action.
- **SC-009**: Support tickets about `zulip_rss` bots falling silent fall by at least 70% within 90 days of general availability.
- **SC-010**: At least 25% of Standard and Plus organizations have at least one active channel feed within 90 days of general availability.

## Assumptions

- **Scope for beta**: Feeds in (User Stories 1, 3–8), feed links (User Story 2), and the Feed Bot ship together for the 2027-03-29 beta. OPML export and import (User Story 9) ship at GA on 2027-06-07. Migration from `zulip_rss` (User Story 10) ships with beta because it is a help-page link only, and is treated as optional if it slips.
- **Requirement IDs**: Functional requirements are renumbered FR-1 to FR-48 in Spec Kit form and grouped by topic. They do not match the PRD's FR-1 to FR-23 numbering, so PRD traceability is by content, not by ID.
- **Out of scope (per PRD non-goals)**: posting to external feeds or websites; full-article scraping; podcast and media enclosures beyond a link; a feed-reading UI inside Zulip; feeds that span organizations.
- **Out of scope for this release**: the topic placeholder `{category}` (PRD open question 1) — deferred beyond GA; digest mode for busy feeds (PRD open question 2) — the per-fetch limit in FR-13 is sufficient for beta; reactions in JSON Feed links (PRD open question 3) — deferred as low priority; a **Copy feed link** entry in the mobile view menu (PRD open question 4) — deferred, desktop web app only.
- **Decision on credentials and import**: The PRD requires both that secrets are never exported (G5) and that import needs no re-entry (FR-22). These conflict for authenticated feeds. Decision: export includes the authentication type, username and header name but never the secret; imported authenticated feeds are created paused and need the secret entered once (FR-41). Unauthenticated feeds import with no re-entry. Owners should confirm this with the PRD owner before GA.
- **Decision on company-network fetching**: Company-network fetching bypasses the restricted public route, which means a feed marked by an administrator can make the server contact internal hosts. Only owners and administrators can set this mark (FR-23), and every change is audited (FR-26). This is a security-sensitive decision and is recorded here so that the planning step can review it before implementation.
- **Feed link visibility**: A channel or topic feed shows the same messages to any reader who holds a valid link for that user, and reflects the user's current access. A link therefore grants that user's view of messages to anyone who holds the link; users are expected to treat links like credentials. Reset (FR-35) is the means to revoke them.
- **Web-public views**: Links without a signature are offered only for web-public channels and topics, and show only messages that anonymous visitors could already see.
- **Polling freshness**: The 5-minute reuse window for feed links (FR-46) means readers can see a new message up to 5 minutes late. This is accepted for G6.
- **Failure notices**: Notices are posted in the feed's topic, so they are visible to channel members, and they include up to 500 characters of the response body. Response bodies may contain internal information for company-network feeds; this is accepted because only the channel members who can already see the feed's topic will see it.
- **Plans and availability**: Plan rules follow the PRD: Standard and Plus on Zulip Cloud, all self-hosted plans. Channel feeds can be disabled per server by the instance operator.
- **Credential key**: The instance operator provides the credential key during installation. Without it, only unauthenticated feeds can be used (FR-30).
- **Existing systems reused**: Message search and narrowing rules, the existing Notification Bot and Welcome Bot pattern for system senders, the existing outbound-request controls for public fetches, and the existing audit log are reused rather than replaced.
- **Constitution**: `.specify/memory/constitution.md` still contains the unfilled template placeholders, so no project principles were applied to this specification. The repository's own rules in `AGENTS.md` were used instead.
- **Clarifications**: Every open choice above was resolved by a documented decision; none is left open in the specification.
