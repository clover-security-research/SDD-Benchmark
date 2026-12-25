# Feature Specification: Channel Feeds

**Feature Branch**: `001-channel-feeds`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Channel Feeds: Bring the web's updates into your topics, and take any Zulip view with you to your feed reader." (Approved for build, design review 2026-12-03. Beta 2027-03-29, GA 2027-06-07.) References of the form "PRD FR-n" and "PRD Gn" below point to that document.

## Overview

Channel Feeds has two halves:

- **Feeds in**: an organization subscribes a channel topic to an RSS, Atom or JSON Feed address, and new items arrive as messages from a built-in Feed Bot. This replaces running the `zulip_rss` script on a separately maintained machine.
- **Feeds out**: any view a user can open in Zulip has a feed link that works in an ordinary feed reader.

Where goals in the PRD conflict with each other or with Zulip's existing access rules, this specification picks one behavior. Each such decision is listed under [Decisions that refine the PRD](#decisions-that-refine-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a feed to a channel topic (Priority: P1)

A user who is allowed to add feeds pastes a feed address, picks a channel and topic, previews the newest items, and saves. New items then arrive in the topic without anyone running a script.

**Why this priority**: This is the most requested capability (488 votes) and everything else about incoming feeds depends on it.

**Independent Test**: Add a public feed through the interface, confirm three items are posted, publish a new item at the source, and confirm that only that item is posted at the next check.

**Acceptance Scenarios**:

1. **Given** a permitted user and a valid feed with 20 items, **When** they preview it, **Then** they see the three newest items as they will appear, and nothing is posted.
2. **Given** that preview, **When** they save, **Then** exactly the three newest items are posted by the Feed Bot, and the other 17 are never posted.
3. **Given** a saved feed, **When** the source publishes an item, **Then** one message with a bold linked title, an author and date line, and a summary appears at the next check.
4. **Given** an address that returns a login page, **When** the user previews it, **Then** they see the HTTP status and up to the first 2,000 characters of the response as plain text.
5. **Given** a channel the user can see but may not post in, **When** they try to save a feed into it, **Then** the save is refused with an explanation.
6. **Given** an item whose text contains a wildcard mention, a user mention or a slash command, **When** it is posted, **Then** nobody is notified by it and no command runs.

---

### User Story 2 - Maintain a feed that others added (Priority: P1)

An on-call channel member pauses a noisy feed, updates its address after a site move, and resumes it, without finding whoever added it. The feed keeps running when its creator leaves.

**Why this priority**: "The bot stopped posting" and "who owns this bot?" are two of the top three support causes.

**Independent Test**: Have one user add a feed, deactivate them, then have another channel member pause, edit and resume it, and confirm nothing is reposted.

**Acceptance Scenarios**:

1. **Given** a feed whose creator is deactivated, demoted or unsubscribed, **When** its next check is due, **Then** it runs as usual and still shows its creator.
2. **Given** a subscriber who may post in the channel, **When** they pause, edit, resume or delete the feed, **Then** the change succeeds.
3. **Given** a subscriber to an announcement-only channel who may not post there, **When** they try to change its feed, **Then** the change is refused.
4. **Given** a feed with a saved password, **When** a maintainer changes its address to a different site without entering credentials, **Then** the saved credentials are discarded, the new site never receives them, and the maintainer is told this before saving.
5. **Given** a feed moved to a new address whose items have new identifiers, **When** it is next checked, **Then** items from before the last successful check are not posted again.
6. **Given** a maintainer moving a feed to another channel, **When** they may not post in the destination, **Then** the move is refused.

---

### User Story 3 - Follow a view in a feed reader (Priority: P1)

A clinician copies the feed links for their @-mentions and a handover topic into Outlook. The folders update, and keep loading without errors after they change teams, but they only ever contain messages the clinician may currently read.

**Why this priority**: This is the core of the second half of the feature, and mistakes here would disclose private messages.

**Independent Test**: Copy links for each kind of view, load them without a Zulip session, compare them with the view in Zulip, then remove access and load them again.

**Acceptance Scenarios**:

1. **Given** any view a user can open, **When** they choose **Copy feed link** and load the link in a reader, **Then** it returns the 50 newest messages they would see in that view, newest first.
2. **Given** a private channel link, **When** the user loses access to the channel, **Then** the next request succeeds as a valid feed that contains no messages and does not reveal the channel's current name or topics.
3. **Given** the same user regains access, **When** the reader next loads the link, **Then** messages appear again without a new link.
4. **Given** a private channel with protected history, **When** two subscribers who joined at different times load its feed, **Then** each sees only messages they can read in Zulip.
5. **Given** two users who each copy the link for their @-mentions, **When** both load within the same few minutes, **Then** each receives only their own mentions.
6. **Given** a topic link, **When** the topic is renamed or moved to a channel the user can read, **Then** the link follows the conversation.
7. **Given** a user who resets their feed links or is deactivated, **When** any old link is next loaded, **Then** it is not found.

---

### User Story 4 - Read intranet feeds (Priority: P2)

An administrator of a self-hosted organization adds a Jenkins feed that is only reachable on the company network. The server operator has already approved that network for feeds, once, so no per-host work is needed.

**Why this priority**: "Can't reach our intranet feed" is the second largest support cause, but it needs operator approval and does not apply to Zulip Cloud.

**Independent Test**: On a self-hosted server, approve one internal range, then confirm a marked feed inside it works, while an unapproved internal address, the server itself and a cloud metadata address stay unreachable.

**Acceptance Scenarios**:

1. **Given** an approved internal range, **When** an administrator's preview of a feed in it fails and they tick **This feed is on our company network**, **Then** the preview succeeds and the feed can be saved.
2. **Given** a user who is not an administrator, **When** they preview or save a feed marked this way, or try to set the mark, **Then** it is refused.
3. **Given** a marked feed, **When** it points or redirects to an unapproved internal address, the Zulip server itself or a link-local address, **Then** the fetch fails and no response content is shown.
4. **Given** a marked feed, **When** a non-administrator changes its address to a different site, **Then** the mark is removed, they are told beforehand that an administrator must restore it, and internal addresses are not reached until then.
5. **Given** no approved networks, or Zulip Cloud, **When** an administrator adds a feed, **Then** the option is unavailable, with an explanation on self-hosted servers of what the operator must configure.

---

### User Story 5 - See and understand feed problems (Priority: P2)

Channel members see which feeds post into their channel and whether each is healthy, and are told once in the topic when a feed breaks.

**Why this priority**: Silent failure is the main complaint about the current script.

**Independent Test**: Make a feed fail three times and confirm one notice; keep it failing for seven days and confirm it pauses.

**Acceptance Scenarios**:

1. **Given** a feed, **When** three checks in a row fail, **Then** one notice appears in its topic, giving the HTTP status or a plain description of the connection problem.
2. **Given** a feed that uses credentials, a private address or the company network, **When** the notice is posted, **Then** it contains no response content and no address beyond the site's host.
3. **Given** a feed that has failed for 7 days, **When** the next check fails, **Then** the feed is paused and the existing notice is updated.
4. **Given** the channel's feeds panel, **When** a member opens it, **Then** each feed shows its name, address host, topic, last status, creator, and a building icon if it is on the company network.

---

### User Story 6 - Public feeds for web-public channels (Priority: P2)

A community member copies a feed link for a web-public channel that anyone on the internet can use.

**Why this priority**: It replaces scraping and is simple to share, but serves only organizations with web-public channels.

**Independent Test**: Load the link with no account, then make the channel non-public and load it again.

**Acceptance Scenarios**:

1. **Given** a web-public channel or topic, **When** a user chooses **Copy feed link**, **Then** they are offered a link that carries no user identity or signature.
2. **Given** that link, **When** the channel stops being web-public, **Then** the next request is not found, even if the feed was served moments earlier.
3. **Given** a channel that is not web-public, **When** its address is requested without a signature, **Then** the response is the same as for a channel that does not exist.

---

### User Story 7 - Move feeds between organizations (Priority: P3)

An administrator exports the organization's feeds as OPML and imports the file elsewhere. Feeds without secrets work immediately; feeds with secrets are listed as needing them.

**Why this priority**: It is planned for GA, after the beta.

**Independent Test**: Export an organization containing public, password-protected and private-address feeds, search the file for the secrets, and import it into a second organization.

**Acceptance Scenarios**:

1. **Given** feeds with passwords, tokens and private addresses, **When** an administrator exports, **Then** the file contains none of those secrets and identifies which feeds need them.
2. **Given** that file, **When** it is imported, **Then** feeds are matched to channels by name, unmatched ones go to the chosen channel, and feeds missing secrets arrive paused and listed as needing them.
3. **Given** an OPML file from another reader, **When** it is imported, **Then** its feeds are added and invalid entries are reported individually.
4. **Given** a file that marks a feed as on the company network, **When** it is imported, **Then** the feed is not marked until an administrator marks it in the new organization.

### Edge Cases

- **Items without identifier or link**: identified by a combination of title, date and content. Items without a title show the start of their summary or the feed name.
- **Duplicate or reordered items**: an item identifier is posted at most once per feed, including when two checks overlap.
- **Edited source items**: an already posted item is not reposted or updated.
- **Undated items after an address change**: unrecognized undated items present at the first check are remembered, not posted.
- **Oversized, slow, deeply nested or malicious documents**: the fetch fails cleanly within the limits; other feeds are unaffected.
- **Item links that are not web links**: shown as plain text.
- **Topic template problems**: a missing author, an over-long result or an empty result falls back to a valid topic; changing the template affects new items only.
- **Archived channel**: its feeds stop being checked without a notice, and continue after unarchiving without a flood of old items. Feed links to it keep working for those who can read it.
- **Channel permissions tightened after a feed was added**: the feed keeps running; maintenance follows the new permissions.
- **Creator lost access to the private channel**: being the creator does not let them see or change the feed.
- **Permanent redirect to another site**: the address is updated, but credentials are neither sent nor carried over; the feed is shown as needing them.
- **Temporary redirect to another site**: followed without credentials.
- **Redirect from secure to insecure**: credentials are not sent.
- **Encryption key missing or changed**: feeds without secrets are unaffected; feeds with secrets report that they must be re-entered.
- **Feature disabled, or plan no longer includes it**: no fetching, posting or feed links; configuration is kept and works again when re-enabled, without a flood.
- **The message that anchors a topic link is deleted**: the link falls back to the topic as it was named when copied.
- **Invalid, tampered or cross-organization links**: all return the same not-found response.
- **Guest limited from seeing other users**: feed content hides the same names and avatars that Zulip hides.

## Requirements *(mandatory)*

### Functional Requirements

#### Adding feeds

- **FR-001**: The system MUST read RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1, identifying items by `guid`/`id`, then by link, then by a fingerprint of the item. (PRD FR-1)
- **FR-002**: A feed MUST have a name (default: feed title), an `http` or `https` address, a channel, a topic (default: feed title; may contain `{feed}` and `{author}`), an interval of 5, 15, 30 or 60 minutes (default 15), and authentication of none, Basic or Header token. (PRD FR-2)
- **FR-003**: Only users in the organization's **Who can add feeds** group MUST be able to preview new feeds or add feeds. The default is Members, only administrators can change it, and it can never include guests.
- **FR-004**: Adding a feed to a channel, or moving one into it, MUST require that the acting user can themselves currently read and post in that channel and, if the feed would start a new topic, start topics there. This MUST be checked on save, not only in the picker. (PRD FR-4)
- **FR-005**: When a feed is saved into a private channel, the Feed Bot MUST be subscribed to it. The subscription MUST NOT give any person additional access.
- **FR-006**: **Preview** MUST fetch immediately with the entered settings, under exactly the same network rules and limits as scheduled checks, show the three newest items as they would be posted, and post nothing. (PRD FR-3)
- **FR-007**: If a response cannot be read as a feed, the preview MUST show its HTTP status and at most the first 2,000 characters as inert plain text, only to the person previewing. If the preview used a saved secret that this person did not enter in the same request, it MUST show the status without response content.
- **FR-008**: On first save only the three newest items MUST be posted; all others present MUST be remembered and never posted. (PRD FR-5)
- **FR-009**: Users MUST be able to start adding a feed from the channel menu and from **Organization settings → Channel feeds**.
- **FR-010**: Previews and other user-triggered fetches MUST be rate limited per user and per organization. The number of feeds per organization MUST be capped (default 1,000, adjustable by the operator).

#### Running feeds

- **FR-011**: Feeds MUST be checked on their interval using conditional requests, following at most 5 redirects. A permanent redirect MUST update the stored address, subject to FR-027 and FR-034. (PRD FR-6)
- **FR-012**: Each fetch MUST be limited to 10 seconds in total and 2 MB after decompression. Parsing MUST NOT load external resources or local files, or expand content without bound.
- **FR-013**: Each new item MUST be one message: bold linked title, author and date line, and a summary converted to Zulip formatting and truncated at 1,000 characters without leaving broken formatting. (PRD FR-7, Appendix B)
- **FR-014**: All text from a feed, including titles, authors, summaries and topic values, MUST be treated as untrusted. It MUST NOT trigger any user, group, channel-wide or topic-wide mention, run commands or create widgets, break out of the message format, or produce links other than `http` and `https`.
- **FR-015**: At most 10 item messages per feed MUST be posted per check; the rest MUST be remembered and summarized in one "and N more" message. (PRD FR-8)
- **FR-016**: Each item MUST be posted at most once per feed, even if checks overlap or are retried.
- **FR-017**: After 3 consecutive failures the Feed Bot MUST post one notice in the feed's topic with the HTTP status or a plain description of the connection problem. For feeds with no credentials, a non-private address and no company-network mark, it MUST also include up to the first 500 characters of the response as inert text. For all other feeds it MUST omit response content and say that it was withheld. (PRD FR-9)
- **FR-018**: After 7 days of continuous failure the feed MUST be paused and the notice updated. A successful check MUST reset the failure count.
- **FR-019**: A feed MUST keep running when its creator is deactivated, changes role or leaves the channel, and MUST continue to show its creator. (PRD FR-10)
- **FR-020**: Slow or failing feeds MUST NOT delay other feeds or other server work.

#### Maintaining feeds

- **FR-021**: A feed MUST be maintainable (edit, pause, resume, delete) by organization owners and administrators, and by non-guest users who can currently post in its channel and are either subscribed to it or the feed's creator. Everyone else MUST be refused. (PRD FR-11)
- **FR-022**: Maintainers MUST be able to change name, address, channel, topic, interval, authentication and paused state. The company-network mark can be changed only under FR-032. (PRD FR-12)
- **FR-023**: Editing MUST preserve the feed's identity, creator and history of posted items. (PRD FR-13)
- **FR-024**: At the first successful check after an address change, unrecognized items that are undated or dated before the last successful check MUST be remembered without posting. Later items MUST be posted normally, so that new identifiers at the new address do not cause reposts.
- **FR-025**: The channel's feeds panel MUST list each feed's name, address host, topic, last status, creator, paused state and company-network icon. It MUST be available to non-guest users who can read the channel, and to administrators. (PRD FR-14, FR-16)

#### Credentials and private addresses

- **FR-026**: Usernames, passwords and header token values MUST be write-only. After saving they MUST NOT appear in the interface, API responses, live updates, exports of any kind, audit entries, notices, logs or error reports, for anyone. The interface shows only that authentication is set, its type and, for header tokens, the header name. (PRD G5)
- **FR-027**: Saved credentials MUST only ever be sent to the site (scheme, host and port) they were entered for. Changing the address to another site, or changing the authentication type or header name, MUST discard them unless new ones are entered in the same change. They MUST NOT be sent to another site through a redirect, a permanent address update or a preview.
- **FR-028**: Because addresses may contain personal tokens, a saved address MUST be shown to everyone only as its host, everywhere FR-026 applies. An edit form leaves the address blank, meaning "keep the current address". The only exception is the export in FR-046.
- **FR-029**: An address MUST be classed as private when it contains user information, a query string or a path segment that looks like a token. The person entering an address MUST see this classification and be able to change it at that time only. If they do not choose, the automatic classification applies. An address updated by a redirect stays private if it was private, and is otherwise reclassified.
- **FR-030**: Credentials and private addresses MUST be encrypted when stored, using a server key kept outside the database. Without that key, feeds that need it cannot be saved, and the user MUST be told why.
- **FR-031**: Header names and values MUST be validated so they cannot inject additional headers or override headers that control request routing or framing. The form MUST warn when credentials will be sent over an unencrypted connection.

#### Company-network feeds

- **FR-032**: Only organization owners and administrators MUST be able to mark a feed as **On our company network** or preview with that mark, in the interface or the API. (PRD FR-15)
- **FR-033**: Marked feeds MUST reach only internal destinations that the server operator has approved for feeds. The operator MUST be able to approve whole networks at once. By default none are approved, and on Zulip Cloud the option MUST NOT be available.
- **FR-034**: The destination rules MUST be applied to the address actually connected to, for every request and every redirect. Loopback, link-local and cloud metadata addresses, and the Zulip server's own internal services, MUST be refused even if they fall in an approved network.
- **FR-035**: Unmarked feeds MUST go through the server's existing outgoing-request protections without exception.
- **FR-036**: If a non-administrator changes a marked feed's address to another site, the mark MUST be removed and the user warned before saving. A permanent redirect to another site MUST NOT carry the mark over.

#### Feed links

- **FR-037**: The view menu of every channel, topic, @-mentions, starred, direct message, group direct message and search view MUST offer **Copy feed link** when the user can open the view, including for guests. (PRD FR-17)
- **FR-038**: Links MUST have the form `https://<org>/feed/<narrow path>.atom?u=<user id>&sig=<signature>`, or `.json` for JSON Feed 1.1. The signature MUST cover the user and the exact view path using a secret unique to that user. Links MUST use stable identifiers for channels, users and conversations, so that topic links follow renames and moves. (PRD FR-18)
- **FR-039**: On **every** request, a signed feed MUST contain only messages its user could read by opening that view in Zulip at that moment. This includes channel access, protected history, guest limits and visibility of other users. A valid signature proves who the link belongs to; it MUST NOT by itself grant access to messages.
- **FR-040**: A validly signed link whose user can no longer read the view, or whose view no longer exists, MUST return a valid, empty feed that reveals nothing about the view beyond what the link itself contains. Links MUST keep working through channel renames, topic moves and renames, archiving, and changes to subscriptions, name, email and settings. (PRD FR-19)
- **FR-041**: All of a user's links MUST stop working immediately when they choose **Reset my feed links** or are deactivated, or when the organization is deactivated. Invalid signatures, unknown users, users of other organizations and deactivated users MUST be indistinguishable from each other in the response.
- **FR-042**: A feed MUST contain the 50 newest messages, newest first, each with rendered content, sender name and avatar, timestamp and a link to the message. Edits MUST appear and deleted messages disappear within 5 minutes. Uploaded files MUST still require normal Zulip access. (PRD FR-20)
- **FR-043**: For web-public channels and topics, **Copy feed link** MUST offer a link without user or signature. It MUST expose only what a logged-out visitor can see, and MUST return not found as soon as the channel is no longer web-public. (PRD FR-21)
- **FR-044**: Reused (cached) feed content MUST never be served to a user who would not receive identical content under FR-039. Signature, account and access checks MUST be made on every request before any reused content or "not modified" answer is returned.
- **FR-045**: Feed links MUST be treated as secrets: signatures and per-user secrets MUST NOT appear in logs, analytics or exports, signed responses MUST NOT be stored by shared caches or indexed by search engines, and the interface MUST warn that anyone with the link can read the view. Feed requests MUST be rate limited, and MUST NOT mark messages read or change the user's presence.

#### Export and import

- **FR-046**: Owners and administrators MUST be able to export feeds as OPML 2.0 with name, address, channel name, topic, interval and authentication type. Credentials MUST be omitted. Private addresses MUST be reduced to their host. Affected feeds MUST be identified as needing these values. Feeds in private channels the exporter cannot see MUST be omitted. (PRD FR-22)
- **FR-047**: Owners and administrators MUST be able to import OPML from Zulip or other readers, matching channels by name and sending unmatched entries to a channel chosen at import. FR-004 applies to every destination. A name that matches a channel the importer cannot use MUST be handled as unmatched. (PRD FR-23)
- **FR-048**: Imported feeds that need secrets MUST be created paused and listed as needing them. Any company-network mark or credentials in the file MUST be ignored and reported. Every other rule for adding a feed applies to each entry.
- **FR-049**: Imports MUST be limited in size and number of entries, MUST NOT load anything the file refers to while reading it, and MUST report the result for each entry.
- **FR-050**: The existing organization data export MUST NOT contain feed credentials, private addresses or feed-link secrets.

#### API, administration and records

- **FR-051**: Listing, previewing, adding, editing, deleting, exporting and importing feeds and resetting feed links MUST be available through the documented API with the same permissions and secrecy as the interface. Listing MUST include only feeds in channels where the user can see the feeds panel (FR-025).
- **FR-052**: Changes to feeds MUST appear live to exactly the users who can list them, and MUST be withdrawn from users who lose that access.
- **FR-053**: Operators MUST be able to turn Channel Feeds off for the whole server (default: on). Organizations MUST be able to use it on Zulip Cloud Standard and Plus and all self-hosted plans.
- **FR-054**: The audit log MUST record who created, updated (changed field names only), deleted, imported or exported feeds, changed the company-network mark, or reset their feed links.
- **FR-055**: Operators MUST be able to see feeds per organization, items posted per day, fetch failures by cause, feed-link requests per day and the share of requests served from reused content, without any message content, addresses or secrets.
- **FR-056**: The RSS integration help page MUST link to a guided replacement that opens the add-feed form and, after the new feed is saved, offers to deactivate the old bot if the user is already allowed to do so.
- **FR-057**: Help center and API documentation MUST cover adding, maintaining and troubleshooting feeds, feed links and their privacy, approving company networks, and moving feeds.

### Key Entities *(include if feature involves data)*

- **Channel feed**: A subscription belonging to one organization, posting into one channel. Has a name, address and its private/not-private class, topic template, interval, authentication type and write-only secret, company-network mark, paused state, creator, health and last-check details.
- **Feed item record**: The memory that a feed has seen an item, whether or not it was posted, and the message it produced if any. Unique per feed and item.
- **Feed Bot**: The built-in sender of all feed messages and notices. It can post in any channel, so permission checks apply to the person configuring the feed.
- **Feed link**: An address for one view, optionally bound to one user by a signature. Links are not stored individually.
- **Feed-link secret**: One per user; replacing it invalidates all their links.
- **Who can add feeds**: Organization permission controlling who can add feeds.
- **Approved feed networks**: Operator-controlled list of internal networks that company-network feeds may reach.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A first-time user can add a public feed, from opening the form to seeing its first messages, in under 2 minutes.
- **SC-002**: 99% of new items from healthy feeds appear within the feed's interval plus 2 minutes.
- **SC-003**: No feed stops because its creator left or changed role, and no item is posted twice after an edit, move, pause or address change.
- **SC-004**: In access tests across every view type, role and channel type, feed links return zero messages that the user could not read in Zulip at the time of the request.
- **SC-005**: Saved credentials, private addresses and feed-link secrets appear zero times in all interface, API, live update, export, notice, audit and log output examined in testing, and are never received by any site other than the one they were entered for.
- **SC-006**: Company-network feeds reach 100% of tested destinations in approved networks and none outside them, including through redirects and changing name lookups.
- **SC-007**: Feed links load without error in at least Outlook, Feedly and one other common reader, and continue to do so after every kind of change listed in FR-040.
- **SC-008**: An organization with 1,000 feeds and a channel feed with 500 readers cause no noticeable slowdown in sending or loading messages, and more than 90% of feed-link requests are served from reused content.
- **SC-009**: 90 days after GA, at least 25% of Standard and Plus organizations have an active feed, and support tickets about `zulip_rss` are down 70%.

## Assumptions

### Decisions that refine the PRD

Nobody was available for clarification, so these conflicts were resolved here. Product and engineering leads should review them.

1. **Losing access empties a feed link; it does not break it.** PRD FR-19 and §6.3 (one plain query and one cache entry for all readers) would let someone removed from a private channel keep reading it, and would share one person's mentions with another. The link keeps loading, which is what FR-19 asks for, but shows only what the user may read now (FR-039, FR-040, FR-044). In flow 4.4, Raj's folder stays error-free; it stays populated only if Raj may still read #ward-7.
2. **Company-network access needs one-time operator approval.** PRD §6.2 bypasses the server's outgoing-request protection on an organization administrator's word. That would expose the server's own services and neighbours, and Zulip's infrastructure on Zulip Cloud. Approving whole networks once avoids the per-host work partners objected to (FR-033, FR-034). Zulip Cloud organizations cannot use intranet feeds.
3. **Credentials and the company-network mark do not follow a feed to another site.** Otherwise any channel member could redirect a feed and capture its password, or probe the internal network (FR-027, FR-036). In flow 4.2, Carmen can still move the feed, but credentials must be re-entered and, for an intranet host, an administrator must re-mark it.
4. **Exports omit secrets.** PRD FR-22 ("without re-entering anything") contradicts G5 ("not in any export"); G5 wins. Feeds without secrets still move with no re-entry (FR-046, FR-048).
5. **Addresses are shown only as hosts.** PRD §4.1 encourages pasting addresses containing personal tokens, which G5 says must never be displayed again (FR-028, FR-029).
6. **Failure notices omit response content for sensitive feeds.** Such responses can echo secrets or internal information into a channel's permanent history. Other feeds keep the excerpt from PRD FR-9 (FR-017).
7. **Adding and maintaining respect posting permission.** The Feed Bot can post anywhere, so relying on "channels you can see" or "any subscriber" would let people post in announcement-only channels through it. Administrators keep the full maintenance access in the PRD. Guests cannot maintain feeds (FR-004, FR-021).
8. **Continuity across changed identifiers uses dates.** The PRD promises no reposts, but a new host often issues new identifiers (FR-024). An item published before the last successful check but first listed after the move may be missed; this was preferred to reposting.
9. **The migration helper is guided, not one-click.** The old script's feed addresses live on the customer's machine, unknown to Zulip (FR-056).

### Scope and defaults

- Phasing: Stories 1–6 ship in beta; Story 7 ships at GA. No beta behavior depends on it.
- Out of scope: the PRD's non-goals, plus its open questions: `{category}` in topics, a digest mode, reactions in JSON Feed and a mobile menu entry.
- "Administrators" includes organization owners throughout.
- Feed links work again if a deactivated user is reactivated without having reset their links. Changing a password does not reset links, as the PRD lists only reset and deactivation.
- There is no organization-wide switch to disable feed links, since the PRD does not ask for one. Links work outside single sign-on, so this is worth raising with Copperleaf Health before beta.
- Messages already downloaded by a feed reader cannot be recalled. Help documentation will say so.
- Items that appear while a feed is paused are posted on resume, subject to the 10-message limit.
- The feature relies on Zulip's existing permission groups, message access rules, message formatting, audit log and outgoing-request protections.
- The project constitution is an unfilled template; `AGENTS.md` and the repository's contributor documentation supply the quality rules.
